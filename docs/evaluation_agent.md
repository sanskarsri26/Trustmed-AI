# Evaluation agent, benchmarks, and metrics

This module implements a deterministic offline research evaluator. It runs adapters,
imports local benchmark releases, checks the question grid, and scores saved outputs.
It is outside the online Drug/Clinical/Lab agent architecture. It does not add a
fourth specialist, implement medical verification, or generate medical answers.

## Benchmark plan

| Dataset | Purpose | Primary scores | Labels and limits |
| --- | --- | --- | --- |
| HealthSearchQA | Primary consumer-health benchmark | Reviewed correctness, relevance, completeness, clarity, supported claims, citations | Original release has questions only. Obtain blinded human/validated-judge reviews and retrieval judgments separately. |
| PubMedQA | Additional research QA | Yes/no/maybe label accuracy | Use a fixed held-out labeled partition. This adapter uses question-only open-domain inputs, without the provided abstract, and must be reported as that protocol. |
| MedQA | Secondary medical exam subset | Exact option-label accuracy | Use official English test split; record 4-option or 5-option version. |
| MedMCQA | Secondary exam subset | Exact option-label accuracy | Use a labeled held-out split, often validation. Do not fabricate labels for unlabeled test questions. Original `cop` is 1-based; 0-based mirrors need a separate converter. |
| Curated cases | Diabetes, drugs, labs, contraindications, conflicts, source authority | Reviewed answer quality, conflict and abstention accuracy, source classification | Freeze case selection and judgments before evaluating. Include answerable and unanswerable cases. |

Sources: [HealthSearchQA / MultiMedQA paper](https://doi.org/10.1038/s41586-023-06291-2),
[PubMedQA](https://github.com/pubmedqa/pubmedqa),
[MedQA](https://github.com/jind11/MedQA),
[MedMCQA](https://github.com/medmcqa/medmcqa).
Dataset acquisition, license checks, clinical annotation, and actual benchmark model
runs remain separate work. This change does not include measured benchmark results.

Suggested first experiment: freeze 100 HealthSearchQA questions, a 100-question
held-out PubMedQA subset, and 50 each from MedQA and MedMCQA. These are proposed
pilot sizes, not existing samples or claims of statistical power. Preserve the
full benchmark and selected IDs. Define diabetes membership before seeing outputs;
report diabetes-focused and general-medical questions separately. The current
five-document corpus cannot support broad medical coverage.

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

