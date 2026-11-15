# Final research evaluation — November 14, 2026

**Post-evaluation update:** [routing and TrustScore follow-up](routing_trustscore_followup.md)
records the subsequent fixes. The frozen measurements below are preserved. To
reproduce that original protocol, use revision `9895325`; the current runtime
intentionally has different terminology and verifier prompts.

**The model-assisted pilot research evaluation is complete.** This is the scope
selected by the user. It includes reserved validation/test runs, blinded source
review, baseline comparisons, uncertainty estimates, TrustScore diagnostics,
behavior checks, controlled failures and a reproducible metric export. No human
review or clinical validation is claimed.

The main finding is mixed: the larger corpus improves the observed test
retrieval metrics, and the published TrustMedAI test claims receive full support
under the model review. Specialist routing generalizes poorly, validation answer
coverage is low, and the calibration sample cannot test score discrimination.
These results do not establish superiority over baseline RAG or clinical readiness.

## Protocol and evidence

[The protocol](../configs/research_evaluation_protocol.json) freezes the source
revision, corpus/artifact hashes, generation settings, retrieval settings and
calibration before reserved-test inference. The archived v2 review and release
manifest remain unchanged; the new protocol records authorization to score test.
No runtime prompt, routing, retrieval or calibration tuning followed test scoring.

| Evaluation component | Size and provenance |
| --- | --- |
| Historical development retrieval | 13 questions; 161 internally reviewed pooled query/passage pairs; previously reproduced on both snapshots |
| Answer development cases | 8 engineering questions × 3 systems = 24 existing outputs |
| Reserved validation | 3 questions × 3 systems = 9 new outputs |
| Reserved test | 3 questions × 3 systems = 9 new outputs |
| New reserved retrieval | 6 questions × 4 retrievers × 2 corpora = 48 new outputs |
| Model review | 14 shared source pools and 42 answers; all 56 packets completely reviewed |

The two corpora contain 13 documents/205 chunks and 59 documents/468 chunks.
The original document/section labels apply only to the exact original snapshot.
New top-five passage pools cover both corpora and all four retrievers. A passage
receives 0 for irrelevant/topic-only, 1 for partial, or 2 for directly sufficient
evidence. Pooled recall is relative to this shared judged pool, not all relevant
passages in the corpus.

Review packets omit system names, TrustScores, latency, model identity and
pipeline verification states. Citation/answer style can still reveal architecture.
Qwen3-30B-A3B performs review in separate calls with a source-review rubric.
It is the same model family used for generation, so shared errors and self-
preference remain possible. The model reads answer text for claims missing from
the declared inventory; those additional claims enter common-source support.

Every system is assessed against a shared reference pool for source
corroboration. Cited support and citation entailment are separate measures for
retrieval-based answers. The base LLM has no supplied citations, so its citation
metrics are **not applicable**, rather than factual-error labels. Missing
corroboration in the pool is not proof that a medical statement is false.

## Reserved test retrieval

Macro averages over three test queries. Cells show original 13 → expanded 59.
Precision/Recall/F1/nDCG are at five passages. MRR is observed within that depth.

| Retriever | Precision | Pooled Recall | Pooled F1 | MRR | nDCG | Direct sufficient @1 |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 | .333 → .467 | .276 → .390 | .300 → .422 | .528 → .567 | .261 → .367 | .000 → .000 |
| Dense | .600 → .733 | .524 → .657 | .556 → .689 | 1.000 → 1.000 | .571 → .776 | .000 → .333 |
| Hybrid/RRF | .467 → .667 | .390 → .590 | .422 → .622 | 1.000 → .833 | .416 → .533 | .000 → .000 |
| Graph-augmented | .467 → .667 | .390 → .590 | .422 → .622 | 1.000 → .833 | .416 → .533 | .000 → .000 |

Dense has the strongest observed expanded-corpus test ranking. Hybrid's pooled
recall improves while its MRR decreases. Only one Dense rank-one passage is
judged directly sufficient; the other systems have no directly sufficient
rank-one passage on this tiny test. Partial relevance must not be mistaken for
a complete answer.

Expanded-minus-original nDCG deltas and 95% paired percentile bootstrap intervals:

| Retriever | Delta | 95% interval |
| --- | ---: | --- |
| BM25 | +.106 | [−.006, +.214] |
| Dense | +.206 | [.000, +.485] |
| Hybrid/RRF | +.117 | [.000, +.182] |
| Graph-augmented | +.117 | [.000, +.182] |

