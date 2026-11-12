# Biomedical extraction and knowledge graph

The knowledge pipeline reads the existing chunk text and keeps the character
offsets and source identifiers. PostgreSQL stores mentions, normalized concepts,
normalization decisions, and supported relationships. JSONL carries those
records between environments. Neo4j projects the PostgreSQL records for
traversal. Sol remains available for future batches that outgrow local compute.

```text
Chunk text -> mention + exact offsets -> terminology lookup -> canonical entity
                                                     |
                                 explicit sentence + two matched concepts
                                                     |
                                            PostgreSQL claim
                                                     |
                               Neo4j edge -> chunk -> document -> source URL
```

## Extract and review

Run from the repository root. File mode requires the existing expanded chunk
snapshot. PostgreSQL mode requires the corpus release to have been imported.

```powershell
python scripts/extract_entities.py --output data/entities/review_mentions.jsonl
python -m alembic upgrade head
python scripts/extract_entities.py --source postgres --output data/entities/db_mentions.jsonl
```

The default uses the versioned lexicon in configs/entities.yaml. It covers a
small set of conditions, drug names, lab names, and findings. Broad labels and
abbreviations can need context. For example, a mention of insulin could describe
a hormone. The lexicon records a candidate type. The optional BC5CDR adapter
adds disease and chemical spans in batches. Unrecognized types stay unresolved.
Exact configured spans take precedence over overlapping model detections.

The published BC5CDR model 0.5.4 requires spaCy >=3.7.4,<3.8. In a separate
compatible Python environment, install the biomedical extra and model from
[scispaCy](https://github.com/allenai/scispacy#available-models), then pass
`--bc5cdr`. The Windows validation here used the lexicon after the model
installation failed during dependency resolution.

## Normalize a small sample

Set the UTS API key in the local ignored .env and load it into the shell as
TRUSTMED_UMLS_API_KEY. The Python commands read environment variables. Set the
UMLS release explicitly so cache entries and normalization records identify
the terminology version.

```powershell
python scripts/extract_entities.py --source postgres --normalize --umls-release YOUR_RELEASE --term metformin --term "type 2 diabetes" --term A1C --output data/entities/tiny_normalization.jsonl
```

The command writes the mentions and sidecar JSONL files for entities,
normalizations, and claims. RxNorm uses exact/normalized drug lookup and records
the data/API version. UMLS uses exact search with semantic filters for conditions,
findings, and labs, and records eligible SNOMEDCT_US codes for lab concepts.
A single candidate is MATCHED, several candidates are AMBIGUOUS, and zero are
UNRESOLVED. API failures abort the run. Lookups reuse the disk cache for the same
term, type, service, and release, with at most two requests per second per client.

Relationship rules require two matched entities in an explicit sentence with
the correct subject and object types. For instance, an exact affirmative
“X is used to treat Y” yields USED_FOR. “X and Y are discussed” yields no edge.
The first rules also cover explicit diagnosis and “can cause” findings. Claims
preserve the exact sentence, span, chunk ID, rule version, and positive polarity.
These records capture what the source states and are intended for inspection.

## Sync and inspect Neo4j

Install the database and graph extras. Set a private Neo4j password of at least
eight characters in TRUSTMED_NEO4J_PASSWORD before starting the service. Compose
binds Neo4j to local ports 7474 and 7687. Reuse the same password with the existing
Neo4j volume. See the [official Neo4j driver guide](https://neo4j.com/docs/python-manual/current/query-simple/).

```powershell
docker compose up -d postgres neo4j
python scripts/sync_knowledge_graph.py
python scripts/neo4j_healthcheck.py
python scripts/query_knowledge_graph.py --entity Metformin
```

Sync uses stable IDs and uniqueness constraints for entities, chunks, and
documents. Every projected medical relationship carries the PostgreSQL claim
ID and supporting chunk ID. Each mentioned-in edge carries the normalization
ID. Neo4j keeps source titles and URLs while PostgreSQL keeps the underlying text.

Opt in to live Neo4j fixture tests with TRUSTMED_TEST_NEO4J=1 and the local
connection settings. The tests exercise a repeat sync and traversal back to
the fixture source, then remove the isolated fixture nodes.

## Glossary

- **Named entity recognition (NER)** locates names or terms in text. A mention
  is one occurrence of a term with its exact position. Ten occurrences of
  “metformin” can all refer to one canonical concept.
- **Terminology normalization** maps a mention to a standardized concept.
  UMLS groups biomedical names under concept unique identifiers (CUIs).
  RxNorm gives standardized drug concepts RxCUIs. Selected SNOMED CT identifiers
  link lab concepts to a vocabulary used in clinical records.
- **A relationship** connects two canonical concepts with a typed assertion.
  Its evidence is the source sentence and its chunk and document identifiers.
- **A knowledge graph** stores concepts as nodes and assertions as edges.
  Neo4j makes traversal practical, for example following a drug to a condition
  and then finding the original source. PostgreSQL owns the auditable records.
  GraphRAG and specialist agents are separate layers that would consume this
  graph after the concepts and relationships have been reviewed.

## Run the diabetes demo without a UMLS key

The reviewed map uses exact aliases and entity types. It records Metformin as
RxNorm 6809 and type 2 diabetes as MeSH D003924. Generic A1C and HbA1c mentions
share the local identifier hba1c-test. The LOINC link in the map is a reference
for a specific measurement. Unlisted terms remain unresolved.

With the local database credentials loaded, run:

```powershell
python scripts/extract_entities.py --source postgres --curated configs/terminology_demo.yaml --output data/entities/curated_demo_v1.jsonl
python scripts/sync_knowledge_graph.py
python scripts/query_knowledge_graph.py --entity Metformin
```

Use a fresh output filename for each run. Omit --source postgres to preview the
same records from the local chunk file. The existing sentence rules determine
whether the corpus supports any medical relationships.

## Inspect graph retrieval

Run graph search with the PostgreSQL and Neo4j connection settings loaded:

```powershell
python -m scripts.search_graph --query "What is metformin used for?"
python -m scripts.search_graph --query "What drugs are used for type 2 diabetes?"
python -m scripts.inspect_retrievers --query "What is metformin used for?" --chunks PATH_TO_CHUNKS --embeddings PATH_TO_SAVED_EMBEDDINGS
```

The resolver matches whole canonical names and configured aliases. Each result
follows one stored semantic edge in either direction. PostgreSQL supplies the
claim and exact supporting span. An absent or inconsistent claim is excluded.
Graph ranks use relation priorities (USED_FOR 3, ASSESSES 2, HAS_FINDING 1),
then chunk and claim identifiers for ties. The inspection command displays
independent result lists on their own scoring scales.

The expanded offline map is diabetes-demo-v2. It retains the original
three concept IDs and adds reviewed local aliases for conditions, findings,
and labs. A run can combine --curated with --normalize to try external
services for unmatched terms. Curated matches take priority. Bare insulin
remains unresolved in this mode because the text can refer to the hormone or
a medication. Configure --umls-release and a local key to enable UMLS lookup
for a small set of terms. A failed lookup is recorded as unresolved.

The graph retains mention links for both imported mapping releases. A search
returns each supporting chunk at most once.
