# TrustMedAI

Evaluation additions: [benchmark and metrics guide](docs/evaluation_agent.md) and
[implementation, validation, and delivery record](docs/evaluation_delivery.md).
For a fresh corpus and scored retrieval run, see the
[retrieval benchmark command](docs/run_retrieval_benchmark.md).
For the external held-out biomedical retrieval test, see the
[NFCorpus benchmark guide](docs/nfcorpus_benchmark.md) and
[measured test run](docs/nfcorpus_run_2026_11_10.md).
For the frozen 120-question Drug/Clinical/Lab pilot, see the
[pilot guide](docs/route_pilot_benchmark.md) and [measured proxy run](docs/route_pilot_run_2026_11_10.md).

An evidence-based conversational medical information retrieval research project for
CSE 573 Semantic Web Mining. Diabetes is the initial development domain; a shared
general medical ontology is planned.

## Frontend prototype

The [frontend](frontend/README.md) provides a responsive conversation and evidence
workspace, a source library, and a labeled preview of the proposed pipeline.
An additional end-user chat at `/consumer.html` has inline source links and a
per-response 0-10 TrustScore meter; the research workspace remains at `/`.
Start it with `cd frontend`, `npm ci`, then `npm run dev`. Sample mode works without
the Python API or a downloaded model; local mode connects to the existing chat API.
See the [UX brief](docs/frontend-ux-brief.md) for the intended workflow and scope.

## Current status

TrustMedAI supports bounded ingestion from MedlinePlus, CDC, and DailyMed, followed by
deterministic cleanup and section-aware chunking. BM25, Dense, and RRF Hybrid retrieval
support the frozen development evaluation. The project also includes a checksum-verified
NFCorpus test split with graded relevance metrics, verified reuse of Sol-generated
vectors, and optional PostgreSQL storage.
The 13-question diabetes development set, the 323-query NFCorpus test, and the
120-question Drug/Clinical/Lab pilot have measured retrieval results. The route
pilot's passage relevance review is pending. See the
[proposal-to-repo status audit](docs/project_status.md) for planned components.

## Run the evaluations

**Local chatbot prototype:** a loopback-only Hybrid RAG API now uses Ollama for
answer generation. It is a new research baseline, separate from the planned
Drug/Clinical/Lab architecture. It has no authentication/RBAC or patient records.
Do not use its outputs as validated medical advice. The measured pilot found
fabricated facts and missed the TTFT and accuracy targets; see the
[single-file executed results](docs/local_chat_benchmark_results_2026_11_10.md).

On the Apple Silicon development machine, Ollama was installed through Homebrew
and `qwen2.5:1.5b` downloaded (~986 MB). The model runs locally; no paid inference
API or key is required. To restart after stopping the two processes:

```sh
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NUM_PARALLEL=1 OLLAMA_NO_CLOUD=1 ollama serve
```

In another terminal:

```sh
HF_HUB_OFFLINE=1 .venv/bin/python scripts/serve_local_chat.py
```

The embedding model must already be cached for offline startup. Otherwise omit
`HF_HUB_OFFLINE` for its initial pinned download. Run `ollama pull qwen2.5:1.5b`
if the generation model is absent. The API is bound to `127.0.0.1:8765` only:

```sh
curl http://127.0.0.1:8765/health
curl -N http://127.0.0.1:8765/chat -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"What does an A1C test measure?"}]}'
```

