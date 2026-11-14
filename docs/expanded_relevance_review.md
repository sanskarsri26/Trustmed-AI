# Milestones 43–45 follow-up

The successor release `authoritative-v2-next` contains **59 documents and 468 chunks**. Its source counts are 27 MedlinePlus, 30 CDC, and 2 DailyMed. This compares with 13 documents and 205 chunks in the baseline and 34 documents and 335 chunks in the first expanded release. The successor reused 335 vectors, computed 133, and removed zero. The pinned encoder and 768-dimensional float32 format were verified. The baseline files and calibration coefficients were preserved.

- Chunk SHA-256 `5a7b3d78293995b7fa7060bbc3b6cb48d53aa0f2df5d3223f27d36c9e95aaa5a`
- Embedding manifest SHA-256 `cd5dfde53c1141ab71d1027ca83c7b6f803a8b5f3e3c52b9ddc393e0b96b585e`
- Vector matrix SHA-256 `b4eac4ed15a9bf43f2a10aceae81311ecd8083f3368531619450fb76f4354a81`

The bounded successor list uses links from the CDC diabetes index and MedlinePlus health topics and test pages, with two representative DailyMed SET IDs proposed for new labels. DailyMed's robots URL redirected to its homepage on both hostnames. The collector retained the two existing labels and skipped new ones. The 59-document snapshot meets the accepted scale-up scope. [CDC diabetes](https://www.cdc.gov/diabetes/living-with/index.html) · [MedlinePlus blood ketone test](https://medlineplus.gov/lab-tests/ketones-in-blood/) · [DailyMed REST resources](https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm)

## Pooled passage relevance

The primary comparison uses an internal development review of all 161 distinct query/passage pairs across the baseline and successor top five from all four retrievers. The reviewed grades are 83 irrelevant (0), 42 useful partial (1), and 36 direct sufficient (2). Original judgments and ranks were preserved. No validation or held-out test questions entered this review. This single internal review has no independent adjudication, and recall and observed MRR describe the shared top-five pool.

| Retriever | P@1 | P@3 | P@5 | Recall@5 | Observed MRR | nDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | .385 → .769 | .564 → .590 | .508 → .585 | .451 → .497 | .615 → .833 | .471 → .535 |
| Dense | .923 → .923 | .641 → .744 | .554 → .631 | .507 → .573 | .962 → .962 | .640 → .736 |
| Hybrid | .923 → .923 | .692 → .744 | .569 → .708 | .511 → .623 | .962 → .962 | .649 → .725 |
| Graph-augmented | 1.000 → 1.000 | .692 → .744 | .569 → .692 | .511 → .608 | 1.000 → 1.000 | .658 → .738 |

The successor improved pooled Recall@5 and nDCG@5 for every retriever. BM25 improved at rank one, and the other three matched baseline P@1. The earlier frozen document labels missed relevant new passages. Results apply to these 13 development queries and this pool.

| Query | Baseline Hybrid top-five grades | Successor Hybrid top-five grades | Assessment |
| --- | --- | --- | --- |
| q001 | 2, 2, 0, 0, 1 | 2, 2, 1, 2, 0 | Rank one matched and the successor retrieved more useful passages. The CDC leader explicitly includes symptoms common to type 2. |
| q011 | 2, 1, 0, 0, 0 | 1, 2, 2, 1, 0 | Rank one became less specific, while ranks two and three both directly addressed kidney testing. |
| q013 | 2, 1, 1, 0, 1 | 2, 2, 2, 1, 1 | Rank one matched and the next two passages explained how high blood glucose damages kidney structures. |

## Frozen-judgment diagnostic (historical)

These document-level results measure how well each version recovers the original judgments. New pages are unjudged in this table. Each cell shows baseline → successor.

| Retriever | P@1 | P@3 | P@5 | Recall@5 | Observed MRR | nDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | .308 → .308 | .282 → .205 | .215 → .200 | 1.000 → .923 | .590 → .526 | .695 → .608 |
| Dense | .923 → .692 | .359 → .359 | .215 → .215 | 1.000 → 1.000 | .962 → .833 | .972 → .876 |
| Hybrid | .923 → .615 | .359 → .333 | .215 → .215 | 1.000 → 1.000 | .962 → .776 | .965 → .833 |
| Graph-augmented | .923 → .615 | .359 → .333 | .215 → .215 | 1.000 → 1.000 | .962 → .776 | .965 → .833 |

The review CSV records original document and section matches alongside the completed passage grades. The scoring script requires a complete pool and uses the existing evaluation agent.

