"""Configuracao congelada do piloto prospectivo de 14 dias (Google x NewsCatcher).

Modulo puro e testavel offline: nao faz rede nem le segredos. Reutiliza os
helpers existentes de janela temporal (``google_news.get_time_window``)
sem altera-los.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from google_news import get_time_window as google_day_window

PILOT_ID = "pilot_prospective_14d"
FIRST_TARGET_DATE = date(2026, 12, 25)
LAST_TARGET_DATE = date(2027, 1, 7)
TOTAL_DAYS = 14

QUERIES = {
    "A": "new artificial intelligence model launch AI coding agent",
    "B": "major scientific discovery technological breakthrough impact",
}
LANGUAGE = "en"
GOOGLE_LIMIT = 100
NC_LIMIT = 50
NC_EFFORT = "low"
NC_SEARCH_WINDOW = "2d"
EXECUTION_TIME_UTC = time(12, 0)  # 09:00 America/Sao_Paulo (UTC-3) do dia seguinte
BACKFILL_LIMIT_HOURS = 48

THEMES = ("A", "B")


def target_dates() -> list[date]:
    return [FIRST_TARGET_DATE + timedelta(days=i) for i in range(TOTAL_DAYS)]


def is_valid_target_date(value: date) -> bool:
    return FIRST_TARGET_DATE <= value <= LAST_TARGET_DATE


def day_index(target: date) -> int:
    if not is_valid_target_date(target):
        raise ValueError(f"Data-alvo fora do piloto (14 dias): {target.isoformat()}")
    return (target - FIRST_TARGET_DATE).days + 1


def run_id(target: date) -> str:
    return f"pilot14_{target.isoformat()}"


def intended_window(target: date) -> tuple[datetime, datetime]:
    start = datetime.combine(target, time.min, tzinfo=UTC)
    return start, start + timedelta(days=1)


def google_window_for(target: date) -> dict:
    """Janela exata de 1 dia UTC para os operadores after:/before: do Google."""
    noon = datetime.combine(target, time(12, 0), tzinfo=UTC)
    return google_day_window(1, now=noon)


def planned_execution_at(target: date) -> datetime:
    return datetime.combine(target + timedelta(days=1), EXECUTION_TIME_UTC, tzinfo=UTC)


def is_current_day_partial(target: date, now: datetime | None = None) -> bool:
    moment = now or datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return target >= moment.astimezone(UTC).date()


def is_late_beyond_backfill(target: date, now: datetime | None = None) -> bool:
    moment = now or datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    deadline = planned_execution_at(target) + timedelta(hours=BACKFILL_LIMIT_HOURS)
    return moment.astimezone(UTC) > deadline


def frozen_queries() -> list[dict]:
    return [
        {"theme": theme, "query_text": text, "language": LANGUAGE}
        for theme, text in QUERIES.items()
    ]


def manifest_record() -> dict:
    """Registro do plano (sem segredos), gravado pelo ``init`` do runner."""
    days = []
    for target in target_dates():
        start, end = intended_window(target)
        days.append(
            {
                "day_index": day_index(target),
                "target_date": target.isoformat(),
                "run_id": run_id(target),
                "intended_window": {
                    "start_utc": fmt_z(start),
                    "end_exclusive_utc": fmt_z(end),
                },
                "planned_execution_at_utc": fmt_z(planned_execution_at(target)),
                "status": "planned",
                "gap_reason": None,
            }
        )
    return {
        "pilot_id": PILOT_ID,
        "first_target_date": FIRST_TARGET_DATE.isoformat(),
        "last_target_date": LAST_TARGET_DATE.isoformat(),
        "total_days": TOTAL_DAYS,
        "language": LANGUAGE,
        "queries": frozen_queries(),
        "google": {"limit": GOOGLE_LIMIT, "window_mode": "exact_day_after_before"},
        "newscatcher": {
            "endpoint": "POST /news-api/search",
            "limit": NC_LIMIT,
            "effort": NC_EFFORT,
            "search_window": NC_SEARCH_WINDOW,
            "local_filter": "published_at in intended_window",
            "credits_per_search_nominal": 1,
        },
        "planned_execution_time_utc": EXECUTION_TIME_UTC.strftime("%H:%M"),
        "execution_note": "09:00 America/Sao_Paulo (UTC-3) do dia seguinte ao dia-alvo; coleta mira o dia UTC completo anterior.",
        "backfill_limit_hours": BACKFILL_LIMIT_HOURS,
        "days": days,
    }


def fmt_z(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
