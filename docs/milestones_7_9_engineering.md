# Report A — Milestones 7–9 engineering results

Measured on local Windows CPU, 22 October 2026. Scope stops at cleanup, independent
dense retrieval, and comparison. No branch, commit, push, hybrid fusion, generation,
agents, graph, terminology integration, or TrustScore logic was added.

## Changes

**Added:**

- `src/trustmed/preprocessing/text_cleanup.py`
- `src/trustmed/retrieval/dense.py` and `embeddings.py`
- `src/trustmed/evaluation/retrieval_comparison.py`
- `scripts/clean_documents.py`, `search_dense.py`, and `compare_retrievers.py`
- `tests/test_text_cleanup.py`, `test_dense.py`, and `test_retrieval_comparison.py`
- These two reports under `docs/`.

**Modified:** `.gitignore`, `README.md`, `configs/retrieval.yaml`, `pyproject.toml`,
`hpc/README.md`, `src/trustmed/retrieval/config.py`, and
`src/trustmed/preprocessing/chunking.py` (preserve the original raw hash alongside
the cleaned-parent hash). Existing schemas, BM25 logic, metric conventions, questions,
and judgments were not changed.

**Direct dependencies added:** `sentence-transformers>=5,<6` and `numpy>=1.26,<3`.
PyTorch, Transformers, SciPy, and scikit-learn arrive as Sentence Transformers runtime
dependencies; no service, vector database, or application clustering code was added.

**Cleanup:** explicit known mojibake repairs, NFC, whitespace normalization, anchored
MedlinePlus breadcrumbs/page URLs, a narrowly matched drug pronunciation preamble,
and a duplicated heading-only menu only when its headings recur later. Clinical
content and provenance stay intact. Cleanup metadata records version, original/cleaned
hashes, and applied rules. Raw documents retain their IDs and are never overwritten.

**Dense baseline:** one embedding per chunk, separate `encode_document()`/`encode_query()`
API calls, exact in-memory cosine search, stable chunk-ID ties, and existing
`RetrievalResult`/`EvidenceItem` output. CPU is default; batch size and CPU/CUDA/auto
are configurable. A fake injected encoder keeps unit tests offline. Model weights are
cached locally, but embedding matrices are not persisted.

## Corpus and model

| Document | Raw words | Cleaned words | Cleaned chunks |
| --- | ---: | ---: | ---: |
| Diabetes Type 2 | 755 | 755 | 7 |
| Diabetes | 978 | 978 | 7 |
| A1C | 197 | 197 | 1 |
| Metformin | 1943 | 1848 | 11 |
| Diabetes and kidney disease | 1053 | 1036 | 9 |
| Total | 4926 | 4814 | 35 |

Two documents changed. Cleaned text contains 29,329 characters. Chunk word counts:
**average 138.14, minimum 42, maximum 248**. Raw corpus: 37 chunks; cleaned corpus: 35.
A1C remains whole. Metformin remains split, including its important-warning sections.

