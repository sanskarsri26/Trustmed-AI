"""Reciprocal rank fusion across independent retrieval lists."""

from trustmed.latency import timed
from trustmed.schemas import RetrievalResult


@timed("rrf")
def fuse_rankings(query, rankings, *, top_k=5, rrf_k=60):
    if top_k < 1 or rrf_k <= 0:
        raise ValueError("top_k and rrf_k must be positive")
    candidates = {}
    for method, results in rankings.items():
        for rank, result in enumerate(results, 1):
            entry = candidates.setdefault(
                result.chunk_id, {"results": {}, "ranks": {}, "contributions": {}}
            )
            if method in entry["ranks"]:
                continue
            entry["results"][method] = result
            entry["ranks"][method] = rank
            entry["contributions"][method] = 1 / (rrf_k + rank)

    ordered = sorted(
        candidates.items(),
        key=lambda pair: (
            -sum(pair[1]["contributions"].values()),
            min(pair[1]["ranks"].values()),
            pair[0],
        ),
    )
    output = []
    for rank, (chunk_id, item) in enumerate(ordered[:top_k], 1):
        results = item["results"]
        original = next(iter(results.values()))
        evidence = next((result.evidence for result in results.values() if result.evidence), None)
        score = sum(item["contributions"].values())
        metadata = {
            **original.metadata,
            "retrieval_methods": list(results),
            "component_ranks": item["ranks"],
            "rrf_contributions": item["contributions"],
            "rrf_score": score,
            "rrf_k": rrf_k,
        }
        if "graph" in results:
            metadata["graph_evidence"] = results["graph"].metadata
        output.append(
            RetrievalResult(
                query=query,
                chunk_id=chunk_id,
                score=score,
                rank=rank,
                retriever="multi_rrf",
                evidence=evidence.model_copy(
                    deep=True, update={"metadata": {**evidence.metadata, **metadata}}
                )
                if evidence
                else None,
                metadata=metadata,
            )
        )
    return output
