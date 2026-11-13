# Patient-experience retrieval

The query CLI accepts `--with-experiences` to read the separate PostgreSQL corpus. The policy runs for lived-experience wording, such as “what do patients say” and “day to day.” Clinical questions without these cues skip experience retrieval.

```text
Clinical corpus   → Existing BM25 / Dense / Graph / RRF → E citations
Experience corpus → Experience BM25 / optional Dense / RRF → P citations
```

Use `--experience-dense` to enable a separate in-memory embedding matrix using the same pinned model. Existing authoritative embedding artifacts remain unchanged. Experience results retain source, URL, rank, document and chunk IDs, and contributing retrievers. Exact normalized duplicates are collapsed before ranking. A set of search hits cannot establish how often an experience occurs in a population.

For a versioned experience matrix, run `python -m scripts.generate_embeddings --chunks EXPERIENCE_CHUNKS.jsonl --output EXPERIENCE_EMBEDDINGS`. This writes an independent matrix, metadata, and manifest with its own corpus hash. Pass those paths as `--experience-chunks` and `--experience-embeddings` with `--with-experiences`. The loader validates the manifest and checks that its chunks match the PostgreSQL experience corpus.
