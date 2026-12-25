"""CLI do NewsDiscovery_Test.

Lê as consultas de ``config/queries.json``, busca notícias no Google
News e no GDELT, compara as duas fontes e grava o relatório em
``output/results.json``. Falhas de uma fonte não impedem a outra.

Cada consulta pode ser uma string simples ou um objeto com ``text``,
``language`` (pt/en/es/fr) e ``edition`` geográfica opcional, por
exemplo::

    {"text": "mercado financeiro", "language": "pt"}
    {"text": "mercado financeiro", "language": "pt",
     "edition": {"gl": "BR", "ceid": "BR:pt"}}

Sem ``edition``, o Google News é consultado em modo global (sem
restrição ao Brasil) e o GDELT sem recorte geográfico.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from compare import compare
from gdelt import fetch_gdelt
from gdelt import get_time_window as gdelt_window
from google_news import fetch_google_news
from google_news import get_time_window as google_window

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "queries.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "output" / "results.json"
DEFAULT_THRESHOLD = 0.6
DEFAULT_LANGUAGE = "pt"
DEFAULT_DAYS = 7
SUPPORTED_LANGUAGES = ("pt", "en", "es", "fr")


def _validate_language(value: object) -> str:
    """Valida um idioma informado (pt/en/es/fr)."""
    text = str(value or "").strip().lower()
    if text not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Idioma não suportado: {value!r}. "
            f"Use um de: {', '.join(SUPPORTED_LANGUAGES)}."
        )
    return text


def _validate_edition(value: object) -> dict | None:
    """Valida a edição geográfica opcional (``gl``/``ceid``)."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("Campo 'edition' deve ser um objeto com 'gl' e/ou 'ceid'.")  # noqa: TRY004
    edition: dict[str, str] = {}
    for key in ("gl", "ceid"):
        raw = value.get(key)
        if raw is None:
            continue
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"Campo 'edition.{key}' deve ser uma string não vazia.")
        edition[key] = raw.strip()
    return edition or None


def _normalize_query_item(item: object) -> dict | None:
    """Converte um item bruto em consulta estruturada (ou ``None`` se vazia)."""
    if isinstance(item, str):
        text = item.strip()
        if not text:
            return None
        return {
            "text": text,
            "language": DEFAULT_LANGUAGE,
            "edition": None,
        }
    if isinstance(item, dict):
        text = str(item.get("text") or item.get("query") or "").strip()
        if not text:
            return None
        language = item.get("language")
        resolved_language = (
            _validate_language(language) if language else DEFAULT_LANGUAGE
        )
        return {
            "text": text,
            "language": resolved_language,
            "edition": _validate_edition(item.get("edition")),
        }
    raise ValueError("Cada consulta deve ser uma string ou um objeto com 'text'.")


