# Comprehensive evaluation

The final evaluator consumes normalized predictions, keeps missing and failed
outputs in the system/question grid, and reports observed engineering checks
separately from reviewed outcomes. It complements the existing frozen-release,
external retrieval, and pipeline audit evaluators.

## Reproduce measurements

Install the declared `dev,database,graph,orchestration,embeddings` extras. Export
runtime settings from your private environment. Never put credentials in commands
that will be committed. Start Compose, migrate PostgreSQL, import the snapshot,
and project the graph using the handoff setup instructions.

Historical comparison, using the bundled complete internal development pool:

```sh
python -m scripts.report_handoff_comparison \
  --bundle TrustMedAI-Sanskar-Handoff \
  --output data/reports/handoff_final_metrics.json
```

This hydrates saved chunk IDs from their respective corpus snapshots. It reports
pooled passage Precision, Recall, F1, observed reciprocal rank, graded nDCG,
direct sufficient evidence (grade 2), publisher concentration, duplicate slots,
and lexical overlap. It requires exactly the complete shared top-five pool.
Deltas pair the same queries; they do not establish statistical significance.
Use the existing `score_expanded_relevance` evaluator for bootstrap intervals.

Live matched comparison (creates a fresh output directory):

```sh
python -m scripts.run_final_benchmark \
  --chunks TrustMedAI-Sanskar-Handoff/corpus/authoritative-v2-next/chunks.jsonl \
  --embeddings TrustMedAI-Sanskar-Handoff/embeddings/authoritative-v2-next \
  --calibration TrustMedAI-Sanskar-Handoff/calibration/trustscore_calibration_v1.json \
  --with-graph --output data/reports/final_matched
```

The systems share the corpus snapshot (where applicable), Voyager model,
temperature, token cap, top-k, and development questions. Baseline RAG uses hybrid
retrieval and one generation call. The base LLM gets no retrieved passages. Full
TrustMedAI uses routing, specialists, fusion, canonical provenance, verification,
relevance checking, repair and the frozen calibration. Prompts differ according
to each architecture. The baseline has an explicit three-claim brevity request;
these are engineering comparators, not a standardized external leaderboard.

The encoder warms once outside response latency; `warmup_seconds` is retained.
System latency includes all per-answer calls; nearest-rank p50/p95/p99 use the
recorded milliseconds. Calls retain provider usage. Malformed structured output
is a failure and still retains known billed tokens. A network failure can have
unknown usage. All systems run sequentially in a fixed order, so repeated,
randomized runs are needed for strong latency comparisons.

Neo4j failure disables graph retrieval and records availability in the run
configuration. It must not be described as a successful graph ablation. Missing
or mismatched document vectors fail artifact loading. Runtime retrieval and
model failures remain per-question errors. Initialization failures can stop a
run before predictions exist; preserve the failed directory and choose a new
one for a retry. Raw outputs contain medical text and stay under ignored paths.

## Review and score outputs

`questions.jsonl`, `predictions.jsonl`, `configs.json`, and `report.json` are saved.
To attach judgments, copy predictions to a new file, preserve identities and
outputs, and add `review` objects. Supported methods are `internal_human`,
`independent_human`, and `model`, each requiring a nonempty `reviewer` identity.
Methods receive separate summaries. This records declared provenance; it does
not verify reviewer independence.

Example review for a one-claim answer:

```json
{
  "reviewer": "reviewer-1",
  "method": "independent_human",
  "claims": {"G1": "supported"},
  "citation_links": [{"claim_id": "G1", "evidence_id": "E1", "supports": true}],
  "answer_supported": true,
  "answer_relevant": true,
  "memory": {"kind": "pronoun", "correct": true}
}
```

Claim judgments must cover exactly the published claim inventory. Labels are
`supported`, `partially_supported`, `unsupported`, `contradicted`, or
`unverifiable`. Every emitted claim/citation link needs a boolean support label.
Omit dimensions without review; empty factual inventories yield null rates.
Memory categories are pronoun, topic_switch, correction, ambiguous, long_context,
and isolation. Add `should_abstain` to a reviewed question only when the expected
behavior has been established for that corpus and task. Routing expectations in
the bundled cases are engineering expectations, not clinical judgments.

```sh
python -m scripts.report_final_benchmark \
  --questions data/reports/final_matched/questions.jsonl \
  --predictions data/reports/final_matched/reviewed_predictions.jsonl \
  --configs data/reports/final_matched/configs.json \
  --systems trustmed baseline_rag base_llm \
  --output data/reports/final_reviewed.json
```

Support calibration uses reviewed binary claim support and frozen calibrated
claim scores. Brier error, fixed-bin ECE, score bins and pairwise answer-score
ordering are diagnostics of evidence support, not medical truth probabilities.
Abstention/evidence-gap answers must have null displayed scores. Review all
support and relevance dimensions independently; a supported tangent fails
relevance. Source balance does not itself establish quality or independence.

## Coverage and limits

| Requested dimension | Implementation / evidence |
| --- | --- |
| BM25, Dense, Hybrid/RRF, Graph | Existing retrieval runner; pooled comparison across all four |
| Sufficient evidence at rank one | `direct_evidence`, grade 2 separated from partial grade 1 |
| Routing and mixed/no-specialist | Exact-set accuracy, PRF, per-agent confusion, route strata |
| Claim support | Complete-inventory reviewed support categories |
| Citation correctness | E-ID syntax, available IDs, canonical mapping, reviewed entailment |
| TrustScore behavior | Null-score contract, ordering, reliability, Brier/ECE; no refit |
| Relevance and abstention | Separate support/relevance cells, abstention PRF and coverage |
| Memory behavior and safety | Reviewed categories, fresh-retrieval checks, provenance leaks; long-history regressions |
| Patient experience | Lane-boundary checks and score-invariance metric; existing patient-experience tests |
| 13 versus 59 documents | Matched historical passage pool and per-query deltas |
| Source balance/redundancy | Publisher shares/HHI, repeated IDs/documents, lexical-overlap pairs |
| Latency and Voyager usage | Complete-run latency and per-call usage; failures retained |
| Graceful degradation | Fault-category summaries; existing Voyager, graph and saved-artifact regression tests |
| End-to-end and baselines | Live full pipeline, single-call RAG, same-model no-retrieval baseline |
| Reporting/error analysis | Fingerprinted inputs, complete grids, review-method cohorts, class-only failure summaries |

The eight live cases are synthetic development cases. The historical pool is a
single internal review of 13 development questions. Neither establishes held-out
performance. No independent claim, citation-entailment, relevance, or memory
labels are manufactured by these scripts. Corpus-wide recall and clinical
safety remain outside what these measurements establish.
