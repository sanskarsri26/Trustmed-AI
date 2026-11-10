# Reuse Sol corpus vectors

The active checkout now includes the BM25, Dense, Hybrid, encoder, config, JSONL,
and benchmark prerequisites from the verified Milestones 4–12 commit 6524835.
No branch was switched and the model revision, frozen splits, and chunk bytes
were not changed. Saved-vector support extends Dense; Hybrid reuses the same
Dense implementation and BM25 still searches text.

```text
Sol job 841469 -> vectors.npy + metadata.jsonl + manifest.json
                       |
     exact chunk SHA-256 + file hashes + encoder metadata + row IDs
                       |
      question -> query encoder -> Dense search -> optional RRF with BM25
```

The loader rejects corrupted vector/metadata files, incompatible model, pinned
revision or normalization settings, changed corpus bytes, mismatched row IDs,
wrong dimensions, or non-finite/zero vectors. It validates provenance before
loading the query model. The saved mode skips document encoding; it still
encodes queries locally and keeps the exact cosine search in memory.
This is not an approximate index or a change to the RRF algorithm.

The local copy of the three Sol files belongs under
`data/embeddings/expanded-psavjani-841469/` and is ignored by Git.
Install the project embedding extra into an isolated Python environment when
needed. On a deeply nested Windows checkout, use a short environment and cache
path. Point HF_HOME to an existing cache to avoid a new download.

```powershell
$artifacts = 'data/embeddings/expanded-psavjani-841469'
$chunks = 'data/chunks/expanded_chunks.jsonl'
python scripts/search_dense.py --chunks $chunks --embeddings $artifacts --query "What does an A1C test measure?"
python scripts/search_hybrid.py --chunks $chunks --embeddings $artifacts --query "What does an A1C test measure?"
python scripts/compare_saved_embeddings.py --embeddings $artifacts --output data/reports/sol_saved_embedding_comparison_v1.json
```

Omit --embeddings from a search to build the corpus matrix on demand. The
comparison runs both modes against the exact same 13 frozen development
questions, the same query encoder, and the same retrieval settings. It reports
exact ordered agreement at K and over the full available ranking for chunks
and deduplicated documents, along with document metrics and failures. Small
numerical differences across machines can affect near ties; matching top-K
rankings do not imply bit-for-bit equality. This is a reproducibility check,
not a new held-out benchmark or an attempt to tune the model. Validation and
test questions remain unscored.

Local checks: 36 tests passed; isolated integration with the earlier stack:
97 passed. Ruff lint/format and Git whitespace passed. The downloaded vectors
and metadata hashes were matched against Sol stdout before comparison.

## Measured agreement

Sol job 841469 produced a 205 × 768 float32 matrix. The downloaded file hashes
matched the job log. The expanded corpus and v1 development split were unchanged.
Both Dense and Hybrid matched all 13 full chunk rankings and all 13 full
document rankings, including ordered top 1, 3 and 5. All four runs completed
13/13 queries without retrieval failures. No validation/test results were generated.

| Mode | P@1 | R@1 | Observed MRR |
| --- | ---: | ---: | ---: |
| dense_on_demand | 0.9231 | 0.8846 | 0.9615 |
| dense_saved | 0.9231 | 0.8846 | 0.9615 |
| hybrid_on_demand | 0.9231 | 0.8846 | 0.9615 |
| hybrid_saved | 0.9231 | 0.8846 | 0.9615 |

Expanded-corpus judgments still reflect the legacy development annotations.
These scores verify parity between indexing modes; they do not compare
quality against the earlier five-document corpus.

Machine-readable results: `data/reports/sol_saved_embedding_comparison_v1.json` (ignored).
