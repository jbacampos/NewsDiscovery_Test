"""Testes offline do snapshot de assinatura NewsCatcher (sessao fake).

Nenhum teste chama a rede: usa ``NewsCatcherClient`` com sessao fake
e chave sintetica, verificando que ela nunca aparece no snapshot.
"""

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
import requests

from newscatcher_client import NewsCatcherClient
from newscatcher_config import DEFAULT_BASE_URL, NewsCatcherConfig
from newscatcher_subscription import fetch_subscription_snapshot

SECRET = "test-key-NAO-DEVE-APARECER-555"
CHECKED_AT = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)
CHECKED_AT_Z = "2026-12-27T12:00:00Z"


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response=None, exc=None):
        self._response = response if response is not None else FakeResponse()
        self._exc = exc
        self.calls = []

    def get(self, url, *, headers=None, params=None, timeout=None):
        self.calls.append(
            {"url": url, "headers": headers, "params": params, "timeout": timeout}
        )
        if self._exc is not None:
            raise self._exc
        return self._response


class StubClient:
    """Cliente minimo: devolve/levanta o roteirizado, sem transporte."""

    def __init__(self, payload=None, exc=None):
        self._payload = payload
        self._exc = exc
        self.calls = []

    def get_json(self, path, **kwargs):
        self.calls.append(path)
        if self._exc is not None:
            raise self._exc
        return self._payload


def make_client(session):
    return NewsCatcherClient(NewsCatcherConfig(api_key=SECRET), session=session)


def valid_payload():
    return {
        "plan": "platform_free",
        "credits_balance": 9978.0,
        "daily_request_limit": None,
        "daily_requests_used": 42,
        "credits_per_search": {"low": 1, "medium": 5, "high": 10},
        "story": {"enabled": True, "credits_per_request": 1},
    }


def test_valid_response_records_plan_balance_and_timestamp():
    session = FakeSession(FakeResponse(200, valid_payload()))
    snapshot = fetch_subscription_snapshot(make_client(session), checked_at=CHECKED_AT)
    assert snapshot == {
        "checked_at_utc": CHECKED_AT_Z,
        "plan": "platform_free",
        "credits_balance": 9978.0,
        "status": "ok",
        "error": None,
    }
    assert len(session.calls) == 1  # sem retries
    (call,) = session.calls
    assert call["url"] == f"{DEFAULT_BASE_URL}/news-api/subscription"
    assert call["headers"]["x-api-key"] == SECRET
    assert SECRET not in str(snapshot)


def test_zero_balance_is_valid():
    payload = {"plan": "platform_free", "credits_balance": 0}
    session = FakeSession(FakeResponse(200, payload))
    snapshot = fetch_subscription_snapshot(make_client(session), checked_at=CHECKED_AT)
    assert snapshot["status"] == "ok"
    assert snapshot["credits_balance"] == 0


@pytest.mark.parametrize(
    "payload, expected_plan, expected_credits, field",
    [
        ({"plan": "platform_free"}, "platform_free", None, "credits_balance"),
        (
            {"plan": "platform_free", "credits_balance": "9978"},
            "platform_free",
            None,
            "credits_balance",
        ),
        (
            {"plan": "platform_free", "credits_balance": True},
            "platform_free",
            None,
            "credits_balance",
        ),
        (
            {"plan": "platform_free", "credits_balance": None},
            "platform_free",
            None,
            "credits_balance",
        ),
        ({"credits_balance": 10}, None, 10, "'plan'"),
        ({"plan": 123, "credits_balance": 10}, None, 10, "'plan'"),
        ({"plan": "  ", "credits_balance": 10}, None, 10, "'plan'"),
    ],
)
def test_missing_or_invalid_fields_fail_without_coercion(
    payload, expected_plan, expected_credits, field
):
    session = FakeSession(FakeResponse(200, payload))
    snapshot = fetch_subscription_snapshot(make_client(session), checked_at=CHECKED_AT)
    assert snapshot["status"] == "failed"
    assert snapshot["plan"] == expected_plan
    assert snapshot["credits_balance"] == expected_credits
    assert snapshot["checked_at_utc"] == CHECKED_AT_Z
    assert field in snapshot["error"]
    assert len(session.calls) == 1
    assert SECRET not in str(snapshot)


@pytest.mark.parametrize(
    "status, error_type",
    [
        (401, "NewsCatcherAuthError"),
        (429, "NewsCatcherRateLimitError"),
        (500, "NewsCatcherServerError"),
    ],
)
def test_http_error_recorded_as_failure_without_retry(status, error_type):
    session = FakeSession(FakeResponse(status))
    snapshot = fetch_subscription_snapshot(make_client(session), checked_at=CHECKED_AT)
    assert snapshot == {
        "checked_at_utc": CHECKED_AT_Z,
        "plan": None,
        "credits_balance": None,
        "status": "failed",
        "error": snapshot["error"],
    }
    assert snapshot["error"].startswith(error_type)
    assert str(status) in snapshot["error"]
    assert len(session.calls) == 1
    assert SECRET not in str(snapshot)


@pytest.mark.parametrize(
    "exc", [requests.ConnectionError("falha simulada"), requests.Timeout("lento")]
)
def test_connection_failure_recorded_as_failure(exc):
    session = FakeSession(exc=exc)
    snapshot = fetch_subscription_snapshot(make_client(session), checked_at=CHECKED_AT)
    assert snapshot["status"] == "failed"
    assert snapshot["plan"] is None and snapshot["credits_balance"] is None
    assert snapshot["error"].startswith("NewsCatcherConnectionError")
    assert len(session.calls) == 1
    assert SECRET not in str(snapshot)


def test_non_object_payload_recorded_as_failure():
    client = StubClient(payload=["inesperado"])
    snapshot = fetch_subscription_snapshot(client, checked_at=CHECKED_AT)
    assert snapshot["status"] == "failed"
    assert snapshot["plan"] is None and snapshot["credits_balance"] is None
    assert "objeto JSON" in snapshot["error"]
    assert client.calls == ["/news-api/subscription"]


def test_unexpected_client_exception_recorded_as_failure():
    client = StubClient(exc=RuntimeError("falha inesperada"))
    snapshot = fetch_subscription_snapshot(client, checked_at=CHECKED_AT)
    assert snapshot["status"] == "failed"
    assert snapshot["error"].startswith("RuntimeError")
