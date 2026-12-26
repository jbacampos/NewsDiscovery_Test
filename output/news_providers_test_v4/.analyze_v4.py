"""Analise v4: tabelas de titulos para avaliacao editorial manual."""

import json
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
RAW = ROOT / "output" / "news_providers_test_v4" / "_raw.json"
START = datetime(2026, 11, 27, tzinfo=UTC)
END = datetime(2026, 12, 4, tzinfo=UTC)


def inw(ts):
    if not ts:
        return False
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return START <= dt.astimezone(UTC) < END


def src(a):
    s = a.get("source")
    return (s.get("name") or s.get("domain") or "") if isinstance(s, dict) else (s or "")


def dom(a):
    s = a.get("source")
    if isinstance(s, dict) and s.get("domain"):
        return s["domain"]
    return a.get("domain") or ""


def main():
    d = json.loads(RAW.read_text(encoding="utf-8"))
    for key in ["google:A", "newscatcher:A", "google:B", "newscatcher:B"]:
        v = d["searches"][key]
        arts = v.get("articles") or v.get("articles_all") or []
        print(f"\n===== {key} n={len(arts)} =====")
        print("DOMAINS:", Counter(dom(a) or "?" for a in arts).most_common(30))
        print("SOURCES:", Counter(src(a) for a in arts).most_common(30))
        for i, a in enumerate(arts):
            mark = "IN " if inw(a.get("published_at")) else "OUT"
            extra = ""
            if key.startswith("newscatcher"):
                extra = f" | ct={a.get('content_type')} nr={(a.get('story') or {}).get('newsrooms')} sid={(a.get('story') or {}).get('id','')[:8]}"
            print(f"{i:02d} [{mark}] {(a.get('published_at') or '')[:19]} | {src(a)} ({dom(a)}) | {(a.get('title') or '')[:160]}{extra}")
        if key.startswith("newscatcher"):
            groups = defaultdict(list)
            for a in arts:
                groups[(a.get("story") or {}).get("id")].append(a)
            multi = {k: v2 for k, v2 in groups.items() if len(v2) > 1}
            print(f"--- STORIES multi ({len(multi)} de {len(groups)} IDs) ---")
            for sid, items in multi.items():
                nr = (items[0].get("story") or {}).get("newsrooms")
                print(f" story {str(sid)[:12]} n={len(items)} newsrooms={nr}")
                for a in items:
                    print(f"    [{(a.get('published_at') or '')[:10]}] {src(a)} | {(a.get('title') or '')[:150]}")


if __name__ == "__main__":
    main()
