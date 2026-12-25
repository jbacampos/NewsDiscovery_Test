"""Testes para src/main.py (load_queries, run e CLI com fetchers injetados)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import main as cli_main
import pytest
from main import load_queries, main, resolve_geography, run, write_report
from normalize import normalize


def _write(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def _query(text="mercado", language="pt", edition=None):
    return {"text": text, "language": language, "edition": edition}


def test_load_queries_object_format(tmp_path):
    path = _write(tmp_path, "q.json", json.dumps({"queries": [" a ", "", "b"]}))
    assert load_queries(path) == [
        {"text": "a", "language": "pt", "edition": None},
        {"text": "b", "language": "pt", "edition": None},
    ]


def test_load_queries_list_format(tmp_path):
    path = _write(tmp_path, "q.json", json.dumps(["x", "y"]))
    assert load_queries(path) == [
        {"text": "x", "language": "pt", "edition": None},
        {"text": "y", "language": "pt", "edition": None},
    ]


def test_load_queries_structured_items(tmp_path):
    payload = {
        "queries": [
            {"text": "mercado financeiro", "language": "en"},
            {"query": "economía", "language": "es", "edition": {"gl": "MX"}},
            {"text": "marché", "language": "fr"},
        ]
    }
    path = _write(tmp_path, "q.json", json.dumps(payload))
    assert load_queries(path) == [
        {"text": "mercado financeiro", "language": "en", "edition": None},
        {"text": "economía", "language": "es", "edition": {"gl": "MX"}},
        {"text": "marché", "language": "fr", "edition": None},
    ]


def test_load_queries_invalid_language_raises(tmp_path):
    path = _write(
        tmp_path,
        "q.json",
        json.dumps({"queries": [{"text": "x", "language": "de"}]}),
    )
    with pytest.raises(ValueError, match="Idioma não suportado"):
        load_queries(path)


def test_load_queries_invalid_format(tmp_path):
    path = _write(tmp_path, "q.json", json.dumps({"outro": []}))
    with pytest.raises(ValueError):
        load_queries(path)


def test_load_queries_empty_raises(tmp_path):
    path = _write(tmp_path, "q.json", json.dumps({"queries": []}))
    with pytest.raises(ValueError):
        load_queries(path)


def test_load_queries_non_string_item_raises(tmp_path):
    path = _write(tmp_path, "q.json", json.dumps({"queries": [123]}))
    with pytest.raises(ValueError):
        load_queries(path)


def test_resolve_geography_global_and_edition():
    global_q = resolve_geography(_query())
    assert global_q["google_news"]["mode"] == "global"
    assert global_q["google_news"]["edition"] is None
    assert global_q["gdelt"]["mode"] == "global"
    edition_q = resolve_geography(_query(edition={"gl": "BR", "ceid": "BR:pt"}))
    assert edition_q["google_news"]["mode"] == "edition"
    assert edition_q["google_news"]["edition"] == {
        "gl": "BR",
        "ceid": "BR:pt",
    }
    assert edition_q["gdelt"]["mode"] == "global"


def test_run_with_one_failing_source():
    shared = normalize(
        {"title": "Mercado fecha em alta hoje", "url": "https://ex.com/1"}
    )
    other = normalize({"title": "Outro assunto qualquer", "url": "https://ex.com/2"})

    def google_fetcher(query, **kwargs):
        return [shared, other]

    def failing_gdelt(query, **kwargs):
        raise RuntimeError("GDELT indisponível")

    report = run(
        [_query("mercado hoje")],
        google_fetcher=google_fetcher,
        gdelt_fetcher=failing_gdelt,
    )
    item = report["queries"][0]
    assert item["errors"]["google_news"] is None
    assert "indisponível" in item["errors"]["gdelt"]
    assert item["comparison"]["counts"]["only_a"] == 2
    assert report["summary"]["google_news_total"] == 2
    assert report["summary"]["matched_total"] == 0
    assert report["generated_at"].endswith("Z")
    assert item["executed"] is True
    assert report["not_executed"] == []


def test_run_counts_matches():
    article = normalize(
        {"title": "Mesma manchete nos dois lados", "url": "https://ex.com/9"}
    )

    def fetcher(query, **kwargs):
        return [article]

    report = run([_query("q")], google_fetcher=fetcher, gdelt_fetcher=fetcher)
    assert report["summary"]["matched_total"] == 1
    assert report["summary"]["possible_matches_total"] == 0
    assert report["summary"]["only_google_news_total"] == 0


def test_run_report_fields():
    calls = []

    def google_fetcher(query, **kwargs):
        calls.append(("google", query, kwargs))
        return [normalize({"title": "A", "url": "https://ex.com/a"})]

    def gdelt_fetcher(query, **kwargs):
        calls.append(("gdelt", query, kwargs))
        return []

    report = run(
        [_query("mercado", language="es", edition={"gl": "BR", "ceid": "BR:pt"})],
        google_fetcher=google_fetcher,
        gdelt_fetcher=gdelt_fetcher,
    )
    item = report["queries"][0]
    assert item["query"] == "mercado"
    assert item["language"] == "es"
    assert item["geography"]["google_news"]["mode"] == "edition"
    assert item["geography"]["google_news"]["edition"] == {
        "gl": "BR",
        "ceid": "BR:pt",
    }
    assert item["geography"]["gdelt"]["mode"] == "global"
    assert item["period"]["days"] == 7
    assert item["period"]["start_date"]
    assert item["period"]["end_date"]
    assert item["period"]["gdelt"]["startdatetime"]
    assert item["period"]["google_news"]["start_at"]
    assert item["counts"] == {"google_news": 1, "gdelt": 0}
    assert item["executed"] is True
    assert report["period"]["days"] == 7
    assert report["days"] == 7
    assert report["summary"]["by_query"][0]["google_news"] == 1
    assert report["summary"]["by_query"][0]["gdelt"] == 0
    assert report["summary"]["executed_queries"] == 1
    assert report["summary"]["not_executed_queries"] == 0
    # Os fetchers recebem idioma, edição (Google) e a janela compartilhada.
    google_kwargs = calls[0][2]
    assert google_kwargs["language"] == "es"
    assert google_kwargs["edition"] == {"gl": "BR", "ceid": "BR:pt"}
    assert google_kwargs["window"]["days"] == 7
    gdelt_kwargs = calls[1][2]
    assert gdelt_kwargs["language"] == "es"
    assert gdelt_kwargs["window"]["days"] == 7


def test_run_all_sources_failed_marks_not_executed():
    def failing(query, **kwargs):
        raise RuntimeError("indisponível")

    report = run(
        [_query("mercado")],
        google_fetcher=failing,
        gdelt_fetcher=failing,
    )
    item = report["queries"][0]
    assert item["executed"] is False
    assert item["counts"] == {"google_news": 0, "gdelt": 0}
    assert "indisponível" in item["errors"]["google_news"]
    assert "indisponível" in item["errors"]["gdelt"]
    assert report["summary"]["not_executed_queries"] == 1
    assert report["summary"]["executed_queries"] == 0
    assert len(report["not_executed"]) == 1
    assert report["not_executed"][0]["query"] == "mercado"
    assert report["not_executed"][0]["reason"] == "all_sources_failed"


def test_write_report_creates_parents_and_roundtrips(tmp_path):
    out = tmp_path / "sub" / "report.json"
    returned = write_report({"ok": True, "texto": "olá"}, out)
    assert returned == out
    assert json.loads(out.read_text(encoding="utf-8")) == {
        "ok": True,
        "texto": "olá",
    }


def test_main_with_query_flag_and_injected_fetchers(tmp_path, monkeypatch):
    out = tmp_path / "out.json"

    def fake_google(query, **kwargs):
        return [normalize({"title": "Título igual", "url": "https://ex.com/a"})]

    def fake_gdelt(query, **kwargs):
        return [normalize({"title": "Título igual", "url": "https://ex.com/a"})]

    monkeypatch.setattr(cli_main, "fetch_google_news", fake_google)
    monkeypatch.setattr(cli_main, "fetch_gdelt", fake_gdelt)

    code = main(["--query", "teste", "--query", "outra", "--output", str(out)])
    assert code == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["summary"]["queries"] == 2
    assert data["summary"]["matched_total"] == 2
    assert data["summary"]["possible_matches_total"] == 0


def test_main_with_language_edition_and_days_flags(tmp_path, monkeypatch):
    out = tmp_path / "out.json"
    seen = {}

    def fake_google(query, **kwargs):
        seen["google"] = kwargs
        return []

    def fake_gdelt(query, **kwargs):
        seen["gdelt"] = kwargs
        return []

    monkeypatch.setattr(cli_main, "fetch_google_news", fake_google)
    monkeypatch.setattr(cli_main, "fetch_gdelt", fake_gdelt)

    code = main(
        [
            "--query",
            "economy",
            "--language",
            "en",
            "--gl",
            "US",
            "--ceid",
            "US:en",
            "--days",
            "7",
            "--output",
            str(out),
        ]
    )
    assert code == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["days"] == 7
    assert data["queries"][0]["language"] == "en"
    assert data["queries"][0]["geography"]["google_news"]["mode"] == "edition"
    assert data["queries"][0]["geography"]["google_news"]["edition"] == {
        "gl": "US",
        "ceid": "US:en",
    }
    assert seen["google"]["language"] == "en"
    assert seen["google"]["edition"] == {"gl": "US", "ceid": "US:en"}
    assert seen["google"]["window"]["days"] == 7
    assert seen["gdelt"]["language"] == "en"
    assert seen["gdelt"]["window"]["days"] == 7


def test_main_invalid_language_exits(tmp_path):
    with pytest.raises(SystemExit):
        main(
            [
                "--query",
                "x",
                "--language",
                "de",
                "--output",
                str(tmp_path / "out.json"),
            ]
        )


def test_main_missing_config_returns_2(tmp_path):
    code = main(
        [
            "--config",
            str(tmp_path / "inexistente.json"),
            "--output",
            str(tmp_path / "out.json"),
        ]
    )
    assert code == 2
