# TrustMedAI

An evidence-based conversational medical information retrieval research project for
CSE 573 Semantic Web Mining. Diabetes is the initial domain; the shared ontology is
general medical.

## Current status

Implemented: Python 3.11+ src-layout scaffold, shared Pydantic v2 contracts, small
configurable MedlinePlus ingestion, medical-aware chunking, a BM25 baseline, and a
deterministic development retrieval evaluation. Dense retrieval, embeddings, knowledge
graphs, agents, LLM answer generation, and TrustScore computation are not implemented.
Exactly three future specialist agents remain planned: Drug, Clinical, and Lab.

## Architecture principles

- Exactly three future specialist agents: Drug, Clinical, Lab.
- Patient experience is an evidence type, never a separate agent, and remains distinct
  from authoritative medical evidence.
- One shared general medical ontology supports all components.
- Documents, future chunks, claims, and evidence retain provenance and citation links.
- TrustScore will express evidence strength, not the probability an answer is correct.

## Windows PowerShell setup

Run from the repository root with Python 3.11 or newer:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest --basetemp "$env:TEMP\trustmed-pytest-$([guid]::NewGuid().ToString('N'))"
python -m ruff check .
python -m ruff format --check .
```

If activation is restricted, use `.\.venv\Scripts\python.exe` in place of `python`.
The example uses an installed Python 3.13; select another installed 3.11+ version if needed.
`.env.example` documents that no secrets are needed; `.env` and generated data are ignored.
Small saved HTML fixtures remain source controlled.

## MedlinePlus ingestion

`configs/sources.yaml` holds a small explicitly configured diabetes URL list under
`sources.medlineplus.urls` (HTTPS on medlineplus.gov). No discovery or whole-site
crawl occurs. Configuration supports enabled, source_type, timeout in seconds, and
inter-request delay in seconds. Source type must be authoritative_medical.

```powershell
python scripts/ingest_medlineplus.py --config configs/sources.yaml
python scripts/ingest_medlineplus.py --config configs/sources.yaml --limit 3 --timeout 20 --output data/raw/medlineplus_documents.jsonl
```

Paths are relative to the working directory. Each run overwrites its output JSONL;
empty or disabled configuration leaves output untouched. Individual fetch failures,
redirects, and empty/unsupported pages are logged and skipped; there are no retries.
An all-failed nonempty batch produces an empty output file, so review logs and count.
The custom User-Agent and default one-second delay keep requests polite.

Extraction prefers the topic summary, then article/main content containers, strips
navigation where practical, and normalizes whitespace. Unsupported layouts are skipped.
Original URLs, UTC retrieval timestamps, source type, and SHA-256 text hashes are kept;
URL-derived IDs stay stable across content changes. Publication dates remain unknown
rather than inferred. Topic-summary extraction does not attempt a complete site archive.
Tests use saved HTML and mocked HTTP and require no live internet.

Future GPU-heavy embeddings, biomedical inference, clustering, and evaluation sweeps
will run on ASU HPC via Slurm. Current work is local/CPU; see `hpc/README.md` for the
intentionally incomplete job templates.


## Local chunking, BM25, and development evaluation

Current data flow:

```text
MedlinePlus URL -> Document -> Chunk[] -> BM25 index -> user query -> RetrievalResult[]
```

Run these from the repository root after editable installation:

```powershell
python scripts/chunk_documents.py --input data/raw/medlineplus_documents.jsonl --output data/chunks/medlineplus_chunks.jsonl --config configs/retrieval.yaml
python scripts/build_bm25.py --chunks data/chunks/medlineplus_chunks.jsonl
python scripts/search_bm25.py --chunks data/chunks/medlineplus_chunks.jsonl --query "What are symptoms of type 2 diabetes?" --top-k 5
python scripts/evaluate_bm25.py --chunks data/chunks/medlineplus_chunks.jsonl --questions data/eval/dev_retrieval_questions.jsonl --top-k 5 --show-failures
```

The optional build command validates chunks and builds an ephemeral index; it saves no
index artifact. Search and evaluation rebuild the tiny index in memory. All four CLIs
accept `--config configs/retrieval.yaml`. Chunking also accepts a positive `--limit`;
input and output must be different paths. JSONL validation errors identify the line.
Chunk output is overwritten, so use another output path when comparing configurations.

Chunking defaults to target/max/min sizes of 220/300/40 words with up to 40 overlap
words. Documents at or below the maximum stay whole. Longer documents use conservative
question headings, short standalone title lines, common medical heading hints, and
uppercase subheadings. Small neighboring sections may be combined without moving their
headings. Oversized sections pack whole sentences, repeat their heading, and overlap
only complete trailing sentences within the same section and available size budget.
Overlap is a cap rather than a guarantee: a sentence longer than its budget is omitted
from overlap. Small final groups are merged or rebalanced where size permits. An
indivisible oversized sentence is retained intact and flagged in metadata; there is no
arbitrary character slicing. The sentence splitter is heuristic, not a biomedical NLP
model. Stored wording, case, qualifiers, units, and numbers are retained.

Chunk IDs hash document ID, ordinal, and normalized text hash. Chunk metadata includes
section labels, counts, algorithm version, configuration, text hash, and parent content
hash, alongside copied document metadata. Schema provenance fields are copied unchanged.
Merged short sections have combined labels; unheaded chunks use null section titles.

BM25 uses Okapi term-frequency/length normalization (k1=1.5, b=0.75) and positive IDF
`log(1 + (N - df + 0.5)/(df + 0.5))`. Query terms are unique. Tokens use Unicode NFKC,
configurable lowercase and optional minimal stopwords (off by default), retaining
alphanumeric terms and decimal/slash measurements such as A1C, 6.5, and 130/80.
Passages are never token-normalized in storage. Only positive-scoring chunks are
returned; unknown or empty queries can return no results. Ties sort by chunk ID.
Retrieval results contain the original query, rank, score, section metadata, and a
citable EvidenceItem copied from the source chunk. Preview text is capped at 240
characters and unsupported legacy Windows console characters are escaped.

The source-controlled 13-question JSONL file is a manually specified development set,
not a benchmark or a clinical validation set. Judgments follow the requested five
article titles and were fixed before retrieval runs. Section hints are descriptive and
not required for credit. Title comparisons ignore case and repeated whitespace.
Evaluation retrieves all matching chunks and ranks unique document titles by their
first chunk occurrence. K counts unique documents, whereas the search CLI shows chunk
ranks and can return several chunks from one document. Duplicate titles would be
indistinguishable in this small title-based judgment scheme.

Precision@K is relevant unique documents divided by K (including unfilled slots);
Recall@K divides by the number of judged relevant documents. MRR averages the reciprocal
rank of the first relevant document over the full document ranking, with zero for no
match. Scores are macro-averaged over questions. Missing judged corpus titles, duplicate
question IDs, and empty evaluation sets are errors. With only five documents, Recall@5
is an easy ceiling and must not be treated as evidence of section-level precision.

The current five-document run produces 37 chunks: average 133.70 words, minimum 42,
maximum 248. A1C remains a single chunk. Fixed-set document-level metrics are:

| Metric | @1 | @3 | @5 |
| --- | --- | --- | --- |
| Precision | 0.6923 | 0.3590 | 0.2154 |
| Recall | 0.6538 | 1.0000 | 1.0000 |

MRR is 0.8462. The A1C measurement query ranks the diabetes diagnosis section first and
A1C second. A kidney-test query ranks broad content above the specific testing section.
The raw drug and encyclopedia documents retain some navigation, table-of-contents,
reference, and encoding artifacts; these can attract lexical matches. This milestone
does not silently delete or repair source content. No questions or relevance labels
were changed to improve these results. Generated chunks and raw corpus data remain
ignored; small fixtures and development questions are source controlled.

A recommended next milestone is a separate dense-retrieval baseline compared against
this fixed BM25 baseline, after reviewing the observed extraction artifacts and adding
section-level judgments. That work has not been started.
