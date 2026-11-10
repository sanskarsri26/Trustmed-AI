# PostgreSQL persistence: milestones 16–18

PostgreSQL stores sources, raw and cleaned documents, ordered corpus membership,
chunks, corpus and evaluation releases, judgments, and vector artifact registrations.
Vectors stay in the existing Sol artifact files. File search remains available.
No extensions, graph database, or application agents are introduced.

The database schema is a frozen Alembic revision. Repositories use SQLAlchemy
table models and map query results into the existing Document, Chunk and
ReleaseQuestion contracts. Raw and cleaned content, hashes and metadata share
one document row. Stable source/document/chunk IDs are preserved. Membership
ordinals reproduce input order; separate chunk memberships avoid assuming every
future release uses the same chunking. A snapshot is immutable by identity:
imports use PostgreSQL ON CONFLICT DO NOTHING and compare existing values,
then fail on conflicts. Re-chunking or changing source content requires a
separate versioning decision; this importer will not silently overwrite history.

## Start PostgreSQL on Windows

Open Docker Desktop and wait for the Linux engine to run. From PowerShell at
the repository root, confirm both client and server are reachable:

```powershell
docker version
docker compose version
```

If the engine is unavailable, start/fix Docker Desktop or use an existing
PostgreSQL database with a fresh TrustMedAI database/schema. No Docker install
is performed by the project. Compose uses the official PostgreSQL 17 image,
a named volume, a healthcheck and a loopback-only port (default 55432).
Set a private local password at the prompt; keep the same PowerShell window
for subsequent commands. Do not paste credentials into chat or into Sol.

```powershell
$env:TRUSTMED_DB_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Local TrustMedAI DB password' -AsSecureString)).Password
docker compose up -d --wait postgres
docker compose ps
```

Alternatively supply TRUSTMED_DATABASE_URL (or DATABASE_URL) for an existing
PostgreSQL endpoint. The URL takes precedence over the split variables. The
application reads process environment variables. Compose may also read an
ignored .env; it is not automatically loaded by the Python commands.
A named volume survives container stops; changing the environment password
does not update a previously initialized database user's password.

If the local database was provisioned with a generated password in `.env`,
load that password into each new PowerShell session before running the Python
commands below. This reads the file without displaying the password.

```powershell
$passwordLine = Get-Content -LiteralPath .env | Where-Object { $_ -like 'TRUSTMED_DB_PASSWORD=*' }
$env:TRUSTMED_DB_PASSWORD = ($passwordLine -split '=', 2)[1]
```

## Validate, migrate, and import

In an isolated virtual environment, install the database and development
extras. Use the same activated environment for the commands below.

```powershell
python -m pip install -e ".[database,dev]"
python scripts/import_to_postgres.py --dry-run
python -m alembic upgrade head
python scripts/import_to_postgres.py
python scripts/import_to_postgres.py
```

The first import inserts the snapshot. A second import should report existing
records and zero inserts. The importer checks all files before connecting and
writes the corpus, Sol registration and evaluation release in one transaction.
Any conflict or foreign-key failure rolls it back. It verifies the original
raw-file SHA-256 in the ingest summary, cleaned-corpus fingerprint in the
prior preflight, exact chunk-file SHA-256 in the vector manifest, and every
vector/metadata file and row identity. Release metadata retains the original
ledger (including the failed request), summary and file hashes. The stored
ordered-chunk semantic fingerprint protects DB reads without pretending the
database stores the original JSONL byte formatting. The importer does not
fetch sources or change frozen judgments. Use `--help` for input overrides.

Expected verified local inputs: 3 sources, 13 documents, 205 chunks, one corpus
release, one embedding artifact registration (Sol 841469), and one frozen
evaluation release with 19 questions and 26 judgments. Pending validation/test
questions have no fabricated relevance labels and are not scored.

The migration supports an explicit downgrade on a disposable database only.
Downgrade deletes these tables and their data; don't use it as routine cleanup.
`docker compose stop postgres` stops the container without removing the volume.

## Load from files or PostgreSQL

File search keeps the existing `search_dense.py` and `search_hybrid.py` commands.
For a DB query:

```powershell
python scripts/search_postgres.py --retriever bm25 --query "What does an A1C test measure?"
python scripts/search_postgres.py --retriever dense --query "What does an A1C test measure?"
```

Dense/Hybrid require the existing embedding extra and cached query model;
BM25 does not load the transformer. Dense resolves the artifact registered
for the release and passes its ordered Chunk objects through the same
saved-vector validator as file mode. It does not recreate JSONL or move
vectors into SQL. If the artifact files have moved, pass --artifact-dir;
the manifest and file hashes must still match. Use --artifact-id when a
release has multiple registered artifacts. Registration paths are resolved
relative to the working directory unless absolute; run from the repository root.

## Verify parity

```powershell
python scripts/compare_storage_backends.py --output data/reports/storage_parity.json
```

This checks ordered IDs, exact text, source and section metadata, original
fingerprints, evaluation records, and registered vectors. It compares full
BM25 results for the 13 frozen development questions. To also compare full
Dense and Hybrid results with the same query encoder and saved vectors, install
`.[embeddings]` in an isolated environment, point HF_HOME at the existing model
cache if desired, then run:

```powershell
python scripts/compare_storage_backends.py --rankings --output data/reports/storage_parity_rankings.json
```

Parity refuses to overwrite reports. No validation or test queries are run.
The opt-in PostgreSQL test uses TRUSTMED_TEST_DATABASE_URL and a temporary
schema in a rolled-back transaction; supply a local test DB user with schema
creation rights. It exercises upgrade, idempotent import, conflict rejection,
readback, vector registration and downgrade. Normal tests need no live DB or
transformer model.
