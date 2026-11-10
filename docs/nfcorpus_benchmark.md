# Held-out biomedical retrieval benchmark

The repository can evaluate its retrieval systems on the **test split** of the
[BEIR NFCorpus package](https://github.com/beir-cellar/beir/wiki/Datasets-available).
The [NFCorpus owners](https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/)
describe academic use terms and how their relevance links were constructed.
The archive is downloaded locally and verified against BEIR's published MD5
`a89dba18a62ef92f7d323ec890a0d38d`. The source corpus is ignored by Git.

From a Python 3.11+ environment with `pip install -e '.[dev]'`:

```sh
python scripts/prepare_nfcorpus.py \
  --download --split test --output data/benchmarks/nfcorpus_test
python scripts/run_nfcorpus_benchmark.py \
  --systems bm25 dense hybrid --output data/reports/nfcorpus_run_001
```

Preparation preserves all 3,633 source documents, converts them into the repo's
chunk format, and keeps the official test query IDs and positive graded qrels.
The current two-value provenance schema records these scientific articles under
`authoritative_medical`; that field is not a clinical-guideline endorsement and
is not scored in this benchmark.
The archive checksum, data counts, source URL, and chunking configuration hash
are saved in `manifest.json`. Test qrels are passed only to the offline scorer;
retriever adapters receive question text. The runner checks corpus, chunk, and
qrel identities before scoring and records input hashes and model settings.

Scores use unique document IDs, ordered by each document's first matching chunk.
The run reports precision, recall, hit rate, MAP, and graded nDCG at 1, 3, 5,
10, and 100, plus observed reciprocal rank. At most 1,000 chunks per query are
ranked by default; `--max-chunks` changes that depth. Evidence passages are not
duplicated in this retrieval-only output. A retrieved document ID remains in
`predictions.jsonl`, and the full source documents remain in the prepared data.
`diagnostics.jsonl` joins each question with its first relevant rank, top ten
document IDs, and nDCG@10 for error review.
The report includes all-query and successful-query views, coverage, failures,
per-question scores, paired system differences with bootstrap intervals,
fingerprints, runtime versions, and index build time. Per-query latency excludes
index construction and model loading; compare both timing fields for cost.

This experiment evaluates biomedical **article retrieval**. NFCorpus questions
come from nutrition-oriented consumer content and its relevance judgments are
derived from source links; they are not independent clinical correctness labels.
The use of chunk retrieval and first-chunk document ranking differs from a
standard whole-document BEIR submission. Do not compare its numbers to a BEIR
leaderboard as though the protocols were identical. Medical answer quality,
citation support, abstention, and TrustScore require answer outputs and separate
reviews; this dataset alone cannot measure them.

The five-document diabetes experiment remains available in
[run_retrieval_benchmark.md](run_retrieval_benchmark.md). It is a development
diagnostic. NFCorpus `test` is the held-out external retrieval evaluation.
