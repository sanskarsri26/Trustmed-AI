# Authoritative corpus expansion and development retrieval

Branch `feature/milestones-43-45` is based on `7d72086`, which includes the initial TrustScore calibration and the browser memory fix.

## Corpus and storage

| | Baseline | Expanded |
| --- | ---: | ---: |
| MedlinePlus documents | 8 | 21 |
| CDC documents | 3 | 11 |
| DailyMed documents | 2 | 2 |
| Total documents | 13 | 34 |
| Chunks and embedding rows | 205 | 335 |
| Document JSONL bytes | 236,096 | 374,881 |
| Chunk JSONL bytes | 573,706 | 871,339 |
| Vector bytes | 629,888 | 1,029,248 |
| Vector metadata bytes | 67,279 | 110,372 |

The baseline chunk SHA-256 is `7631f689f430cad84d7d8ceea4eb036795c618d07f733055697c669158f35e05`. The expanded chunk SHA-256 is `47615cf35ef2aa6264c5eed1e3f5896b1da48dd3f9c39b712d7b3fa232728366`. The baseline artifact is `expanded-psavjani-841469`. The new artifact is `data/embeddings/authoritative_v2`.

Discovery uses a sorted, deduplicated manifest of explicitly chosen diabetes URLs and DailyMed SET IDs. The run recorded 21 new documents and 11 unavailable candidates. DailyMed returned an HTTP 302 for its robots file, so both baseline labels were retained and no new labels were fetched. The CDC and MedlinePlus unavailable candidates returned HTTP 404. The expanded set adds coverage for C-peptide, ketones, gestational diabetes, and several complications. The run yielded 34 documents against the initial target of 100–300.

