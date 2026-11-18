# TrustMedAI

**Evidence-Grounded Conversational Medical Question Answering with Hybrid Retrieval, Multi-Agent Orchestration, and Trust Scoring**

Arizona State University · CSE 573 — Semantic Web Mining · Fall 2026 · Group 1

TrustMedAI is a conversational research application that connects medical answers to inspectable source passages. It combines authoritative diabetes information, lexical and semantic retrieval, a biomedical knowledge graph, three specialist roles, and claim verification. A separate patient-experience pipeline presents reviewed Druglib observations with their own citations.

[GitHub repository](https://github.com/sanskarsri26/Trustmed-AI) · [Live course demo](https://trustmedai-qpy3yctwi-prathamsavjanis-projects.vercel.app)

The course demo is temporarily available for the presentation. Availability depends on the backend, databases and institutional inference service.

TrustMedAI is an academic research prototype. Use its answers as general information and consult a qualified healthcare professional for diagnosis or treatment decisions.

## Contents

- [Overview and features](#overview-and-features)
- [System architecture](#system-architecture)
- [Technologies and datasets](#technologies-and-datasets)
- [Retrieval and multi-agent orchestration](#retrieval-and-multi-agent-orchestration)
- [Evidence verification and TrustScore](#evidence-verification-and-trustscore)
- [Real Druglib patient experiences](#real-druglib-patient-experiences)
- [Conversational memory](#conversational-memory)
- [Application Screenshots](#application-screenshots)
- [Installation and setup](#installation-and-setup)
- [Selected evaluation highlights](#selected-evaluation-highlights)
- [Repository guide](#repository-guide)
- [Team contributions](#team-contributions)
- [References and academic disclaimer](#references-and-academic-disclaimer)

## Overview and features

Medical questions require relevant sources, faithful interpretation and clear evidence boundaries. A fluent answer alone gives readers little help checking where a statement came from. Follow-up questions add another challenge because words such as “it,” or a question such as “What are some symptoms?”, depend on the conversation.

TrustMedAI retrieves fresh passages for each medical question, preserves document and chunk provenance, and checks generated claims against their citations. Readers can open the supporting passage directly from an answer. When the available evidence leaves a gap, the application can withhold unsupported claims or request clarification.

The implemented system provides:

- **Multiple retrieval paths.** BM25 keyword matching, Dense semantic search, Reciprocal Rank Fusion (RRF), and PostgreSQL-backed Neo4j graph retrieval.
- **Three specialists.** Drug, Clinical and Lab roles coordinate through a deterministic LangGraph workflow.
- **Grounded generation.** ASU Voyager hosts Qwen for structured answers, claim verification and answer-relevance assessment.
- **Inspectable evidence.** E-prefixed clinical citations, expandable source cards and original-source links connect statements to passages.
- **Evidence TrustScore.** A calibrated 0–10 display summarizes support for the published clinical claims.
- **Patient experiences.** A minimized real Druglib release uses separate retrieval, source-specific verification and P-prefixed citations.
- **Conversation continuity.** PostgreSQL memory supports pronouns, implicit follow-ups, topic switches, returns to earlier topics and clarification.

## System architecture

### Online question-answering workflow

```text
                       React / Vite chat interface
                                   |
                       same-origin /api/chat (NDJSON)
                                   |
                         Python browser-serving API
                                   |
                  PostgreSQL memory + reference resolution
                                   |
                  Query understanding + retrieval planning
                                   |
                 +-----------------+-------------------+
                 |                                     |
                 v                                     v
      AUTHORITATIVE MEDICAL LANE              PATIENT-EXPERIENCE LANE
      BM25 + Dense + Neo4j Graph              Eligible experience questions
                 |                            Druglib BM25 + Dense
                 v                                     |
        RRF evidence aggregation                       v
                 |                              Separate experience RRF
                 v                                     |
      Drug / Clinical / Lab specialists                |
                 +-----------------+-------------------+
                                   |
                     Structured grounding request
                     Clinical E evidence / P evidence
                                   |
                         ASU Voyager hosted Qwen
                                   |
                 +-----------------+-------------------+
                 |                                     |
      Clinical claim + citation checks       Source-specific anecdote checks
      Relevance + bounded repair             Attribution + qualifier checks
                 |                                     |
      Clinical claim TrustScore                        |
                 +-----------------+-------------------+
                                   |
                    Final answer + E/P source cards
                                   |
                  Persist updated conversation state
```

The two evidence lanes maintain independent provenance and verification. Clinical scoring receives authoritative E evidence. Patient observations retain their P evidence references through publication.

### Offline corpus preparation

```text
 MedlinePlus / CDC / DailyMed                 Official UCI Druglib archive
              |                                          |
 Bounded source manifest + ingestion          Diabetes-related pilot selection
              |                                          |
 Cleanup + deduplication                      Privacy review + minimization
              |                                          |
 Section-aware chunks                         Independent experience chunks
              |                                          |
 Stable IDs + content hashes                  Stable IDs + DOI provenance
              |                                          |
       +------+-----------+                       +------+-----------+
       |                  |                       |                  |
       v                  v                       v                  v
 PostgreSQL        Pinned encoder          Isolated PostgreSQL   Same pinned encoder
 canonical         saved 468 x 768          experience schema    saved 42 x 768
 documents/chunks  vectors + manifest                           vectors + manifest
       |
 Mentions -> reviewed concepts -> source-backed claims
       |
 Neo4j projection with PostgreSQL claim and chunk references
```

Release manifests bind the files to their hashes, model revision, normalization setting and vector-row order. Startup validation detects mismatched snapshots, IDs and embedding artifacts before serving an explicitly selected Druglib release.

### Conversational question answering

```text
 New question + conversation UUID
                |
 Load prior turns and topic state from PostgreSQL
                |
 Resolve explicit / implicit references
                |
       +--------+----------------------+
       |                               |
 Ambiguous reference             Contextualized question
       |                               |
 Clarification                   Fresh evidence retrieval
                                       |
                              Selected specialist roles
                                       |
                              Grounded Voyager response
                                       |
                              Verification + finalization
                                       |
                              Answer + citations + score
                                       |
                              Persist turn and topic update
```

## Technologies and datasets

| Component | Technology and responsibility |
| --- | --- |
| Interface | React, TypeScript, Vite and Lucide icons for chat, source inspection and score rendering |
| Browser API | Python `ThreadingHTTPServer` with the existing NDJSON chat protocol |
| Orchestration | LangGraph state transitions and Drug, Clinical and Lab specialists |
| Hosted model | ASU Voyager Qwen, requested as `qwen3-30b-a3b`; verified served identifier `qwen3-30b-a3b-instruct-2507` |
| Keyword retrieval | In-project Okapi BM25 implementation |
| Semantic retrieval | Sentence Transformers encoder with normalized vectors and exact cosine search |
| Graph retrieval | Neo4j projection backed by canonical PostgreSQL records |
| Persistence | PostgreSQL, SQLAlchemy, psycopg and Alembic migrations |
| Evaluation | Versioned protocols, passage judgments, retrieval metrics and answer-support analysis |
| Testing | pytest, Ruff, Vitest and HTTP gateway tests |
| Deployment | Vercel frontend and streaming gateway connected to the persistent AWS Python backend |

### Authoritative medical corpus

| Source | Documents |
| --- | ---: |
| MedlinePlus | 27 |
| CDC | 30 |
| DailyMed | 2 |
| **Total** | **59** |

The frozen expanded release contains **468 chunks** and **468 × 768 normalized vectors**. It focuses on diabetes, associated conditions, medication information and laboratory testing.

The encoder is `sentence-transformers/multi-qa-mpnet-base-cos-v1`, pinned to revision `d51b22a1dfa8184e9258074e56e2875e50612dca`. Document and query encoding use the same model architecture. Saved vectors, including those generated on ASU Sol, are reusable after manifest validation.

Cleanup preserves source wording, medical qualifiers, units and numerical thresholds. Section-aware chunking targets 220 words, with a 300-word maximum, 40-word minimum and up to 40 words of sentence overlap. Indivisible long sentences are retained and flagged. Chunk IDs incorporate the document, ordinal and normalized text hash. Records preserve source URLs, timestamps, content hashes and section metadata.

### Real patient-experience pilot

The selected UCI Druglib pilot contains **42 real patient-written reviews**, represented by **42 documents, 42 chunks and a separate 42 × 768 vector matrix**. The active minimized PostgreSQL schema is `experience_druglib_v1_minimized`. The project owner reviewed the selected records for the academic demonstration. Dataset attribution uses [DOI 10.24432/C55G6J](https://doi.org/10.24432/C55G6J).

Approved runtime snapshots, original-review mappings, privacy-review records and embeddings are supplied through private project storage. They are excluded from the public repository and frontend assets. The historical importer and staging workflow are documented in the [Druglib pilot guide](docs/druglib_experience_pilot.md). The explicit minimized-release validator in [`experience_release.py`](src/trustmed/retrieval/experience_release.py) defines the current runtime checks.

## Retrieval and multi-agent orchestration

BM25 matches exact medical terms, medication names and measurements. Dense retrieval finds semantically related passages using normalized embeddings. Both return the existing evidence structures, preserving each passage's provenance.

The Hybrid retriever combines candidate ranks using RRF. With the configured constant `k = 60`, each returned candidate contributes `1 / (60 + rank)` to its fusion score. The default candidate depth is 20. Equal scores use the best contributing rank, followed by chunk ID, for deterministic ordering. The fused pipeline can include verified graph candidates. Retrieval scores retain their own meanings through this process.

GraphRetriever resolves recognized biomedical entities, traverses supported relationships in Neo4j and checks the corresponding claim and passage in PostgreSQL. Each usable graph result carries a source-backed chunk reference. When the graph service is unavailable, the fused pipeline can continue with BM25 and Dense and records its status.

| Specialist | Responsibility |
| --- | --- |
| Drug | Medication use, precautions and medication-related evidence |
| Clinical | Conditions, symptoms and general clinical information |
| Lab | Laboratory tests, measurements and diagnostic-test information |

Query understanding and deterministic intent routing choose the applicable roles. LangGraph dispatches those specialists over the retrieved evidence and aggregates their structured outputs before generation. Shared generation, verification and finalization apply a consistent publication contract across roles. The workflow has explicit state transitions and bounded actions.

See the [query pipeline](docs/query_pipeline.md), [knowledge graph workflow](docs/knowledge_graph.md) and [routing follow-up](docs/routing_trustscore_followup.md) for implementation details and evaluation context.

## Evidence verification and TrustScore

Voyager generates structured factual claims with evidence IDs. The application checks citation identity, canonical PostgreSQL provenance, passage support, polarity, relevant source qualifications and answer relevance. Verification examines population, conditions, quantities, uncertainty and causal direction. A bounded repair pass can revise a draft using verification feedback. Finalization withholds unsupported material and reports evidence gaps when needed.

The frozen claim-strength rubric uses eight factors:

| Factor | Contribution |
| --- | --- |
| R | Source reputation |
| Q | Verification quality |
| A | Independent source-family agreement |
| T | Source recency |
| L | Retrieval-rank relevance |
| C | Verified support coverage |
| E | Explicit verified-rule support |
| F | Contradictory cited evidence penalty |

```text
z = clamp(0.20R + 0.20Q + 0.15A + 0.10T
          + 0.10L + 0.15C + 0.10E - 0.20F, 0, 1)

g(z) = sigmoid(0.505444 * z + 1.278609)

Answer TrustScore = 10 * mean(g(z) for the published clinical claims)
```

The initial logistic calibration was fitted on 43 reviewed development claims, with 36 supported and 7 unsupported labels. Its small, support-heavy sample produces a relatively narrow score range. The stored artifact retains full-precision parameters and the scoring-configuration hash. Calibration remains frozen during reserved evaluation.

TrustScore describes evidence support on a 0–10 scale. Clinical reliability requires additional independent validation. A complete abstention has no factual-claim score. A missing calibration artifact produces `CALIBRATION_PENDING` and a null numeric score. Patient-experience observations are excluded from clinical TrustScore.

The implementation is in [`scoring.py`](src/trustmed/trustscore/scoring.py), with calibration review guidance in the [labeling guide](docs/trustscore_labeling_guide.md).

## Real Druglib patient experiences

```text
Approved minimized Druglib release
               |
Experience query policy + resolved medication context
               |
Separate BM25 + Dense -> experience RRF
               |
Selected P passages -> Voyager observation generation
               |
Source-specific verification and publication checks
               |
Patient-reported observations with P citations
```

Each published observation must be supported by its own cited passage. The verifier checks medication and condition attribution, frequency, duration, quantities, outcomes and causal implications. User wording, another review or clinical evidence cannot supply missing details for an attributed anecdote. Unsupported observations are repaired through the existing path or withheld.

**E citations** identify authoritative medical evidence. **P citations** identify patient-reported experience. Individual reviews provide personal observations with limited representativeness. They cannot establish treatment effectiveness, population prevalence or causality. P evidence stays outside clinical claim scoring and the clinical knowledge graph. Experience retrieval failures are isolated so the authoritative answer can still complete.

See [experience retrieval](docs/patient_experience_retrieval.md) and [generation integration](docs/patient_experience_integration.md) for the evidence contracts and separation rules.

## Conversational memory

The API reuses a conversation UUID while PostgreSQL stores turns and topic updates. Reference resolution tracks the active medical topic, handles explicit pronouns and recognizes implicit follow-ups when the topic is clear.

```text
User: What is type 2 diabetes?
User: What are some symptoms?

Resolved retrieval question:
What are the symptoms of type 2 diabetes?
```

Explicit topic changes take priority. A user can move from diabetes to metformin, then to A1C, or return with “Going back to type 2 diabetes...”. Questions containing multiple entities retain their relationships. Ambiguous references prompt clarification. Reset and expiration boundaries constrain inherited context.

Conversation history supplies context for interpreting the question. Each medical response still requires fresh authoritative retrieval and claim verification. See [memory resolution](docs/memory_resolution.md), [conversation persistence](docs/conversation_memory.md) and [memory safety](docs/memory_safety.md).

## Application Screenshots

These captures show the live course application. Clinical source cards are shown with their supporting passages. Patient-experience captures show verified observations and citation controls with review passages collapsed.

### Chat interface

![TrustMedAI live chat interface with starter questions](docs/images/chat-interface.png)

The conversation interface provides clinical, medication and laboratory entry points.

### Clinical answer

![Clinical answer with inline E citations](docs/images/clinical-answer.png)

Inline E citations connect each clinical claim to its source evidence.

### Evidence TrustScore

![Backend-calculated clinical Evidence TrustScore with separate E and P source cards](docs/images/trustscore.png)

The backend supplies the calibrated clinical score. Patient observations retain separate P citations.

### Supporting source passage

![Expanded clinical source card with its supporting passage and original-source link](docs/images/source-card.png)

Readers can inspect the exact clinical passage and follow its source link.

### Patient-reported experiences

![Real Druglib observations with separate P citation controls](docs/images/patient-experiences.png)

Druglib observations retain their own citations and dataset attribution.

### Conversational follow-up

![Implicit symptoms follow-up retaining the type 2 diabetes topic](docs/images/conversation-followup.png)

The follow-up inherits the established topic and retrieves evidence for the new question.

## Installation and setup

### Prerequisites and dependencies

Use Python **3.11+**, with 3.12 used by the documented AWS runtime, and Node.js **24** for the current frontend. Install Docker with Compose for PostgreSQL and Neo4j. Access to the team's GitHub repository is required for cloning. Live generation requires authorized ASU Voyager access. Dense retrieval requires the pinned encoder weights or permission to download that public model on first use.

```bash
git clone https://github.com/sanskarsri26/Trustmed-AI.git
cd Trustmed-AI
```

On Windows PowerShell, a short virtual-environment path helps with Windows path-length limits:

```powershell
$trustmedEnv = Join-Path $env:LOCALAPPDATA 'TrustMedAI/venv'
py -3.12 -m venv $trustmedEnv
& (Join-Path $trustmedEnv 'Scripts/Activate.ps1')
```

On a Unix shell:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install the backend extras and frontend dependencies:

```bash
python -m pip install -e ".[dev,database,graph,orchestration,embeddings]"
npm --prefix frontend ci
```

### Environment and databases

Copy the tracked [`.env.example`](.env.example) to an ignored `.env`. Set your own PostgreSQL and Neo4j passwords and your Voyager key. The example already contains the actual variable names, host defaults and endpoint. Use `TRUSTMED_VOYAGER_MODEL=qwen3-30b-a3b` for the documented catalog ID and retain the verified reasoning setting `none`. Load the variables into every shell that starts Python. Compose reads `.env` automatically.

PowerShell supports the simple `NAME=value` format in the supplied example:

```powershell
Copy-Item .env.example .env
# Edit .env locally before loading it.
Get-Content .env | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        $value = $matches[2].Trim().Trim('"').Trim("'")
        [Environment]::SetEnvironmentVariable($matches[1], $value, 'Process')
    }
}
$env:HF_HOME = Join-Path $env:LOCALAPPDATA 'TrustMedAI/huggingface'
```

For a Unix shell, use shell-compatible quoting for values in `.env`:

```bash
cp .env.example .env
# Edit .env locally before loading it.
set -a
. ./.env
set +a
```

Start the local services and run migrations:

```bash
docker compose --profile knowledge up -d
python -m alembic upgrade head
```

The default PostgreSQL endpoint is `127.0.0.1:55432`, database/user `trustmed`. Neo4j uses `bolt://127.0.0.1:7687`, user/database `neo4j`, and derives its container authentication from `TRUSTMED_NEO4J_PASSWORD`. Keep the configured password consistent with an existing volume.

### Frozen runtime data

Request the authorized private runtime handoff from the project team to reproduce the frozen corpus and real Druglib release. Extract its top-level directory under `.local/handoff/`. The supplied bundle includes documents, chunks, vector manifests, calibration, canonical graph records and a README with import instructions. It contains no application credentials.

Set the bundle location in your active backend shell:

```powershell
$bundle = '.local/handoff/trustmed-aws-private-handoff-20261117'
```

```bash
bundle=.local/handoff/trustmed-aws-private-handoff-20261117
```

With the repository environment loaded, validate the files, import them and synchronize the clinical graph using the supplied helper:

```bash
python "$bundle/setup/import_runtime_data.py"
python "$bundle/setup/import_runtime_data.py" --import-data --sync-graph --verify-live
```

The first command checks files and manifests. The second restores the selected canonical records, selects the isolated Druglib storage and projects the clinical graph. Its detailed checks and retry/conflict behavior are documented inside the private handoff. The expected release contains 59 authoritative documents, 468 authoritative chunks, and 42 Druglib documents/chunks.

For a newly collected authoritative corpus, the repository also provides a bounded rebuild path:

```bash
python -m scripts.build_authoritative_snapshot --config configs/authoritative_v2_next.yaml --max-documents 59 --output data/corpus/authoritative_v2_next
python -m scripts.generate_embeddings --chunks data/corpus/authoritative_v2_next/chunks.jsonl --output data/embeddings/authoritative_v2_next
python -m scripts.import_authoritative_snapshot --snapshot data/corpus/authoritative_v2_next --embeddings data/embeddings/authoritative_v2_next --release-id authoritative-v2-next
```

Use fresh output directories. Live websites can change, so a new collection may differ from the frozen evaluation snapshot. Follow the [graph workflow](docs/knowledge_graph.md) to prepare canonical concepts and claims for a new release. Authorized Druglib staging and minimization remain a separate preparation step. The original archive importer alone does not create the approved minimized runtime release.

### Start the backend

Use the private handoff's matched artifact paths. The explicit experience opt-in applies to the project's approved hosted-processing and demonstration arrangement.

PowerShell:

```powershell
$backendArgs = @(
    '-m', 'scripts.serve_voyager_chat',
    '--chunks', "$bundle/artifacts/corpus/authoritative-v2-next/chunks.jsonl",
    '--embeddings', "$bundle/artifacts/embeddings/authoritative-v2-next",
    '--calibration', "$bundle/artifacts/calibration/trustscore_calibration_v1.json",
    '--experience-release', 'experience_druglib_v1_minimized',
    '--experience-chunks', "$bundle/artifacts/experience/experience_druglib_v1_minimized/chunks.jsonl",
    '--experience-embeddings', "$bundle/artifacts/experience/experience_druglib_v1_minimized/embeddings",
    '--allow-minimized-experience', '--port', '8765'
)
python @backendArgs
```

Unix shell:

```bash
python -m scripts.serve_voyager_chat \
  --chunks "$bundle/artifacts/corpus/authoritative-v2-next/chunks.jsonl" \
  --embeddings "$bundle/artifacts/embeddings/authoritative-v2-next" \
  --calibration "$bundle/artifacts/calibration/trustscore_calibration_v1.json" \
  --experience-release experience_druglib_v1_minimized \
  --experience-chunks "$bundle/artifacts/experience/experience_druglib_v1_minimized/chunks.jsonl" \
  --experience-embeddings "$bundle/artifacts/experience/experience_druglib_v1_minimized/embeddings" \
  --allow-minimized-experience --port 8765
```

The API binds to loopback port 8765. `/health` checks database availability, and `/config` identifies the provider/model and explicitly selected experience release. A successful live answer additionally exercises retrieval, Voyager and verification.

### Start the frontend and run checks

In another terminal:

```bash
cd frontend
npm run dev -- --port 5174
```

Open `http://127.0.0.1:5174/consumer.html` for the chat interface and select **Live Voyager**. Vite proxies `/api` to the Python service. Try “What does an A1C test measure?” or “What do patients report about taking metformin?”.

From the repository root, run the existing checks:

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
npm --prefix frontend test
npm --prefix frontend run build
git diff --check
```

Unit tests cover deterministic routing, memory, provenance, scoring, artifact validation and verification behavior. Synthetic fixtures support repeatable tests independently of the real runtime release. PostgreSQL tests use `TRUSTMED_TEST_DATABASE_URL`; Neo4j tests opt in with `TRUSTMED_TEST_NEO4J=1` and the configured connection settings. Some checks require their named external environment. Consult the [PostgreSQL guide](docs/postgresql_persistence.md) before enabling database tests.

The live course deployment uses a Vercel frontend/gateway with the Python service, PostgreSQL, graph and private artifacts on AWS. Deployment entrypoints and service configuration are under [`deploy/`](deploy/) and the [AWS deployment guide](docs/aws-deployment.md). Private runtime artifacts stay outside static application assets.

## Selected evaluation highlights

The frozen research evaluation used **three reserved validation questions and three reserved test questions**. Support judgments were model-assisted source reviews. The results below describe these small samples and engineering checks.

| Verified finding | Result and scope |
| --- | --- |
| Dense retrieval | **nDCG@5 0.776**, **MRR@5 1.000**, over three reserved test questions on the expanded corpus |
| TrustMedAI claim support | **8/8 source-supported claims** across the three reserved test answers |
| Displayed-score contract | **14/14** TrustMedAI outputs across development, validation and test satisfied the score/abstention contract |
| Conversational reference resolution | **4/4 evaluated turns** resolved as expected |
| Controlled fault handling | **5/5 cases** passed |
| Reserved answer generation | **18/18 calls** completed across three systems and the two reserved splits |
| Real experience integration | The reviewed 42-record Druglib pilot was integrated through Voyager with verified P citations and separate clinical E evidence |

nDCG@5 measures ranking quality using graded passage judgments. MRR@5 measures the rank of the first relevant passage within the top five. Claim support measures corroboration in the reviewed source evidence. The displayed-score contract checks when numeric scores or null scores are appropriate.

Full comparative results, protocols, routing analyses, calibration diagnostics and per-query measurements remain in the [final research evaluation](docs/final_research_evaluation.md), [metric export](docs/research/final_metrics_2026_11_14.json), [comprehensive evaluation](docs/comprehensive_evaluation.md) and [routing/TrustScore follow-up](docs/routing_trustscore_followup.md). The original reserved evaluation predates the later real Druglib browser integration. Its patient-experience smoke used an isolated synthetic fixture.

TrustMedAI remains an academic research prototype with a diabetes-focused corpus, small evaluation samples and limited independent clinical validation. The selected findings establish observed source support and engineering behavior within that scope. Broader clinical assessment and larger independently reviewed datasets are future work.

## Repository guide

```text
Trustmed-AI/
|-- README.md
|-- frontend/                 React/Vite chat, citations and TrustScore UI
|-- scripts/                  Ingestion, imports, graph sync, API and evaluation CLIs
|   `-- serve_voyager_chat.py  Browser-serving Voyager entrypoint
|-- src/trustmed/
|   |-- local_chat.py         HTTP and NDJSON request/response contracts
|   |-- ingestion/            Authoritative and experience preparation
|   |-- preprocessing/        Cleanup and section-aware chunking
|   |-- retrieval/            BM25, Dense, RRF, graph and experience retrieval
|   |-- orchestration/        LangGraph, memory resolution, specialists and finalization
|   |-- db/                   Canonical corpus, experience and conversation storage
|   |-- knowledge_graph/      Extraction, normalization and Neo4j projection
|   |-- verification/         Claim and provenance checks
|   |-- trustscore/           Frozen formula and development calibration
|   |-- schemas/              Shared typed evidence and pipeline contracts
|   `-- evaluation/           Release-aware retrieval and answer evaluation
|-- configs/                  Sources, terminology, retrieval and evaluation protocols
|-- alembic/                  PostgreSQL schema migrations
|-- tests/                    Python unit and opt-in integration tests
|-- docs/                     Setup guides, reports, metric exports and screenshots
|-- deploy/                   AWS runtime, HTTPS and release-activation configuration
|-- hpc/                      ASU Sol embedding and optional inference workflows
`-- data/                     Selected tracked evaluation files and ignored runtime data
```

## Team contributions

The following summarizes the team's project responsibilities. Shared integration and deployment work is also reflected in Git history.

| Team member | Contribution |
| --- | --- |
| Pratham Manish Savjani | Backend architecture, retrieval pipelines, graph and specialist integration, Voyager, verification, TrustScore, conversational memory and real Druglib integration |
| Sanskar Srivastava | Evaluation methodology, experiments, retrieval comparisons, answer-quality review, reporting and analysis, with routing and verification follow-up |
| Samantha Cox | DEMO presentation, documentation coordination, UI screenshots and demonstration flow |
| Gouri Vaddadi | AWS infrastructure, deployment coordination, configuration and application hosting |
| Cheng-Hsiu Tsai | Frontend development, chat and citation integration, with shared AWS runtime and deployment work recorded as Darius Tsai |

## References and academic disclaimer

- Authoritative sources come from [MedlinePlus](https://medlineplus.gov/), the [CDC](https://www.cdc.gov/diabetes/) and [DailyMed](https://dailymed.nlm.nih.gov/).
- Patient experiences use Kallumadi, S. and Grer, F. (2018), *Drug Reviews (Druglib.com)*, UCI Machine Learning Repository, [DOI 10.24432/C55G6J](https://doi.org/10.24432/C55G6J).
- Semantic retrieval uses the [multi-qa-mpnet-base-cos-v1 model](https://huggingface.co/sentence-transformers/multi-qa-mpnet-base-cos-v1) and [Sentence Transformers](https://www.sbert.net/).
- Orchestration and persistence use [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview), [PostgreSQL](https://www.postgresql.org/docs/) and [Neo4j](https://neo4j.com/docs/).
- Hosted generation uses the [ASU Research Computing AI API](https://docs.rc.asu.edu/ai/api/). ASU Sol supported the saved-embedding workflow.

Third-party datasets and model weights retain their own usage conditions. Dataset attribution and the project's approved handling arrangements apply to runtime data independently of application code. This repository currently has no root LICENSE file granting a general code-reuse license.

TrustMedAI provides general medical information for academic research and demonstration. Evidence TrustScore summarizes source support. A qualified healthcare professional should assess personal symptoms, test results and treatment decisions.
