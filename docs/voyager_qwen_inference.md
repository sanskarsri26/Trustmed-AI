# Hosted Qwen inference on ASU Voyager

TrustMedAI uses ASU Voyager for grounded generation and model-assisted verification. Both call `https://openai.rc.asu.edu/v1` over HTTPS. Retrieval, deterministic verification, repair control, and TrustScore stay in the application. The query pipeline needs no SSH tunnel or Sol GPU allocation. Saved corpus embeddings from Sol are still used locally for Dense retrieval.

Create an API key in the ASU Voyager portal and save it locally in the configured environment variable. Do not paste the key into chat or commit it. The portal's AI LLM tab links to API keys. Follow the [ASU API setup](https://docs.rc.asu.edu/ai/api/) and load `TRUSTMED_VOYAGER_API_KEY` into the shell that runs TrustMedAI.

The client reads the authenticated `/v1/models` catalog before sending prompts. On November 12, 2026, Voyager returned the exact chat model ID `qwen3-30b-a3b`, a 131,072-token context window, JSON Schema support, and function calling support. The entry did not advertise reasoning-effort control, so the client omits the field for this model. With multiple matching IDs, set `TRUSTMED_VOYAGER_MODEL` to the intended exact catalog ID. If the target is unavailable the client lists related Qwen IDs and stops.

| Setting | Default |
| --- | --- |
| `TRUSTMED_GENERATION_PROVIDER` | `voyager` |
| `TRUSTMED_VOYAGER_BASE_URL` | `https://openai.rc.asu.edu/v1` |
| `TRUSTMED_VOYAGER_API_KEY` | Required |
| `TRUSTMED_VOYAGER_MODEL` | Discover from Voyager |
| `TRUSTMED_VOYAGER_REASONING_EFFORT` | `none` when supported. An explicit setting such as `high` requires the catalog to advertise it. |
| `TRUSTMED_VOYAGER_TIMEOUT_SECONDS` | 240 seconds per request attempt |
| `TRUSTMED_VOYAGER_MAX_RETRIES` | 2 additional attempts for HTTP 429, 502, 503, and 504 |
| `TRUSTMED_VOYAGER_MAX_RETRY_DELAY` | 60 seconds. A longer server-requested delay fails explicitly. |
| `TRUSTMED_VOYAGER_TEMPERATURE` | 0 |
| `TRUSTMED_VOYAGER_MAX_TOKENS` | 640 generation tokens. Explicit thinking levels receive at least 4,096 tokens. |
| `TRUSTMED_VOYAGER_VERIFICATION_WORKERS` | 2 simultaneous passage judgments per answer; accepts 1 through 4. Set to 1 for sequential verification. |

The client uses JSON Schema response formatting when the catalog advertises it. Otherwise it prompts with the same schema and validates the JSON locally. Run this from the repository with the local database and corpus artifacts configured:

```powershell
python -m scripts.run_query_pipeline --query "What is metformin used for?" --chunks data/chunks/expanded_chunks.jsonl --embeddings data/embeddings/expanded-psavjani-841469 --mode fused --with-graph --generate
```

Add `--write-smoke-audit data/reports/voyager-smoke.jsonl` to capture a local JSONL trace. The answer includes the provider, model requested, model returned, request IDs, served reasoning effort, token usage, and latency when supplied by Voyager. The audit contains corpus evidence and should stay local unless intentionally shared.

Verification uses a bounded worker pool and an audit collector isolated to each answer. Canonical database checks stay on the calling thread. Identical checks can be reused within the single repair pass. Each answer also reports generation, verification, scoring, and patient-experience wall times in `verification_metadata.phase_seconds`. See [TrustScore latency](trustscore_latency.md) for diagnosis and validation limits.

The optional legacy path is `--generate --provider sol --sol-endpoint http://127.0.0.1:8765`.

## Live fused verification

The five-question run used local BM25, Dense with the saved Sol embeddings, live PostgreSQL-backed Neo4j graph retrieval, graph-augmented RRF, and the existing specialists. BM25 and Dense each returned 20 candidates per question. Voyager returned `qwen3-30b-a3b-instruct-2507` as the response model on all 24 calls and reported served reasoning effort `none`. The request used the catalog ID `qwen3-30b-a3b`.

| Query | Graph candidates | Published citations | Result | End-to-end latency | Total tokens |
| --- | ---: | ---: | --- | ---: | ---: |
| What is metformin used for? | 1 | 1 | Verified answer | 10.2 s | 2,954 |
| What are symptoms of type 2 diabetes? | 1 | 2 | Verified answer | 10.1 s | 2,941 |
| What does A1C measure? | 0 | 1 | Verified answer | 2.5 s | 1,292 |
| Does metformin affect A1C? | 1 | 0 | Evidence-gap response only. Three tangential claims were withheld and retained in the audit. | 9.4 s | 2,723 |
| What are symptoms of diabetes and what does A1C measure? | 0 | 2 | Verified answer covering both parts | 8.1 s | 2,617 |

The local audit is `data/reports/voyager-fused-closure-final.jsonl`. All five rows recorded raw claim scores with `CALIBRATION_PENDING` and null calibrated claim and answer scores. Calibration still requires reviewed development labels.
