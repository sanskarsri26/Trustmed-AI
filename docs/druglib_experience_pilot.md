# UCI Druglib local experience pilot

TrustMedAI staged `experience-druglib-v1` as a local research release. It uses
historical medication reviews from the official UCI dataset rather than new
collection from Druglib.com. UCI lists CC BY 4.0 and separately states research
only, noncommercial use, citation, and no redistribution. Keep the archive,
normalized reviews, database rows, and derived vectors local while these terms
are clarified. The current live browser uses ASU Voyager for anecdote generation
and verification. The Druglib release stays out of that runtime. [UCI dataset
and terms](https://archive.ics.uci.edu/dataset/461/drug+review+dataset+druglib+com)

| Archive profile | Count |
| --- | ---: |
| Reviews | 4,143 |
| Train / test | 3,107 / 1,036 |
| Distinct medication labels | 541 |
| Distinct condition labels | 1,805 |
| Metformin and metformin extended-release | 21 |
| Metformin family including Glucophage and Glucophage XR | 32 |
| Other selected diabetes medication reviews | 9 |
| Explicit type 2 diabetes labels | 9 |
| Other diabetes-related reviews | 33 |
| Reviews with nonblank narrative fields | 4,143 |
| Duplicate normalized narrative triples across the archive | 50 |
| Imported documents / chunks | 42 / 42 |

The pilot selects reviews using diabetes condition labels or the reviewed
medication names present in the archive. It preserves original labels and the
original train/test split and review ID. Unqualified diabetes labels remain
unspecified. The split is retained for provenance. This pilot is not a held-out
evaluation. The 42-item selection has no detected exact duplicates or matches
for the automated privacy exclusions or contact-redaction patterns. Those
counts do not establish that the content is anonymous or that all reviews have
useful narrative detail. The pilot is not representative of patients, and review
frequencies cannot establish the incidence or causes of side effects.

## Rebuild locally

Use the official archive, ignored or restricted output paths, and a development
PostgreSQL connection. Use the archive acquisition timestamp with its timezone
on repeat imports.

```text
python -m scripts.import_druglib --archive DRUGLIB.zip --output PRIVATE_SNAPSHOT --retrieved-at ACQUISITION_TIMESTAMP --persist
python -m scripts.generate_embeddings --chunks PRIVATE_SNAPSHOT/chunks.jsonl --output PRIVATE_VECTORS
```

The optional persistence step uses the existing experience table definitions
and repository in the separate `experience_druglib_v1` schema. The default
browser tables continue to hold the synthetic fixture release. The new
artifact is 42 × 768, float32 and normalized, using the pinned
`sentence-transformers/multi-qa-mpnet-base-cos-v1` revision
`d51b22a1dfa8184e9258074e56e2875e50612dca`. Verify snapshot hashes and alignment
with the imported chunk IDs using the existing saved-embedding loader.

Each review links to the dataset DOI. The archive provides no per-review
publication date or permalink. Future browser validation requires a local
grounding and verification provider or clarification that the intended excerpt
processing and display are permitted. Keep the original E/P and TrustScore
boundaries during that validation.

## Validate the approved minimized snapshot

The project owner reviewed the 42 minimized reviews. Keep the private
provenance mapping and the approval record with the protected release. The
validator does not need the mapping or any credentials beyond the existing
PostgreSQL connection.

```text
python -m scripts.serve_voyager_chat --experience-release experience_druglib_v1_minimized --experience-chunks PRIVATE_SNAPSHOT/chunks.jsonl --experience-embeddings PRIVATE_EMBEDDINGS --check-experience-release --experience-check-query "What do patients report about taking metformin?"
```

The check validates the schema, database document hashes, chunk records,
artifact checksums and row alignment, and finite normalized 768-dimensional
vectors. It reports counts and candidate IDs without serving a page or invoking
Voyager. Explicit release selection fails if artifacts are missing or mismatch.
Serving the minimized release requires an explicit
`--allow-minimized-experience` opt-in in place of the check flags, together with
the normal authoritative artifact paths. Use that flag only after written
permission covers both hosted processing and excerpt display. Without the flag,
the server blocks those operations. With the flag, the server binds only after
validation and reports the selected release in `/api/config`. The selected
retriever never falls back to the default tables. Synthetic fixtures remain
available pending real-data browser validation.

Source citation: Kallumadi, S. & Grer, F. (2018). *Drug Reviews
(Druglib.com)* [Dataset]. UCI Machine Learning Repository.
[DOI 10.24432/C55G6J](https://doi.org/10.24432/C55G6J)
