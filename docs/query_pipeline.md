# Query routing and evidence retrieval

The query pipeline uses LangGraph to run four local steps. The state extends
TrustMedState and records the query, matched concepts, routing rule, retrieval
plan, individual rankings, result counts, and final cited evidence.

```text
Query -> query understanding -> routing -> retrieval -> evidence aggregation
                                             |
                          BM25, Dense, and optional Graph
                                             |
                                  reciprocal rank fusion
```

Query understanding uses whole phrases from the curated terminology and the same
alias matcher as graph search. It reports drug, condition or symptom, lab, mixed,
or unknown intent. A question can carry multiple intents. A bare insulin mention
remains unresolved. The selected agent names identify the roles that process shared evidence.
See the [specialist workflow](specialist_agents.md) for response and trace fields.

In auto mode, a recognized medical query runs fused retrieval. An unknown query
runs the existing Hybrid retriever. The CLI includes Graph in fused retrieval
when --with-graph is set. Use --mode to select bm25, dense, hybrid, graph, or fused
explicitly.

Fused retrieval uses reciprocal rank fusion with the configured Hybrid constant
(default 60). Each retriever contributes 1/(k + rank) per chunk. This makes the
contribution independent of raw BM25, cosine, and graph score scales. A chunk
appears once in the final ranking. The result records the contributing methods,
their ranks and contributions, and any graph claim metadata. When Graph returns
nothing, fused BM25 and Dense use the same candidate depth, score, and tie
ordering as Hybrid.

Install with the orchestration extra, plus database, graph, and embeddings
extras when running the live graph and saved-vector example. Load local database
credentials before enabling graph retrieval. On Windows, use a virtual environment
at a short path if PyTorch installation fails inside a deeply nested checkout.

```powershell
python -m pip install -e ".[orchestration,database,graph,embeddings]"
python -m scripts.run_query_pipeline --query "What is metformin used for?" --chunks PATH_TO_CHUNKS --embeddings PATH_TO_SAVED_EMBEDDINGS --with-graph --top-k 3
```

Neo4j supplies the stored relationship and identifiers. PostgreSQL verifies the
claim and supplies the source passage. The CLI uses existing Sol-generated
document vectors and computes the query vector locally. Its JSON output contains
the cited evidence, routing trace, and structured specialist responses. Answer
generation and TrustScore remain future stages.
# Conversation CLI

Add `--new-conversation` to a generated query to start a session, then use the returned `conversation_id` with `--conversation-id` for follow-ups. Single-turn queries remain available without a conversation ID. See [conversation storage and deletion](conversation_memory.md), [reference resolution](memory_resolution.md), and [memory safety](memory_safety.md).
