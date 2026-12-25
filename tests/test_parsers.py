"""Testes dos parsers/fetchers de src/google_news.py e src/gdelt.py (offline)."""

import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
from gdelt import (
    build_query,
    build_query_params,
    fetch_gdelt,
    parse_gdelt_response,
)
from gdelt import get_time_window as gdelt_window
from google_news import (
    LANGUAGE_HL,
    RSS_SEARCH_URL,
    apply_time_window,
    build_search_url,
    fetch_google_news,
    parse_google_news_rss,
    resolve_edition,
    resolve_language,
)
from google_news import get_time_window as google_window

RSS_FIXTURE = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Google Noticias</title>
    <item>
      <title>Primeira noticia - Fonte A</title>
      <link>https://news.google.com/rss/articles/AAA?oc=5</link>
      <pubDate>Mon, 21 Dec 2026 10:00:00 GMT</pubDate>
      <description>&lt;a href="x"&gt;Resumo&lt;/a&gt;</description>
      <source url="https://fontea.example">Fonte A</source>
    </item>
    <item>
      <title>Segunda noticia</title>
      <link>https://news.google.com/rss/articles/BBB?oc=5</link>
      <pubDate>Mon, 21 Dec 2026 11:00:00 GMT</pubDate>
      <description>Descricao dois</description>
    </item>
  </channel>