def load_queries(path: str | Path) -> list[dict]:
    """Carrega as consultas aceitando ``{"queries": [...]}`` ou uma lista.

    Cada consulta vira um dict ``{"text", "language", "edition"}``.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        raw_queries = data.get("queries")
    elif isinstance(data, list):
        raw_queries = data
    else:
        raise ValueError(  # noqa: TRY004
            "Formato inválido: esperado objeto com 'queries' ou lista de consultas."
        )
    if not isinstance(raw_queries, list):
        raise ValueError("Campo 'queries' deve ser uma lista.")  # noqa: TRY004
    queries: list[dict] = []
    for item in raw_queries:
        normalized_item = _normalize_query_item(item)
        if normalized_item is not None:
            queries.append(normalized_item)
    if not queries:
        raise ValueError("Nenhuma consulta válida encontrada.")
    return queries


def resolve_geography(query: dict) -> dict:
    """Configuração geográfica efetiva de Google News e GDELT."""
    edition = query.get("edition")
    return {
        "google_news": {
            "mode": "edition" if edition else "global",
            "edition": edition,
        },
        "gdelt": {"mode": "global"},
    }


def _effective_period(google_w: dict, gdelt_w: dict) -> dict:
    """Período efetivamente consultado (união das janelas das duas fontes)."""
    return {
        "days": google_w["days"],
        "start_date": google_w["start_date"],
        "end_date": google_w["end_date"],
        "start_at": google_w["start_at"],
        "end_at": gdelt_w["end_at"],
        "google_news": {
            "start_at": google_w["start_at"],
            "end_at": google_w["end_at"],
            "startdatetime": None,
            "enddatetime": None,
        },
        "gdelt": {
            "start_at": gdelt_w["start_at"],
            "end_at": gdelt_w["end_at"],
            "startdatetime": gdelt_w["startdatetime"],
            "enddatetime": gdelt_w["enddatetime"],
        },
    }


def run(
    queries: list[dict],
    *,
    threshold: float = DEFAULT_THRESHOLD,
    days: int = DEFAULT_DAYS,
    now: datetime | None = None,
    google_fetcher=None,
    gdelt_fetcher=None,
) -> dict:
    """Executa as buscas e a comparação para cada consulta."""
    google_fetcher = google_fetcher or fetch_google_news
    gdelt_fetcher = gdelt_fetcher or fetch_gdelt
    moment = now or datetime.now(UTC)
    current_window_google = google_window(days, now=moment)
    current_window_gdelt = gdelt_window(days, now=moment)

    per_query: list[dict] = []
    not_executed: list[dict] = []
    for query in queries:
        text = query["text"]
        language = query["language"]
        edition = query.get("edition")
        errors: dict[str, str | None] = {"google_news": None, "gdelt": None}
        google_articles: list = []
        gdelt_articles: list = []
        try:
            google_articles = (
                google_fetcher(
                    text,
                    language=language,
                    edition=edition,
                    window=current_window_google,
                )
                or []
            )
        except Exception as exc:  # noqa: BLE001
            # Erro de uma fonte não deve bloquear a outra.
            google_articles = []
            errors["google_news"] = str(exc)
        try:
            gdelt_articles = (
                gdelt_fetcher(
                    text,
                    language=language,
                    window=current_window_gdelt,
                )
                or []
            )
        except Exception as exc:  # noqa: BLE001
            gdelt_articles = []
            errors["gdelt"] = str(exc)

        executed = errors["google_news"] is None or errors["gdelt"] is None
        item = {
            "query": text,
            "language": language,
            "geography": resolve_geography(query),
            "period": _effective_period(current_window_google, current_window_gdelt),
            "counts": {
                "google_news": len(google_articles),
                "gdelt": len(gdelt_articles),
            },
            "google_news": google_articles,
            "gdelt": gdelt_articles,
            "comparison": compare(google_articles, gdelt_articles, threshold=threshold),
            "errors": errors,
            "executed": executed,
        }
        per_query.append(item)
        if not executed:
            not_executed.append(
                {
                    "query": text,
                    "language": language,
                    "errors": errors,
                    "reason": "all_sources_failed",
                }
            )

    summary = {
        "queries": len(per_query),
        "executed_queries": sum(1 for i in per_query if i["executed"]),
        "not_executed_queries": len(not_executed),
        "google_news_total": sum(len(i["google_news"]) for i in per_query),
        "gdelt_total": sum(len(i["gdelt"]) for i in per_query),
        "by_query": [
            {
                "query": i["query"],
                "language": i["language"],
                "google_news": i["counts"]["google_news"],
                "gdelt": i["counts"]["gdelt"],
                "executed": i["executed"],
                "errors": i["errors"],
            }
            for i in per_query
        ],
        "matched_total": sum(i["comparison"]["counts"]["matched"] for i in per_query),
        "possible_matches_total": sum(
            i["comparison"]["counts"]["possible_matches"] for i in per_query
        ),
        "only_google_news_total": sum(
            i["comparison"]["counts"]["only_a"] for i in per_query
        ),
        "only_gdelt_total": sum(i["comparison"]["counts"]["only_b"] for i in per_query),
    }
    return {
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "threshold": threshold,
        "days": days,
        "period": _effective_period(current_window_google, current_window_gdelt),
        "queries": per_query,
        "not_executed": not_executed,
        "summary": summary,
    }


def write_report(report: dict, path: str | Path) -> Path:
    """Grava o relatório em JSON (criando as pastas necessárias)."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    output_path.write_text(text, encoding="utf-8")
    return output_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="newsdiscovery",
        description="Busca notícias no Google News e no GDELT e as compara.",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG),
        help="arquivo JSON com as consultas (padrão: config/queries.json)",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="arquivo de saída do relatório (padrão: output/results.json)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="similaridade mínima de título para possível correspondência (0–1, padrão: 0.6)",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=DEFAULT_DAYS,
        help="janela temporal em dias (padrão: 7)",
    )
    parser.add_argument(
        "--language",
        choices=list(SUPPORTED_LANGUAGES),
        default=None,
        help="idioma padrão das consultas (pt/en/es/fr); padrão da configuração: pt",
    )
    parser.add_argument(
        "--gl",
        default=None,
        metavar="CODIGO",
        help="país da edição do Google News (ex.: BR); omisso = global",
    )
    parser.add_argument(
        "--ceid",
        default=None,
        metavar="CODIGO",
        help="edição do Google News (ex.: BR:pt); omisso = global",
    )
    parser.add_argument(
        "--query",
        action="append",
        dest="queries",
        metavar="TEXTO",
        help="consulta (repetível); substitui o arquivo de configuração",
    )
    return parser


