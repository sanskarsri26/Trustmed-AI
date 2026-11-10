# Report B: Evaluator integration and rank fusion

The benchmark evaluator is an offline experiment runner. Drug, Clinical, and Lab are
future medical specialists; evaluation stays outside their runtime path. Questions
enter through a deterministic bridge mapping existing article titles to source IDs.
Question IDs and wording stay unchanged. Only questions/options reach the tested
system; answer keys and relevance judgments stay with the scorer.

BM25 finds lexical matches. Dense retrieval embeds questions and passages and compares
vector directions. Both return the same evidence schema. Their scores have unrelated
scales, so adding them would give an arbitrary advantage to one method. RRF instead
uses positions: a result at rank r contributes 1/(60+r). A chunk retrieved by both
methods receives both contributions. Candidate depth defaults to 20; ties use the best
individual rank followed by chunk ID. The base systems remain separately evaluable.

A correct document can contain the wrong passage. Version 2 judgments therefore retain
the old document labels and add exact section-title labels selected from question
intent before retrieval. A1C has no explicit section, so its two questions have no
section score. These are development annotations requiring independent review, not
clinical judgments. Combined heading metadata is expanded into unique title/section
pairs in source order. K counts those pairs for section metrics, and unique source IDs
for document metrics. Neither view measures whether an answer is medically correct.

Coverage matters: one successful retrieval and one timeout can yield success-only
precision 1.0 but all-query precision 0.5. The report presents both and records counts,
coverage, and failures. Old metric fields retain their eligible-case interpretation.

Leakage preflight reports PASS or REVIEW for ordinary source overlap; exact question
containment gets REVIEW and continues because authoritative FAQ headings can naturally
match evaluation questions. Explicit benchmark metadata, structured answer-key records,
and labeled answer-key text cause FAIL and abort. Review findings are never a proof of
no leakage: paraphrases and pretraining overlap remain outside this check.

```text
MedlinePlus -> raw documents -> cleanup -> chunks
                                         |     |
                                       BM25  Dense
                                         \     /
                                           RRF
                                            |
                                    RetrievalResult[]
                                            |
                         offline evaluator + hidden judgments
                                            |
                    document/section metrics + coverage + diagnostics
```

The engineering report contains measured results when the real-model run is available.
High scores on five documents do not establish broad performance; hybrid is not assumed
to win. No KG, terminology integration, LangGraph, specialists, TrustScore, generation,
verification, or clustering is implemented. The next milestone should expand and freeze
an independently reviewed evaluation set and corpus before adding more reasoning stages.


## Actual results

Document-level:

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| precision@1 | 0.6923 | 1.0000 | 0.9231 |
| precision@3 | 0.3590 | 0.3590 | 0.3590 |
| precision@5 | 0.2154 | 0.2154 | 0.2154 |
| recall@1 | 0.6538 | 0.9615 | 0.8846 |
| recall@3 | 1.0000 | 1.0000 | 1.0000 |
| recall@5 | 1.0000 | 1.0000 | 1.0000 |
| reciprocal_rank_observed | 0.8462 | 1.0000 | 0.9615 |

Section-level (11 judged questions):

| Metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| precision@1 | 0.3636 | 0.9091 | 0.7273 |
| precision@3 | 0.2121 | 0.3333 | 0.3333 |
| precision@5 | 0.1455 | 0.2182 | 0.2000 |
| recall@1 | 0.3182 | 0.8636 | 0.6818 |
| recall@3 | 0.5455 | 0.9091 | 0.9091 |
| recall@5 | 0.6364 | 1.0000 | 0.9091 |
| reciprocal_rank_observed | 0.5221 | 0.9318 | 0.8160 |

Dense performed best. Hybrid improved BM25's first-document ranking but its combination
sometimes diluted the better dense ranking. This is a measured result, not a reason to
change the fixed judgments. Document MRR for dense is perfect on these 13 questions,
but section MRR is 0.9318, showing that choosing the right article does not guarantee
choosing the best part of it. Hybrid's corresponding scores are 0.9615 and 0.8160.

All 13 retrievals succeeded for each system. Success-only and all-query scores therefore
match here. In the offline timeout test, coverage is 0.5, success-only precision is 1.0,
and all-query precision is 0.5. The real preflight reported one REVIEW, no FAIL, and
continued without hiding the overlap finding.

The engineering report includes every requested manual top-three comparison and the
per-query first relevant ranks. The original questions and labels remain unchanged.
Next, expand and independently review the evaluation data before making broader claims
or building terminology/graph/agent stages. Those stages remain unimplemented.
