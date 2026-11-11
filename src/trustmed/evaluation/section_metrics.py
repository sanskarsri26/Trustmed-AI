"""Separate section judgments; unjudged questions never receive fabricated scores."""

from trustmed.evaluation.retrieval_metrics import normalize_title

UNSECTIONED = "[unsectioned]"


def snapshot_section_title(metadata):
    """Name the untitled region for scoring without modifying corpus metadata."""
    return metadata.get("section_title") or UNSECTIONED


def section_scores(results, judgment, ks=(1, 3, 5)):
    relevant = {
        (normalize_title(x["document_title"]), normalize_title(x["section_title"]))
        for x in judgment["relevant_sections"]
    }
    if not relevant:
        return None
    ranked = []
    for result in results:
        if not result.evidence or not result.evidence.title:
            continue
        for section in (result.metadata.get("section_title") or "").split(" / "):
            if not section:
                continue
            key = (normalize_title(result.evidence.title), normalize_title(section))
            if key not in ranked:
                ranked.append(key)
    scores = {}
    for k in ks:
        hits = len(set(ranked[:k]) & relevant)
        scores[f"precision@{k}"] = hits / k
        scores[f"recall@{k}"] = hits / len(relevant)
    scores["reciprocal_rank_observed"] = next(
        (1 / rank for rank, key in enumerate(ranked, 1) if key in relevant), 0.0
    )
    return scores
