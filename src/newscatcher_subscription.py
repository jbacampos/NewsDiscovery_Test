"""Snapshot diario da assinatura NewsCatcher (plano + saldo de creditos).

Usa apenas o transporte existente (``NewsCatcherClient.get_json``,
header ``x-api-key``, uma requisicao sem retries) sobre
``GET /news-api/subscription``. Registra somente ``plan`` e
``credits_balance`` retornados pela API — nenhum outro dado da conta
nem a chave sao persistidos.

Falhas de transporte ou de formato viram snapshot com
``status="failed"``: esta funcao nao levanta excecoes da API, para que
uma falha de assinatura nunca bloqueie as consultas de artigos.
"""

from __future__ import annotations

from datetime import UTC, datetime

from newscatcher_client import NewsCatcherClient

SUBSCRIPTION_PATH = "/news-api/subscription"


def _fmt_z(value: datetime) -> str:
    moment = value if value.tzinfo else value.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _snapshot(
    checked_at_utc: str,
    *,
    plan: str | None,
    credits_balance: float | None,
    status: str,
    error: str | None,
) -> dict:
    return {
        "checked_at_utc": checked_at_utc,
        "plan": plan,
        "credits_balance": credits_balance,
        "status": status,
        "error": error,
    }


def subscription_failure_snapshot(checked_at: datetime, error: str) -> dict:
    """Snapshot de falha (ex.: configuracao indisponivel antes da chamada)."""
    return _snapshot(
        _fmt_z(checked_at),
        plan=None,
        credits_balance=None,
        status="failed",
        error=error,
    )


def fetch_subscription_snapshot(
    client: NewsCatcherClient, *, checked_at: datetime
) -> dict:
    """Consulta a assinatura UMA vez e devolve o snapshot do dia.

    Nunca levanta por falha da API/conexao/formato: o snapshot carrega
    ``status="failed"`` e a descricao resumida em ``error``. Campo
    valido e preservado mesmo quando o outro vem invalido; valor
    invalido/ausente vira ``None`` (sem coercao).
    """
    checked_at_utc = _fmt_z(checked_at)
    try:
        payload = client.get_json(SUBSCRIPTION_PATH)
    except Exception as exc:  # noqa: BLE001 - falha isolada, registrada no snapshot
        return _snapshot(
            checked_at_utc,
            plan=None,
            credits_balance=None,
            status="failed",
            error=f"{type(exc).__name__}: {exc}",
        )
    if not isinstance(payload, dict):
        return _snapshot(
            checked_at_utc,
            plan=None,
            credits_balance=None,
            status="failed",
            error="Resposta de assinatura inesperada: nao e um objeto JSON.",
        )
    plan_raw = payload.get("plan")
    plan = plan_raw if isinstance(plan_raw, str) and plan_raw.strip() else None
    credits_raw = payload.get("credits_balance")
    credits_balance = (
        credits_raw
        if isinstance(credits_raw, (int, float)) and not isinstance(credits_raw, bool)
        else None
    )
    errors = []
    if plan is None:
        errors.append("campo 'plan' ausente ou invalido na resposta de assinatura")
    if credits_balance is None:
        errors.append(
            "campo 'credits_balance' ausente ou invalido na resposta de assinatura"
        )
    if errors:
        return _snapshot(
            checked_at_utc,
            plan=plan,
            credits_balance=credits_balance,
            status="failed",
            error="; ".join(errors),
        )
    return _snapshot(
        checked_at_utc,
        plan=plan,
        credits_balance=credits_balance,
        status="ok",
        error=None,
    )
