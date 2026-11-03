"""Independent chunk-level reciprocal-rank fusion baseline."""

from trustmed.schemas import RetrievalResult


class HybridRetriever:
    def __init__(self, bm25_retriever, dense_retriever, rrf_k=60, candidate_k=20):
        if rrf_k <= 0 or candidate_k < 1:
            raise ValueError("RRF constant and candidate depth must be positive")
        left = {c.chunk_id: c.model_dump() for c in bm25_retriever.chunks}
        right = {c.chunk_id: c.model_dump() for c in dense_retriever.chunks}
        if left != right:
            raise ValueError("Base retrievers must use identical chunks")
        self.chunks = [c.model_copy(deep=True) for c in bm25_retriever.chunks]
        self.bm25 = bm25_retriever
        self.dense = dense_retriever
        self.rrf_k = rrf_k
        self.candidate_k = candidate_k

    def search(self, query, top_k=5):
        if top_k < 1:
            raise ValueError("top_k must be positive")
        depth = min(len(self.chunks), max(self.candidate_k, top_k + 1))
        if not depth or not query.strip():
            return []
        candidates = {}
        for name, retriever in (("bm25", self.bm25), ("dense", self.dense)):
            for rank, result in enumerate(retriever.search(query, top_k=depth), 1):
                item = candidates.setdefault(
                    result.chunk_id,
                    {
                        "result": result,
                        "score": 0.0,
                        "ranks": {},
                    },
                )
                item["score"] += 1 / (self.rrf_k + rank)
                item["ranks"][name + "_rank"] = rank
        ordered = sorted(
            candidates.items(),
            key=lambda pair: (
                -pair[1]["score"],
                min(pair[1]["ranks"].values()),
                pair[0],
            ),
        )
        output = []
        for rank, (chunk_id, item) in enumerate(ordered[:top_k], 1):
            original = item["result"]
            output.append(
                RetrievalResult(
                    query=query,
                    chunk_id=chunk_id,
                    score=item["score"],
                    rank=rank,
                    retriever="hybrid",
                    evidence=original.evidence.model_copy(deep=True) if original.evidence else None,
                    metadata={
                        **original.metadata,
                        "bm25_rank": None,
                        "dense_rank": None,
                        **item["ranks"],
                        "rrf_score": item["score"],
                        "rrf_k": self.rrf_k,
                        "candidate_depth": depth,
                    },
                )
            )
        return output
