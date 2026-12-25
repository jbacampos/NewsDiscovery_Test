"""Comparação de artigos normalizados entre duas fontes.

Somente a igualdade exata de URL canônica é tratada como **match
confirmado**. A similaridade de títulos é apenas uma **possível
correspondência** (indicação para inspeção manual): os dois registros
são preservados e nunca classificados automaticamente como duplicatas.

O casamento é guloso: pares com maior pontuação são aceitos primeiro e
cada artigo participa de no máximo um match confirmado (e de no máximo
uma possível correspondência).
"""

from __future__ import annotations

from difflib import SequenceMatcher

DEFAULT_THRESHOLD = 0.6


def title_similarity(title_a: str, title_b: str) -> float:
    """Similaridade (0–1) entre dois títulos já normalizados."""
    text_a = (title_a or "").strip()
    text_b = (title_b or "").strip()
    if not text_a or not text_b:
        return 0.0
    if text_a == text_b:
        return 1.0
    tokens_a = set(text_a.split())
    tokens_b = set(text_b.split())
    union = tokens_a | tokens_b
    jaccard = len(tokens_a & tokens_b) / len(union) if union else 0.0
    ratio = SequenceMatcher(None, text_a, text_b).ratio()
    return round(0.5 * jaccard + 0.5 * ratio, 4)


def _pair_score(article_a: dict, article_b: dict) -> tuple[float, str]:
    url_a = (article_a.get("canonical_url") or "").strip()
    url_b = (article_b.get("canonical_url") or "").strip()
    if url_a and url_a == url_b:
        return 1.0, "url"
    score = title_similarity(
        article_a.get("normalized_title") or "",
        article_b.get("normalized_title") or "",
    )
    return score, "title"


def compare(
    source_a: list, source_b: list, *, threshold: float = DEFAULT_THRESHOLD
) -> dict:
    """Compara duas listas de artigos normalizados.

    Retorna:
    - ``matches``: correspondências **confirmadas** (URL canônica exata);
    - ``possible_matches``: possíveis correspondências por título similar
      (não confirmadas; ambos os registros são preservados);
    - ``only_a``/``only_b``: artigos sem match confirmado;
    - ``counts``: contagens.

    Nenhum artigo é reutilizado, nem entre matches confirmados nem entre
    possíveis correspondências.
    """
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold deve estar entre 0 e 1.")
    list_a = list(source_a or [])
    list_b = list(source_b or [])

    url_candidates: list[tuple[float, int, int, str]] = []
    title_candidates: list[tuple[float, int, int, str]] = []
    for index_a, article_a in enumerate(list_a):
        for index_b, article_b in enumerate(list_b):
            score, kind = _pair_score(article_a, article_b)
            if kind == "url":
                url_candidates.append((score, index_a, index_b, kind))
            elif score >= threshold:
                title_candidates.append((score, index_a, index_b, kind))

    def _sorted(candidates):
        return sorted(
            candidates,
            key=lambda item: (
                -item[0],
                list_a[item[1]].get("title") or "",
                list_b[item[2]].get("title") or "",
            ),
        )

    used_a: set[int] = set()
    used_b: set[int] = set()
    matches: list[dict] = []
    for score, index_a, index_b, kind in _sorted(url_candidates):
        if index_a in used_a or index_b in used_b:
            continue
        used_a.add(index_a)
        used_b.add(index_b)
        article_a = list_a[index_a]
        article_b = list_b[index_b]
        matches.append(
            {
                "score": score,
                "match_type": "url",
                "confirmed": True,
                "title": article_a.get("title") or article_b.get("title") or "",
                "source_a": article_a,
                "source_b": article_b,
            }
        )

    possible_a: set[int] = set()
    possible_b: set[int] = set()
    possible_matches: list[dict] = []
    for score, index_a, index_b, kind in _sorted(title_candidates):
        if (
            index_a in used_a
            or index_b in used_b
            or index_a in possible_a
            or index_b in possible_b
        ):
            continue
        possible_a.add(index_a)
        possible_b.add(index_b)
        article_a = list_a[index_a]
        article_b = list_b[index_b]
        possible_matches.append(
            {
                "score": score,
                "match_type": "title",
                "confirmed": False,
                "title": article_a.get("title") or article_b.get("title") or "",
                "source_a": article_a,
                "source_b": article_b,
            }
        )

    only_a = [article for index, article in enumerate(list_a) if index not in used_a]
    only_b = [article for index, article in enumerate(list_b) if index not in used_b]
    return {
        "matches": matches,
        "possible_matches": possible_matches,
        "only_a": only_a,
        "only_b": only_b,
        "counts": {
            "a": len(list_a),
            "b": len(list_b),
            "matched": len(matches),
            "possible_matches": len(possible_matches),
            "only_a": len(only_a),
            "only_b": len(only_b),
        },
    }
