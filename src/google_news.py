"""Busca de notícias no Google News via RSS público de pesquisa.

O feed RSS público não exige chave de API. O parser XML é puro
(offline/testável) e o fetch aceita uma sessão injetável.

Idiomas suportados: ``pt``, ``en``, ``es`` e ``fr``. Por padrão **não**
há restrição de localização ao Brasil: ``gl`` e ``ceid`` só são enviados
quando uma edição é configurada explicitamente. A janela temporal é
expressa com os operadores de busca ``after:``/``before:``.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import requests
from normalize import normalize_many

RSS_SEARCH_URL = "https://news.google.com/rss/search"
USER_AGENT = "NewsDiscovery_Test/0.1"

#: Idiomas suportados e seu valor de interface (``hl``) do Google News.
LANGUAGE_HL = {
    "pt": "pt",
    "en": "en",
    "es": "es",
    "fr": "fr",
}

DEFAULT_LANGUAGE = "pt"
DEFAULT_DAYS = 7


def resolve_language(language: str | None) -> str:
    """Valida e normaliza o código de idioma (pt/en/es/fr)."""
    code = (language or DEFAULT_LANGUAGE).strip().lower()
    if code not in LANGUAGE_HL:
        raise ValueError(
            f"Idioma não suportado: {language!r}. "
            f"Use um de: {', '.join(sorted(LANGUAGE_HL))}."
        )
    return code


def resolve_edition(language: str | None, edition: dict | None) -> dict | None:
    """Resolve a edição geográfica opcional do Google News.

    Retorna ``None`` no modo global (sem restrição ao Brasil). Quando um
    objeto ``edition`` é informado, seus valores ``gl``/``ceid`` têm
    prioridade; ``hl`` vem do idioma resolvido.
    """
    if not edition:
        return None
    hl = LANGUAGE_HL[resolve_language(language)]
    resolved = {"hl": hl}
    if edition.get("gl"):
        resolved["gl"] = str(edition["gl"]).strip()
    if edition.get("ceid"):
        resolved["ceid"] = str(edition["ceid"]).strip()
    return resolved


def get_time_window(days: int = DEFAULT_DAYS, *, now: datetime | None = None) -> dict:
    """Janela temporal inclusiva de ``days`` dias terminando em ``now``."""
    if days is None or days <= 0:
        raise ValueError("A janela temporal deve ser de pelo menos 1 dia.")
    end = (now or datetime.now(UTC)).date()
    start = end - timedelta(days=days - 1)
    return {
        "days": days,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        # O operador before: é exclusivo; usa-se o dia seguinte ao fim.
        "end_offset": (end + timedelta(days=1)).isoformat(),
        "start_at": datetime.combine(start, datetime.min.time(), tzinfo=UTC)
        .isoformat()
        .replace("+00:00", "Z"),
        "end_at": datetime.combine(end, datetime.max.time(), tzinfo=UTC)
        .isoformat()
        .replace("+00:00", "Z"),
    }


def apply_time_window(query: str, window: dict) -> str:
    """Acrescenta os operadores ``after:``/``before:`` à consulta."""
    return f"{query} after:{window['start_date']} before:{window['end_offset']}"


def build_search_url(
    query: str,
    *,
    language: str | None = None,
    edition: dict | None = None,
    hl: str | None = None,
    gl: str | None = None,
    ceid: str | None = None,
    days: int = DEFAULT_DAYS,
    window: dict | None = None,
) -> str:
    """Monta a URL de busca RSS do Google News para a consulta.

    - ``language``: pt/en/es/fr (define ``hl`` quando encontrado).
    - ``edition``: configuração geográfica opcional ``{"gl": ..., "ceid": ...}``;
      sem ela, nenhum parâmetro de localização é enviado (modo global).
    - ``hl``/``gl``/``ceid`` explícitos têm prioridade sobre os derivados.
    - ``days``: janela temporal aplicada via ``after:``/``before:``.
    """
    resolved_hl = hl
    if resolved_hl is None and language:
        resolved_hl = LANGUAGE_HL[resolve_language(language)]
    if edition:
        resolved = resolve_edition(language, edition)
        resolved_hl = resolved_hl or (resolved or {}).get("hl")
        gl = gl or (resolved or {}).get("gl")
        ceid = ceid or (resolved or {}).get("ceid")

    effective_window = window or get_time_window(days)
    search_query = apply_time_window(query, effective_window)

    params: dict[str, str] = {"q": search_query}
    if resolved_hl:
        params["hl"] = resolved_hl
    if gl:
        params["gl"] = gl
    if ceid:
        params["ceid"] = ceid
    return f"{RSS_SEARCH_URL}?{urlencode(params)}"


def _text(item: ET.Element, tag: str) -> str:
    element = item.find(tag)
    if element is None or not element.text:
        return ""
    return element.text.strip()


def parse_google_news_rss(xml_text: str | bytes) -> list[dict]:
    """Extrai os itens do feed RSS. Retorna registros brutos (sem normalizar)."""
    if not xml_text:
        return []
    # bytes evitam o erro de "encoding declaration" do ElementTree com str.
    payload = xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text
    if not payload.strip():
        return []
    root = ET.fromstring(payload)
    articles: list[dict] = []
    for item in root.iter("item"):
        source_element = item.find("source")
        articles.append(
            {
                "title": _text(item, "title"),
                "url": _text(item, "link"),
                "pubDate": _text(item, "pubDate"),
                "description": _text(item, "description"),
                "source": (
                    source_element.text.strip()
                    if source_element is not None and source_element.text
                    else ""
                ),
                "source_url": (
                    source_element.get("url", "") if source_element is not None else ""
                ),
                "provider": "google_news",
            }
        )
    return articles


def fetch_google_news(
    query: str,
    *,
    language: str | None = None,
    edition: dict | None = None,
    timeout: int = 15,
    limit: int | None = 25,
    days: int = DEFAULT_DAYS,
    window: dict | None = None,
    hl: str | None = None,
    gl: str | None = None,
    ceid: str | None = None,
    session=None,
) -> list[dict]:
    """Busca e normaliza as notícias do Google News para a consulta."""
    getter = (session or requests).get
    response = getter(
        build_search_url(
            query,
            language=language,
            edition=edition,
            hl=hl,
            gl=gl,
            ceid=ceid,
            days=days,
            window=window,
        ),
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    response.raise_for_status()
    articles = normalize_many(
        parse_google_news_rss(response.text), provider="google_news"
    )
    return articles[:limit] if limit is not None else articles
