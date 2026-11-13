# Qwen inference on ASU Sol

These instructions document the historical smoke and optional legacy provider. Normal grounded generation and verification use [ASU Voyager](voyager_qwen_inference.md). Dense retrieval continues to read the saved Sol embedding artifacts.

The Sol deployment smoke test confirmed that the approved fallback model can generate text through the vLLM chat endpoint. This test used a fixed reply and did not exercise TrustMedAI's evidence or claim verification pipeline.

| Setting | Smoke test |
| --- | --- |
| Slurm job and node | `1166124`, `sg030` |
| Model | `Qwen/Qwen3-30B-A3B-Instruct-2507` |
| Revision from the Hugging Face cache | `0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe` |
| Quantization | None |
| GPUs | 1 NVIDIA A100-SXM4, 80 GiB |
| Tensor parallel size | 1 |
| vLLM | `0.19.2rc1.dev212+g8cd174fa3` |
| Sol container | `/packages/apps/simg/vllm-cu129-nightly-0426.sif` |
| Server settings | 4,096-token context, one concurrent sequence, 0.92 GPU memory utilization, eager mode |
| Smoke request | Temperature 0, output cap 32 tokens |
| Result | `Sol smoke test passed.` |

The approved first choice was `Qwen/Qwen3-235B-A22B-GPTQ-Int4` with tensor parallel size 4 on a single node with four H100 GPUs. Slurm rejected the test request under the course account in the `htc` partition with `Requested node configuration is not available`. The 235B model therefore did not run in that allocation. The 30B model ran in the `public` partition.

The smoke launch resolved the model's default revision. Pin the cached revision above with `--revision` on subsequent runs. Model weights were cached under `/scratch/$USER/trustmed-hf`. vLLM bound to `127.0.0.1:8765`, and the smoke request reached it from a Slurm step on the same node.

## Repeat a run

Submit `hpc/qwen/serve_qwen.slurm` from Sol. It pins the verified cache revision and logs the job ID, GPU, and node. Keep the service on the compute node's loopback interface. If compute-node SSH is available for the allocation, use a local forward through the Sol login host with `ssh -N -L 8765:127.0.0.1:8765 -J USER@sol.asu.edu USER@COMPUTE_NODE`.

For JSONL drafts, submit `hpc/qwen/run_grounded_generation.slurm CODE_DIR MAMBA_ENV INPUT_JSONL OUTPUT_JSONL` with `sbatch`. Use absolute paths visible from the compute node and a new output filename. This runs the client on the same node as vLLM. Install the project dependencies in the selected environment first.

### Reusable Windows testing session

Register a public key once using the [ASU SSH key instructions](https://docs.rc.asu.edu/ssh-keys/). Confirm that `ssh -o BatchMode=yes ASURITE@sol.asu.edu true` works over the ASU VPN. A passphrase-protected key must be available to the Windows SSH agent before launching.

Run `hpc/qwen/start_sol_testing.ps1 -Asurite ASURITE -KeepRunning` in PowerShell. The launcher reuses the existing `trustmed-qwen` job or submits the serving script at `~/trustmed-sol/serve_qwen.slurm` for four hours by default. It waits for vLLM and uses the same Windows endpoint, `http://127.0.0.1:8765`, after reconnecting. With `-KeepRunning` it requests another allocation when the current job completes or times out. Slurm queue and model startup still apply between allocations.

Keep the launcher open during testing. Ctrl+C stops its tunnel and job monitoring. An existing allocation can be reused by running the launcher again or released from Sol with `scancel JOB_ID`.

## Structured API smoke

Slurm job `1170201` started vLLM using the pinned serving script. A direct API test asked what A1C measures and supplied one passage. The server returned a structured claim about average blood sugar citing `E1` (request `chatcmpl-8113b8e02683ba51`). A separate verification request returned `SUPPORTED` and explained that the passage directly stated the claim (request `chatcmpl-9b02314b43b146c3`). Both responses ended with `finish_reason: stop`.

## Five-question pipeline smoke

The Windows client connected to job `1170201` on `sg012` through a private SSH tunnel. The repository's opt-in Sol test passed. The five-question run used BM25 retrieval over the expanded corpus, local PostgreSQL citation checks, and the pinned Sol model for generation and verification.

| Question | Result | Citations | Latency |
| --- | --- | ---: | ---: |
| What is metformin used for? | Verified answer | 1 | 6.4 s |
| What are symptoms of type 2 diabetes? | Verified answer | 2 | 22.5 s |
| What does A1C measure? | Verified answer | 1 | 5.2 s |
| Does metformin affect A1C? | Verified background with an explicit evidence gap. The response also included an off-topic comparison. | 3 | 17.5 s |
| What are symptoms of diabetes and what does A1C measure? | Verified answer covering both parts | 2 | 23.8 s |

The local handoff artifact is `data/reports/sol-1170201-grounded-smoke-final.jsonl`. It records query IDs, answers, citations, verification results, claim factors, scoring status, model settings, and latency. All five rows report `CALIBRATION_PENDING`. This smoke used BM25 and did not exercise live Dense, fused, or Neo4j retrieval.

## Fused retrieval closure preflight

The five questions were replayed locally using the pinned query encoder, the saved corpus vectors from Sol job `841469`, and the live Neo4j and PostgreSQL services. BM25 and Dense each returned 20 candidates per question. Graph returned 1, 1, 0, 1, and 0 results, respectively. The current pipeline matched baseline commit `e855076` for query understanding, component results, fused and Hybrid rankings, and specialist responses on all five questions.

The corpus has 13 documents and 205 chunks. The chunk SHA-256 is `7631f689f430cad84d7d8ceea4eb036795c618d07f733055697c669158f35e05`. The saved embedding manifest SHA-256 is `92fe8627ed9fc4e7a0723d463e346af14898211de46b7b33b7368ff46e364a90`. Neo4j contains 9 canonical concepts and 1 semantic edge.
