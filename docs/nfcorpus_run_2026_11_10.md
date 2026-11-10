# NFCorpus test run — 2026-11-10

The checksum-verified BEIR NFCorpus archive supplied 3,633 documents and 323
test queries with 12,334 positive graded relevance judgments. The repo's
chunker produced 4,153 chunks. BM25, dense, and RRF hybrid each returned a
prediction for all 323 questions. The dense model was the configured
`sentence-transformers/multi-qa-mpnet-base-cos-v1` at pinned revision
`d51b22a1dfa8184e9258074e56e2875e50612dca` on CPU.

| Test metric | BM25 | Dense | Hybrid |
| --- | ---: | ---: | ---: |
| Precision@1 | 0.4272 | 0.4489 | **0.4799** |
| nDCG@10 | 0.3071 | 0.3218 | **0.3452** |
| MAP@100 | 0.1474 | 0.1507 | **0.1735** |
| Recall@100 | 0.2361 | 0.2977 | **0.3107** |

The paired hybrid-minus-dense nDCG@10 difference was 0.0234 with a seeded
question-level bootstrap 95% interval of [0.0094, 0.0394]. The corresponding
hybrid-minus-BM25 difference was 0.0382 [0.0264, 0.0501]. These are estimates
for this test set and protocol, not claims about clinical answer quality.

No relevant document appeared in the top ten for 101 BM25 queries, 94 dense
queries, and 92 hybrid queries. All 969 retrieval calls succeeded. The refined
leakage preflight returned eight REVIEW findings and zero FAIL findings. Manual
inspection showed overlaps with ordinary article titles or topic names, such as
“Are Organic Foods Safer?” and “Iowa Women’s Health Study”; no answer-key
record was identified. The preflight cannot rule out other contamination.

Generated files are local and ignored by Git:

- `data/benchmarks/nfcorpus_test/`: converted corpus, chunks, canonical test
  questions, and manifest.
- `data/reports/nfcorpus_2026_11_10_final/`: predictions, per-query diagnostics,
  complete score report, input hashes, and paired intervals.

The final report was rescored from saved predictions after refining the leakage
diagnostic. It retains the original model revision and prediction fingerprint.
Index build time for this run was not captured; new direct runs record it
separately from per-query latency. The run uses first-chunk document ranking
and a 1,000-chunk candidate depth, so it is a TrustMed retrieval experiment on
NFCorpus rather than a standard whole-document BEIR leaderboard submission.
See [nfcorpus_benchmark.md](nfcorpus_benchmark.md) for commands and limits.
