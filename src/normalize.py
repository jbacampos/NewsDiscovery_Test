"""Normalização de artigos de notícias.

Converte registros brutos do Google News (RSS) e do GDELT para um
esquema comum, que é usado depois na comparação entre as fontes.
"""

from __future__ import annotations

import html
import re
import unicodedata
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

_TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref_src"}
_TAG_RE = re.compile(r"<[^>]+>")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]")
_WS_RE = re.compile(r"\s+")
_COMPACT_FORMATS = ("%Y%m%dT%H%M%SZ", "%Y%m%dT%H%M%S", "%Y%m%d")


def normalize_title(title: str) -> str:
    """Título em minúsculas, sem acentos/pontuação e com espaços colapsados."""
    decomposed = unicodedata.normalize("NFKD", title or "")
    ascii_title = "".join(c for c in decomposed if not unicodedata.combining(c))
    cleaned = _NON_ALNUM_RE.sub(" ", ascii_title.lower())
    return _WS_RE.sub(" ", cleaned).strip()


def canonicalize_url(url: str) -> str:
    """URL padronizada: sem www/fragmento/parâmetros de tracking, query ordenada."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    if not parsed.netloc:
        return raw
    host = (parsed.hostname or "").lower().removeprefix("www.")
    scheme = (parsed.scheme or "https").lower()
    try:
        port = parsed.port
    except ValueError:
        port = None
    is_default_port = (scheme == "http" and port == 80) or (
        scheme == "https" and port == 443
    )
    netloc = host if not port or is_default_port else f"{host}:{port}"
    path = parsed.path.rstrip("/") or "/"
    query_items = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in _TRACKING_PARAMS
    ]
    query = urlencode(sorted(query_items))
    return urlunparse((scheme, netloc, path, "", query, ""))


def _domain(url: str) -> str:
    host = urlparse(url or "").hostname or ""
    return host.lower().removeprefix("www.")


def _format_dt(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def parse_published_at(value: object) -> str | None:
    """Aceita datetime, epoch, ISO 8601, RFC 2822 e o formato compacto do GDELT."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return _format_dt(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _format_dt(datetime.fromtimestamp(value, tz=UTC))
    text = str(value).strip()
    if not text:
        return None
    for fmt in _COMPACT_FORMATS:
        try:
            return _format_dt(datetime.strptime(text, fmt))
        except ValueError:
            continue
    try:
        # Compatível com Python <3.11, que não aceita "Z" em fromisoformat.
        return _format_dt(datetime.fromisoformat(text.replace("Z", "+00:00")))  # noqa: FURB162
    except ValueError:
        pass
    try:
        return _format_dt(parsedate_to_datetime(text))
    except (TypeError, ValueError):
        return None


def _strip_html(text: str) -> str:
    unescaped = html.unescape(text or "")
    return _WS_RE.sub(" ", _TAG_RE.sub(" ", unescaped)).strip()


def _get(article: dict, *keys: str) -> object:
    lowered = {str(key).lower(): value for key, value in article.items()}
    for key in keys:
        value = lowered.get(key.lower())
        if value is not None and value != "":
            return value
    return ""


def normalize(article: dict, provider: str | None = None) -> dict:
    """Normaliza um artigo bruto para o esquema comum do projeto."""
    resolved_provider = provider or str(_get(article, "provider") or "unknown")
    title = _strip_html(str(_get(article, "title", "headline") or ""))
    url = str(_get(article, "url", "link") or "").strip()
    summary = _strip_html(
        str(_get(article, "summary", "description", "snippet", "body") or "")
    )
    return {
        "title": title,
        "url": url,
        "canonical_url": canonicalize_url(url),
        "source": str(
            _get(article, "source", "sourcecollection", "domain") or ""
        ).strip(),
        "domain": _domain(url) or str(_get(article, "domain") or "").strip(),
        "published_at": parse_published_at(
            _get(
                article,
                "published_at",
                "pubDate",
                "seendate",
                "date",
                "published",
            )
        ),
        "summary": summary,
        "normalized_title": normalize_title(title),
        "provider": resolved_provider,
        # Idioma bruto informado pela fonte (ex.: "Portuguese" no GDELT).
        "language": str(_get(article, "language") or "").strip(),
    }


def normalize_many(articles: list, provider: str | None = None) -> list[dict]:
    """Normaliza uma lista removendo duplicados apenas por URL canônica.

    Artigos com títulos idênticos mas URLs diferentes são preservados;
    registros sem URL também são preservados (não há base para deduplicar).
    """
    seen: set[str] = set()
    normalized: list[dict] = []
    for article in articles or []:
        if not isinstance(article, dict):
            continue
        item = normalize(article, provider=provider)
        key = item["canonical_url"]
        if key:
            if key in seen:
                continue
            seen.add(key)
        normalized.append(item)
    return normalized