Intervals resample questions with seed 573 and 2,000 samples. Three queries are
insufficient for strong superiority claims. Graph augmentation returns the same
ranked passages as Hybrid on all six reserved queries in both corpora: **12/12
identical lists**, so this evaluation finds no additional graph benefit.

For validation, expanded nDCG is .534 BM25, .435 Dense, and .617 for Hybrid and
graph augmentation. Expanded pooled recall is .658, .367, .508 and .508.
The mixed validation changes reinforce the small-sample limits. All metrics,
per-query results and paired intervals are retained in the JSON export.

## Answer-system comparison

The systems share the configured Voyager model, temperature, generation token
cap, questions and authoritative corpus where applicable. Baseline RAG uses one
hybrid-retrieval generation call; TrustMedAI adds routing, specialists, canonical
provenance, verification, relevance checking, repair and frozen TrustScore.
The base LLM receives no retrieved passages. Context size and architecture-specific
instructions differ; this is a pilot comparator, not a standardized leaderboard.

Reserved test results:

| System | Common-source supported claims | Cited support | Citation entailment | Direct factual answers | p50 latency | Tokens |
| --- | --- | --- | --- | --- | --- | --- |
| TrustMedAI | 8/8 | 8/8 | 8/8 links | 3/3 | 14.19 s | 12,911 |
| Baseline RAG | 9/9 | 9/9 | 11/11 links | 3/3 | 8.71 s | 17,352 |
| Base LLM | 8/9 | N/A | N/A | 3/3 | 4.72 s | 1,235 |

These are **model support labels**, not accuracy or medical-truth measurements.
The paired per-query common-support difference between the base LLM and either
retrieval system is −.111, with interval [−.333, .000]. Baseline RAG and TrustMedAI
tie on observed test support/relevance. The small sample and shared judge do not
establish a quality winner. Exported [1, 1] bootstrap intervals for identical observations describe only
the observed sample; they are not certainty about future performance.

Validation exposes a coverage problem: TrustMedAI publishes factual answers on
**1/3** questions, compared with **3/3** for baseline RAG. Its three published
validation claims are supported, but the model reviewer judges one full
abstention unnecessary for the actual supplied context. The other abstention
has insufficient supplied context despite answerable material in the broader
pool, indicating a retrieval/context-selection gap. Validation direct-answer
relevance is .333 for TrustMedAI, 1.000 for baseline RAG and .833 for the base LLM.
The base LLM's common-source support is 8/10 including an independently extracted
additional claim; baseline RAG is 9/9 and TrustMedAI 3/3.

Abstention metrics use the reviewer judgment of the actual retrieved E context.
TrustMedAI development abstention precision/recall/F1 is .667/1.000/.800;
validation is .500/1.000/.667. There are no positive abstention targets in test,
so test abstention precision/recall/F1 remain null; correctness is 3/3.
A separate broader-pool flag distinguishes conservative handling of a context
gap from evidence missed by the retrieval/context stage.

The analysis preserves two instrumentation disagreements. The reviewer calls
two full refusals responsive; these remain refusals, not direct factual answers.
One baseline validation draft sets a gap flag while emitting supported factual
claims. It is counted as a factual/partial output, and its flag mismatch is
retained separately. Raw labels, flags, first-pass scoring and the final v2
analysis are preserved; no system output was edited.

## Routing, citations and TrustScore

Exact specialist-set accuracy is **6/8 development, 0/3 validation and 1/3 test**.
Expectations are the frozen question-domain/engineering labels, not clinical
consensus. The curated router misses terminology outside its small mapping,
including blood-ketone/C-peptide development cases and several reserved lab,
clinical and insulin-label questions. End-to-end retrieval can answer some
questions despite selecting no specialist. Published support rates therefore
do not establish successful routing.

All 14 TrustMedAI displayed-score contracts pass: factual answers have a valid
calibrated score, and full abstentions have a null score. Deterministic citation
ID/source mapping checks pass on all factual TrustMedAI answers. Passage
entailment is measured separately by the source-review labels above.

The handoff logistic calibration remains frozen; no test or validation fitting
occurred. Diagnostics use model-labeled published claims:

| Split | Scored claims | Supported / unsupported | Brier | ECE |
| --- | ---: | --- | ---: | ---: |
| Development | 17 | 17 / 0 | .02586 | .16082 |
| Validation | 3 | 3 / 0 | .02641 | .16248 |
| Test | 8 | 8 / 0 | .02626 | .16204 |

