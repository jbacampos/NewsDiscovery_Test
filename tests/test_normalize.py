"""Testes para src/normalize.py."""

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from normalize import (
    canonicalize_url,
    normalize,
    normalize_many,
    normalize_title,
    parse_published_at,
)


def test_normalize_google_news_record():
    article = {
        "title": "Título Exemplo - Fonte",
        "link": "https://www.Exemplo.com/noticia/?utm_source=x&id=1#frag",
        "pubDate": "Mon, 21 Dec 2026 10:00:00 GMT",
        "description": "<p>Resumo &amp; detalhes</p>",
        "source": "Fonte Exemplo",
        "provider": "google_news",
    }
    result = normalize(article)
    assert result["provider"] == "google_news"
    assert result["source"] == "Fonte Exemplo"
    assert result["domain"] == "exemplo.com"
    assert result["canonical_url"] == "https://exemplo.com/noticia?id=1"
    assert result["published_at"] == "2026-12-21T10:00:00Z"
    assert result["summary"] == "Resumo & detalhes"
    assert result["normalized_title"] == "titulo exemplo fonte"


def test_normalize_gdelt_record():
    article = {
        "title": "Outra Manchete",
        "url": "HTTPS://WWW.Site.ORG:443/a/b/?b=2&utm_medium=m&a=1",
        "seendate": "20261221T123000Z",
        "domain": "site.org",
        "snippet": "Trecho da notícia",
    }
    result = normalize(article, provider="gdelt")
    assert result["canonical_url"] == "https://site.org/a/b?a=1&b=2"
    assert result["published_at"] == "2026-12-21T12:30:00Z"
    assert result["domain"] == "site.org"
    assert result["provider"] == "gdelt"


def test_normalize_empty_article():
    result = normalize({})
    assert result["title"] == ""
    assert result["canonical_url"] == ""
    assert result["published_at"] is None
    assert result["provider"] == "unknown"


def test_normalize_title_strips_accents_and_punctuation():
    assert normalize_title("Ação & Reação: Ótimo!") == "acao reacao otimo"
    assert normalize_title("") == ""


def test_canonicalize_url_removes_tracking_and_sorts_query():
    assert (
        canonicalize_url("http://www.ex.com/a/?z=9&utm_campaign=c&a=1&fbclid=x")
        == "http://ex.com/a?a=1&z=9"
    )
    assert canonicalize_url("") == ""
    assert canonicalize_url("sem-scheme.com/x") == "sem-scheme.com/x"


def test_parse_published_at_variants():
    assert parse_published_at(None) is None
    assert parse_published_at("") is None
    assert parse_published_at("lixo") is None
    assert parse_published_at("2026-12-21T10:00:00+03:00") == "2026-12-21T07:00:00Z"
    assert parse_published_at("20261221T100000Z") == "2026-12-21T10:00:00Z"
    assert parse_published_at("20261221") == "2026-12-21T00:00:00Z"
    epoch = datetime(2026, 12, 21, 10, 0, tzinfo=UTC).timestamp()
    assert parse_published_at(epoch) == "2026-12-21T10:00:00Z"
    naive = datetime(2026, 12, 21, 10, 0)
    assert parse_published_at(naive) == "2026-12-21T10:00:00Z"


def test_normalize_many_deduplicates_by_canonical_url():
    articles = [
        {"title": "Um", "url": "https://ex.com/a?utm_source=x"},
        {"title": "Um repetido", "url": "https://www.ex.com/a"},
        {"title": "Dois", "url": "https://ex.com/b"},
    ]
    result = normalize_many(articles, provider="x")
    assert len(result) == 2
    assert result[0]["title"] == "Um"


def test_normalize_many_skips_non_dicts():
    result = normalize_many([None, "texto", {"title": "Ok"}], provider="p")
    assert len(result) == 1
    assert result[0]["title"] == "Ok"
    assert result[0]["provider"] == "p"


def test_normalize_many_preserves_identical_titles_with_different_urls():
    articles = [
        {"title": "Mesma manchete", "url": "https://ex.com/a"},
        {"title": "Mesma manchete", "url": "https://ex.com/b"},
        {"title": "Mesma manchete", "url": "https://other.com/c?id=1"},
    ]
    result = normalize_many(articles, provider="x")
    assert len(result) == 3
    assert {item["canonical_url"] for item in result} == {
        "https://ex.com/a",
        "https://ex.com/b",
        "https://other.com/c?id=1",
    }
    assert all(item["normalized_title"] == "mesma manchete" for item in result)


def test_normalize_many_preserves_articles_without_url():
    articles = [
        {"title": "Sem URL um"},
        {"title": "Sem URL um"},
        {"title": "Sem URL dois"},
    ]
    result = normalize_many(articles, provider="x")
    assert len(result) == 3


def test_normalize_preserves_raw_language():
    article = {"title": "T", "url": "https://ex.com/a", "language": "Portuguese"}
    result = normalize(article, provider="gdelt")
    assert result["language"] == "Portuguese"
    assert normalize({"title": "T"})["language"] == ""
