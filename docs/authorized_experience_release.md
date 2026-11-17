# Authorized patient-experience releases

## Current development dataset

The live development experience tables contain three synthetic documents and
three chunks. The saved experience matrix has three rows and 768 dimensions.
Keep that snapshot available for automated tests and smoke checks.

Mayo Clinic Connect and Patient.info are proposed sources. TrustMedAI has no
verified authorization or approved export for either platform. Mayo Clinic
Connect restricts automated collection and reuse beyond its limited personal-use
terms. Patient.info's main terms restrict using site material for AI and
structured datasets, including manual collection. Obtain the applicable
permission before collecting or importing a pilot. [Mayo Clinic Connect terms](https://connect.mayoclinic.org/terms-of-use/)
· [Patient.info terms](https://patient.info/terms-and-conditions)

## Private release package

Use an authorized export or approved API within the terms of the authorization.
Record the authorized URLs, method, access dates, rate and pagination limits,
and permitted storage, retention, embedding, citation, and display. Confirm
that the permission covers sending the reviewed excerpts to ASU Voyager for
generation and verification if that provider will be used.

Keep the following in access-controlled storage outside the repository.

| Item | Record |
| --- | --- |
| Release manifest | Release ID, real or synthetic classification, platforms, authorization references, scope, collection method and dates, importer revision, aggregate counts, duplicate and privacy exclusions, checksum inventory, attribution and removal obligations |
| Record provenance | Approved source URL and retrieval time, publication time and platform identifiers if available and allowed, authorization reference, reviewed passage hash, and resulting document and chunk IDs |
| Approved import input | De-identified normalized JSONL accepted by the existing importer, with reviewed passages only |
| Derived artifacts | Normalized documents and chunks, vectors, embedding metadata and manifest, each with a SHA-256 checksum |
| Review evidence | Restricted review sample covering authenticity, redaction, uniqueness, relevance, citation support, and erroneous attribution |

Review passages for direct and indirect identifiers before the importer sees
them. Exclude records when safe redaction is uncertain. The current importer
removes common contact details and exact duplicates. Name and re-identification
review, near-duplicate review, and collection authorization remain external
steps. Use the artifact hashes and deterministic document and chunk IDs to join
the private provenance records to the normalized snapshot.

## Import or restore a reviewed release

The current repository reads all rows in the connected database's experience
tables. It has no in-database release selector. Pointing the browser at another
embedding artifact alone does not isolate the release because the BM25 fallback
reads those same tables. Keep one release per database for a pilot. Use a
separate approved test database provisioned with the existing application
schema and canonical clinical data. Preserve the current development database.

With the pilot database connection set in the shell and verified, apply the
existing migrations. Use fresh output paths in restricted storage.

```text
python -m alembic upgrade head
python -m scripts.import_patient_experiences --input APPROVED_PAGES.jsonl --output RELEASE_SNAPSHOT --persist
python -m scripts.generate_embeddings --chunks RELEASE_SNAPSHOT/chunks.jsonl --output RELEASE_EMBEDDINGS
```

Use the pinned encoder configured in `configs/retrieval.yaml`. Verify the
database counts, source breakdown, snapshot and vector checksums, finite
768-dimensional rows, and exact alignment of database and artifact chunk IDs.
To restore, repeat the import into an empty pilot experience dataset from the
same reviewed input and compare the reproduced snapshot to the manifest.

Start an isolated browser backend with the pilot database environment and the
existing authoritative chunks, vectors, and calibration paths. Pass the pilot
paths with `--experience-chunks` and `--experience-embeddings`. Use a separate
loopback port until the pilot passes review. Run the experiential, combined,
causality, and clinical-only questions from the validation brief. Confirm the
source platform, source URL where display is allowed, and support of each P
citation. Confirm that clinical verification and TrustScore use E evidence.
Keep trace output free of identifiable or restricted excerpts.

After review, switch the development backend's database and matching experience
artifact paths together. To roll back, restart with the original database and
original synthetic artifact pair. A release that requires an in-database
selector or field-level citation display restrictions needs additional runtime
support before activation.
