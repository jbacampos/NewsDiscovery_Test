"""Cliente da API de documentação (DOC) do GDELT.

Usa o modo ArtList, que retorna metadados dos artigos. O parser é puro
(offline/testável) e o fetch aceita uma sessão injetável.

Parâmetros efetivamente utilizados (todos suportados pela DOC API):
``query``, ``mode``, ``format``, ``maxrecords``, ``startdatetime`` e
``enddatetime``. O filtro de idioma é expresso pelo operador
``sourcelang:`` **dentro** da string de consulta (ex.:
``mercado sourcelang:portuguese``) — mecanismo documentado da DOC API.
Um parâmetro ``language=`` separado **não** é suportado pela API e foi
removido (verificado empiricamente: era ignorado).

A janela temporal padrão é de 7 dias, via ``startdatetime``/``enddatetime``
nos formatos ``YYYYMMDDHHMMSS``.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import requests
from normalize import normalize_many

DOC_API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
USER_AGENT = "NewsDiscovery_Test/0.1"

#: Idiomas suportados e o valor aceito pelo operador ``sourcelang:``.
LANGUAGE_SOURCELANG = {
    "pt": "portuguese",
    "en": "english",
    "es": "spanish",
    "fr": "french",
}

DEFAULT_LANGUAGE = "pt"
DEFAULT_DAYS = 7
DATETIME_FORMAT = "%Y%m%d%H%M%S"


def resolve_language(language: str | None) -> str:
    """Valida e normaliza o código de idioma (pt/en/es/fr)."""
    code = (language or DEFAULT_LANGUAGE).strip().lower()
    if code not in LANGUAGE_SOURCELANG:
        raise ValueError(
            f"Idioma não suportado: {language!r}. "
            f"Use um de: {', '.join(sorted(LANGUAGE_SOURCELANG))}."
        )
    return code


def format_gdelt_datetime(value: datetime) -> str:
    """Formata um datetime no formato exigido pelo ``startdatetime``."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).strftime(DATETIME_FORMAT)


def get_time_window(days: int = DEFAULT_DAYS, *, now: datetime | None = None) -> dict:
    """Janela temporal de ``days`` dias terminando em ``now`` (UTC)."""
    if days is None or days <= 0:
        raise ValueError("A janela temporal deve ser de pelo menos 1 dia.")
    end = now or datetime.now(UTC)
    if end.tzinfo is None:
        end = end.replace(tzinfo=UTC)
    start = end - timedelta(days=days)
    return {
        "days": days,
        "startdatetime": format_gdelt_datetime(start),
        "enddatetime": format_gdelt_datetime(end),
        "start_at": start.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "end_at": end.astimezone(UTC).isoformat().replace("+00:00", "Z"),
    }


def build_query(query: str, *, language: str | None = None) -> str:
    """Acrescenta o operador ``sourcelang:`` à consulta, se houver idioma."""
    text = (query or "").strip()
    if language:
        code = resolve_language(language)
        operator = f"sourcelang:{LANGUAGE_SOURCELANG[code]}"
        if operator.lower() not in text.lower():
            text = f"{text} {operator}".strip()
    return text


def build_query_params(
    query: str,
    *,
    language: str | None = None,
    max_records: int = 25,
    days: int = DEFAULT_DAYS,
    window: dict | None = None,
    startdatetime: str | None = None,
    enddatetime: str | None = None,
) -> dict:
    """Parâmetros da consulta ArtList do GDELT.

    Somente parâmetros suportados pela DOC API são enviados: ``query``
    (com ``sourcelang:`` embutido quando há idioma), ``mode``,
    ``format``, ``maxrecords``, ``startdatetime`` e ``enddatetime``.
    """
    effective_window = window or get_time_window(days)
    params = {
        "query": build_query(query, language=language),
        "mode": "ArtList",
        "format": "json",
        "maxrecords": str(max_records),
        "startdatetime": startdatetime or effective_window["startdatetime"],
        "enddatetime": enddatetime or effective_window["enddatetime"],
    }
    return params


def parse_gdelt_response(payload: object) -> list[dict]:
    """Extrai os artigos do JSON do GDELT. Retorna registros brutos."""
    if not isinstance(payload, dict):
        return []
    articles: list[dict] = []
    for raw in payload.get("articles") or []:
        if not isinstance(raw, dict):
            continue
        articles.append(
            {
                "title": str(raw.get("title") or ""),
                "url": str(raw.get("url") or ""),
                "seendate": str(raw.get("seendate") or ""),
                "domain": str(raw.get("domain") or ""),
                "language": str(raw.get("language") or ""),
                "sourcecollection": str(raw.get("sourcecollection") or ""),
                "snippet": str(raw.get("snippet") or ""),
                "provider": "gdelt",
            }
        )
    return articles


def fetch_gdelt(
    query: str,
    *,
    language: str | None = None,
    max_records: int = 25,
    days: int = DEFAULT_DAYS,
    window: dict | None = None,
    timeout: int = 15,
    session=None,
) -> list[dict]:
    """Busca e normaliza as notícias do GDELT para a consulta."""
    getter = (session or requests).get
    response = getter(
        DOC_API_URL,
        params=build_query_params(
            query,
            language=language,
            max_records=max_records,
            days=days,
            window=window,
        ),
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        # O GDELT pode responder texto (ex.: limite de requisições) em vez de JSON.
        raise RuntimeError(
            "GDELT retornou uma resposta não-JSON (limite de taxa ou erro do servidor)."
        ) from exc
    return normalize_many(parse_gdelt_response(payload), provider="gdelt")
