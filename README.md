# TrustMedAI

An evidence-based conversational medical information retrieval research project for
CSE 573 Semantic Web Mining. Diabetes is the initial domain; the shared ontology is
general medical.

## Current status

Implemented: Python schemas, bounded ingestion from MedlinePlus/CDC/DailyMed,
frozen evaluation releases, BM25, Dense and Hybrid retrieval over Chunk JSONL,
and verified loading of Sol-generated corpus vectors. The cleanup and chunking
tools are available in the Milestones 4–12 baseline at commit `6524835`.
Knowledge graph, agents, TrustScore, and answer generation are not implemented.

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
