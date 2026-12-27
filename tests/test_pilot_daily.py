"""Testes offline de ponta a ponta do runner diario (fakes, tmp_path, sem rede)."""

import csv
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
import requests

import pilot_daily
from newscatcher_client import NewsCatcherClient
from newscatcher_config import NewsCatcherConfig

SECRET = "test-key-NAO-DEVE-APARECER-777"
NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
TARGET = date(2026, 12, 25)

GOOGLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<item><title>Noticia um dentro - Fonte A</title>
<link>https://news.google.com/rss/articles/AAA?oc=5</link>
<pubDate>Fri, 25 Dec 2026 10:00:00 GMT</pubDate>
<description>Desc um</description>
<source url="https://fontea.example">Fonte A</source></item>
<item><title>Noticia dois fora - Fonte B</title>
<link>https://news.google.com/rss/articles/BBB?oc=5</link>
<pubDate>Sat, 26 Dec 2026 10:00:00 GMT</pubDate>
<description>Desc dois</description>
<source url="https://fonteb.example">Fonte B</source></item>
</channel></rss>"""


class FakeGoogleResponse:
    text = GOOGLE_RSS

    def raise_for_status(self):
        return None


class FakeGoogleSession:
    def __init__(self, fail=False):
        self.calls = []
        self._fail = fail

    def get(self, url, headers=None, timeout=None):
        self.calls.append(url)
        if self._fail:
            raise RuntimeError("falha google simulada")
        return FakeGoogleResponse()


class FakeNCResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


def nc_payload(query):
    return {
        "query": query,
        "effort": "low",
        "sort_by": "relevancy",
        "took_ms": 5,
        "window": {
            "search_window": "2d",
            "hours": 48.0,
            "from": "2026-12-24T12:00:00+00:00",
            "to": "2026-12-26T12:00:00+00:00",
        },
        "count": 2,
        "results": [
            {
                "id": "n1",
                "title": "NC dentro",
                "url": "https://ex.com/1",
                "source": {"domain": "ex.com", "name": "Ex"},
                "published_at": "2026-12-25T00:00:00+00:00",
                "crawled_at": "2026-12-25T01:00:00+00:00",
                "language": "en",
                "country": "US",
                "content_type": "news_report",
                "score": 9.0,
                "snippet": "s1",
                "summary": "sum1",
                "story": {"id": "st-1", "newsrooms": 3},
            },
            {
                "id": "n2",
                "title": "NC fora (fim exclusivo)",
                "url": "https://ex.com/2",
                "source": {"domain": "ex.com", "name": "Ex"},
                "published_at": "2026-12-26T00:00:00+00:00",
                "crawled_at": "2026-12-26T01:00:00+00:00",
                "language": "en",
                "country": "US",
                "content_type": "news_report",
                "score": 8.0,
                "snippet": "s2",
                "summary": "sum2",
                "story": {"id": "st-2", "newsrooms": 1},
            },
        ],
    }


SUBSCRIPTION_PAYLOAD = {
    "plan": "platform_free",
    "credits_balance": 9978.0,
    "daily_request_limit": None,
    "story": {"enabled": True, "credits_per_request": 1},
}


class FakeNCSession:
    def __init__(
        self,
        fail_429=False,
        subscription_payload=None,
        subscription_status=200,
        subscription_exc=None,
    ):
        self.calls = []  # POST /news-api/search
        self.get_calls = []  # GET /news-api/subscription
        self._fail_429 = fail_429
        self._subscription_payload = subscription_payload
        self._subscription_status = subscription_status
        self._subscription_exc = subscription_exc

    def get(self, url, headers=None, params=None, timeout=None):
        self.get_calls.append(
            {"url": url, "headers": headers, "params": params, "timeout": timeout}
        )
        if self._subscription_exc is not None:
            raise self._subscription_exc
        payload = (
            SUBSCRIPTION_PAYLOAD
            if self._subscription_payload is None
            else self._subscription_payload
        )
        return FakeNCResponse(self._subscription_status, payload)

    def post(self, url, headers=None, json=None, timeout=None):
        self.calls.append({"url": url, "json": json})
        if self._fail_429:
            return FakeNCResponse(429)
        return FakeNCResponse(200, nc_payload((json or {}).get("q", "")))


@pytest.fixture()
def pilot_dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot_daily, "PILOT_DIR", tmp_path / "pilot")
    monkeypatch.setattr(
        pilot_daily, "MANIFEST_PATH", tmp_path / "pilot" / "pilot_manifest.json"
    )
    monkeypatch.setattr(pilot_daily, "RUNS_DIR", tmp_path / "pilot" / "runs")
    pilot_daily.init_pilot()
    return tmp_path / "pilot"


def make_runner(google=None, nc=None):
    nc_client = NewsCatcherClient(
        NewsCatcherConfig(api_key=SECRET), session=nc or FakeNCSession()
    )
    return pilot_daily.DailyRunner(
        google_session=google or FakeGoogleSession(),
        nc_client=nc_client,
        now_fn=lambda: NOW,
    )


def test_full_day_writes_all_outputs(pilot_dirs):
    google, nc = FakeGoogleSession(), FakeNCSession()
    record = make_runner(google, nc).run_day(TARGET)
    assert record["status"] == "complete"
    assert len(google.calls) == 2 and len(nc.calls) == 2
    run_dir = pilot_dirs / "runs" / "pilot14_2026-12-25"
    assert (run_dir / "run.json").is_file()
    assert (run_dir / "articles.jsonl").is_file()
    assert (run_dir / "articles.csv").is_file()
    for name in ("google_news_A", "google_news_B", "newscatcher_A", "newscatcher_B"):
        assert (run_dir / "raw" / f"{name}.json").is_file()
    rows = [
        json.loads(line)
        for line in (run_dir / "articles.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    assert len(rows) == 8
    assert all(
        r["in_intended_window"] is True
        for r in rows
        if r["title"] and "dentro" in r["title"]
    )
    assert all(
        r["in_intended_window"] is False
        for r in rows
        if r["title"] and "fora" in r["title"]
    )
    assert record["slots"]["newscatcher:A"]["in_window_count"] == 1
    assert record["slots"]["newscatcher:A"]["outside_window_count"] == 1
    assert record["credits"]["newscatcher_nominal"] == 2
    with open(run_dir / "articles.csv", encoding="utf-8-sig") as handle:
        csv_rows = list(csv.DictReader(handle))
    assert len(csv_rows) == 8


def test_rerun_without_resume_makes_zero_calls(pilot_dirs):
    google, nc = FakeGoogleSession(), FakeNCSession()
    runner = make_runner(google, nc)
    runner.run_day(TARGET)
    google.calls.clear()
    nc.calls.clear()
    assert runner.run_day(TARGET)["status"] == "complete"
    assert google.calls == [] and nc.calls == []


def test_dry_run_makes_zero_calls_and_writes_nothing(pilot_dirs):
    google, nc = FakeGoogleSession(), FakeNCSession()
    record = make_runner(google, nc).run_day(TARGET, dry_run=True)
    assert record["status"] == "dry_run"
    assert google.calls == [] and nc.calls == []
    assert not (pilot_dirs / "runs" / "pilot14_2026-12-25").exists()


def test_google_failure_isolated_and_resume_retries_only_failed(pilot_dirs):
    google = FakeGoogleSession(fail=True)
    nc = FakeNCSession()
    runner = make_runner(google, nc)
    record = runner.run_day(TARGET)
    assert record["status"] == "partial"
    assert record["slots"]["google_news:A"]["status"] == "failed"
    assert record["slots"]["newscatcher:A"]["status"] == "ok"
    nc.calls.clear()
    google._fail = False
    assert runner.run_day(TARGET, resume=True)["status"] == "complete"
    assert nc.calls == []
    assert len(google.calls) == 4


def test_429_stops_remaining_nc_slots(pilot_dirs):
    google, nc = FakeGoogleSession(), FakeNCSession(fail_429=True)
    record = make_runner(google, nc).run_day(TARGET)
    assert record["status"] == "partial"
    assert record["stopped_429"] is True
    assert record["slots"]["newscatcher:A"]["http_status"] == 429
    assert record["slots"]["newscatcher:B"]["status"] == "skipped_429"
    assert len(nc.calls) == 1


def test_current_day_and_out_of_range_rejected(pilot_dirs):
    runner = make_runner()
    with pytest.raises(ValueError):
        runner.run_day(date(2026, 12, 26))
    with pytest.raises(ValueError):
        runner.run_day(date(2026, 12, 24))


def test_no_secret_in_any_output(pilot_dirs):
    make_runner().run_day(TARGET)
    for path in pilot_dirs.rglob("*"):
        if path.is_file() and path.suffix in {".json", ".jsonl", ".csv"}:
            assert SECRET not in path.read_text(encoding="utf-8", errors="ignore"), path


def test_late_beyond_48h_marks_gap(pilot_dirs):
    late_now = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
    nc_client = NewsCatcherClient(
        NewsCatcherConfig(api_key=SECRET), session=FakeNCSession()
    )
    runner = pilot_daily.DailyRunner(
        google_session=FakeGoogleSession(), nc_client=nc_client, now_fn=lambda: late_now
    )
    assert runner.run_day(TARGET)["status"] == "gap"
    manifest = json.loads(
        (pilot_dirs / "pilot_manifest.json").read_text(encoding="utf-8")
    )
    day1 = next(d for d in manifest["days"] if d["target_date"] == "2026-12-25")
    assert day1["status"] == "gap"
    assert day1["gap_reason"] == "late_beyond_48h_no_backfill"


def test_subscription_snapshot_persisted_in_run_json(pilot_dirs):
    nc = FakeNCSession()
    record = make_runner(nc=nc).run_day(TARGET)
    expected = {
        "checked_at_utc": "2026-12-26T12:00:00Z",
        "plan": "platform_free",
        "credits_balance": 9978.0,
        "status": "ok",
        "error": None,
    }
    assert record["newscatcher_subscription"] == expected
    run_dir = pilot_dirs / "runs" / "pilot14_2026-12-25"
    persisted = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert persisted["newscatcher_subscription"] == expected
    assert len(nc.get_calls) == 1
    assert nc.get_calls[0]["url"].endswith("/news-api/subscription")
    assert SECRET not in json.dumps(persisted["newscatcher_subscription"])


def test_subscription_http_failure_does_not_block_articles(pilot_dirs):
    nc = FakeNCSession(subscription_status=500)
    record = make_runner(nc=nc).run_day(TARGET)
    sub = record["newscatcher_subscription"]
    assert record["status"] == "complete"
    assert record["slots"]["newscatcher:A"]["status"] == "ok"
    assert record["slots"]["newscatcher:B"]["status"] == "ok"
    assert len(nc.calls) == 2
    assert sub["status"] == "failed"
    assert sub["plan"] is None and sub["credits_balance"] is None
    assert "NewsCatcherServerError" in sub["error"] and "500" in sub["error"]


def test_subscription_connection_failure_does_not_block_articles(pilot_dirs):
    nc = FakeNCSession(subscription_exc=requests.ConnectionError("sem rede"))
    record = make_runner(nc=nc).run_day(TARGET)
    sub = record["newscatcher_subscription"]
    assert record["status"] == "complete"
    assert len(nc.calls) == 2
    assert sub["status"] == "failed"
    assert sub["error"].startswith("NewsCatcherConnectionError")


def test_subscription_429_does_not_stop_nc_slots(pilot_dirs):
    nc = FakeNCSession(subscription_status=429)
    record = make_runner(nc=nc).run_day(TARGET)
    assert record["status"] == "complete"
    assert record["stopped_429"] is False
    assert record["slots"]["newscatcher:B"]["status"] == "ok"
    assert record["newscatcher_subscription"]["status"] == "failed"
    assert "429" in record["newscatcher_subscription"]["error"]


def test_subscription_auth_failure_is_separate_from_article_slots(pilot_dirs):
    nc = FakeNCSession(subscription_status=401)
    record = make_runner(nc=nc).run_day(TARGET)
    assert record["status"] == "complete"
    for key in ("newscatcher:A", "newscatcher:B"):
        assert record["slots"][key]["status"] == "ok"
        assert record["slots"][key]["error"] is None
    sub = record["newscatcher_subscription"]
    assert sub["status"] == "failed"
    assert sub["error"].startswith("NewsCatcherAuthError")


def test_subscription_missing_balance_recorded_and_slots_continue(pilot_dirs):
    nc = FakeNCSession(subscription_payload={"plan": "platform_free"})
    record = make_runner(nc=nc).run_day(TARGET)
    sub = record["newscatcher_subscription"]
    assert record["status"] == "complete"
    assert sub["status"] == "failed"
    assert sub["plan"] == "platform_free"
    assert sub["credits_balance"] is None
    assert "credits_balance" in sub["error"]


def test_resume_reuses_registered_subscription_without_new_call(pilot_dirs):
    nc = FakeNCSession()
    runner = make_runner(nc=nc)
    first = runner.run_day(TARGET)["newscatcher_subscription"]
    nc.calls.clear()
    nc.get_calls.clear()
    resumed = runner.run_day(TARGET, resume=True)
    assert nc.get_calls == [] and nc.calls == []
    assert resumed["newscatcher_subscription"] == first


def test_resume_reuses_failed_subscription_snapshot(pilot_dirs):
    nc = FakeNCSession(subscription_status=500)
    runner = make_runner(nc=nc)
    first = runner.run_day(TARGET)["newscatcher_subscription"]
    assert first["status"] == "failed"
    nc._subscription_status = 200
    nc.calls.clear()
    nc.get_calls.clear()
    resumed = runner.run_day(TARGET, resume=True)
    assert nc.get_calls == []
    assert resumed["newscatcher_subscription"] == first


def test_dry_run_does_not_check_subscription(pilot_dirs):
    nc = FakeNCSession()
    record = make_runner(nc=nc).run_day(TARGET, dry_run=True)
    assert record["status"] == "dry_run"
    assert nc.get_calls == [] and nc.calls == []
    assert "newscatcher_subscription" not in record


def _manifest_day(pilot_dirs, target_iso):
    manifest = json.loads(
        (pilot_dirs / "pilot_manifest.json").read_text(encoding="utf-8")
    )
    return next(d for d in manifest["days"] if d["target_date"] == target_iso)


def _status_day(target_iso):
    status = pilot_daily.pilot_status()
    return next(d for d in status["days"] if d["target_date"] == target_iso)


def test_complete_run_updates_manifest_and_status_cohere(pilot_dirs):
    record = make_runner().run_day(TARGET)
    assert record["status"] == "complete"
    day = _manifest_day(pilot_dirs, "2026-12-25")
    assert day["status"] == "complete"
    assert day["gap_reason"] is None
    shown = _status_day("2026-12-25")
    assert shown["status"] == shown["run_status"] == "complete"
    untouched = _status_day("2026-12-26")
    assert untouched["status"] == "planned"
    assert untouched["run_status"] is None


def test_partial_run_marks_manifest_partial_not_complete(pilot_dirs):
    google = FakeGoogleSession(fail=True)
    record = make_runner(google=google).run_day(TARGET)
    assert record["status"] == "partial"
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "partial"
    shown = _status_day("2026-12-25")
    assert shown["status"] == shown["run_status"] == "partial"


def test_resume_to_complete_updates_manifest(pilot_dirs):
    google = FakeGoogleSession(fail=True)
    nc = FakeNCSession()
    runner = make_runner(google, nc)
    assert runner.run_day(TARGET)["status"] == "partial"
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "partial"
    google._fail = False
    nc.calls.clear()
    nc.get_calls.clear()
    assert runner.run_day(TARGET, resume=True)["status"] == "complete"
    assert nc.calls == [] and nc.get_calls == []
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "complete"
    shown = _status_day("2026-12-25")
    assert shown["status"] == shown["run_status"] == "complete"


def test_retry_failed_to_complete_updates_manifest(pilot_dirs):
    google = FakeGoogleSession(fail=True)
    runner = make_runner(google=google)
    assert runner.run_day(TARGET)["status"] == "partial"
    google._fail = False
    assert runner.run_day(TARGET, retry_failed=True)["status"] == "complete"
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "complete"
    shown = _status_day("2026-12-25")
    assert shown["status"] == shown["run_status"] == "complete"


def test_resume_still_partial_keeps_manifest_partial(pilot_dirs):
    google = FakeGoogleSession(fail=True)
    runner = make_runner(google=google)
    assert runner.run_day(TARGET)["status"] == "partial"
    assert runner.run_day(TARGET, resume=True)["status"] == "partial"
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "partial"
    shown = _status_day("2026-12-25")
    assert shown["status"] == shown["run_status"] == "partial"


def test_rerun_complete_leaves_manifest_unchanged(pilot_dirs):
    google, nc = FakeGoogleSession(), FakeNCSession()
    runner = make_runner(google, nc)
    runner.run_day(TARGET)
    manifest_path = pilot_dirs / "pilot_manifest.json"
    before = manifest_path.read_text(encoding="utf-8")
    google.calls.clear()
    nc.calls.clear()
    nc.get_calls.clear()
    assert runner.run_day(TARGET)["status"] == "complete"
    assert google.calls == [] and nc.calls == [] and nc.get_calls == []
    assert manifest_path.read_text(encoding="utf-8") == before
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "complete"


def test_gap_day_preserved_when_other_day_completes(pilot_dirs):
    late_now = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
    nc_client = NewsCatcherClient(
        NewsCatcherConfig(api_key=SECRET), session=FakeNCSession()
    )
    runner = pilot_daily.DailyRunner(
        google_session=FakeGoogleSession(), nc_client=nc_client, now_fn=lambda: late_now
    )
    assert runner.run_day(TARGET)["status"] == "gap"
    assert runner.run_day(date(2026, 12, 26))["status"] == "complete"
    day1 = _manifest_day(pilot_dirs, "2026-12-25")
    assert day1["status"] == "gap"
    assert day1["gap_reason"] == "late_beyond_48h_no_backfill"
    assert _manifest_day(pilot_dirs, "2026-12-26")["status"] == "complete"
    pilot_daily._sync_manifest_day(TARGET, "complete")
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "gap"


def test_dry_run_leaves_manifest_planned(pilot_dirs):
    assert make_runner().run_day(TARGET, dry_run=True)["status"] == "dry_run"
    assert _manifest_day(pilot_dirs, "2026-12-25")["status"] == "planned"
    shown = _status_day("2026-12-25")
    assert shown["status"] == "planned"
    assert shown["run_status"] is None
