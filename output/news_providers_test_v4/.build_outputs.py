"""Constroi results.json e sample.csv da v4 a partir de _raw.json."""

import csv
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent
RAW = json.loads((OUT / "_raw.json").read_text(encoding="utf-8"))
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


def spread(items, n=20):
    if len(items) <= n:
        return list(items)
    step = len(items) / n
    return [items[int(i * step)] for i in range(n)]


def top(counter, k=10):
    return [[a, b] for a, b in counter.most_common(k)]


def google_entry(key, v):
    theme = key.split(":")[1]
    arts = v.get("articles") or []
    pub = [a for a in arts if inw(a.get("published_at"))]
    entry = {
        "provider": "google_news", "theme": theme, "query": v["query"],
        "request_url": "https://news.google.com/rss/search",
        "params": v["params"], "window_start_utc": v["window_start_utc"],
        "window_end_exclusive_utc": v["window_end_exclusive_utc"],
        "status_code": v.get("status_code"), "error": v.get("error"),
        "returned_count": v["returned_count"], "in_window_count": len(pub),
        "outside_window_count": len(arts) - len(pub), "articles": pub,
        "articles_outside_window": [a for a in arts if not inw(a.get("published_at"))],
        "notes": "",
    }
    div = {
        "unique_domains_reported_by_feed": len(set(a.get("domain") for a in pub if a.get("domain"))),
        "note": "domain nos registros do Google e o host da URL intermedia (news.google.com); veiculo editorial vem de source/source_url.",
        "unique_sources": len(set(a.get("source") for a in pub if a.get("source"))),
        "top_sources": top(Counter(a.get("source") for a in pub)),
        "unique_source_urls": len(set(a.get("source_url") for a in pub if a.get("source_url"))),
        "top_source_urls": top(Counter(a.get("source_url") for a in pub if a.get("source_url")), 10),
    }
    fields = ["title", "url", "source", "domain", "published_at", "language", "summary"]
    miss = {f: {"missing": sum(1 for a in pub if not a.get(f)), "present": sum(1 for a in pub if a.get(f))} for f in fields}
    return entry, div, miss, len(spread(pub))


def nc_missing(articles):
    def cnt(pred):
        return sum(1 for a in articles if pred(a))
    spec = {
        "title": lambda a: bool(a.get("title")), "url": lambda a: bool(a.get("url")),
        "source": lambda a: bool(a.get("source")), "domain": lambda a: bool(a.get("domain")),
        "published_at": lambda a: bool(a.get("published_at")),
        "crawled_at": lambda a: bool(a.get("crawled_at")),
        "language": lambda a: bool(a.get("language")), "id": lambda a: bool(a.get("id")),
        "story": lambda a: bool(a.get("story")), "story_id": lambda a: bool(a.get("story_id")),
        "story_newsrooms": lambda a: a.get("story_newsrooms") is not None,
        "score": lambda a: a.get("score") is not None,
        "content_type": lambda a: bool(a.get("content_type")),
        "country": lambda a: bool(a.get("country")),
        "entities": lambda a: bool(a.get("entities")),
        "snippet": lambda a: bool(a.get("snippet")), "summary": lambda a: bool(a.get("summary")),
    }
    return {f: {"missing": cnt(lambda a, p=p: not p(a)), "present": cnt(p)} for f, p in spec.items()}


def nc_entry(key, v):
    theme = key.split(":")[1]
    all_arts = v.get("articles_all") or []
    pub = [a for a in all_arts if inw(a.get("published_at"))]
    articles = []
    for a in pub:
        s = a.get("source") or {}
        st = a.get("story") or {}
        articles.append({
            "id": a.get("id"), "title": a.get("title"), "url": a.get("url"),
            "url_type": "original_as_returned",
            "source": s.get("name"), "source_domain": s.get("domain"),
            "domain": s.get("domain"), "published_at": a.get("published_at"),
            "crawled_at": a.get("crawled_at"), "language": a.get("language"),
            "provider": "newscatcher", "theme": theme, "query": v["query"],
            "story": {"id": st.get("id"), "newsrooms": st.get("newsrooms")},
            "story_id": st.get("id"), "story_newsrooms": st.get("newsrooms"),
            "score": a.get("score"), "content_type": a.get("content_type"),
            "country": a.get("country"), "entities": a.get("entities"),
            "snippet": a.get("snippet"), "summary": a.get("summary"),
        })
    entry = {
        "provider": "newscatcher", "theme": theme, "query": v["query"],
        "request_url": v["request_url"], "params": v["params"],
        "target_window": v["target_window"], "search_window_applied": "30d",
        "window_reported": v.get("window_reported"),
        "status_code": v.get("status_code"), "error": v.get("error"),
        "returned_count": v["returned_count"], "in_window_count": len(articles),
        "outside_window_count": v.get("outside_window_count"), "articles": articles,
        "articles_outside_window_count": v.get("outside_window_count"),
        "credits_reported": v.get("credits_reported"),
        "count_reported": v.get("count_reported"), "took_ms": v.get("took_ms"),
        "effort_reported": v.get("effort_reported"),
        "response_top_level_keys": v.get("response_top_level_keys"),
        "notes": "Janela 30d movel + filtro local por published_at; limite 50 truncado pelo ranking no periodo completo de 30d.",
    }
    div = {
        "unique_domains": len(set(a["domain"] for a in articles if a["domain"])),
        "top_domains": top(Counter(a["domain"] for a in articles)),
        "unique_sources": len(set(a["source"] for a in articles if a["source"])),
        "top_sources": top(Counter(a["source"] for a in articles)),
        "note": "Contagens sobre os artigos DENTRO da janela-alvo (8/9); ver articles_outside_window_count para o total retornado.",
    }
    groups = defaultdict(list)
    for a in all_arts:
        groups[(a.get("story") or {}).get("id")].append(a)
    multi = [(sid, items) for sid, items in groups.items() if sid and len(items) > 1]
    multi.sort(key=lambda kv: -len(kv[1]))
    stories = {
        "articles_returned_with_story": sum(1 for a in all_arts if (a.get("story") or {}).get("id")),
        "articles_returned_without_story": sum(1 for a in all_arts if not (a.get("story") or {}).get("id")),
        "unique_story_ids_returned": len([s for s in groups if s]),
        "largest_stories_returned30d": [[sid, len(items)] for sid, items in multi[:10]],
        "newsrooms_reported_by_story_returned30d": {sid: (items[0].get("story") or {}).get("newsrooms") for sid, items in multi},
        "in_window_articles": len(articles),
        "in_window_unique_story_ids": len(set(a["story_id"] for a in articles if a["story_id"])),
        "note": "story.newsrooms = publishers distintos que cobrem a story (documentado); nao e contagem de artigos retornados. Stories examinadas: ate 20/tema (ver report.md).",
    }
    return entry, div, stories, nc_missing(articles), len(spread(articles))