Model: [`sentence-transformers/multi-qa-mpnet-base-cos-v1`](https://huggingface.co/sentence-transformers/multi-qa-mpnet-base-cos-v1),
pinned to `d51b22a1dfa8184e9258074e56e2875e50612dca`; 768 dimensions; 512-token model
input limit. Validation used Python 3.13.2, Sentence Transformers 5.7.0, PyTorch 2.14.1,
Transformers 5.20.2, and NumPy 2.5.4. The exact configured revision is recorded even
though this library build does not populate the model config's resolved-commit field.

## Aggregate and per-query results

Both methods consume the same 35 cleaned chunks. K counts unique document titles;
MRR uses the full ranked document list. The raw-versus-cleaned BM25 control produced
identical values for all seven aggregate metrics. Individual lower-ranked chunks can
still change after removing source navigation.

| Metric | BM25 | Dense |
| --- | ---: | ---: |
| Precision@1 | 0.6923 | 1.0000 |
| Precision@3 | 0.3590 | 0.3590 |
| Precision@5 | 0.2154 | 0.2154 |
| Recall@1 | 0.6538 | 0.9615 |
| Recall@3 | 1.0000 | 1.0000 |
| Recall@5 | 1.0000 | 1.0000 |
| MRR | 0.8462 | 1.0000 |

Winner counts by first judged relevant document rank: **Dense 4, BM25 0, Tie 9,
Neither 0**. Dense improves q001 (common symptoms), q002 (causes), q005 (A1C measurement),
and q011 (kidney testing). BM25 wins no query under this rank-based definition; nine
questions tie. This does not imply identical passage order for those nine questions.

| ID | Expected title(s) | BM25 rank | Dense rank | Winner |
| --- | --- | ---: | ---: | --- |
| q001 | Diabetes Type 2 | 2 | 1 | Dense |
| q002 | Diabetes Type 2 | 2 | 1 | Dense |
| q003 | Diabetes | 1 | 1 | Tie |
| q004 | Diabetes Type 2, Diabetes | 1 | 1 | Tie |
| q005 | A1C | 2 | 1 | Dense |
| q006 | A1C | 1 | 1 | Tie |
| q007 | Diabetes Type 2 | 1 | 1 | Tie |
| q008 | Metformin | 1 | 1 | Tie |
| q009 | Metformin | 1 | 1 | Tie |
| q010 | Metformin | 1 | 1 | Tie |
| q011 | Diabetes and kidney disease | 2 | 1 | Dense |
| q012 | Diabetes and kidney disease | 1 | 1 | Tie |
| q013 | Diabetes and kidney disease | 1 | 1 | Tie |

Dense Recall@1 is 0.9615 despite Precision@1=1 because q004 has two judged relevant
titles: the first position can retrieve only one of them. Precision@3 and @5 have low
ceilings when each question judges only one or two documents relevant. Recall@5 is
easy on a five-document corpus. Section hints are not scored.

## Requested manual top-three inspection

These are **chunk ranks**, while metric ranks deduplicate document titles. The manual
symptom question omits “common”; BM25 gets its first result right, while fixed q001
includes “common” and ranks Diabetes before Diabetes Type 2. The kidney manual question
also differs from q011; neither wording was inserted into the scored question set.

**What are symptoms of type 2 diabetes?**

| Rank | BM25 title / section | Dense title / section |
| ---: | --- | --- |
| 1 | Diabetes Type 2 / What are the symptoms of type 2 diabetes? | Diabetes Type 2 / What are the symptoms of type 2 diabetes? |
| 2 | Diabetes / What are the symptoms of diabetes? / How is diabetes diagnosed? | Diabetes / What are the symptoms of diabetes? / How is diabetes diagnosed? |
| 3 | Diabetes / What are the types of diabetes? | Diabetes Type 2 / How is type 2 diabetes diagnosed? |

**What does an A1C test measure?**

| Rank | BM25 title / section | Dense title / section |
| ---: | --- | --- |
| 1 | Diabetes Type 2 / How is type 2 diabetes diagnosed? | A1C / whole article |
| 2 | A1C / whole article | Diabetes Type 2 / How is type 2 diabetes diagnosed? |
| 3 | Metformin / What other information should I know? / Brand names | Diabetes and kidney disease / Exams and Tests |

**What are side effects of metformin?**

| Rank | BM25 title / section | Dense title / section |
| ---: | --- | --- |
| 1 | Metformin / What side effects can this medication cause? | Metformin / What side effects can this medication cause? |
| 2 | Metformin / Other uses for this medicine / What special precautions should I follow? / What special dietary instructions should I follow? | Metformin / IMPORTANT WARNING: |
| 3 | Metformin / IMPORTANT WARNING: | Metformin / Other uses for this medicine / What special precautions should I follow? / What special dietary instructions should I follow? |

**What kidney tests are used for people with diabetes?**

| Rank | BM25 title / section | Dense title / section |
| ---: | --- | --- |
| 1 | A1C / whole article | Diabetes and kidney disease / Exams and Tests |
| 2 | Diabetes Type 2 / What are the treatments for type 2 diabetes? | Diabetes and kidney disease / Support Groups / Outlook (Prognosis) / When to Contact a Medical Professional / Alternative Names / Patient Instructions |
| 3 | Diabetes and kidney disease / Support Groups / Outlook (Prognosis) / When to Contact a Medical Professional / Alternative Names / Patient Instructions | Diabetes Type 2 / How is type 2 diabetes diagnosed? |


The A1C measurement problem improves from document rank 2 to 1. The manual kidney-test
query improves the dedicated kidney article from document rank 3 to 1, and retrieves
its specific “Exams and Tests” chunk first. Fixed q011 improves from document rank 2
to 1. Remaining BM25 failure cases include general Diabetes beating Diabetes Type 2
for q001/q002, and unrelated lower-ranked medication information for the A1C query.

## Validation and reproducibility

- Full offline suite: **62 passed**, using an explicit writable temporary basetemp.
- Ruff check: **passed**. Ruff formatting check: **passed**.
- Git whitespace check: **passed**.
- Real cleanup/chunking, raw-versus-cleaned BM25 control, dense evaluation/comparison,
  all four manual queries, and the standalone dense-search CLI were run.
- The real-model runs used offline mode after a public weight download; query inference
  ran locally. No authentication was required.
- The deeply nested repository `.venv` hit Windows MAX_PATH during PyTorch installation.
  Validation succeeded in `C:/Users/prath/AppData/Local/Temp/tm789-env`; model files are
  under `C:/Users/prath/AppData/Local/Temp/tm789-hf`. These temporary directories may
  need recreating later. The README documents the short-path setup. No global package
  installation or system setting change was needed.

Generated local diagnostics: `data/reports/bm25_dense_comparison.json` and
`data/reports/cleanup_baseline_control.json` (ignored as local outputs). They include
all questions, expected titles, both first relevant ranks, top results, chunk previews,
winners, configuration, versions, and hashes. Question-file SHA-256:
`bf7df363ea9a5d4efa3c79194e2c76c7eef78c7228fdc3e31ae00582253a04f3`.
This matches the hash recorded before implementation. Chunk-file SHA-256:
`6517169bc66a8326b0f6c7d70b3b0ce15f6e3f8362776a60c0f71795e08aeb42`.

## Limits and next milestone

This is a small title-judged development experiment, not a final benchmark or clinical
validation. A relevant title does not guarantee that the selected section supports an
answer. Dense retrieval always finds neighbors in a nonempty corpus, even for unrelated
queries; no abstention threshold was learned. Cleanup covers explicit artifacts rather
than every possible page layout. Some reference/footer content remains. Sentence and
heading detection remain heuristic. The encoder has a finite token limit, and results
can vary slightly across numerical libraries/devices. No latency benchmark is claimed.

**Recommended Milestone 10:** add and evaluate a separately configured BM25+dense
reciprocal-rank-fusion baseline against these independent baselines, keeping the fixed
13 questions and adding separately versioned section-level judgments. Do not replace
the existing judgments or claim broader gains without a larger held-out set. This next
milestone has not been implemented.
