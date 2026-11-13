# Patient-experience ingestion

Mayo Clinic Connect and Patient.info are the target sources. Their forum terms restrict automated collection. No live posts were collected. Patient.info's robots file also excludes profile and account paths. The importer accepts bounded local, normalized public discussion exports and synthetic fixtures. It performs no network, pagination, or login operations. [Mayo Clinic Connect terms](https://connect.mayoclinic.org/terms-of-use/) · [Patient Communities terms](https://community.patient.info/tos) · [Patient.info robots directives](https://patient.info/robots.txt)

Supply JSONL records with `source`, `url`, `retrieved_at`, and `html`. Normalize each discussion to an `h1` and `article[data-experience-post]` entries with a `[data-post-body]` element and optional `time[datetime]`. The synthetic HTML fixture shows this format. A source export should contain public post text and omit profile and author metadata.

```text
Local discussion export → Topic filtering and redaction → Documents → Deterministic chunks
                                                            ↓
                                                    JSONL + PostgreSQL
```

Run `python -m scripts.import_patient_experiences --input PAGES.jsonl --output data/patient_experiences/SNAPSHOT`. Optional JSON configuration controls diabetes topics and limits, with defaults of ten pages and eight posts per page. A reserved rate-delay setting applies to a future permitted live adapter. Add `--persist` after migrating the database to `0003_experience` to import into the separate canonical experience tables. Repeat imports with identical IDs are idempotent.

The importer preserves source, canonical discussion URL, topic, dates, content hashes and version. It drops quoted blocks, removes obvious contact details and normalizes duplicates. Redaction is best effort and cannot identify every name, address, or personal detail. Source HTML remains outside the output snapshot.
