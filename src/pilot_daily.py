"""Runner diario do piloto prospectivo (Google News x NewsCatcher).

Uma execucao mira o dia UTC completo anterior (padrao) ou ``--target-date``.
Cada consulta executa no maximo uma requisicao (sem retries automaticos);
falha de um slot nao bloqueia os demais, exceto HTTP 429 do NewsCatcher,
que interrompe os slots NC restantes do dia. Slots concluidos nunca sao
re-consultados (retomada idempotente).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests

from google_news import build_search_url, parse_google_news_rss
from newscatcher_client import (
    NewsCatcherClient,
    NewsCatcherError,
    NewsCatcherRateLimitError,
)
from newscatcher_config import NewsCatcherConfig
from newscatcher_search import search_articles
from newscatcher_subscription import (
    fetch_subscription_snapshot,
    subscription_failure_snapshot,
)
from normalize import canonicalize_url, normalize_title
from pilot_config import (
    GOOGLE_LIMIT,
    PILOT_ID,
    QUERIES,
    THEMES,
    day_index,
    fmt_z,
    google_window_for,
    intended_window,
    is_current_day_partial,
    is_late_beyond_backfill,
    is_valid_target_date,
    manifest_record,
)
from pilot_config import run_id as make_run_id

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PILOT_DIR = PROJECT_ROOT / "output" / PILOT_ID
MANIFEST_PATH = PILOT_DIR / "pilot_manifest.json"
RUNS_DIR = PILOT_DIR / "runs"
USER_AGENT = "NewsDiscovery_Test/0.1"


def in_intended_window(published_at, start: datetime, end: datetime) -> bool:
    if not published_at:
        return False
    try:
        dt = datetime.fromisoformat(str(published_at).replace("Z", "+00:00"))  # noqa: FURB162
    except ValueError:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return start <= dt.astimezone(UTC) < end


def _atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(path)


def _read_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _manifest() -> dict | None:
    return _read_json(MANIFEST_PATH)


def _domain_from_source_url(source_url: str) -> str | None:
    host = urlparse(source_url or "").hostname
    return host.lower().removeprefix("www.") if host else None


def _short_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", "ignore")).hexdigest()[:12]


def init_pilot() -> Path:
    """Cria o manifesto do piloto (idempotente; nunca sobrescreve lacunas registradas)."""
    PILOT_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    existing = _manifest()
    if existing is None:
        _atomic_write_json(MANIFEST_PATH, manifest_record())
    else:
        _atomic_write_json(MANIFEST_PATH, existing)
    return MANIFEST_PATH


def _mark_gap(target: date, reason: str) -> None:
    manifest = _manifest()
    if manifest is None:
        return
    for day in manifest.get("days") or []:
        if (
            day.get("target_date") == target.isoformat()
            and day.get("status") == "planned"
        ):
            day["status"] = "gap"
            day["gap_reason"] = reason
    _atomic_write_json(MANIFEST_PATH, manifest)


def _sync_manifest_day(target: date, run_status: str) -> None:
    """Espelha o status final do ``run.json`` no manifesto do dia.

    ``complete``/``partial`` conforme o desfecho da execucao (inclusive
    retomadas); ``gap`` e sua justificativa nunca sao sobrescritos.
    Sem mudanca de status, o manifesto nao e reescrito.
    """
    manifest = _manifest()
    if manifest is None:
        return
    changed = False
    for day in manifest.get("days") or []:
        if (
            day.get("target_date") == target.isoformat()
            and day.get("status") != "gap"
            and day.get("status") != run_status
        ):
            day["status"] = run_status
            changed = True
    if changed:
        _atomic_write_json(MANIFEST_PATH, manifest)


def _google_articles(
    raw_items: list[dict],
    *,
    rid: str,
    idx: int,
    theme: str,
    query_text: str,
    collected_at: datetime,
) -> list[dict]:
    records = []
    for rank, item in enumerate(raw_items, start=1):
        url = item.get("url") or ""
        records.append(
            {
                "record_key": f"{rid}:google_news:{theme}:{rank}:{_short_hash(url)}",
                "run_id": rid,
                "day_index": idx,
                "provider": "google_news",
                "theme": theme,
                "query_text": query_text,
                "rank": rank,
                "provider_article_id": None,
                "title": item.get("title") or None,
                "url_raw": url or None,
                "url_type": "intermediate",
                "canonical_url": canonicalize_url(url) or None,
                "normalized_title": normalize_title(item.get("title") or ""),
                "source_name": item.get("source") or None,
                "source_domain": _domain_from_source_url(item.get("source_url") or ""),
                "source_url": item.get("source_url") or None,
                "published_at": item.get("published_at"),
                "published_at_raw": item.get("pubDate") or None,
                "collected_at": fmt_z(collected_at),
                "crawled_at": None,
                "language_reported": None,
                "query_language": "en",
                "country": None,
                "content_type": None,
                "score": None,
                "snippet": None,
                "summary": item.get("summary") or None,
                "story_id": None,
                "story_newsrooms": None,
            }
        )
    return records


def _nc_records(envelope: dict, start: datetime, end: datetime) -> list[dict]:
    for article in envelope["articles"]:
        article.setdefault(
            "canonical_url", canonicalize_url(article.get("url_raw") or "") or None
        )
        article.setdefault(
            "normalized_title", normalize_title(article.get("title") or "")
        )
        article["in_intended_window"] = in_intended_window(
            article.get("published_at"), start, end
        )
    return envelope["articles"]


def _slot(
    theme,
    query_text,
    provider,
    attempts,
    *,
    status="pending",
    http_status=None,
    error=None,
    returned_count=0,
    in_window_count=0,
    outside_count=0,
    started=None,
    finished=None,
    window_reported=None,
    google_url=None,
) -> dict:
    return {
        "theme": theme,
        "query_text": query_text,
        "provider": provider,
        "status": status,
        "attempts": attempts,
        "http_status": http_status,
        "error": error,
        "returned_count": returned_count,
        "in_window_count": in_window_count,
        "outside_window_count": outside_count,
        "truncation_risk": bool(
            returned_count >= (GOOGLE_LIMIT if provider == "google_news" else 50)
        ),
        "started_at_utc": fmt_z(started) if started else None,
        "finished_at_utc": fmt_z(finished) if finished else None,
        "window_reported": window_reported,
        "request_url": google_url,
    }


def _read_slot_articles(run_dir: Path, provider: str, theme: str) -> list[dict]:
    path = run_dir / "raw" / f"{provider}_{theme}.json"
    payload = _read_json(path)
    if not payload:
        return []
    return list(payload.get("curated_articles") or [])


def _write_slot_raw(run_dir: Path, provider: str, theme: str, payload: dict) -> None:
    _atomic_write_json(run_dir / "raw" / f"{provider}_{theme}.json", payload)


def _write_articles(run_dir: Path, articles: list[dict]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = run_dir / "articles.jsonl"
    tmp = jsonl_path.with_suffix(".jsonl.tmp")
    tmp.write_text(
        "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in articles),
        encoding="utf-8",
    )
    tmp.replace(jsonl_path)
    columns = [
        "record_key",
        "run_id",
        "day_index",
        "provider",
        "theme",
        "query_text",
        "rank",
        "provider_article_id",
        "title",
        "url_raw",
        "url_type",
        "source_name",
        "source_domain",
        "published_at",
        "collected_at",
        "language_reported",
        "country",
        "content_type",
        "score",
        "story_id",
        "story_newsrooms",
        "in_intended_window",
        "summary",
    ]
    with open(
        run_dir / "articles.csv", "w", newline="", encoding="utf-8-sig"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for article in articles:
            writer.writerow({c: article.get(c) for c in columns})


class DailyRunner:
    """Executa um dia do piloto com fetchers injetaveis (testavel offline)."""

    def __init__(self, *, google_session=None, nc_client=None, now_fn=None):
        self._google_session = google_session
        self._nc_client = nc_client
        self._now_fn = now_fn or (lambda: datetime.now(UTC))

    def _now(self) -> datetime:
        moment = self._now_fn()
        return moment if moment.tzinfo else moment.replace(tzinfo=UTC)

    def _fetch_google_rss(self, url: str) -> str:
        session = self._google_session or requests
        response = session.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        response.raise_for_status()
        return response.text

    def _fetch_nc(
        self, query: str, *, rid: str, idx: int, theme: str, at: datetime
    ) -> dict:
        client = self._nc_client or NewsCatcherClient(
            NewsCatcherConfig.from_local_secrets()
        )
        return search_articles(
            client, query, run_id=rid, day_index=idx, theme=theme, collected_at=at
        )

    def _check_subscription(self, previous) -> dict:
        """Snapshot diario de plano/saldo, uma vez por execucao.

        Reutiliza o snapshot ja registrado no ``run.json`` anterior
        (retomada idempotente, inclusive se foi falha). Falha aqui
        nunca bloqueia os slots de artigos nem e confundida com
        falha deles: fica apenas na secao propria do registro.
        """
        if isinstance(previous, dict) and previous:
            return previous
        checked_at = self._now()
        try:
            client = self._nc_client or NewsCatcherClient(
                NewsCatcherConfig.from_local_secrets()
            )
        except Exception as exc:  # noqa: BLE001 - falha isolada da assinatura
            return subscription_failure_snapshot(
                checked_at, f"{type(exc).__name__}: {exc}"
            )
        return fetch_subscription_snapshot(client, checked_at=checked_at)

    def run_day(
        self,
        target: date,
        *,
        resume: bool = False,
        retry_failed: bool = False,
        dry_run: bool = False,
    ) -> dict:
        if not is_valid_target_date(target):
            raise ValueError(
                f"Data-alvo fora do piloto de 14 dias: {target.isoformat()}"
            )
        started = self._now()
        if is_current_day_partial(target, started):
            raise ValueError(
                "Data-alvo e o dia corrente ou futuro em UTC; o piloto mira "
                "somente dias UTC completos ja encerrados."
            )
        if is_late_beyond_backfill(target, started) and not dry_run:
            _mark_gap(target, "late_beyond_48h_no_backfill")
            return {
                "run_id": make_run_id(target),
                "target_date": target.isoformat(),
                "status": "gap",
                "reason": "late_beyond_48h_no_backfill",
                "started_at_utc": fmt_z(started),
                "finished_at_utc": fmt_z(self._now()),
            }
        start, end = intended_window(target)
        rid, idx = make_run_id(target), day_index(target)
        if dry_run:
            return {
                "run_id": rid,
                "target_date": target.isoformat(),
                "status": "dry_run",
                "started_at_utc": fmt_z(started),
                "finished_at_utc": fmt_z(started),
                "intended_window": {
                    "start_utc": fmt_z(start),
                    "end_exclusive_utc": fmt_z(end),
                },
                "google_window": google_window_for(target),
                "queries": [{"theme": t, "query_text": QUERIES[t]} for t in THEMES],
                "note": "dry-run: nenhuma chamada de rede realizada.",
            }
        return self._execute(
            target, rid, idx, start, end, resume, retry_failed, started
        )

    def _run_google_slot(
        self, target, rid, idx, theme, query_text, start, end, previous_attempts
    ):
        run_dir = RUNS_DIR / rid
        window = google_window_for(target)
        url = build_search_url(query_text, language="en", window=window)
        slot_start = self._now()
        try:
            xml_text = self._fetch_google_rss(url)
        except Exception as exc:  # noqa: BLE001 - falha isolada do slot
            slot = _slot(
                theme,
                query_text,
                "google_news",
                previous_attempts + 1,
                status="failed",
                error=f"{type(exc).__name__}: {exc}",
                started=slot_start,
                finished=self._now(),
                google_url=url,
            )
            _write_slot_raw(
                run_dir,
                "google_news",
                theme,
                {
                    "provider": "google_news",
                    "theme": theme,
                    "query_text": query_text,
                    "request_url": url,
                    "window": window,
                    "error": slot["error"],
                    "raw_items": [],
                },
            )
            return slot, []
        raw_items = parse_google_news_rss(xml_text)
        sliced = raw_items[:GOOGLE_LIMIT]
        # Recupera published_at normalizado sem deduplicar: usa helper existente por item.
        from normalize import parse_published_at

        normalized = []
        for item in sliced:
            record = dict(item)
            record["published_at"] = parse_published_at(item.get("pubDate"))
            record["summary"] = (item.get("description") or "").strip()
            normalized.append(record)
        records = _google_articles(
            normalized,
            rid=rid,
            idx=idx,
            theme=theme,
            query_text=query_text,
            collected_at=slot_start,
        )
        for record in records:
            record["in_intended_window"] = in_intended_window(
                record.get("published_at"), start, end
            )
        in_count = sum(1 for r in records if r["in_intended_window"])
        slot = _slot(
            theme,
            query_text,
            "google_news",
            previous_attempts + 1,
            status="ok",
            http_status=200,
            returned_count=len(records),
            in_window_count=in_count,
            outside_count=len(records) - in_count,
            started=slot_start,
            finished=self._now(),
            google_url=url,
        )
        _write_slot_raw(
            run_dir,
            "google_news",
            theme,
            {
                "provider": "google_news",
                "theme": theme,
                "query_text": query_text,
                "request_url": url,
                "window": window,
                "params": {
                    "hl": "en",
                    "after": window["start_date"],
                    "before": window["end_offset"],
                },
                "raw_items": sliced,
                "curated_articles": records,
            },
        )
        return slot, records

    def _run_nc_slot(self, rid, idx, theme, query_text, start, end, previous_attempts):
        run_dir = RUNS_DIR / rid
        slot_start = self._now()
        try:
            envelope = self._fetch_nc(
                query_text, rid=rid, idx=idx, theme=theme, at=slot_start
            )
        except NewsCatcherRateLimitError as exc:
            slot = _slot(
                theme,
                query_text,
                "newscatcher",
                previous_attempts + 1,
                status="rate_limited",
                http_status=429,
                error=f"{type(exc).__name__}: {exc}",
                started=slot_start,
                finished=self._now(),
            )
            _write_slot_raw(
                run_dir,
                "newscatcher",
                theme,
                {
                    "provider": "newscatcher",
                    "theme": theme,
                    "query_text": query_text,
                    "error": slot["error"],
                    "http_status": 429,
                    "raw_results": [],
                },
            )
            return slot, [], True
        except NewsCatcherError as exc:
            slot = _slot(
                theme,
                query_text,
                "newscatcher",
                previous_attempts + 1,
                status="failed",
                http_status=getattr(exc, "status_code", None),
                error=f"{type(exc).__name__}: {exc}",
                started=slot_start,
                finished=self._now(),
            )
            _write_slot_raw(
                run_dir,
                "newscatcher",
                theme,
                {
                    "provider": "newscatcher",
                    "theme": theme,
                    "query_text": query_text,
                    "error": slot["error"],
                    "http_status": slot["http_status"],
                    "raw_results": [],
                },
            )
            return slot, [], False
        except Exception as exc:  # noqa: BLE001 - falha isolada do slot
            slot = _slot(
                theme,
                query_text,
                "newscatcher",
                previous_attempts + 1,
                status="failed",
                error=f"{type(exc).__name__}: {exc}",
                started=slot_start,
                finished=self._now(),
            )
            _write_slot_raw(
                run_dir,
                "newscatcher",
                theme,
                {
                    "provider": "newscatcher",
                    "theme": theme,
                    "query_text": query_text,
                    "error": slot["error"],
                    "raw_results": [],
                },
            )
            return slot, [], False
        records = _nc_records(envelope, start, end)
        in_count = sum(1 for r in records if r["in_intended_window"])
        slot = _slot(
            theme,
            query_text,
            "newscatcher",
            previous_attempts + 1,
            status="ok",
            http_status=200,
            returned_count=envelope["returned_count"],
            in_window_count=in_count,
            outside_count=envelope["returned_count"] - in_count,
            started=slot_start,
            finished=self._now(),
            window_reported=envelope.get("window_reported"),
        )
        _write_slot_raw(
            run_dir,
            "newscatcher",
            theme,
            {
                "provider": "newscatcher",
                "theme": theme,
                "query_text": query_text,
                "params": envelope["params"],
                "window_reported": envelope.get("window_reported"),
                "count_reported": envelope.get("count_reported"),
                "took_ms": envelope.get("took_ms"),
                "effort_reported": envelope.get("effort_reported"),
                "response_top_level_keys": envelope.get("response_top_level_keys"),
                "raw_results": envelope["raw_results"],
                "curated_articles": records,
            },
        )
        return slot, records, False

    def _execute(self, target, rid, idx, start, end, resume, retry_failed, started):
        run_dir = RUNS_DIR / rid
        previous = _read_json(run_dir / "run.json")
        previous_slots = (previous or {}).get("slots") or {}
        subscription = self._check_subscription(
            (previous or {}).get("newscatcher_subscription")
        )
        slots: dict[str, dict] = {}
        all_articles: list[dict] = []
        stop_nc = False
        for theme in THEMES:
            query_text = QUERIES[theme]
            gkey = f"google_news:{theme}"
            prev_g = previous_slots.get(gkey)
            if prev_g and prev_g.get("status") == "ok":
                slots[gkey] = prev_g
                all_articles.extend(_read_slot_articles(run_dir, "google_news", theme))
            elif (
                prev_g and prev_g.get("status") != "ok" and not (resume or retry_failed)
            ):
                slots[gkey] = prev_g
            else:
                slot, records = self._run_google_slot(
                    target,
                    rid,
                    idx,
                    theme,
                    query_text,
                    start,
                    end,
                    previous_attempts=(prev_g or {}).get("attempts", 0),
                )
                slots[gkey] = slot
                all_articles.extend(records)
            nkey = f"newscatcher:{theme}"
            prev_n = previous_slots.get(nkey)
            if stop_nc:
                slots[nkey] = _slot(
                    theme,
                    query_text,
                    "newscatcher",
                    (prev_n or {}).get("attempts", 0),
                    status="skipped_429",
                    error="HTTP 429 em slot anterior do dia; sem retry.",
                )
                continue
            if prev_n and prev_n.get("status") == "ok":
                slots[nkey] = prev_n
                all_articles.extend(_read_slot_articles(run_dir, "newscatcher", theme))
                continue
            if prev_n and prev_n.get("status") != "ok" and not (resume or retry_failed):
                slots[nkey] = prev_n
                continue
            slot, records, hit_429 = self._run_nc_slot(
                rid,
                idx,
                theme,
                query_text,
                start,
                end,
                previous_attempts=(prev_n or {}).get("attempts", 0),
            )
            slots[nkey] = slot
            all_articles.extend(records)
            if hit_429:
                stop_nc = True
        finished = self._now()
        status = (
            "complete"
            if all(s["status"] == "ok" for s in slots.values())
            else "partial"
        )
        run_record = {
            "run_id": rid,
            "day_index": idx,
            "pilot_id": PILOT_ID,
            "target_date": target.isoformat(),
            "started_at_utc": fmt_z(started),
            "finished_at_utc": fmt_z(finished),
            "reference_now_utc": fmt_z(started),
            "intended_window": {
                "start_utc": fmt_z(start),
                "end_exclusive_utc": fmt_z(end),
            },
            "google_window": google_window_for(target),
            "status": status,
            "stopped_429": any(s.get("http_status") == 429 for s in slots.values()),
            "slots": slots,
            "credits": {
                "newscatcher_nominal": sum(
                    s.get("attempts", 0)
                    for s in slots.values()
                    if s["provider"] == "newscatcher"
                ),
                "newscatcher_reported": None,
                "note": "Nominal = 1 credito/slot NC tentado (effort low); respostas nao informam consumo.",
            },
            "newscatcher_subscription": subscription,
            "truncation_note": "returned_count < limite NAO prova cobertura completa; == limite sinaliza truncation_risk.",
        }
        _atomic_write_json(run_dir / "run.json", run_record)
        _write_articles(run_dir, all_articles)
        _sync_manifest_day(target, status)
        return run_record


def pilot_status() -> dict:
    manifest = _manifest()
    if manifest is None:
        return {
            "initialized": False,
            "pilot_id": PILOT_ID,
            "manifest": str(MANIFEST_PATH),
        }
    days = []
    for day in manifest.get("days") or []:
        run = _read_json(RUNS_DIR / day.get("run_id", "") / "run.json")
        days.append({**day, "run_status": (run or {}).get("status")})
    return {"initialized": True, "pilot_id": PILOT_ID, "days": days}


def _parse_target(text: str | None, now: datetime) -> date:
    if text:
        return date.fromisoformat(text)
    from datetime import timedelta

    return now.astimezone(UTC).date() - timedelta(days=1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pilot_daily",
        description="Coleta diaria do piloto prospectivo de 14 dias (Google x NewsCatcher).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="cria o manifesto do piloto (idempotente)")
    sub.add_parser("status", help="mostra o estado dos 14 dias")
    run_p = sub.add_parser("run", help="executa a coleta de um dia (padrao: ontem UTC)")
    run_p.add_argument("--target-date", help="AAAA-MM-DD (dia UTC completo)")
    run_p.add_argument(
        "--resume",
        action="store_true",
        help="reexecuta somente slots ausentes/falhados",
    )
    run_p.add_argument(
        "--retry-failed", action="store_true", help="reexecuta somente slots falhados"
    )
    run_p.add_argument(
        "--dry-run",
        action="store_true",
        help="mostra o plano sem nenhuma chamada de rede",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "init":
        path = init_pilot()
        print(f"Manifesto pronto: {path}")
        return 0
    if args.command == "status":
        print(json.dumps(pilot_status(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "run":
        if _manifest() is None:
            print("Manifesto ausente. Execute 'init' primeiro.", file=sys.stderr)
            return 2
        runner = DailyRunner()
        try:
            target = _parse_target(args.target_date, runner._now())
            record = runner.run_day(
                target,
                resume=args.resume,
                retry_failed=args.retry_failed,
                dry_run=args.dry_run,
            )
        except ValueError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(record, ensure_ascii=False, indent=2)[:4000])
        return 0 if record.get("status") in ("complete", "dry_run", "gap") else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
