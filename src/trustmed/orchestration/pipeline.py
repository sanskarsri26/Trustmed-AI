"""Local LangGraph orchestration for routing and evidence retrieval."""

import re
from typing import Literal

from pydantic import Field

from trustmed.agents.specialists import analyze_evidence
from trustmed.latency import timed
from trustmed.orchestration.grounding import DIAGNOSIS_QUESTION
from trustmed.orchestration.medication_scope import (
    applicable,
    drug_aliases,
    product_comparison,
    requested_products,
)
from trustmed.orchestration.memory import unresolved_medication_request
from trustmed.orchestration.understanding import Intent, QueryUnderstanding, understand
from trustmed.retrieval.fusion import fuse_rankings
from trustmed.schemas import RetrievalResult, TrustMedState
from trustmed.schemas.agent import AgentResponse
from trustmed.schemas.common import AgentType, SourceType
from trustmed.schemas.entity import EntityType
from trustmed.schemas.grounding import ExperienceEvidence, GroundingRequest, PriorAnswerContext

Mode = Literal["auto", "bm25", "dense", "hybrid", "graph", "fused"]


class PipelineState(TrustMedState):
    request_id: str | None = None
    mode: Mode = "auto"
    top_k: int = Field(default=5, ge=1)
    understanding: QueryUnderstanding | None = None
    retrieval_plan: list[str] = Field(default_factory=list)
    retrieval_query: str | None = None
    diagnostic_candidates: list[RetrievalResult] = Field(default_factory=list)
    retrieval_results: dict[str, list[RetrievalResult]] = Field(default_factory=dict)
    final_results: list[RetrievalResult] = Field(default_factory=list)
    retrieval_trace: dict[str, int] = Field(default_factory=dict)
    retrieval_status: dict[str, str] = Field(default_factory=dict)
    specialist_plan: list[AgentType] = Field(default_factory=list)
    specialist_responses: list[AgentResponse] = Field(default_factory=list)
    specialist_trace: dict[str, str] = Field(default_factory=dict)
    grounding_request: GroundingRequest | None = None
    prior_answer_context: PriorAnswerContext | None = None
    grounded_answer: dict | None = None
    patient_experience_evidence: list[ExperienceEvidence] = Field(default_factory=list)
    experience_query_reason: str = "not_configured"


