"""Testes para src/compare.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
from compare import compare, title_similarity
from normalize import normalize


def _article(title: str, url: str = "") -> dict:
    return normalize({"title": title, "url": url})


def test_title_similarity_identical_is_one():
    assert title_similarity("a b c", "a b c") == 1.0


def test_title_similarity_empty_is_zero():
    assert title_similarity("", "abc") == 0.0
    assert title_similarity("abc", "") == 0.0


def test_title_similarity_partial():
    score = title_similarity("mercado fecha em alta hoje", "mercado fecha em alta")
    assert 0.5 < score < 1.0


def test_compare_matches_by_canonical_url():
    a = [_article("Manchete um", "https://ex.com/n1")]
    b = [_article("Título totalmente diferente", "https://www.ex.com/n1?utm_source=x")]
    result = compare(a, b)
    assert result["counts"]["matched"] == 1
    assert result["matches"][0]["match_type"] == "url"
    assert result["matches"][0]["confirmed"] is True
    assert result["matches"][0]["score"] == 1.0
    assert result["possible_matches"] == []
    assert result["only_a"] == [] and result["only_b"] == []


def test_compare_similar_title_is_only_possible_match():
    a = [_article("Mercado fecha em alta nesta segunda-feira")]
    b = [_article("Mercado fecha em alta nesta segunda")]
    result = compare(a, b)
    assert result["counts"]["matched"] == 0
    assert result["matches"] == []
    assert result["counts"]["possible_matches"] == 1
    assert result["possible_matches"][0]["match_type"] == "title"
    assert result["possible_matches"][0]["confirmed"] is False
    # Ambos os registros são preservados para inspeção.
    assert result["possible_matches"][0]["source_a"] == a[0]
    assert result["possible_matches"][0]["source_b"] == b[0]
    assert result["only_a"] == a and result["only_b"] == b


def test_compare_same_title_different_urls_is_not_confirmed():
    a = [_article("Manchete idêntica", "https://ex.com/a")]
    b = [_article("Manchete idêntica", "https://ex.com/b")]
    result = compare(a, b)
    assert result["counts"]["matched"] == 0
    assert result["counts"]["possible_matches"] == 1
    assert result["only_a"] == a and result["only_b"] == b


def test_compare_no_match_below_threshold():
    a = [_article("Gatos dominam a internet")]
    b = [_article("Mercado financeiro despenca")]
    result = compare(a, b)
    assert result["counts"] == {
        "a": 1,
        "b": 1,
        "matched": 0,
        "possible_matches": 0,
        "only_a": 1,
        "only_b": 1,
    }
    assert result["possible_matches"] == []


def test_compare_never_reuses_an_article():
    a = [_article("Mesmo título exato")]
    b = [_article("Mesmo título exato"), _article("Mesmo título exato")]
    result = compare(a, b)
    assert result["counts"]["matched"] == 0
    assert result["counts"]["possible_matches"] == 1
    assert len(result["possible_matches"]) == 1
    assert len(result["only_b"]) == 2


def test_compare_empty_inputs():
    result = compare([], [])
    assert result["counts"] == {
        "a": 0,
        "b": 0,
        "matched": 0,
        "possible_matches": 0,
        "only_a": 0,
        "only_b": 0,
    }
    assert compare(None, None)["matches"] == []
    assert compare(None, None)["possible_matches"] == []


def test_compare_invalid_threshold():
    with pytest.raises(ValueError):
        compare([], [], threshold=1.5)
