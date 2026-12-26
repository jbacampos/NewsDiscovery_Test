"""Testes offline de pilot_config (janelas, run_id, datas, consultas congeladas)."""

import sys
from datetime import UTC, date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from pilot_config import (
    FIRST_TARGET_DATE,
    LAST_TARGET_DATE,
    QUERIES,
    TOTAL_DAYS,
    day_index,
    google_window_for,
    intended_window,
    is_current_day_partial,
    is_late_beyond_backfill,
    is_valid_target_date,
    manifest_record,
    planned_execution_at,
    run_id,
    target_dates,
)


def test_target_dates_cover_approved_interval():
    dates = target_dates()
    assert len(dates) == TOTAL_DAYS == 14
    assert dates[0] == date(2026, 12, 25)
    assert dates[-1] == date(2027, 1, 7)
    assert dates[0] == FIRST_TARGET_DATE and dates[-1] == LAST_TARGET_DATE


def test_day_index_and_run_id():
    assert day_index(date(2026, 12, 25)) == 1
    assert day_index(date(2027, 1, 7)) == 14
    assert run_id(date(2026, 12, 26)) == "pilot14_2026-12-26"
    with pytest.raises(ValueError):
        day_index(date(2026, 12, 24))
    with pytest.raises(ValueError):
        day_index(date(2027, 1, 8))


def test_intended_window_is_full_utc_day():
    start, end = intended_window(date(2026, 12, 25))
    assert start == datetime(2026, 12, 25, 0, 0, tzinfo=UTC)
    assert end == datetime(2026, 12, 26, 0, 0, tzinfo=UTC)


def test_google_window_exact_day():
    window = google_window_for(date(2026, 12, 25))
    assert window["start_date"] == "2026-12-25"
    assert window["end_offset"] == "2026-12-26"
    assert window["start_at"] == "2026-12-25T00:00:00Z"


def test_planned_execution_is_next_day_noon_utc():
    assert planned_execution_at(date(2026, 12, 25)) == datetime(
        2026, 12, 26, 12, 0, tzinfo=UTC
    )


def test_current_day_partial_and_backfill():
    now = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
    assert is_current_day_partial(date(2026, 12, 26), now) is True
    assert is_current_day_partial(date(2026, 12, 25), now) is False
    assert is_late_beyond_backfill(date(2026, 12, 25), now) is False
    late = datetime(2026, 12, 29, 12, 0, 1, tzinfo=UTC)
    assert is_late_beyond_backfill(date(2026, 12, 25), late) is True


def test_validity_and_frozen_queries():
    assert is_valid_target_date(date(2026, 12, 25)) is True
    assert is_valid_target_date(date(2027, 1, 7)) is True
    assert is_valid_target_date(date(2026, 12, 24)) is False
    assert QUERIES["A"] == "new artificial intelligence model launch AI coding agent"
    assert (
        QUERIES["B"] == "major scientific discovery technological breakthrough impact"
    )


def test_manifest_record_shape():
    manifest = manifest_record()
    assert manifest["total_days"] == 14
    assert len(manifest["days"]) == 14
    assert manifest["days"][0]["status"] == "planned"
    assert manifest["newscatcher"]["search_window"] == "2d"
    assert manifest["newscatcher"]["effort"] == "low"
