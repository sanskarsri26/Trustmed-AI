# Frontend integration

## Live Voyager demo

Start `python -m scripts.serve_voyager_chat --chunks PATH --embeddings PATH` with the
existing PostgreSQL and Voyager environment variables loaded in the server shell.
Start Vite from `frontend` and open `/consumer.html`. Live Voyager is the consumer
page default. The adapter runs BM25 and Dense, and adds the existing Neo4j graph
retriever to fused plans when Neo4j is configured. Graph passages are checked
against PostgreSQL. Known Neo4j connection failures leave BM25 and Dense
available. The server logs candidate counts and branch status separately, so a
completed graph search with zero hits is distinguishable from an outage.

Experiential questions can search the separate PostgreSQL experience tables using
BM25. Supply both `--experience-chunks` and `--experience-embeddings` to add
experience Dense and RRF. An unreadable or mismatched snapshot falls back to
experience BM25. The browser displays verified anecdotes as P citations alongside
their own source passages. Clinical claims use E citations and only the clinical
claims contribute to TrustScore.

The adapter shows the current calibration status and accepts
the latest user question and an optional conversation ID. The browser reuses the ID
returned with each live answer. PostgreSQL stores the conversation using migration
`0004_conversation`. New chat starts a separate session.
The Ollama server described below is the legacy prototype.

The browser interface connects to the local chat service. Separate retrieval and
knowledge-graph workflows are described below so that the interface can distinguish
current behavior from the full proposed system.

## Legacy Ollama prototype

| Capability | Current implementation | Frontend implication |
| --- | --- | --- |
| Conversational answers | `src/trustmed/local_chat.py` uses file-backed BM25 or Hybrid retrieval and local Ollama generation. | An actual streaming chat adapter can connect to the loopback API. |
| Evidence | The chat stream sends passage identifiers, document/chunk IDs, title, URL, exact text and optional section title. | Link `[S1]` references to their source passages. Retrieval alone does not verify a generated claim. |
| Query understanding | `orchestration/understanding.py` resolves curated aliases and recognizes drug, clinical, lab, mixed or unknown intent. | Topic choices can help users formulate questions. They must not imply completed specialist execution. |
| Retrieval orchestration | `orchestration/pipeline.py` runs understanding, routing, retrieval, aggregation and specialist evidence analysis through LangGraph. | Specialist responses and execution traces belong to this separate query CLI, not the chat endpoint. |
| Knowledge graph | `knowledge_graph/` and `retrieval/graph.py` support exact-span claims, PostgreSQL provenance and one-hop Neo4j retrieval. | A future graph viewer can expose supported relations; the chat API currently does not return graph results. |
| Persistence | PostgreSQL repositories preserve immutable corpus/evaluation snapshots and external vector registrations. | This is research-data persistence, not saved user conversations or patient records. |
| TrustScore | The grounded pipeline returns `trust_score` with `score_0_10` and a calibration status. The loopback chat endpoint does not emit it. | The end-user meter can display a calibrated 0–10 score. Absent and pending scores stay unscored. |
| Specialist evidence analysis | Drug, Clinical and Lab specialists select shared evidence and return source quotations or stored relationship observations in the separate query pipeline. | The specialists are not connected to `/chat`; their observations do not independently validate medical claims. |
| Grounded generation and verification | The separate grounded pipeline generates, verifies and optionally repairs claims, then scores evidence support. | This path is not connected to the loopback chat service. Citation presence in that service does not establish verified claim support. |

The curated demonstration vocabulary centers on diabetes, metformin, A1C and
related findings/labs. Bare insulin intentionally remains unresolved because it
can refer to a hormone or medication. The sources configured for ingestion are
MedlinePlus, CDC and DailyMed.

## Chat API contract

Start command: `python scripts/serve_local_chat.py`. Defaults: loopback
`127.0.0.1:8765`, Ollama at `127.0.0.1:11434`, model `qwen2.5:1.5b`, Hybrid
retrieval and `data/chunks/expanded_chunks.jsonl`.

- `GET /health` returns `{"ok": true}` only when the configured model is listed
  by Ollama. It is not an end-to-end generation or clinical-quality check.
- `GET /config` exposes model/retrieval configuration and provenance.
- `POST /chat` accepts `messages` with user/assistant roles and optional
  `max_tokens` (default 192; range 1–256). The last message must be a user
  question. There are at most 20 messages, 12,000 characters per message,
  24,000 characters across the conversation, and 65,536 request bytes.
- The response is NDJSON: one `evidence` event, `token` events, then a `done`
  event with answer, evidence, token usage, timing and stop reason. A generation
  failure can produce an `error` event instead. An interrupted connection is not
  a completed answer.

The API rejects browser POST origins from a different port. Development must
use a same-origin proxy and remove or rewrite the forwarded Origin header to
the API's allowed origin. The frontend adapter uses `/api/chat` and
`/api/health`; the proxy removes `/api` when forwarding. Do not loosen the
backend's origin checks to make the prototype work.

Generation is serialized. Evidence can arrive while generation is still queued;
show evidence retrieval separately from answer generation. The server stores
no conversation history, authenticates no user and exposes no RBAC or patient
record tools. Browser cancellation stops receiving the answer; the server has
no explicit generation-cancellation endpoint.

## Scope of the prototype

This checkout does not contain the ignored raw/cleaned/chunk/vector artifacts
needed for the default live startup. Ollama, its model and a source snapshot
must be prepared separately. Example conversations should be visibly labeled
and kept separate from live requests; connection failures must never silently
turn into fabricated live results.

The richer `EvidenceItem` schema includes source type, source name and dates,
but `local_chat.py` does not emit those fields. The current frontend can show
source title/domain, section and passage. Authority classifications, freshness,
retrieval ranking scores, conflicts, source diversity and TrustScore need
explicit API support before they can be shown as measured values.

Historical reports describe different datasets and milestones. For example,
the 120-question Drug/Clinical/Lab retrieval pilot's route strata are not
routing accuracy, and NFCorpus ranking metrics are not answer correctness.
The local chat reports document a separate exploratory Qwen baseline with
observed errors. Keep such results in research context, with their original
dataset, denominator and limitations, rather than as product success badges.
