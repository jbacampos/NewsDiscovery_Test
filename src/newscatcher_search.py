"""Busca prospectiva no NewsCatcher para o piloto (payload + mapping).

Usa apenas o transporte existente (``NewsCatcherClient.post_json``) e os
parametros documentados de ``POST /news-api/search``. Nao usa endpoint
``/articles`` nem campos Enterprise (ex.: ``entities``).
"""

from __future__ import annotations

from datetime import UTC, datetime

from newscatcher_client import NewsCatcherClient
from pilot_config import NC_EFFORT, NC_LIMIT, NC_SEARCH_WINDOW

SEARCH_PATH = "/news-api/search"


def build_search_payload(query: str) -> dict:
    return {
        "q": query,
        "effort": NC_EFFORT,
        "limit": NC_LIMIT,
        "languages": ["en"],
        "search_window": NC_SEARCH_WINDOW,
    }


def _source_fields(raw: dict) -> tuple[str | None, str | None]:
    source = raw.get("source")
    if isinstance(source, dict):
        return source.get("name"), source.get("domain")
    if isinstance(source, str) and source.strip():
        return source.strip(), None
    return None, None


def _story_fields(raw: dict) -> tuple[str | None, int | None]:
    story = raw.get("story")
    if not isinstance(story, dict):
        return None, None
    newsrooms = story.get("newsrooms")
    return story.get("id"), newsrooms if isinstance(newsrooms, int) else None


def map_article(
    raw: dict,
    *,
    run_id: str,
    day_index: int,
    theme: str,
    query_text: str,
    rank: int,
    collected_at: datetime,
) -> dict:
    """Mapeia um resultado bruto para o registro curado do piloto."""
    source_name, source_domain = _source_fields(raw)
    story_id, story_newsrooms = _story_fields(raw)
    return {
        "record_key": f"{run_id}:newscatcher:{theme}:{rank}",
        "run_id": run_id,
        "day_index": day_index,
        "provider": "newscatcher",
        "theme": theme,
        "query_text": query_text,
        "rank": rank,
        "provider_article_id": raw.get("id"),
        "title": raw.get("title"),
        "url_raw": raw.get("url"),
        "url_type": "original_as_returned",
        "source_name": source_name,
        "source_domain": source_domain,
        "published_at": raw.get("published_at"),
        "collected_at": collected_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "crawled_at": raw.get("crawled_at"),
        "language_reported": raw.get("language"),
        "query_language": "en",
        "country": raw.get("country"),
        "content_type": raw.get("content_type"),
        "score": raw.get("score"),
        "snippet": raw.get("snippet"),
        "summary": raw.get("summary"),
        "story_id": story_id,
        "story_newsrooms": story_newsrooms,
    }


def search_articles(
    client: NewsCatcherClient,
    query: str,
    *,
    run_id: str,
    day_index: int,
    theme: str,
    collected_at: datetime,
) -> dict:
    """Executa UMA busca (sem retries) e devolve resultados mapeados + envelope."""
    payload = build_search_payload(query)
    data = client.post_json(SEARCH_PATH, payload)
    results = data.get("results") or []
    articles = [
        map_article(
            raw,
            run_id=run_id,
            day_index=day_index,
            theme=theme,
            query_text=query,
            rank=index + 1,
            collected_at=collected_at,
        )
        if isinstance(raw, dict)
        else {
            "record_key": f"{run_id}:newscatcher:{theme}:{index + 1}",
            "run_id": run_id,
            "day_index": day_index,
            "provider": "newscatcher",
            "theme": theme,
            "query_text": query,
            "rank": index + 1,
            "provider_article_id": None,
            "title": None,
            "url_raw": None,
            "url_type": "original_as_returned",
            "source_name": None,
            "source_domain": None,
            "published_at": None,
            "collected_at": collected_at.astimezone(UTC)
            .isoformat()
            .replace("+00:00", "Z"),
            "crawled_at": None,
            "language_reported": None,
            "query_language": "en",
            "country": None,
            "content_type": None,
            "score": None,
            "snippet": None,
            "summary": None,
            "story_id": None,
            "story_newsrooms": None,
        }
        for index, raw in enumerate(results)
    ]
    return {
        "params": payload,
        "window_reported": data.get("window"),
        "count_reported": data.get("count"),
        "took_ms": data.get("took_ms"),
        "effort_reported": data.get("effort"),
        "response_top_level_keys": list(data.keys()),
        "returned_count": len(results),
        "articles": articles,
        "raw_results": results,
    }
