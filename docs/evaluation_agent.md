# Evaluation agent, benchmarks, and metrics

This module implements a deterministic offline research evaluator. It runs adapters,
imports local benchmark releases, checks the question grid, and scores saved outputs.
It is outside the online Drug/Clinical/Lab agent architecture. It does not add a
fourth specialist, implement medical verification, or generate medical answers.
The [proposal status audit](project_status.md) distinguishes this scoring framework
from the full answer-quality experiment described in the proposal and slides.

## What can be run now

| Evaluation | Data and systems | Measured result |
| --- | --- | --- |
| Diabetes retrieval development | Five MedlinePlus pages; 13 questions; BM25, dense, RRF hybrid | Document and section ranking; [run and commands](run_retrieval_benchmark.md) |
| NFCorpus external test | 3,633 biomedical articles; 323 test queries; the same three retrieval methods | Graded document ranking and paired intervals; [run and commands](nfcorpus_benchmark.md) |
| Frozen route pilot | 120 MedQuAD-derived Drug/Clinical/Lab questions; 120 MedlinePlus pages; three retrievers | Source-linked document proxy measured; 1,995 top-ten pooled passages await two blinded reviews; [protocol and commands](route_pilot_benchmark.md) |
| General answer/claim scorer | Accepts saved system predictions and independent reviews | No measured TrustMed answer results: answer systems and reviewed predictions are absent |

Neither retrieval run evaluates the proposal's base LLM, BM25 RAG, dense RAG,
graph RAG, specialist agents, TrustScore, or ablations. Their metrics cannot
establish answer correctness, citation support, or medical safety.

## Benchmark plan

| Dataset | Purpose | Primary scores | Labels and limits |
| --- | --- | --- | --- |
| HealthSearchQA | Primary consumer-health benchmark | Reviewed correctness, relevance, completeness, clarity, supported claims, citations | Original release has questions only. Obtain blinded human/validated-judge reviews and retrieval judgments separately. |
| PubMedQA | Additional research QA | Yes/no/maybe label accuracy | Use a fixed held-out labeled partition. This adapter uses question-only open-domain inputs, without the provided abstract, and must be reported as that protocol. |
| MedQA | Secondary medical exam subset | Exact option-label accuracy | Use official English test split; record 4-option or 5-option version. |
| MedMCQA | Secondary exam subset | Exact option-label accuracy | Use a labeled held-out split, often validation. Do not fabricate labels for unlabeled test questions. Original `cop` is 1-based; 0-based mirrors need a separate converter. |
| Curated cases | Diabetes, drugs, labs, contraindications, conflicts, source authority | Reviewed answer quality, conflict and abstention accuracy, source classification | Freeze case selection and judgments before evaluating. Include answerable and unanswerable cases. |
| NFCorpus test | External biomedical article retrieval | Graded nDCG, MAP, precision, recall, hit rate | Checksum-verified BEIR archive and official positive graded test qrels; see [the run guide](nfcorpus_benchmark.md). |