@timed("graph.compile")
def build_pipeline(
    terminology,
    retrievers,
    *,
    rrf_k=60,
    candidate_k=20,
    generator=None,
    verifier=None,
    provenance=None,
    calibration=None,
    experience_retriever=None,
    conversation_store=None,
    graph_configured=None,
):
    from langgraph.graph import END, START, StateGraph

    medication_names = drug_aliases(terminology)
    medication_products = getattr(terminology, "medication_products", {})

    if conversation_store is not None:
        from sqlalchemy.exc import SQLAlchemyError

        from trustmed.orchestration.memory import MemoryRetriever, additional_answer_context

        memory = MemoryRetriever(conversation_store, terminology)

    @timed("memory.resolve")
    def resolve_references(state):
        if conversation_store is None or state.conversation_id is None:
            return {"resolved_query": state.user_query}
        try:
            history, context = memory.retrieve_context(state.conversation_id)
            status = "AVAILABLE"
        except (SQLAlchemyError, LookupError, OSError, RuntimeError):
            history, context, status = [], {}, "UNAVAILABLE"
        object_resolution = memory.resolve_object_followup(state.user_query, history, context)
        if object_resolution is None:
            query, resolution = memory.resolve(state.user_query, context)
            bindings = {}
        else:
            query, resolution, bindings = object_resolution
        prior_answer = None
        if generator is not None:
            query, prior_answer = additional_answer_context(
                state.user_query, query, history, context, terminology
            )
        return {
            "resolved_query": query,
            "prior_answer_context": prior_answer,
            "reference_resolution": resolution,
            "memory_status": status,
            "memory_trace": {
                "recent_message_count": len(history),
                "loaded_kinds": sorted(context),
                **bindings,
            },
        }

    def persist_turn(state):
        if conversation_store is None or state.conversation_id is None or not state.final_response:
            return {}
        values = memory.extract(state.user_query, state.understanding, state.reference_resolution)
        try:
            conversation_store.save_turn(
                state.conversation_id, state.user_query, state.final_response, values
            )
        except (SQLAlchemyError, LookupError, OSError, RuntimeError):
            return {"memory_status": "UNAVAILABLE"}
        return {"memory_trace": {**state.memory_trace, "updated_kinds": sorted(values)}}

    def clarification(state):
        return {"final_response": "Which medication, condition, or test do you mean?"}

    @timed("query.understand")
    def query_understanding(state):
        result = understand(state.resolved_query, terminology)
        return {"understanding": result, "warnings": result.warnings}

    @timed("specialist.route")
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

    @timed("clinical.retrieve")
    def retrieval(state):
        query = state.resolved_query
        conditions = [
            entity
            for entity in state.understanding.resolved_entities
            if entity.entity_type == EntityType.MEDICAL_CONDITION
        ]
        diagnostic = len(conditions) == 1 and DIAGNOSIS_QUESTION.search(query)
        if diagnostic:
            name = conditions[0].canonical_name
            alias = next(
                (
                    term
                    for (kind, term), (_, candidate) in terminology.concepts.items()
                    if kind == EntityType.MEDICAL_CONDITION and candidate["name"] == name
                ),
                name,
            )
            query = re.sub(rf"\b{re.escape(name)}\b", lambda _: alias, query, flags=re.I)
        depth = max(candidate_k, state.top_k + 1) if state.mode == "fused" else state.top_k
        hybrid = retrievers.get("hybrid")
        results = {}
        status = {}
        warnings = list(state.warnings)
        if state.mode == "fused" and graph_configured is False:
            status["graph"] = "not_configured"
            warnings.append("Graph not configured. Fused retrieval used BM25 and Dense.")
        for name in state.retrieval_plan:
            limit = depth
            if state.mode == "fused" and hybrid is not None and name in ("bm25", "dense"):
                limit = min(depth, len(hybrid.chunks))
            try:
                rows = retrievers[name].search(query, top_k=limit) if limit else []
            except Exception as exc:
                if name != "graph" or state.mode != "fused":
                    raise
                from neo4j.exceptions import (
                    AuthError,
                    ConfigurationError,
                    ServiceUnavailable,
                    SessionExpired,
                )

                if not isinstance(
                    exc, (AuthError, ConfigurationError, ServiceUnavailable, SessionExpired)
                ):
                    raise
                status[name] = "unavailable"
                warnings.append("Graph unavailable. Fused retrieval used BM25 and Dense.")
                continue
            status[name] = "completed"
            results[name] = [
                row
                for row in rows
                if row.evidence is None
                or row.evidence.source_type == SourceType.AUTHORITATIVE_MEDICAL
            ]
        diagnostic_candidates = []
        if diagnostic and generator is not None and "bm25" in state.retrieval_plan:
            diagnostic_candidates = [
                row
                for row in retrievers["bm25"].search(
                    f"{query} diagnostic tests used to confirm a diagnosis", top_k=5
                )
                if row.evidence and row.evidence.source_type == SourceType.AUTHORITATIVE_MEDICAL
            ]
        return {
            "retrieval_results": results,
            "retrieval_query": query,
            "diagnostic_candidates": diagnostic_candidates,
            "retrieval_trace": {name: len(rows) for name, rows in results.items()},
            "retrieval_status": status,
            "warnings": warnings,
        }

    @timed("clinical.select")
    def evidence_aggregation(state):
        wanted = requested_products(state.resolved_query, state.understanding)
        rankings = {
            name: [
                row
                for row in rows
                if row.evidence is None
                or applicable(
                    row.evidence,
                    state.resolved_query,
                    wanted,
                    medication_names,
                    medication_products,
                )
            ]
            for name, rows in state.retrieval_results.items()
        }
        if state.mode == "fused":
            results = fuse_rankings(state.retrieval_query, rankings, top_k=state.top_k, rrf_k=rrf_k)
        else:
            results = rankings[state.retrieval_plan[0]]
        evidence = {}
        for result in results:
            if result.evidence is not None:
                evidence.setdefault(result.evidence.evidence_id, result.evidence)
        return {"final_results": results, "evidence": list(evidence.values())}

    def specialist_dispatch(state):
        plan = [
            role
            for role in (AgentType.DRUG, AgentType.CLINICAL, AgentType.LAB)
            if role in state.selected_agents
        ]
        return {"specialist_plan": plan, "specialist_responses": []}

    def specialist_node(role):
        def execute(state):
            try:
                response = analyze_evidence(
                    role,
                    state.understanding,
                    state.final_results,
                    terminology,
                    state.retrieval_trace,
                )
            except Exception as exc:
                response = AgentResponse(
                    agent=role,
                    interpreted_query=state.user_query,
                    status="ERROR",
                    limitations=["Specialist evidence processing failed."],
                    metadata={"error_type": type(exc).__name__},
                )
            return {"specialist_responses": [*state.specialist_responses, response]}

        return execute

    def next_specialist(state):
        completed = len(state.specialist_responses)
        if completed < len(state.specialist_plan):
            return state.specialist_plan[completed].value
        return "aggregate"

    def specialist_aggregation(state):
        return {
            "specialist_trace": {
                response.agent.value: response.status for response in state.specialist_responses
            }
        }

    @timed("experience.retrieve")
    def experience_retrieval(state):
        from trustmed.retrieval.experience import requests_experiences

        if experience_retriever is None or not requests_experiences(state.resolved_query):
            reason = "not_configured" if experience_retriever is None else "query_not_experiential"
            return {"experience_query_reason": reason, "patient_experience_evidence": []}
        try:
            entities = state.understanding.resolved_entities
            scope = ()
            if len(entities) == 1:
                name = entities[0].canonical_name
                scope = (
                    name,
                    *(
                        alias
                        for (_, alias), (_, candidate) in terminology.concepts.items()
                        if candidate["name"] == name
                    ),
                )
            wanted = set(medication_names).intersection(e.canonical_name for e in entities)
            if wanted:
                evidence = experience_retriever.search(
                    state.resolved_query,
                    scope=scope,
                    product_scope=(
                        wanted,
                        medication_names,
                        product_comparison(state.resolved_query, wanted),
                    ),
                )
            else:
                evidence = experience_retriever.search(state.resolved_query, scope=scope)
        except (ValueError, RuntimeError, OSError):
            return {"experience_query_reason": "unavailable", "patient_experience_evidence": []}
        return {
            "experience_query_reason": "experience_requested",
            "patient_experience_evidence": evidence,
        }

    graph = StateGraph(PipelineState)
    nodes = (
        query_understanding,
        routing,
        retrieval,
        evidence_aggregation,
        experience_retrieval,
        specialist_dispatch,
    )
    for node in (*nodes, specialist_aggregation, resolve_references, clarification, persist_turn):
        graph.add_node(node.__name__, node)
    names = [node.__name__ for node in nodes]
    graph.add_edge(START, "resolve_references")
    graph.add_conditional_edges(
        "resolve_references",
        lambda state: (
            "clarification"
            if state.reference_resolution in {"AMBIGUOUS_REFERENCE", "UNRESOLVED_REFERENCE"}
            or unresolved_medication_request(state.user_query, terminology)
            else "query_understanding"
        ),
        ["clarification", "query_understanding"],
    )
    graph.add_edge("clarification", "persist_turn")
    graph.add_edge("persist_turn", END)
    for left, right in zip(names[:-1], names[1:], strict=True):
        graph.add_edge(left, right)
    role_nodes = {
        role.value: f"{role.value}_specialist"
        for role in (AgentType.DRUG, AgentType.CLINICAL, AgentType.LAB)
    }
    for role, name in role_nodes.items():
        graph.add_node(name, specialist_node(AgentType(role)))
    routes = {**role_nodes, "aggregate": "specialist_aggregation"}
    for name in ("specialist_dispatch", *role_nodes.values()):
        graph.add_conditional_edges(name, next_specialist, routes)
    if generator is None:
        graph.add_edge("specialist_aggregation", END)
    else:
        from trustmed.orchestration.finalization import finalize
        from trustmed.orchestration.grounding import build_grounding_request

        if verifier is None or provenance is None:
            raise ValueError("Grounded generation requires a verifier and canonical provenance")

        @timed("grounding.prepare")
        def grounding_request_builder(state):
            return {
                "grounding_request": build_grounding_request(
                    state,
                    medication_names=medication_names,
                    medication_products=medication_products,
                )
            }

        @timed("answer.finalize")
        def grounded_finalization(state):
            answer = finalize(state.grounding_request, generator, verifier, provenance, calibration)
            return {
                "grounded_answer": answer.model_dump(mode="json"),
                "final_response": answer.answer_text,
            }

        graph.add_node("grounding_request_builder", grounding_request_builder)
        graph.add_node("grounded_finalization", grounded_finalization)
        graph.add_edge("specialist_aggregation", "grounding_request_builder")
        graph.add_edge("grounding_request_builder", "grounded_finalization")
        graph.add_edge("grounded_finalization", "persist_turn")
    return graph.compile()