All observations occupy the 8–10 score bin, with means about 8.38–8.39. There
are **zero comparable supported-versus-unsupported pairs**, so ordering
concordance is undefined. This evaluation measures score/abstention contracts
and support-label calibration error; it cannot establish discrimination or that
a higher score predicts better support. These are evidence-support diagnostics,
not probabilities of medical correctness.

## Behavior, efficiency and failures

The four-turn live memory case resolves Metformin, switches to A1C and resolves
the final HbA1c pronoun correctly: **4/4 exact expected resolutions**. Additional
regressions cover corrections, ambiguity, conversation isolation, long history,
fresh retrieval and exclusion of assistant/user statements from clinical evidence.
This is limited behavior coverage, not a population estimate of memory accuracy.

The synthetic experience smoke publishes one supported single-person observation
from one P passage. Source inspection finds no population/efficacy generalization.
No P evidence enters clinical claims or the score evidence inventory. Controlled
regressions cover anecdote-score invariance; the separate live smoke alone does
not establish a causal intervention result.

Five controlled faults pass: unavailable graph search with fused fallback,
missing saved vectors with a structured error, explicit BM25 fallback without
vectors, unavailable Voyager with a sanitized error, and malformed adapter
output retained as a failed case. Existing tests additionally cover malformed
provider output, retry rules, artifact mismatch and unsafe/unsupported claims.
Running services were not deliberately stopped for these injections.

All 18 new reserved answer calls and 48 retrieval outputs complete without
execution errors. Test p95 latency is 17.52 s TrustMedAI, 8.75 s baseline RAG and
4.80 s base LLM. With three observations p95 is the maximum. Encoder warmup is
outside per-response timing and is recorded separately. These are fixed-order,
single-run timings and should not be generalized as stable performance estimates.

Review required 96 billed attempts, including rejected incomplete outputs, using
481,147 total tokens (418,421 prompt; 62,726 completion). One additional diagnostic review used 4,956 tokens, bringing all review/debug
usage to 486,103 tokens across 97 calls. Review cost is separate from the
system-response token totals. The 56 final packets have exact inventory
coverage. Initial incomplete list responses were rejected; keyed schemas then
required every passage/claim/link, including negative judgments. Every attempt
and its schema/rubric fingerprint remains in the append-only review journal.

Verification: **307 Python tests passed, 3 default opt-in skips**; the explicit
PostgreSQL/Neo4j run has **7 passing tests**. Ruff lint, formatting and whitespace
checks pass. Frontend code is unchanged from its earlier 50-test passing run.

## Deliverables and reproduction

- [Complete metric export](research/final_metrics_2026_11_14.json): split-level and
  per-query metrics, paired intervals, structural checks, calibration, behaviors,
  faults, fingerprints and explicit limitations; no raw answer/passages or secrets.
- [Historical expanded-corpus results](comprehensive_evaluation_results_2026_11_14.md)
  retain the separate 13-question development comparison.
- Local raw artifacts: `data/reports/research_final_20261114/`, including reserved
  outputs, the 13-document legacy report, blinded packets, private mapping,
  review attempts, both analysis versions, source snapshots and JUnit reports.

With the private runtime environment exported, use fresh directories/filenames:

```sh
python -m scripts.run_research_retrieval --output data/reports/research_repeat/retrieval
python -m scripts.run_final_benchmark \
  --cases data/reports/research_final_20261114/heldout_cases.json \
  --chunks TrustMedAI-Sanskar-Handoff/corpus/authoritative-v2-next/chunks.jsonl \
  --embeddings TrustMedAI-Sanskar-Handoff/embeddings/authoritative-v2-next \
  --calibration TrustMedAI-Sanskar-Handoff/calibration/trustscore_calibration_v1.json \
  --with-graph --output data/reports/research_repeat/answers
python -m scripts.review_research_outputs prepare \
  --root data/reports/research_repeat --packets data/reports/research_repeat/review
python -m scripts.review_research_outputs judge --packets data/reports/research_repeat/review
python -m scripts.score_research_evaluation --root data/reports/research_repeat \
  --output data/reports/research_repeat/final_report.json
```

The final scored artifact for this run is `final_report_v2.json`; v1 is retained
for the analysis audit. The legacy release is byte-verified and was not relabeled
for the expanded corpus. Reruns may produce different generations/judgments even
at temperature zero; retain hashes and avoid tuning against this consumed test.
The three-question test has topic overlap with development and is a reserved
pilot, not evidence of unseen-topic generalization. Independent human/clinical
validation is outside the model-only scope chosen for this evaluation.
