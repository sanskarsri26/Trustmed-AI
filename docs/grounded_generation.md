# Grounded generation

```text
Query → Retrieval → Specialists → GroundingRequest
      → Qwen draft → Claim verification → TrustScore
      → Optional repair and rescore → Verified answer
```

The local pipeline selects specialist and graph-backed passages and fills from ranked retrieval. It prefers one passage per source family before adding more from that family. Request defaults are eight passages, two per document, and a conservative 2,200-byte budget for serialized evidence records. The request records omitted chunks and assigns evidence IDs in selection order.

The request carries a trace ID, question, resolved concepts, intents, specialist statuses and evidence selections, passages and provenance, evidence counts, limitations, and pipeline version. The model sees passages as JSON string fields and is instructed to treat their content as data. It returns structured claim text and evidence IDs through the ASU Voyager chat endpoint.

Use `scripts.run_query_pipeline --generate` with the Voyager credential configured to run the verified path. Supply a reviewed calibration artifact with `--calibration` when available. Use `--request-id` to keep a stable evaluation query ID. The command returns the final answer and claim audit as JSON.

Use `--write-grounding-request` to append requests to a JSONL file for Sol batch inference. Batch output contains unpublished drafts, query IDs, settings, and latency. Use the final pipeline JSON for evaluation of verified answers. No benchmark split is executed by these commands.

Use `--generate --mode fused --with-graph --write-smoke-audit PATH` to append the full retrieval and generation trace. The smoke audit includes counts per retriever, fused evidence IDs, specialist selections, the grounding evidence, verified and withheld claims, raw scores, and the rendered answer.

Voyager is the default generation and verification provider. The validated 30B Sol deployment remains available for explicit legacy use. The saved Sol corpus embeddings remain the input to local Dense retrieval. See [Voyager setup](voyager_qwen_inference.md) and [historical Sol deployment](sol_qwen_inference.md).

Ordinary tests inject fake generation and verification or mock the Voyager HTTP client. HTTP errors, timeouts and malformed responses lead to a limited answer with a recorded reason. The selected provider does not fall back to another model.