def _edition_from_args(args) -> dict | None:
    edition: dict[str, str] = {}
    if args.gl:
        edition["gl"] = args.gl.strip()
    if args.ceid:
        edition["ceid"] = args.ceid.strip()
    return edition or None


def _apply_cli_defaults(queries: list[dict], args) -> list[dict]:
    language = args.language or DEFAULT_LANGUAGE
    edition = _edition_from_args(args)
    for query in queries:
        if query.get("_from_cli"):
            if not args.language:
                query["language"] = language
            if edition and not query.get("edition"):
                query["edition"] = edition
        else:
            if args.language:
                query["language"] = args.language
            if edition and not query.get("edition"):
                query["edition"] = edition
        query.pop("_from_cli", None)
    return queries


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not 0.0 <= args.threshold <= 1.0:
        parser.error("--threshold deve estar entre 0 e 1.")
    if args.days <= 0:
        parser.error("--days deve ser pelo menos 1.")

    try:
        if args.queries:
            texts = [q.strip() for q in args.queries if q.strip()]
            if not texts:
                raise ValueError("Nenhuma consulta válida informada via --query.")
            queries = [
                {
                    "text": text,
                    "language": args.language or DEFAULT_LANGUAGE,
                    "edition": _edition_from_args(args),
                    "_from_cli": True,
                }
                for text in texts
            ]
        else:
            queries = load_queries(args.config)
            queries = _apply_cli_defaults(queries, args)
    except (OSError, ValueError) as exc:
        print(f"Erro ao carregar consultas: {exc}", file=sys.stderr)
        return 2

    report = run(queries, threshold=args.threshold, days=args.days)
    output_path = write_report(report, args.output)

    for item in report["queries"]:
        for provider, error in item["errors"].items():
            if error:
                print(
                    f"Aviso [{item['query']}] {provider}: {error}",
                    file=sys.stderr,
                )
    summary = report["summary"]
    print(f"Consultas processadas: {summary['queries']}")
    print(
        f"Google News: {summary['google_news_total']} | "
        f"GDELT: {summary['gdelt_total']} | "
        f"Matches confirmados: {summary['matched_total']} | "
        f"Possíveis correspondências: {summary['possible_matches_total']}"
    )
    if summary["not_executed_queries"]:
        print(
            f"Consultas não executadas: {summary['not_executed_queries']}",
            file=sys.stderr,
        )
    print(f"Relatório gravado em: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