```text
python scripts/score_expanded_relevance.py --review data/evaluation/review/expanded_relevance_dev.csv --baseline data/reports/milestone45-baseline --expanded data/reports/milestone45-successor --output data/reports/expanded_relevance_reviewed.json
```

### Passage competition

The diagnostic JSON contains the ordered top five, sections, and full passages for every retriever and both versions on q001, q011, and q013. These preliminary comparisons describe the leading Hybrid passages and are internal development observations.

- **q001, type 2 symptoms.** Baseline ranks Diabetes Type 2, Diabetes, Diabetes, Diabetes Type 1, Diabetes Type 2. Successor ranks Symptoms of Diabetes, Diabetes Type 2, Symptoms of Diabetes, Diabetes, Type 1 Diabetes. The new leader is relevant but less specific. It lists symptoms shared by types 1 and 2 and continues into type 1 details. The direct reviewed passage stays second.
- **q011, kidney tests.** Baseline ranks Diabetes and kidney disease three times, Microalbumin Creatinine Ratio, Diabetes Tests. Successor ranks Chronic Kidney Disease, Diabetic Kidney Problems, Diabetes and kidney disease twice, Diabetes Tests. The successor leader mentions blood and urine tests generally. The runner-up distinguishes urine protein testing from a blood test for kidney function. The baseline Exams and Tests section is more specific and remains third.
- **q013, kidney damage.** Baseline ranks Diabetes and kidney disease twice, Glipizide and Metformin HCl Tablets, then Diabetes and kidney disease twice. Successor ranks Diabetic Kidney Problems, Chronic Kidney Disease twice, Diabetes Complications, then Diabetes and kidney disease. The new leader directly connects high glucose over time with kidney damage and offers comparable first-pass relevance. The CDC passages provide broader screening and progression context.

### Source distribution and redundancy

Each retriever returned 65 top-five slots. Pair counts use 130 within-query pairs for each retriever. Lexical overlap is token-set Jaccard of at least 0.8.

| Retriever | MedlinePlus | CDC | DailyMed | Same document pairs | High overlap pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 60.0% | 29.2% | 10.8% | 13 | 1 |
| Dense | 60.0% | 26.2% | 13.8% | 33 | 0 |
| Hybrid | 63.1% | 23.1% | 13.8% | 34 | 3 |
| Graph-augmented | 61.5% | 24.6% | 13.8% | 34 | 3 |

MedlinePlus still supplies the majority of results. Repeated documents are more common than near-identical passages under this lexical measure. Exact cosine search and the existing ranking settings were retained.

## Checks

PostgreSQL registered 59 document and 468 chunk memberships, adding 25 documents and 133 chunks. Importing the same release again inserted zero rows. The final live PostgreSQL and Neo4j integration suite passed with 244 Python tests and one skip. All 50 frontend tests passed. Ruff lint, formatting, and Git whitespace checks passed. All three successor artifact hashes matched.

Voyager returned a calibrated 8.40 for the supported metformin-use response. The metformin/A1C relationship query examined fresh BM25, Dense, and graph results and abstained with a null score and `NOT_APPLICABLE`. The calibrated regression fixture deliberately supplies supported background claims and verifies that their raw and calibrated scores remain in the audit. An empty factual response remains unscored.

The answer-relevance gate now checks the resolved query and verified claims with the existing Voyager model. It allows one shared repair attempt and withholds an answer that remains tangential. In that case the user sees an evidence gap and an inapplicable answer score, with claim support retained in the audit. TrustScore still measures evidence support using the frozen formula and calibration. The relevance check adds one provider call on the usual factual path, and its judgment can still vary.

The final PostgreSQL-backed conversation resolved turn 2 to Metformin, switched to A1C on turn 3, and resolved turn 4 to HbA1c. BM25 and Dense each returned fresh results on all four turns. The last answer explained the measurement and its approximately three-month interval with an E citation. It was marked `ANSWER_RELEVANT`.

The live blood-ketone response stated that the test measures blood ketone levels and helps detect elevated ketones in people with diabetes, in the context of diabetic ketoacidosis. It cited E1, was marked `ANSWER_RELEVANT`, and scored 8.39 for evidence support. The regression tests exercise both repair with direct evidence and unscored abstention when only a supported symptom tangent is available. The live metformin/A1C response remained an abstention with a null score. The standalone A1C, C-peptide, type 2 symptoms, and type 2 prevention cases also returned direct cited information in the relevance smoke.
