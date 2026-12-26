"""Coletor temporario do experimento v4 (NewsCatcher x Google News)."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from google_news import fetch_google_news, get_time_window  # noqa: E402
from newscatcher_client import NewsCatcherClient, NewsCatcherError, NewsCatcherRateLimitError  # noqa: E402
from newscatcher_config import NewsCatcherConfig  # noqa: E402

START = datetime(2026, 11, 27, tzinfo=UTC)
END_EXCL = datetime(2026, 12, 4, tzinfo=UTC)
QUERIES = {
    "A": "new artificial intelligence model launch AI coding agent",
    "B": "major scientific discovery technological breakthrough impact",
}
OUT = Path(__file__).resolve().parent
RAW_PATH = OUT / "_raw.json"


def z(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def in_window(published_at, start=START, end=END_EXCL) -> bool:
    if not published_at:
        return False
    try:
        dt = datetime.fromisoformat(str(published_at).replace("Z", "+00:00"))
    except ValueError:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return start <= dt.astimezone(UTC) < end


def google_search(theme, query, window):
    try:
        articles = fetch_google_news(query, language="en", days=7, window=window, limit=100)
        return {
            "provider": "google_news", "theme": theme, "query": query,
            "params": {"hl": "en", "after": "2026-11-27", "before": "2026-12-04"},
            "window_start_utc": z(START), "window_end_exclusive_utc": z(END_EXCL),
            "status_code": 200, "error": None,
            "returned_count": len(articles),
            "in_window_count": sum(1 for a in articles if in_window(a.get("published_at"))),
            "articles": articles,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "provider": "google_news", "theme": theme, "query": query,
            "params": {"hl": "en", "after": "2026-11-27", "before": "2026-12-04"},
            "window_start_utc": z(START), "window_end_exclusive_utc": z(END_EXCL),
            "status_code": getattr(exc, "status_code", None),
            "error": f"{type(exc).__name__}: {exc}",
            "returned_count": 0, "in_window_count": 0, "articles": [],
        }


def nc_search(client, theme, query):
    payload = {"q": query, "effort": "low", "limit": 50, "languages": ["en"], "search_window": "30d"}
    entry = {
        "provider": "newscatcher", "theme": theme, "query": query,
        "request_url": "https://api.newscatcherapi.com/news-api/search",
        "params": payload,
        "target_window": {"start_inclusive_utc": z(START), "end_exclusive_utc": z(END_EXCL)},
        "error": None, "status_code": None, "returned_count": 0,
        "in_window_count": 0, "outside_window_count": 0, "articles_all": [],
        "credits_reported": None, "response_top_level_keys": [],
        "window_reported": None, "count_reported": None,
        "took_ms": None, "effort_reported": None,
    }
    try:
        data = client.post_json("/news-api/search", payload)
        results = data.get("results") or []
        entry["status_code"] = 200
        entry["returned_count"] = len(results)
        entry["response_top_level_keys"] = list(data.keys())
        entry["window_reported"] = data.get("window")
        entry["count_reported"] = data.get("count")
        entry["took_ms"] = data.get("took_ms")
        entry["effort_reported"] = data.get("effort")
        entry["credits_reported"] = data.get("credits")
        entry["articles_all"] = results
        entry["in_window_count"] = sum(
            1 for a in results if isinstance(a, dict) and in_window(a.get("published_at"))
        )
        entry["outside_window_count"] = entry["returned_count"] - entry["in_window_count"]
    except NewsCatcherRateLimitError as exc:
        entry["status_code"] = getattr(exc, "status_code", 429)
        entry["error"] = f"{type(exc).__name__}: {exc}"
    except NewsCatcherError as exc:
        entry["status_code"] = getattr(exc, "status_code", None)
        entry["error"] = f"{type(exc).__name__}: {exc}"
    except Exception as exc:  # noqa: BLE001
        entry["error"] = f"{type(exc).__name__}: {exc}"
    return entry


def main() -> int:
    executed_at = datetime.now(UTC)
    window = get_time_window(days=7, now=datetime(2026, 12, 3, 23, 59, tzinfo=UTC))
    assert window["start_date"] == "2026-11-27", window
    assert window["end_offset"] == "2026-12-04", window
    client = NewsCatcherClient(NewsCatcherConfig.from_local_secrets())
    searches: dict = {}
    stopped_429 = False
    for theme, query in QUERIES.items():
        g = google_search(theme, query, window)
        searches[f"google:{theme}"] = g
        print(f"google:{theme}", g["returned_count"], g["in_window_count"], g["error"])
        if stopped_429:
            continue
        entry = nc_search(client, theme, query)
        searches[f"newscatcher:{theme}"] = entry
        print(f"newscatcher:{theme}", entry["returned_count"], entry["in_window_count"],
              entry["outside_window_count"], entry["status_code"], entry["error"])
        if entry["status_code"] == 429:
            stopped_429 = True
            print("HTTP 429 — interrompendo imediatamente, sem retries.")
            break
    raw = {
        "executed_at_utc": z(executed_at), "window_start_utc": z(START),
        "window_end_exclusive_utc": z(END_EXCL), "google_window": window,
        "stopped_429": stopped_429, "searches": searches,
    }
    RAW_PATH.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RAW ->", RAW_PATH, "stopped_429=", stopped_429)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
