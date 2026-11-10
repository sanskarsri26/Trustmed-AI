# Proposal commitments and repository status

Status checked on **2026-11-10** against the team's proposal, presentation,
repository code, tracked data, and local benchmark reports. The proposal and
slides describe a planned research system. Their dates and target metrics do
not establish that a component was built or measured.

| Proposed component or experiment | Status in this repository | Evidence or next dependency |
| --- | --- | --- |
| Shared data contracts and provenance | Implemented as schemas | `src/trustmed/schemas/` defines documents, chunks, evidence, claims, and state. A schema is not a running ontology or graph. |
| Five initial sources: MedlinePlus, CDC, DailyMed, Mayo Clinic Connect, Patient.info | Partial | Bounded MedlinePlus, CDC, and DailyMed ingestion exists. The expanded local run included 8, 3, and 2 documents respectively; one CDC request failed. Mayo Clinic Connect, Patient.info, and patient-experience storage remain absent. See [Stage 1](stage1_corpus_and_evaluation.md). |
| Cleaning, chunking, and citations | Partial | Deterministic cleanup and section/sentence chunking retain document IDs, URLs, hashes, and passage provenance. The expanded ingest includes exact duplicate handling, but semantic near-duplicate detection, table extraction, and citation validation are absent. |
| BM25, dense, and hybrid retrieval | Implemented as retrieval baselines | `src/trustmed/retrieval/` has BM25, one Sentence Transformers dense model, and reciprocal-rank fusion, including verified reuse of external Sol vectors. Optional PostgreSQL persistence stores corpus and release metadata. The hybrid has no graph branch; TF-IDF RAG and answer generation are absent. |
| Expanded corpus and evaluation release | Implemented as a partial workflow | The Stage 1 run produced 13 documents and 205 chunks; a frozen release has 13 development, 3 validation, and 3 test questions. New validation/test judgments are pending. See [Stage 1](stage1_corpus_and_evaluation.md) and [PostgreSQL persistence](postgresql_persistence.md). |
| Diabetes retrieval development evaluation | Implemented and measured | 13 questions, five documents, and document judgments; 11 questions have section judgments. See [development run](benchmark_run_2026_11_10.md). Section annotations still need independent review. |
| External held-out retrieval benchmark | Implemented and measured | Checksum-verified BEIR NFCorpus test: 323 queries and graded document qrels. See [NFCorpus run](nfcorpus_run_2026_11_10.md). This is an added article-retrieval experiment, not a substitute for the proposal's answer benchmarks. |
| 120-question Drug/Clinical/Lab retrieval pilot | Frozen and proxy run complete; human review pending | 40 per route, 40 development / 80 test, 120 MedlinePlus pages, 681 chunks, three retrievers, 1,995 pooled top-10 passages. Source-linked document numbers are in the [pilot run](route_pilot_run_2026_11_10.md). Two independent passage judgments and adjudication remain. |
| HealthSearchQA, PubMedQA, MedQA, MedMCQA | Import and scoring support only | Local release converters and an offline scorer exist. No frozen imported samples, answer-system predictions, reviewed answers, or reported QA results are in the repo. |
| Drug, Clinical, and Lab routes; LangGraph state | Schema only | `src/trustmed/agents/` and `orchestration/` contain no runtime pipeline. Routing and session memory are absent. |
| Biomedical NER, UMLS/RxNorm/SNOMED CT, shared ontology, knowledge graph | Schema or plan only | `terminology/` and `knowledge_graph/` have no implementation. No normalized entities, relationships, graph index, or graph retrieval run exists. |
| Patient-source noise filtering, clustering, and rule induction | Not implemented | `clustering/` is empty; no patient corpus, reviewed cluster labels, mined rules, rule precision, or noise-filter ablation exists. |
| Evidence aggregation, conflict handling, TrustScore | Schema/config only | `trustscore/` and `evidence/` have no engine. `configs/trustscore.yaml` is a proposed configuration, not a calibrated or measured score. |
| RAG answers, claim verification, citations, guardrails | Not implemented | `verification/` has no verifier and there is no generation or guardrail pipeline. The evaluator can **score supplied reviewed predictions** but cannot create or review answers. |
| Full-system baseline comparison and ablations | Not run | Base LLM, BM25 RAG, dense RAG, graph RAG, full TrustMed, and component-removal systems do not exist as comparable answer pipelines. |
| Safety, calibration, and response-time targets | Not measured end to end | The scorer has fields for reviews, confidence, TrustScore, and timing. No clinical annotations, claim-support calibration, guardrail runs, or measured p95 answer latency exist. The presentation's eight-second p95 is a target. |

## What the current evaluations establish

The development run compares retrieval on five MedlinePlus pages. The external
NFCorpus run compares document ranking on biomedical articles. The route pilot
compares retrieval on 120 source-linked MedlinePlus pages and prepares blinded
passage reviews. All three record per-question outputs, coverage, failures,
fingerprints, and ranking metrics. NFCorpus adds graded nDCG/MAP and paired
question-level intervals. The route pilot's source links are proxy document
judgments, not reviewed passage qrels. These runs do **not** test generated answer correctness,
source authority judgments, citation support, medical safety, TrustScore, or
the proposal's full-system hypothesis.

## Remaining work to meet the proposal's evaluation plan

1. Implement the answer-producing baselines and full pipeline, or explicitly
   narrow the final research claim to retrieval.
2. Freeze HealthSearchQA/PubMedQA answer samples before testing. The
   source-grounded Drug/Clinical/Lab retrieval pilot is now frozen at 120
   questions (40 development, 80 test); retain its corpus snapshot for exact
   comparisons.
3. Obtain independent passage relevance and answer/claim/citation judgments.
   Record reviewer agreement and adjudication. HealthSearchQA does not supply
   gold answers or retrieval qrels by itself.
4. Compare the same systems on the same corpus snapshot, questions, model,
   prompts, and budget. Run the proposed component ablations only after those
   components exist. Report paired differences and coverage, including failures.
5. Measure end-to-end latency, safety and guardrail behavior, TrustScore evidence
   quality, rule precision, noise filtering errors, and uncertainty communication
   with valid annotations. Preserve the distinction between an evidence-strength
   index and a probability that a medical answer is correct.

For executable commands and result paths, start with [README](../README.md#run-the-evaluations).

## Next benchmark step

The [frozen pilot](route_pilot_benchmark.md) now pools top-ten passages from
BM25, dense, and hybrid retrieval into 1,995 blinded review cases. Two
reviewers should judge these independently, followed by adjudication and
reporting of agreement, passage P@5, pooled Recall@5, and observed MRR by
route. This is the main outstanding work for the pilot. All 120 source pages
are MedlinePlus, so the pilot does not test cross-source authority choices.

Once answer systems exist, use the same frozen questions for correctness,
supported factual claims, citation support, abstention, and uncertainty review.
Keep those answer results separate from retrieval metrics. A secondary useful
comparison is a whole-document NFCorpus BM25/dense run to isolate the effect of
TrustMed's chunking before comparing with standard BEIR reports.
