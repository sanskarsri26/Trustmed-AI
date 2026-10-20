# TrustMedAI

An evidence-based conversational medical information retrieval research project for
CSE 573 Semantic Web Mining. Diabetes is the initial domain; the shared ontology is
general medical.

## Current status

Implemented: Python 3.11+ src-layout scaffold, shared Pydantic v2 contracts, and a small
configurable MedlinePlus HTML-to-Document JSONL ingestion prototype. All other package
directories are placeholders. No chunking, retrieval, models, knowledge graph, agents,
TrustScore computation, or answer generation is implemented.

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
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

If activation is restricted, use `.\.venv\Scripts\python.exe` in place of `python`.
The example uses an installed Python 3.13; select another installed 3.11+ version if needed.
`.env.example` documents that no secrets are needed; `.env` and generated data are ignored.
Small saved HTML fixtures remain source controlled.

## MedlinePlus ingestion

`configs/sources.yaml` intentionally starts with an empty URL list because the original
repository contained no source URLs. Add a few manually reviewed diabetes topic URLs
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

Future GPU-heavy embeddings, biomedical inference, clustering, and evaluation sweeps
will run on ASU HPC via Slurm. Current work is local/CPU; see `hpc/README.md` for the
intentionally incomplete job templates.
