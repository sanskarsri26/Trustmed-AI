# Drug, Clinical, and Lab specialists

TrustMedAI retrieves evidence once per query. Each selected specialist receives
the same ranked results, resolved entities, intents, and retrieval trace. The
specialists filter that shared evidence using role-specific concept types and
stored graph predicates. They retain retrieval order.

```text
Query understanding -> routing -> shared retrieval -> evidence aggregation
                                                             |
                                                     specialist dispatch
                                                  /          |          \
                                               Drug       Clinical      Lab
                                                  \          |          /
                                                   specialist aggregation
                                                             |
                                                            END
```

- **Drug** selects passages about the resolved drug. The current graph
  can supply a stored USED_FOR observation with its supporting passage.
- **Clinical** selects condition and finding passages. A HAS_FINDING
  observation requires a retrieved graph claim with its supporting passage.
- **Lab** selects passages about the resolved test, including aliases such as
  A1C and HbA1c. An ASSESSES observation requires a stored graph claim.

A lexical match selects a source passage for review. It establishes that the
passage mentions the concept. Structured relationship observations require
retrieved graph claim metadata and supporting text present in that passage.
Responses preserve citation URLs, document and chunk IDs, ranking metadata,
and the relationship's claim ID where available.

Dispatch runs selected specialists in Drug, Clinical, Lab order. An unknown
query yields an empty specialist plan. Each role returns an AgentResponse with
status, resolved entities, selected evidence, an exact excerpt from the stored
passage or a stored relationship observation, limitations, and selection metadata. A role returns
NO_RELEVANT_EVIDENCE when its filter finds no passage. An ERROR response records
the exception type and keeps other specialist responses available.

Use the existing [query pipeline CLI](query_pipeline.md). Its JSON adds
specialist_plan, specialist_responses, and specialist_trace. The CLI stops at
structured evidence analysis. Specialist output consists of source quotations
and stored claim references. Answer generation and TrustScore are later stages.

PostgreSQL remains the canonical source for passages and claim provenance.
Neo4j supplies graph relationships. Sol supplies saved document embeddings
generated offline. The specialists run locally and read the retrieved evidence.