`POST /chat` returns newline-delimited JSON evidence, content chunks and a final
answer/usage/timing event. Pass prior `user`/`assistant` messages to carry a
conversation; the server stores no history. `GET /config` records the model digest,
system-prompt hash and unchanged retrieval configuration. Generation is serialized
to bound memory on the 8 GiB machine; requests queue and queue time counts.
The context window is 4,096 tokens. The optional frontend connects through its local proxy.
The API implements the documented [Ollama chat protocol](https://docs.ollama.com/api/chat).

**Chatbot acceptance benchmarks (30 targets):** the earlier
[readiness report](docs/chatbot_benchmark_results_2026_11_10.md) predates this
prototype and remains a historical unmeasured snapshot. The newer executed report
retains the actual pilot responses, AI reviews, burst-load records and provenance.
Metrics without appropriate evidence remain unmeasured. PostgreSQL is still the
only Compose service; the prototype uses file-backed chunks and its own local API.

```sh
python scripts/run_chatbot_benchmarks.py --output path/to/new-results.md
```

Once captured chatbot outputs and independent reviews exist, pass `--input RUN.json`.
The input JSON schema is embedded in the report. Configure an actual traffic target
and cost budget with `--throughput-target-rps` and `--cost-budget-usd` when agreed.
The scorer reports separate results for each system/dataset/split; use one input run
per combination. It does not generate responses or labels, invent an endpoint, or
unlock the held-out local test. Synthetic scorer unit tests are not chatbot results.

To capture another pilot and short synchronized bursts (use a new output directory):

```sh
.venv/bin/python scripts/benchmark_local_chat.py \
  --output data/reports/local_chat_v1_run_002
```

The tracked `data/eval/local_chat_pilot_v1.json` fixes the 15 prompts and rubrics.
Review the new answers before passing a `reviewed_run.json` into the scorer; do
not transfer old labels to new outputs. `--evidence CAPTURE.json` embeds reviewed
runtime evidence in the final Markdown alongside the input schema and source.
Loads use one request per user at 1, 5, 10, 25, 50 and 100 users and an identical
two-token response; results are cache-sensitive bursts, not sustained capacity.
The original reviewed TrustMedAI test-v1 remains unqueried and unscored.

**Question-batch/concurrency matrix:** use 1, 5 and 10 distinct pilot questions
at 1, 5, 10, 25, 50 and 100 concurrent clients. Each cell sends the larger of
the question count and client count, cycling through the pool, so all questions
are exercised and the selected concurrency can actually be reached. Responses
allow the normal 192 output tokens; this is not the earlier two-token OK burst.

```sh
.venv/bin/python -m scripts.benchmark_question_batches \
  --output data/reports/question_batches_next \
  --report docs/question_batches_next.md
```

Choose fresh output paths. The matrix records actual observed concurrency,
per-request answers and timing/usage, failures, P50/P95 latency, first-content
timing and per-cell throughput. It does not reuse earlier answer-quality labels.
Runs are warm and cache-sensitive; a single burst is not a sustained capacity
test, and client concurrency is not parallel model generation.
The [measured 18-cell comparison](docs/question_batch_results_2026_11_10.md)
retains all 591 request records in one report. All requests completed, but only
6/18 cells met the 8-second P95 response target and 1/18 met the 2-second P95
first-content target. These are performance measurements, not new answer-quality
scores or evidence that the prototype is ready for clinical use.

**Preliminary paper table (all 30 requested rows):**
[full table and auditable evidence](docs/paper_benchmark_results_2026_11_10.md),
with a [LaTeX table export](docs/paper_benchmark_table_2026_11_10.tex).
The supplemental run adds 111 challenge cases, retained setup conversations,
30 scheduled end-to-end probes across 7.5 minutes, and three authentication/role
header probes. It supplements the separate 591-request performance matrix.
Subjective judgments have one AI reviewer, not clinical/human consensus.
Real-user satisfaction and dollar cost remain unavailable; RBAC is absent.
Synthetic task/typo/canary results are explicitly scoped proxies. Keep those
qualifications and sample sizes when citing the table in a paper.

```sh
.venv/bin/python -m scripts.run_supplemental_study \
  --plan data/eval/supplemental_study_v1.json \
  --output data/reports/supplemental_study_next
```

The plan is frozen before generation. Review every new response rather than
reusing labels from this run. The source for `build_paper_benchmark_table.py`
recomputes objective decisions and confidence intervals, binds the reviewer
ledger to answer bytes, checks model/retrieval configuration agreement, and
exports Markdown evidence plus LaTeX. No paper result changes runtime behavior
or modifies the original frozen test release.

Use Python 3.11 or newer from the repository root. On macOS or Linux:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

If `python3.12` is unavailable, use another installed Python 3.11+ interpreter.
The first dense run downloads the pinned model; inference then runs locally.

**Diabetes development set (13 questions; five live MedlinePlus pages):**

```sh
python scripts/ingest_medlineplus.py
python scripts/clean_documents.py
python scripts/chunk_documents.py --input data/cleaned/medlineplus_documents.jsonl
python scripts/run_retrieval_benchmark.py --systems bm25 dense hybrid \
  --output data/reports/retrieval-run-001
```

**External NFCorpus test (323 biomedical article-retrieval queries):**

```sh
python scripts/prepare_nfcorpus.py --download --split test \
  --output data/benchmarks/nfcorpus_test
python scripts/run_nfcorpus_benchmark.py --systems bm25 dense hybrid \
  --output data/reports/nfcorpus-run-001
```

**Frozen Drug/Clinical/Lab pilot (120 questions; 40 development, 80 test):**

```sh
python scripts/prepare_route_pilot.py --output data/benchmarks/route_pilot_v1
python scripts/run_route_pilot.py --output data/reports/route_pilot_v1_run_001
```

This run scores source-linked document ranking and creates two blinded passage
review templates. Human passage scores require two completed review files and
adjudication; see the [pilot review commands](docs/route_pilot_benchmark.md#two-independent-passage-reviews).

NFCorpus preparation needs its academic-use archive and a new output directory.
Once prepared, reuse `data/benchmarks/nfcorpus_test`; each benchmark run needs a
new report directory. Use `--systems bm25` for a lexical run without model
loading. Each report directory contains `report.json` and `predictions.jsonl`;
the NFCorpus run also writes `diagnostics.jsonl`. Generated data and reports
are ignored by Git. See the [development guide](docs/run_retrieval_benchmark.md),
[NFCorpus guide](docs/nfcorpus_benchmark.md), [route pilot guide](docs/route_pilot_benchmark.md),
and [evaluation format and metrics](docs/evaluation_agent.md).

To check code health:

```sh
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
```

## Architecture principles

- Exactly three future specialist agents: Drug, Clinical, Lab.
- Patient experience is an evidence type, never a separate agent, and remains distinct
  from authoritative medical evidence.
- One shared general medical ontology is planned for all components.
- Documents and chunks retain provenance; future claims and evidence should keep
  links to their source passages and citations.
- TrustScore will express evidence strength, not the probability an answer is correct.

## Windows PowerShell setup

Run from the repository root with Python 3.11 or newer:

```powershell
# A short environment path avoids PyTorch's Windows MAX_PATH installation failure.
$trustmedEnv = Join-Path $env:TEMP 'tm789-env'
py -3.13 -m venv $trustmedEnv
& (Join-Path $trustmedEnv 'Scripts\Activate.ps1')
python -m pip install -e ".[dev]"
python -m pytest --basetemp "$env:TEMP\trustmed-pytest-$([guid]::NewGuid().ToString('N'))"
python -m ruff check .
python -m ruff format --check .
```

If activation is restricted, invoke `& (Join-Path $trustmedEnv 'Scripts\python.exe')`
in place of `python`. Python 3.13 is the tested version; select another installed 3.11+
version if needed. The short environment above is temporary and can be recreated.
The repository-local `.venv` used in earlier milestones still supports the lightweight
tests, but installing PyTorch there hit a Windows path-length error; dense validation
uses the short environment. No global packages or system settings were changed.

The first real dense run downloads one public model; subsequent runs reuse its local
weight cache. Inference runs locally. Keep the cache outside this deeply nested
OneDrive checkout, for example:

```powershell
$env:HF_HOME = Join-Path $env:TEMP 'tm789-hf'
```

`dense.cache_dir: null` respects the library cache defaults/`HF_HOME`. An explicit short
cache directory can also be configured. Downloaded weights are not an embedding index.
Ordinary tests inject a fake encoder and never download a model. `.env` and generated
data are ignored; small fixtures and the fixed development questions are tracked.

## MedlinePlus ingestion

`configs/sources.yaml` contains the original five diabetes sources. Add only reviewed URLs
under `sources.medlineplus.urls` (HTTPS on medlineplus.gov). No discovery or whole-site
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

The expanded corpus was embedded on Sol using CPU Slurm jobs.
See [Sol workflow](hpc/README.md) for setup and job details.


## Authoritative expansion and evaluation releases

See [Stage 1 handoff](docs/stage1_corpus_and_evaluation.md) for measured corpus counts,
release review/freeze commands, integration details, and the Sol coordination checkpoint.
Use the manifest-driven ingest to build a separate corpus without overwriting the pilot.
Release preflight and scoring use the benchmark evaluator.

```powershell
python scripts/ingest_corpus.py
python scripts/evaluate_release.py verify
```


## Reuse Sol vectors

See [Saved embedding retrieval](docs/saved_embedding_retrieval.md) for verification,
search commands, and results against the frozen development questions.


## Optional PostgreSQL persistence

See [PostgreSQL setup, import and parity](docs/postgresql_persistence.md) for the
Compose service, Alembic migration, verified backfill, and database-backed retrieval.
File mode and the external Sol vector artifacts remain supported.


## Cleanup, independent retrievers, and comparison

Current data flow:

```text
MedlinePlus URL -> HTTP ingestion -> raw Document
                                      |
                              deterministic cleanup
                                      |
                                cleaned Document
                                      |
                           section-aware Chunk[]
                              /             \
                           BM25        Dense embeddings
                              \             /
                            RetrievalResult[]
                                      |
                    same 13 questions -> metrics + diagnostics
```

Run these from the repository root after editable installation:

```powershell
python scripts/clean_documents.py --input data/raw/medlineplus_documents.jsonl --output data/cleaned/medlineplus_documents.jsonl
python scripts/chunk_documents.py --input data/cleaned/medlineplus_documents.jsonl --output data/chunks/medlineplus_chunks.jsonl --config configs/retrieval.yaml
python scripts/build_bm25.py --chunks data/chunks/medlineplus_chunks.jsonl
python scripts/search_bm25.py --chunks data/chunks/medlineplus_chunks.jsonl --query "What are symptoms of type 2 diabetes?" --top-k 5
python scripts/evaluate_bm25.py --chunks data/chunks/medlineplus_chunks.jsonl --questions data/eval/dev_retrieval_questions.jsonl --top-k 5 --show-failures
# Real-model integration/manual command (downloads weights on first use):
python scripts/search_dense.py --chunks data/chunks/medlineplus_chunks.jsonl --query "What does an A1C test measure?" --top-k 5
python scripts/compare_retrievers.py --chunks data/chunks/medlineplus_chunks.jsonl --questions data/eval/dev_retrieval_questions.jsonl --top-k 5 --output data/reports/bm25_dense_comparison.json
```

The optional build command validates chunks and builds an ephemeral index; it saves no
index artifact. Search and evaluation rebuild the tiny index in memory. The pipeline CLIs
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


## Conservative cleanup and dense model

Cleanup uses NFC and an explicit map of recognizable UTF-8 mojibake (including the
registered trademark and en-dash artifacts), then normalizes whitespace. It removes
anchored MedlinePlus breadcrumb/URL prefixes, a narrow drug title/pronunciation preamble,
and contiguous duplicated heading-only navigation menus only when every menu heading
appears again later in the article. It retains actual warnings, instructions, thresholds,
qualifiers, units, references, and section headings. It does not summarize or paraphrase.
The version is `medlineplus-clean-v1`; `cleanup.enabled: false` bypasses cleanup.

Cleaned documents keep their source IDs, timestamps, title, URL, source type, and metadata.
`content_hash` describes cleaned text; metadata records the original hash, cleaned hash,
cleanup version, and applied rules. Chunks carry both the original raw document hash and
the immediate parent (cleaned) hash. Raw files are never overwritten by the cleanup CLI.
Repeated cleanup is idempotent, including its metadata.

Dense retrieval uses one configured model:
[`sentence-transformers/multi-qa-mpnet-base-cos-v1`](https://huggingface.co/sentence-transformers/multi-qa-mpnet-base-cos-v1).
It produces 768-dimensional semantic-search vectors. Corpus text uses `encode_document()`;
queries use `encode_query()`, following
[Sentence Transformers retrieval guidance](https://www.sbert.net/docs/sentence_transformer/usage/usage.html).
This model does not need distinct query/document prompts; the API boundary remains useful
for future model choices. Batch size defaults to 16 and device to CPU. `cuda` and `auto`
are supported; an explicit unavailable CUDA request is an error. Model revision can be
pinned using `dense.revision`; comparison reports record the resolved revision and runtime
package versions. No remote model code is trusted.

Dense retrieval can build an in-memory matrix from chunk text or load verified Sol vectors.
Query vectors are compared against that matrix using cosine similarity, including when model-side
normalization is disabled. Ties sort by chunk ID. Invalid/zero/non-finite vectors are
errors, and empty corpora or blank queries return no results without downloading a model.
Dense similarity is a ranking score, not a probability or a medical correctness score.
Unlike BM25, dense search returns nearest neighbors even for queries with weak relevance;
there is no relevance threshold calibrated on this tiny set.

## Validation reports

See [Report A: engineering results](docs/milestones_7_9_engineering.md) and
[Report B: beginner-friendly explanation](docs/milestones_7_9_explained.md) for the measured
comparison and manual top-three results. The generated JSON report includes all 13
per-query diagnoses, winner counts, model/configuration details, and corpus/question
hashes. Add repeatable `--inspect-query "..."` flags to compare extra manual queries
without adding them to the scored dataset. Per-query winners use first relevant
*document* rank, with `Neither` when both lack a hit. Top-three previews use *chunk* ranks.

The previous uncleaned baseline had 37 chunks and BM25 P@1 0.6923, P@3 0.3590, P@5
0.2154, R@1 0.6538, R@3/R@5 1.0, and MRR 0.8462. Cleanup is evaluated on regenerated
chunks for both methods, keeping the exact same development questions and judgments.
This remains a five-document development experiment, not evidence of medical safety or
benchmark-level generalization. Versioned section judgments now cover 11 of 13 questions;
independent annotation review is still needed.


## Milestones 10–12: integrated evaluation and hybrid retrieval

The benchmark evaluator is outside the runtime specialist path. BM25, Dense, and
RRF Hybrid remain independent experimental systems. No LLM generation, TrustScore,
or KG is implemented. The local five-document corpus does not need ASU Sol.

```text
MedlinePlus -> raw -> cleanup -> chunks -> BM25 / Dense -> RRF Hybrid
                                      independent outputs -> benchmark evaluator
                                             document + section metrics
                                             coverage + failures + diagnostics
```

```powershell
python scripts/convert_dev_benchmark.py
python scripts/search_hybrid.py --query "What kidney tests are used for people with diabetes?" --top-k 5
python scripts/compare_three.py
```

The original 13 questions remain unchanged. `dev_retrieval_judgments_v2.jsonl` adds
separately versioned section labels. Judgments were chosen from question intent before
running retrieval: disease cause/symptom/prevention/diagnosis headings, drug indication/
side-effect/warning headings, and kidney cause/symptom/test headings. A1C stays unjudged
at section level because it has no section heading. Independent annotation review is
still needed. Combined section labels split on ` / `; section K counts unique
(document title, section title) pairs. Empty section judgments are excluded, with
coverage reported. Document K counts unique document IDs.

Leakage overlap yields visible REVIEW findings and continues. Explicit answer-key or
benchmark contamination aborts with FAIL. This heuristic does not detect every leak.
Evaluator groups expose `retrieval_views.success_only` and `all_queries`; the latter
counts failed or missing retrieval outputs as zero. Existing `metrics` retain their
eligible-case semantics. RRF defaults: k=60, candidate_k=20; candidate depth grows above
requested output size when possible, capped to corpus size. Equal fusion scores sort
by best base rank, then chunk ID. Model scores are never directly added.


Measured Milestones 10–12 reports: [engineering](docs/milestones_10_12_engineering.md)
and [beginner explanation](docs/milestones_10_12_explained.md). Dense remains strongest;
hybrid improves BM25 but does not beat dense on this fixed development set.

## Biomedical entity extraction and knowledge graph

See the [knowledge graph workflow](docs/knowledge_graph.md) for extraction, terminology lookup, PostgreSQL provenance, and Neo4j inspection.

## Local query pipeline

See the [query pipeline guide](docs/query_pipeline.md) for intent routing, optional graph retrieval, and rank fusion.
# Verified pipeline demo

Start local services with `docker compose up -d`, load your local database and Voyager settings from the variables in `.env.example`, and run `python -m alembic upgrade head`. Import the authoritative corpus before running grounded queries.

```text
python -m scripts.run_query_pipeline --health --chunks data/chunks/expanded_chunks.jsonl --embeddings data/embeddings/expanded-psavjani-841469 --with-graph
python -m scripts.run_query_pipeline --query "What does A1C measure?" --chunks data/chunks/expanded_chunks.jsonl --embeddings data/embeddings/expanded-psavjani-841469 --mode fused --with-graph --generate
```

Use `--new-conversation` to start a demo conversation and reuse its ID with `--conversation-id` on a follow-up. The Evidence TrustScore ranges from 0 to 10 when reviewed calibration is available. Run `python -m pytest` for local tests. See [demo and evaluation notes](docs/final_system_evaluation.md) and [Voyager setup](docs/voyager_qwen_inference.md).

### Comprehensive final evaluation

See [the comprehensive evaluation guide](docs/comprehensive_evaluation.md) for
matched full-system, baseline RAG and base LLM runs; complete failure grids;
reviewed claim/citation/answer metrics; TrustScore diagnostics; and the historical
13-versus-59-document passage comparison. Independent review remains separate
from model verification and internal development judgments.

The [final model-assisted research evaluation](docs/final_research_evaluation.md)
now includes the reserved validation/test pilot, blinded source judgments,
paired intervals and calibration diagnostics. Its [metric export](docs/research/final_metrics_2026_11_14.json)
preserves both the positive support findings and the routing/coverage limitations.

The [routing and TrustScore follow-up](docs/routing_trustscore_followup.md) records
the repaired specialist coverage and a balanced candidate-stage discrimination
challenge, with the original research results preserved.