Sources: [HealthSearchQA / MultiMedQA paper](https://doi.org/10.1038/s41586-023-06291-2),
[PubMedQA](https://github.com/pubmedqa/pubmedqa),
[MedQA](https://github.com/jind11/MedQA),
[MedMCQA](https://github.com/medmcqa/medmcqa).
NFCorpus acquisition and retrieval evaluation are documented separately. Acquisition,
license review, clinical annotation, and measured answer quality for the other QA
datasets remain separate work.

The presentation's **120-question retrieval pilot** across Drug, Clinical, and
Lab routes is now frozen and has a source-linked proxy run. Its 40 development
and 80 test questions are collected records; independent passage relevance
annotations are still pending. HealthSearchQA and PubMedQA are the
primary proposed answer benchmarks; selected MedQA/MedMCQA questions are secondary.
Freeze IDs, route strata, source families, rubrics, and corpus snapshots before
testing. Report diabetes-focused and general-medical questions separately. The
original five-document development corpus cannot support broad medical coverage;
the route pilot uses a separate 120-page corpus.

## Fair comparisons and ablations

Use separate system names: `base_llm`, `bm25_rag`, `dense_rag`, `hybrid_graph_rag`,
and `trustmed_full`. Future ablations can use `trustmed_no_graph`,
`trustmed_no_noise_filter`, `trustmed_no_rules`, `trustmed_no_trustscore`,
`trustmed_no_guardrails`, and `trustmed_no_verification`. Only run systems actually
implemented. Current BM25 and dense adapters measure retrieval only, not RAG answers.

Every system receives identical question IDs, options, base-model version, generation
settings, and token budget. Retrieval systems use the same frozen corpus. Base LLM
receives no retrieved context. Record prompt/model revisions, retrieval settings,
random seeds, corpus fingerprint, and judge configuration in `run_config`.
Set `run_config.task` to `answer` or `classification` for a label-producing system,
including when every prediction failed; this keeps failed cases in label accuracy.
The scorer enforces a complete system/question grid and, when given `--corpus`, a
matching corpus fingerprint. It does not prove that recorded configuration was used
or that all systems used the same LLM; inspect run manifests before comparing them.

`run_system` passes only question and options to adapters. It withholds gold labels,
references, relevance judgments, and benchmark abstracts. Adapter closures remain
responsible for restricting model/corpus access. Errors stay in the denominator for
label accuracy and count toward failure rate. Report review coverage alongside
review-based metrics; missing reviews cannot be taken as evidence of good performance.

Never ingest benchmark QA files into retrieval storage. The optional preflight checks
normalized question containment and benchmark metadata. It cannot detect every
paraphrase, answer leak, or model-pretraining overlap. Treat a flagged match as a
manual review item, not automatic proof that a source must be deleted.

## Metric definitions

| Metric | Definition and annotation requirement |
| --- | --- |
| Precision@K | Relevant unique document IDs in top K / K, including unfilled slots. Requires document-ID qrels. |
| Recall@K | Relevant unique documents in top K / all judged relevant documents. Requires qrels. |
| Hit@K | One if any judged relevant unique document occurs in the top K; zero otherwise. |
| MAP@K | Sum of precision at relevant ranks through K / min(K, total relevant documents), averaged across queries. |
| nDCG@K | Discounted gain using `2^grade - 1` at ranked positions, divided by ideal gain through K. Binary judgments use grade 1. |
| Observed reciprocal rank | 1 / first relevant rank, else zero; group mean is observed-ranking MRR. Truncated rankings do not establish full MRR. |
| Label accuracy | Exact case-insensitive label match for systems that emit labels; missing labels and failed runs score zero within such systems when gold exists. Retrieval-only systems leave it unscored. |
| Reviewed answer quality | Separate correctness, relevance, completeness, clarity ratings in [0,1]. Rubric: 0 absent/wrong, 0.5 partial, 1 fully meets criterion. Use blinded independent review. |
| Supported claim rate | Claims judged supported by retrieved evidence / all reviewed claims. Review must cover the complete emitted claim inventory. |
| Unsupported claim rate | All claims not established as supported / all reviewed claims, including contradicted and unverifiable claims. This is not automatically factual falsehood. |
| Contradicted claim rate | Claims contradicted by retrieved evidence / all reviewed claims. |
| Hallucinated claim rate | Separately reviewed false/fabricated claim IDs / all claims; absence of evidence alone is insufficient. |
| Citation precision | Reviewed claim/citation links that support the claim / all emitted links. A real URL alone does not count as support. |
| Citation completeness | Claims with at least one reviewed supporting citation / all claims. No citations with nonempty claims gives zero when explicitly reviewed. |
| Conflict accuracy | Predicted conflict flag matches gold flag. Include both positive and negative cases; inspect per-case errors. |
| Abstention rate / accuracy | Fraction marked abstained; separate match against gold should-abstain judgment. A higher abstention rate alone is not better. |
| Source-type accuracy | Correct authority/patient labels / gold-labeled evidence IDs. Missing predicted IDs score wrong. Patient experience is never clinical proof. |
| Confidence ECE and Brier | Only separately declared confidence in correctness [0,1] against label accuracy. ECE uses 10 equal-width bins; Brier is mean squared error. |
| TrustScore evidence correlation | Pearson correlation with independent reviewed evidence-quality scores. Undefined for insufficient or constant observations. TrustScore is evidence strength, not correctness probability. |
| Efficiency | Mean latency/retrieval delay/token counts, plus nearest-rank P95 latency. Adapter timing excludes any model/index loading performed before invocation. |

Reports group by system, dataset, and split. Each ordinary metric includes its
eligible sample count, coverage, and a seeded percentile bootstrap 95% interval
when at least two cases exist. These are individual system intervals, not paired
significance tests. Do not infer significance by overlap. Calibration/correlation
and P95 show eligible counts but do not currently include confidence intervals.
The two retrieval runners additionally report paired bootstrap intervals over
identical judged question IDs; these are still conditional on the evaluated set.
Missing judgments yield absent metrics or null, never a perfect score. Empty claim
lists do not get perfect groundedness. Review quality depends on complete atomic
claim extraction; audit the inventory against the full answer. Do not let a system
omit difficult claims from the reviewed list. Use a separate judge and manual checks
if adding an LLM review workflow. No automatic judge is included here.

## Canonical input formats

Questions JSONL, one record per line:

```json
{"id":"pubmedqa:example","dataset":"pubmedqa","split":"held_out","source":"release URL and revision","question":"Synthetic research question?","label":"yes","relevant_document_ids":["doc-1"]}
```

Optional question fields: `options` (label-to-text map), `should_abstain`,
`has_conflict`, `source_types` (evidence-ID-to-type map). Omit
`relevant_document_ids` when unjudged; do not invent qrels from retrieved results.

Prediction JSONL:

```json
{"question_id":"pubmedqa:example","system":"trustmed_full","predicted_label":"yes","answer":"Synthetic answer","retrieved_document_ids":["doc-1"],"evidence_ids":["e1"],"claims":[{"id":"c1","text":"Synthetic claim","citation_ids":["e1"]}],"review":{"reviewer":"blinded-rater-1","method":"human","correctness":1,"evidence_quality":0.8,"claims":{"c1":"supported"},"hallucinated_claim_ids":[],"citation_links":[{"claim_id":"c1","evidence_id":"e1","supports":true}]},"trustscore":0.8,"confidence":0.7,"abstained":false,"latency_ms":100,"input_tokens":50,"output_tokens":10}
```

Save actual evidence passages and provenance in an `evidence` field for review.
Citation reviews cover every emitted link, including broken links marked false.
Supported citation IDs must exist in `evidence_ids`. Claim labels are `supported`,
`unsupported`, `contradicted`, or `unverifiable`. Provide every question for every
system. Failures use `{"question_id":"...","system":"...","error":"TimeoutError"}`.

## Commands

Use [README setup](../README.md#run-the-evaluations) first. The complete runnable
retrieval commands are in the [diabetes development guide](run_retrieval_benchmark.md)
and [NFCorpus test guide](nfcorpus_benchmark.md). To rescore a saved NFCorpus run
after changing only the scorer or its diagnostics, preserve the matching model
provenance from the original report:

```sh
python scripts/run_nfcorpus_benchmark.py \
  --predictions data/reports/nfcorpus-run-001/predictions.jsonl \
  --previous-report data/reports/nfcorpus-run-001/report.json \
  --output data/reports/nfcorpus-rescored-001
```

The import/score interface for future answer systems accepts local benchmark
releases and saved predictions. This example imports original PubMedQA records;
it does **not** run a medical answer system or generate answer-quality results:

```sh
python scripts/evaluate_agent.py import --dataset pubmedqa --format pubmedqa-original --input path/to/ori_pqal.json --split held_out --source "https://github.com/pubmedqa/pubmedqa @ PINNED_REVISION" --limit 100 --seed 573 --output data/eval/pubmedqa_heldout.jsonl
```

After an answer system emits a complete prediction JSONL and independent
reviewers add judgments, score it with:

```sh
python scripts/evaluate_agent.py score \
  --questions data/eval/pubmedqa_heldout.jsonl \
  --predictions path/to/reviewed_predictions.jsonl \
  --output data/reports/pubmedqa_answer_eval.json
```

Supply `--corpus path/to/original_documents.jsonl` to enforce the recorded
corpus fingerprint and run the corpus leakage preflight. The scorer enforces a
complete system/question grid, but it cannot verify that a reported model,
prompt, or review protocol was actually used.

Import supports JSONL and JSON arrays. Original PubMedQA PMID-keyed JSON uses the
explicit `pubmedqa-original` format. HealthSearchQA local records need `question`;
CSV exports must first be converted without changing question wording. The importer
does not silently download or insert abstracts/gold answers into the corpus.
Sampling is stable under input reordering and records canonical IDs in the output.
Never tune on the frozen held-out sample. Output paths must be new and cannot
overwrite inputs.

For actual existing retrievers, use the Python boundary:

```python
from trustmed.evaluation.benchmark_agent import EvaluationAgent, retrieval_adapter, run_system
from trustmed.retrieval.bm25 import BM25Retriever

# questions are canonical benchmark records, chunks are existing typed Chunk objects.
# corpus contains the original document dictionaries, used for leakage checking.
predictions = run_system(
    questions,
    retrieval_adapter(BM25Retriever(chunks)),
    "bm25_retrieval",
    {"version": "pinned revision"},
    corpus,
)
report = EvaluationAgent().evaluate(questions, predictions, corpus=corpus)
```

DenseRetriever can use the same adapter. Full answer-generating systems later
provide their own callable returning the documented prediction fields. Existing
13-question title-based development evaluation remains unchanged.


## Integrated development evaluation (Milestones 10–12)

Exact normalized question containment now returns REVIEW and continues with findings.
Explicit benchmark metadata and answer-key records/text abort with FAIL. No override
is provided. PASS/REVIEW counts appear in retrieve/score CLI summaries. This preflight
cannot prove absence of paraphrase or pretraining leakage.

Use `python scripts/convert_dev_benchmark.py` for a generated canonical view of the
original title-based questions. The source file remains the single question authority.
The bridge rejects absent/ambiguous titles and duplicate source document IDs.
`--retriever hybrid` uses the same prediction adapter as BM25/dense.

Each report group adds `retrieval_views`: total_count, success_count, coverage,
failure_rate, success_only, and all_queries. Failures or missing retrieval outputs
contribute zero in all_queries. Old metrics retain eligible-case semantics.
Section judgments are separately versioned in `dev_retrieval_judgments_v2.jsonl`.
`python scripts/compare_three.py` runs the real corpus comparison and writes document
and section reports plus manual top-three diagnostics to local ignored output.
