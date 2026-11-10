# Route pilot retrieval run — 2026-11-10

The frozen [120-question pilot](route_pilot_benchmark.md) used 120 live
MedlinePlus source pages, 681 chunks, and BM25, dense, and RRF hybrid retrieval.
There were 40 development and 80 test questions, with no retrieval failures.
The three top-10 passage lists yielded **1,995 unique pooled cases** for two
independent reviewers. No passage reviewer judgments have been entered, so
passage relevance scores and reviewer agreement are **pending**.

The following numbers use only the source URL's document ID as a **proxy**.
They measure whether a retriever found the associated page; they do not show
that a particular passage answers the question.

| Split | System | Source-linked P@1 | Source-linked Recall@5 | Observed MRR |
| --- | --- | ---: | ---: | ---: |
| Development (40) | BM25 | 0.875 | 0.950 | 0.908 |
| Development (40) | Dense | 0.950 | 0.950 | 0.957 |
| Development (40) | Hybrid | 0.900 | 0.975 | 0.942 |
| Test (80) | BM25 | 0.900 | 0.950 | 0.921 |
| Test (80) | Dense | 0.975 | 0.988 | 0.982 |
| Test (80) | Hybrid | 0.925 | 0.938 | 0.933 |

Test route breakdown (source-linked P@1):

| Route | Questions | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: | ---: |
| Clinical | 26 | 1.000 | 1.000 | 1.000 |
| Drug | 27 | 0.741 | 0.926 | 0.778 |
| Lab | 27 | 0.963 | 1.000 | 1.000 |

Dense was stronger than BM25 and hybrid on this proxy, especially for Drug
questions. The Clinical and Lab questions often name the source topic, making
source-page retrieval easy. Do not tune on the test split and then call it
untouched. The raw generated report at
`data/reports/route_pilot_v1_run_2026_11_10/report.json` includes per-question
records, route summaries, paired bootstrap intervals, model metadata, and
SHA-256 input fingerprints. Generated reports and source pages are ignored by
Git; reruns against live pages may differ.