MedlinePlus collection is scoped to health topic summaries and medical test information. CDC pages use the diabetes section. DailyMed fetches structured drug labels by SET ID. [MedlinePlus content use](https://medlineplus.gov/about/using/usingcontent/) · [CDC access rules](https://www.cdc.gov/robots.txt) · [DailyMed web services](https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm)

The CPU run reused all 205 old vectors, computed 130, and removed zero. The encoder is `sentence-transformers/multi-qa-mpnet-base-cos-v1` at revision `d51b22a1dfa8184e9258074e56e2875e50612dca`, with normalized 768-dimensional float32 vectors. The PostgreSQL release `authoritative-v2-clean` has 34 document memberships and 335 chunk memberships. The first import added 21 canonical documents and 130 chunks. The second import inserted zero rows.

## Retrieval results

Scores use 13 frozen development questions. Each cell gives baseline → expanded. The existing judgments identify relevant baseline documents and sections. New documents still need independent relevance judgments, so the table measures retention of previously judged evidence.

| Retriever | P@1 | P@5 | Recall@5 | nDCG@5 | Observed MRR | Median ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | .308 → .231 | .215 → .200 | 1.000 → .923 | .695 → .609 | .590 → .515 | 6.0 → 16.9 | 9.8 → 29.0 |
| Dense | .923 → .769 | .215 → .215 | 1.000 → 1.000 | .972 → .915 | .962 → .885 | 41.4 → 41.6 | 16,391.6 → 560.9 |
| Hybrid | .923 → .692 | .215 → .215 | 1.000 → 1.000 | .965 → .870 | .962 → .833 | 48.8 → 69.6 | 87.2 → 86.7 |
| Graph-augmented RRF | .923 → .692 | .215 → .215 | 1.000 → 1.000 | .965 → .870 | .962 → .833 | 51.1 → 49.4 | 266.6 → 106.5 |

The timings use benchmark retrieval depth and include lazy model startup. With 13 measurements, nearest-rank p95 is the maximum. The baseline Dense p95 includes a cold model load. The graph comparison uses the existing verified graph and excludes results outside each corpus.

Dense retained the strongest first-result metrics on the expanded set. Dense, Hybrid, and Graph-augmented retrieval preserved judged Recall@5. Graph fusion produced the same aggregate scores as Hybrid on the expanded set. MedlinePlus accounted for 47–52 of the 65 top-five chunk slots per retriever, compared with 49–55 on the baseline.

The expanded Hybrid run moved a general CDC symptom page ahead of the reviewed type 2 diabetes page on q001. On q011 and q013, a new MedlinePlus kidney page displaced the reviewed kidney page. These are cases of competing topics or overlapping sources. Independent passage judgments will show whether those substitutions help or hurt the answers. Keep the baseline as the default until that review. The frozen calibration is used as-is. Corpus expansion can change evidence-factor distributions.

## Live validation

Eight Voyager requests completed through the expanded retrieval and generation pipeline. Metformin use, side effects, type 2 diabetes symptoms, and the lactic acidosis warning returned cited claims. The new C-peptide topic also returned cited claims. PostgreSQL-backed memory resolved the second turn to Metformin, switched the active topic to A1C on turn 3, and resolved the fourth turn to HbA1c. The fourth answer gave a general monitoring description and omitted the averaging interval.

The metformin/A1C relationship question abstained as expected, but its response object still carried a calibrated score of 8.38 from three individually supported claims. That score should be investigated as an answer-level presentation issue before adopting the expanded release. The TrustScore formula and calibration were left intact.

Python validation passed with 241 tests and one skip, including the live PostgreSQL and Neo4j integrations. All 50 frontend tests passed. Ruff lint, format, Git whitespace, and the Sol batch script syntax checks passed.

## Run it

Run from the repository root with the project Python environment active. Fill in the paths to the existing **cleaned** baseline documents, baseline chunks, and baseline embedding directory.

```text
python scripts/build_authoritative_snapshot.py --config configs/authoritative_v2.yaml --max-documents 35 --dry-run
python scripts/build_authoritative_snapshot.py --config configs/authoritative_v2.yaml --max-documents 35 --previous-documents PATH_TO_CLEANED_BASELINE --output data/corpus/authoritative_v2_next
python scripts/generate_embeddings.py --chunks data/corpus/authoritative_v2_next/chunks.jsonl --output data/embeddings/authoritative_v2_next --previous-chunks PATH_TO_BASELINE_CHUNKS --previous-embeddings PATH_TO_BASELINE_EMBEDDINGS --dry-run
```

Remove `--dry-run` to generate locally. On Sol, transfer the snapshot and verified baseline files, make the repository available at `CODE`, and run the following with paths visible from the compute node. The job expects the pinned model in the Hugging Face cache and an existing `trustmed-embed` environment. The batch script was prepared for CPU execution. No new Sol job was submitted.

```bash
sbatch --account=class_cse57382398fall2026 CODE/hpc/sol_incremental_embeddings.slurm CODE CHUNKS OUTPUT PREVIOUS_CHUNKS PREVIOUS_EMBEDDINGS
```

After validation, register the release with `scripts/import_authoritative_snapshot.py --snapshot SNAPSHOT --embeddings EMBEDDINGS --release-id RELEASE_ID`. To try the artifact without changing the default, give `--chunks` and `--embeddings` to `scripts/run_query_pipeline.py`. Add `--generate --provider voyager --calibration PATH_TO_FROZEN_CALIBRATION` for a scored answer and `--with-graph` to enable graph evidence.

## Why this is versioned

More documents can cover previously missing questions. Similar pages also compete for the first few positions, which is why we compare both corpora on the same questions. BM25 rewards exact matches such as a drug name or test abbreviation, while Dense compares meaning and RRF combines rankings. Exact cosine search remains practical at this corpus size.

An embedding is a numeric representation of a chunk. The same chunk text and pinned encoder allow the old vector to be copied. New or changed chunks get new vectors. Chunk-file hashes bind each vector set to its exact source files, and each metadata row must point to the chunk represented by the vector in the same row. Separate artifact versions make previous results reproducible and let the team switch back. Patient-experience vectors stay in their own retrieval lane because anecdotal evidence has a different role.
