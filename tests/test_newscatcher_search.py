"""Testes offline de newscatcher_search (payload + mapping, sessao fake)."""

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from newscatcher_client import (
    NewsCatcherAuthError,
    NewsCatcherClient,
    NewsCatcherError,
    NewsCatcherRateLimitError,
)
from newscatcher_config import NewsCatcherConfig
from newscatcher_search import build_search_payload, map_article, search_articles

SECRET = "test-key-NAO-DEVE-APARECER-999"
AT = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response):
        self._response = response
        self.calls = []

    def post(self, url, *, headers=None, json=None, timeout=None):
        self.calls.append(
            {"url": url, "headers": headers, "json": json, "timeout": timeout}
        )
        return self._response


def make_client(session):
    return NewsCatcherClient(NewsCatcherConfig(api_key=SECRET), session=session)


def sample_payload():
    return {
        "query": "q",
        "effort": "low",
        "sort_by": "relevancy",
        "took_ms": 12,
        "window": {
            "search_window": "2d",
            "hours": 48.0,
            "from": "2026-12-25T12:00:00+00:00",
            "to": "2026-12-27T12:00:00+00:00",
        },
        "count": 1,
        "results": [
            {
                "id": "abc123",
                "title": "Titulo teste",
                "url": "https://ex.com/news/1?utm_source=x",
                "source": {"domain": "ex.com", "name": "Ex News"},
                "published_at": "2026-12-26T10:00:00+00:00",
                "crawled_at": "2026-12-26T11:00:00+00:00",
                "language": "en",
                "country": "US",
                "content_type": "news_report",
                "score": 12.5,
                "snippet": "snip",
                "summary": "sum",
                "story": {"id": "story-1", "newsrooms": 7},
            }
        ],
    }


def test_payload_has_exactly_documented_keys():
    payload = build_search_payload("consulta teste")
    assert payload == {
        "q": "consulta teste",
        "effort": "low",
        "limit": 50,
        "languages": ["en"],
        "search_window": "2d",
    }
    assert "entities" not in payload and "include" not in payload


def test_search_articles_maps_full_result():
    session = FakeSession(FakeResponse(200, sample_payload()))
    envelope = search_articles(
        make_client(session),
        "consulta teste",
        run_id="pilot14_2026-12-26",
        day_index=1,
        theme="A",
        collected_at=AT,
    )
    assert len(session.calls) == 1
    assert session.calls[0]["json"] == build_search_payload("consulta teste")
    assert envelope["returned_count"] == 1
    assert envelope["window_reported"]["search_window"] == "2d"
    assert envelope["count_reported"] == 1
    (article,) = envelope["articles"]
    assert article["provider_article_id"] == "abc123"
    assert article["source_name"] == "Ex News" and article["source_domain"] == "ex.com"
    assert article["story_id"] == "story-1" and article["story_newsrooms"] == 7
    assert article["collected_at"] == "2026-12-27T12:00:00Z"
    assert article["query_language"] == "en"
    assert SECRET not in str(article) and SECRET not in str(envelope["params"])


def test_map_article_handles_missing_fields():
    article = map_article(
        {}, run_id="r", day_index=2, theme="B", query_text="q", rank=3, collected_at=AT
    )
    assert article["provider_article_id"] is None
    assert article["title"] is None and article["story_id"] is None
    assert article["story_newsrooms"] is None and article["country"] is None


def test_search_propagates_typed_errors_without_retry():
    for status, expected in [
        (401, NewsCatcherAuthError),
        (429, NewsCatcherRateLimitError),
        (500, NewsCatcherError),
    ]:
        session = FakeSession(FakeResponse(status))
        with pytest.raises(expected) as excinfo:
            search_articles(
                make_client(session),
                "q",
                run_id="r",
                day_index=1,
                theme="A",
                collected_at=AT,
            )
        assert len(session.calls) == 1
        assert SECRET not in str(excinfo.value)