</rss>
"""


class FakeResponse:
    def __init__(self, text="", payload=None, json_error=False):
        self.text = text
        self._payload = payload
        self._json_error = json_error
        self.status_ok = True

    def raise_for_status(self):
        self.status_ok = True

    def json(self):
        if self._json_error:
            raise ValueError("No JSON")
        return self._payload


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.last_url = None
        self.last_params = None
        self.last_headers = None
        self.last_timeout = None

    def get(self, url, params=None, headers=None, timeout=None):
        self.last_url = url
        self.last_params = params
        self.last_headers = headers
        self.last_timeout = timeout
        return self.response


def test_parse_google_news_rss_extracts_items():
    articles = parse_google_news_rss(RSS_FIXTURE)
    assert len(articles) == 2
    assert articles[0]["title"] == "Primeira noticia - Fonte A"
    assert articles[0]["source"] == "Fonte A"
    assert articles[0]["source_url"] == "https://fontea.example"
    assert articles[1]["source"] == ""


def test_parse_google_news_rss_handles_empty_input():
    assert parse_google_news_rss("") == []
    assert parse_google_news_rss("   ") == []
    assert parse_google_news_rss(None) == []


def test_build_search_url_contains_query_and_locale():
    url = build_search_url("inteligência artificial")
    assert url.startswith(RSS_SEARCH_URL + "?")
    parsed_qs = parse_qs(urlparse(url).query)
    assert "after:" in parsed_qs["q"][0]
    assert "inteligência artificial" in parsed_qs["q"][0]


def test_build_search_url_languages():
    for code, hl in LANGUAGE_HL.items():
        url = build_search_url("teste", language=code)
        parsed_qs = parse_qs(urlparse(url).query)
        assert parsed_qs["hl"] == [hl], code


def test_resolve_language_rejects_unsupported():
    assert resolve_language("EN") == "en"
    assert resolve_language(None) == "pt"
    with pytest.raises(ValueError):
        resolve_language("de")


def test_build_search_url_global_by_default():
    url = build_search_url("teste", language="pt")
    parsed_qs = parse_qs(urlparse(url).query)
    assert "gl" not in parsed_qs
    assert "ceid" not in parsed_qs
    assert parsed_qs["hl"] == ["pt"]


def test_build_search_url_with_edition():
    url = build_search_url(
        "teste", language="pt", edition={"gl": "BR", "ceid": "BR:pt"}
    )
    parsed_qs = parse_qs(urlparse(url).query)
    assert parsed_qs["hl"] == ["pt"]
    assert parsed_qs["gl"] == ["BR"]
    assert parsed_qs["ceid"] == ["BR:pt"]


def test_resolve_edition_global_and_configured():
    assert resolve_edition("pt", None) is None
    assert resolve_edition("pt", {"gl": "BR", "ceid": "BR:pt"}) == {
        "hl": "pt",
        "gl": "BR",
        "ceid": "BR:pt",
    }


def test_google_time_window_seven_days():
    from datetime import UTC, datetime

    window = google_window(7, now=datetime(2026, 12, 25, 12, 0, tzinfo=UTC))
    assert window["days"] == 7
    assert window["start_date"] == "2026-12-19"
    assert window["end_date"] == "2026-12-25"
    assert window["end_offset"] == "2026-12-26"
    query = apply_time_window("mercado", window)
    assert query == "mercado after:2026-12-19 before:2026-12-26"


def test_build_search_url_applies_default_seven_day_window():
    url = build_search_url("mercado", language="pt")
    parsed_qs = parse_qs(urlparse(url).query)
    q = parsed_qs["q"][0]
    assert "after:" in q and "before:" in q
    assert q.startswith("mercado after:")


def test_fetch_google_news_uses_session_and_normalizes():
    session = FakeSession(FakeResponse(text=RSS_FIXTURE))
    articles = fetch_google_news("teste", session=session, limit=1)
    assert len(articles) == 1
    assert articles[0]["provider"] == "google_news"
    assert articles[0]["published_at"] == "2026-12-21T10:00:00Z"
    assert session.last_url.startswith(RSS_SEARCH_URL)
    assert "User-Agent" in session.last_headers


def test_parse_gdelt_response_extracts_articles():
    payload = {
        "articles": [
            {
                "title": "Manchete GDELT",
                "url": "https://news.example/1",
                "seendate": "20261221T120000Z",
                "domain": "news.example",
                "language": "Portuguese",
                "sourcecollection": "news",
                "snippet": "resumo",
            },
            "nao-dict",
        ]
    }
    articles = parse_gdelt_response(payload)
    assert len(articles) == 1
    assert articles[0]["provider"] == "gdelt"
    assert articles[0]["seendate"] == "20261221T120000Z"


def test_parse_gdelt_response_invalid_payloads():
    assert parse_gdelt_response(None) == []
    assert parse_gdelt_response({}) == []
    assert parse_gdelt_response({"articles": None}) == []


def test_build_query_params_artlist():
    from datetime import UTC, datetime

    window = gdelt_window(7, now=datetime(2026, 12, 25, 12, 0, tzinfo=UTC))
    params = build_query_params("teste", max_records=10, window=window)
    assert params["query"] == "teste"
    assert params["mode"] == "ArtList"
    assert params["format"] == "json"
    assert params["maxrecords"] == "10"
    assert params["startdatetime"] == "20261218120000"
    assert params["enddatetime"] == "20261225120000"
    # Apenas parâmetros suportados pela DOC API são enviados.
    assert set(params) == {
        "query",
        "mode",
        "format",
        "maxrecords",
        "startdatetime",
        "enddatetime",
    }
    assert "language" not in params
    assert "timespan" not in params


def test_build_query_languages():
    assert build_query("mercado", language="pt") == "mercado sourcelang:portuguese"
    assert build_query("market", language="en") == "market sourcelang:english"
    assert build_query("mercado", language="es") == "mercado sourcelang:spanish"
    assert build_query("marché", language="fr") == "marché sourcelang:french"
    assert build_query("mercado") == "mercado"
    # Não duplica o operador quando já está presente.
    assert (
        build_query("mercado sourcelang:portuguese", language="pt")
        == "mercado sourcelang:portuguese"
    )
    with pytest.raises(ValueError):
        build_query("mercado", language="de")


def test_gdelt_time_window_seven_days():
    from datetime import UTC, datetime

    window = gdelt_window(7, now=datetime(2026, 12, 25, 12, 0, tzinfo=UTC))
    assert window["days"] == 7
    assert window["startdatetime"] == "20261218120000"
    assert window["enddatetime"] == "20261225120000"
    assert window["start_at"] == "2026-12-18T12:00:00Z"
    assert window["end_at"] == "2026-12-25T12:00:00Z"


def test_fetch_gdelt_uses_session_and_normalizes():
    payload = {
        "articles": [
            {
                "title": "Manchete GDELT",
                "url": "https://news.example/1?utm_source=x",
                "seendate": "20261221T120000Z",
                "domain": "news.example",
                "language": "Portuguese",
            }
        ]
    }
    session = FakeSession(FakeResponse(payload=payload))
    articles = fetch_gdelt("teste em pt", language="pt", session=session)
    assert len(articles) == 1
    assert articles[0]["canonical_url"] == "https://news.example/1"
    assert articles[0]["published_at"] == "2026-12-21T12:00:00Z"
    assert articles[0]["language"] == "Portuguese"
    assert session.last_params["mode"] == "ArtList"
    assert session.last_params["query"] == "teste em pt sourcelang:portuguese"
    assert "startdatetime" in session.last_params
    assert "enddatetime" in session.last_params
    assert "language" not in session.last_params


def test_fetch_gdelt_non_json_raises_runtime_error():
    session = FakeSession(FakeResponse(text="Please wait...", json_error=True))
    with pytest.raises(RuntimeError, match="não-JSON"):
        fetch_gdelt("teste", session=session)
