"""Local LangGraph orchestration for routing and evidence retrieval."""

from typing import Literal

from pydantic import Field

from trustmed.orchestration.understanding import Intent, QueryUnderstanding, understand
from trustmed.retrieval.fusion import fuse_rankings
from trustmed.schemas import RetrievalResult, TrustMedState

Mode = Literal["auto", "bm25", "dense", "hybrid", "graph", "fused"]


class PipelineState(TrustMedState):
    mode: Mode = "auto"
    top_k: int = Field(default=5, ge=1)
    understanding: QueryUnderstanding | None = None
    retrieval_plan: list[str] = Field(default_factory=list)
    retrieval_results: dict[str, list[RetrievalResult]] = Field(default_factory=dict)
    final_results: list[RetrievalResult] = Field(default_factory=list)
    retrieval_trace: dict[str, int] = Field(default_factory=dict)


def build_pipeline(terminology, retrievers, *, rrf_k=60, candidate_k=20):
    from langgraph.graph import END, START, StateGraph

    def query_understanding(state):
        result = understand(state.user_query, terminology)
        return {"understanding": result, "warnings": result.warnings}

    def routing(state):
        understanding = state.understanding
        mode = state.mode
        if mode == "auto":
            mode = "hybrid" if understanding.intent_labels == [Intent.UNKNOWN] else "fused"
        if mode == "fused":
            plan = ["bm25", "dense"]
            if "graph" in retrievers:
                plan.append("graph")
        else:
            plan = [mode]
        missing = set(plan) - retrievers.keys()
        if missing:
            raise ValueError(f"Retrievers not configured: {', '.join(sorted(missing))}")
        return {
            "mode": mode,
            "retrieval_plan": plan,
            "selected_agents": understanding.agent_candidates,
        }

    def retrieval(state):
        depth = max(candidate_k, state.top_k + 1) if state.mode == "fused" else state.top_k
        hybrid = retrievers.get("hybrid")
        results = {}
        for name in state.retrieval_plan:
            limit = depth
            if state.mode == "fused" and hybrid is not None and name in ("bm25", "dense"):
                limit = min(depth, len(hybrid.chunks))
            results[name] = retrievers[name].search(state.user_query, top_k=limit) if limit else []
        return {
            "retrieval_results": results,
            "retrieval_trace": {name: len(rows) for name, rows in results.items()},
        }

    def evidence_aggregation(state):
        if state.mode == "fused":
            results = fuse_rankings(
                state.user_query, state.retrieval_results, top_k=state.top_k, rrf_k=rrf_k
            )
        else:
            results = state.retrieval_results[state.retrieval_plan[0]]
        evidence = {}
        for result in results:
            if result.evidence is not None:
                evidence.setdefault(result.evidence.evidence_id, result.evidence)
        return {"final_results": results, "evidence": list(evidence.values())}

    graph = StateGraph(PipelineState)
    nodes = (query_understanding, routing, retrieval, evidence_aggregation)
    for node in nodes:
        graph.add_node(node.__name__, node)
    for left, right in zip(
        (START, *(node.__name__ for node in nodes)),
        (*(node.__name__ for node in nodes), END),
        strict=True,
    ):
        graph.add_edge(left, right)
    return graph.compile()