def build():
    searches, diversity, stories, missing, sample_groups = {}, {}, {}, {}, {}
    for key, v in RAW["searches"].items():
        if key.startswith("google"):
            entry, div, miss, n = google_entry(key, v)
            searches[key], diversity[key], missing[key] = entry, div, miss
            sample_groups[key] = n
        else:
            entry, div, st, miss, n = nc_entry(key, v)
            searches[key], diversity[key], stories[key], missing[key] = entry, div, st, miss
            sample_groups[key] = n
    window_note = (
        "Google News: 7 dias completos UTC [2026-11-27, 2026-12-04) via after:/before:. "
        "NewsCatcher /search nao documenta datas absolutas (from_date/to_date sao so de /articles; "
        "verificado na docs oficial em 2026-12-26): usado search_window=30d (janela movel do instante "
        "da chamada, window.from~2026-11-26T11:33Z) + filtro local por published_at; limite 50 truncou "
        "a coleta (8/50 no Tema A e 9/50 no Tema B dentro da janela-alvo). Equivalencia NAO afirmada."
    )
    meta = {
        "executed_at_utc": RAW["executed_at_utc"],
        "window_start_utc": RAW["window_start_utc"],
        "window_end_exclusive_utc": RAW["window_end_exclusive_utc"],
        "window_end_exclusive": True, "google_window": RAW["google_window"],
        "window_note": window_note, "language": "en",
        "google_limit": 100, "newscatcher_limit": 50,
        "newscatcher_search_window": "30d",
        "newscatcher_local_filter": "published_at em [2026-11-27T00:00:00Z, 2026-12-04T00:00:00Z)",
        "effort": "low", "sample_per_group_max": 20,
        "known_plan": "platform_free (assinatura v2; sem nova consulta nesta rodada)",
        "known_balance_before": 9980, "credits_reported_total": None,
        "credits_notes": "Saldo inicial conhecido (v2): 9980, plano platform_free; credits_per_search {low:1, medium:5, high:10}. As respostas v4 nao informaram creditos; previsao de ate 2 creditos nao confirmada empiricamente; saldo final nao reconsultado (sem consulta extra).",
        "stopped_429": RAW.get("stopped_429", False),
        "newscatcher_note": "POST https://api.newscatcherapi.com/news-api/search, x-api-key, payload minimo {q, effort:low, limit:50, languages:[en], search_window:30d}; filtro local por published_at; sem paginacao; sem nova consulta de assinatura.",
        "google_note": "URLs intermediarias do Google News; nao resolvidas por scraping. Registros preservados sem descarte por similaridade; contagens editoriais usam apenas artigos dentro da janela-alvo.",
        "docs_checked": "2026-12-26: docs oficiais (news/filters, quickstart, response-fields, articles, stories) - /search sem from_date/to_date (so /articles); search_window relativo; entities = campo Enterprise (include), ausente no plano gratuito.",
    }
    return {"meta": meta, "searches": searches, "diversity": diversity,
            "stories": stories, "missing_fields": missing, "sample_groups": sample_groups}


def write_sample(data):
    cols = ["provider", "theme", "group", "rank_original", "in_window", "title", "url",
            "source", "domain", "published_at", "language", "summary", "id", "story_id",
            "story_newsrooms", "content_type", "country", "score"]
    rows = []
    for key in ["google:A", "newscatcher:A", "google:B", "newscatcher:B"]:
        provider, theme = key.split(":")
        arts = data["searches"][key]["articles"]
        if len(arts) <= 20:
            idxs = list(range(len(arts)))
        else:
            step = len(arts) / 20
            idxs = [int(i * step) for i in range(20)]
        for pos in idxs:
            a = arts[pos]
            rows.append({
                "provider": provider, "theme": theme, "group": key,
                "rank_original": pos + 1, "in_window": "yes",
                "title": a.get("title") or "", "url": a.get("url") or "",
                "source": a.get("source") or "", "domain": a.get("domain") or "",
                "published_at": a.get("published_at") or "",
                "language": a.get("language") or "",
                "summary": a.get("summary") or a.get("snippet") or "",
                "id": a.get("id") or "", "story_id": a.get("story_id") or "",
                "story_newsrooms": a.get("story_newsrooms") if a.get("story_newsrooms") is not None else "",
                "content_type": a.get("content_type") or "",
                "country": a.get("country") or "",
                "score": a.get("score") if a.get("score") is not None else "",
            })
    with open(OUT / "sample.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def main():
    data = build()
    (OUT / "results.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    n = write_sample(data)
    print("results.json + sample.csv rows=", n, "groups=", data["sample_groups"])


if __name__ == "__main__":
    main()
