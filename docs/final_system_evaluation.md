# Final system evaluation

## Scope and configuration

The run used the pinned [demo configuration](../configs/final_demo.json), a 13-document, 205-chunk authoritative corpus, saved Sol embeddings, and ASU Voyager Qwen for generation and verification. The observed Voyager response model was `qwen3-30b-a3b-instruct-2507`. The retrieval configuration fingerprint was `e05d449e136793cc226be69bf6d3d295a8b00e094dab57477e1f754e57df82e7`. Reviewed claim-support labels were unavailable. Calibration was not fit, and the held-out test split was not scored.

## Completed engineering verification

### Development retrieval ablation

The existing evaluation agent scored 13 curated v2 development questions with legacy judgments. Every variant used five ranked chunks before document deduplication. RRF fused up to 20 candidates per component with k=60.

| Variant | Precision@5 | Recall@5 | Observed MRR | nDCG@5 |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 0.200 | 0.923 | 0.571 | 0.662 |
| Dense | 0.215 | 1.000 | 0.962 | 0.972 |
| BM25 + Dense | 0.215 | 1.000 | 0.962 | 0.965 |
| BM25 + Dense + Graph | 0.215 | 1.000 | 0.962 | 0.965 |

Dense improved the observed ranking metrics over BM25 on this set. Fusion and graph augmentation did not improve the reported aggregates over Dense. Full-system observations below use a separate engineering question set and are not an additional retrieval metric row.

### Live smoke / system observations

Five fixed engineering questions exercised the fused pipeline, specialists, Voyager, verification and TrustScore. The verifier marked 14 observed claim decisions as supported. Five E citations were published across the four factual answers, and the metformin/A1C question returned an evidence-gap response. No invalid clinical claim citation IDs were observed. These are model and pipeline observations, not independent support judgments.

Median pipeline time was 10.2 seconds. Voyager used 4,860 generation tokens and 6,987 verification tokens. Raw claim scores were available, and all five audits reported `CALIBRATION_PENDING`. Independently reviewed routing, claim support, abstention, memory and experience labels are still needed for final metrics. The memory and experience regressions are covered by existing engineering tests and their earlier live smokes.

Local machine-readable reports are `data/reports/final_retrieval_ablation.json` and `data/reports/final_system_evaluation.json`. Use `python -m scripts.evaluate_release audit --predictions AUDIT.jsonl --output REPORT.json` to summarize fresh pipeline audits. Keep the reports local when they contain conversation or evidence text.

### Implementation regressions

The Python and frontend suites cover the 0–10 score contract, retrieval, verification, and safety behavior. PostgreSQL and Neo4j integration checks and the startup health probe passed.

## Pending human review

An initial local calibration was subsequently fitted on 43 development claims (36 supported, 7 unsupported). Its calibrated claim-support values span 0.782–0.842 on those rows. This small, support-heavy set limits score spread. Refit when independently reviewed development labels or a larger, more balanced development set becomes available. The earlier smoke measurements above predate this fit.

Final TrustScore calibration, held-out claim support, routing accuracy, abstention quality, memory accuracy, patient-experience grounding and generalization, and final validation/test metrics await reviewed labels. See the [labeling guide](trustscore_labeling_guide.md). The frozen development claim packet is the calibration input. The other packets serve separate evaluation dimensions.

## Demo

Use the [README startup command](../README.md#verified-pipeline-demo) to probe PostgreSQL, the embedding artifact, Voyager and optionally Neo4j without inference. If Neo4j is unavailable, fused mode can continue using BM25 and Dense with a warning. An explicit `--mode bm25` can use the authoritative chunk file when saved embeddings are missing. PostgreSQL and generation failures produce structured CLI errors. The existing local-chat HTTP server remains a separate prototype with its existing contract.

Try the metformin, type 2 diabetes symptoms, A1C, and metformin/A1C queries. For memory, start a generated metformin query with `--new-conversation` and follow up with “What are its side effects?” using the returned ID. For ambiguity, start a new conversation with “Compare metformin and insulin” and repeat the follow-up. For the experience lane, import the synthetic fixture as described in [experience ingestion](patient_experience_ingestion.md) and enable `--with-experiences`.
