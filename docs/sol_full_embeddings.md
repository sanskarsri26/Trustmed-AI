# Sol full-corpus embedding handoff

The four-row smoke test passed on sc051, job 840744: COMPLETED, exit code 0:0,
elapsed 1:55. The writer verified finite float32 vectors of shape (4, 768),
artifact hashes, and chunk/document IDs. It ran Python 3.12.16 with Torch 2.15.0+cpu
and Sentence Transformers 5.7.0. The first model download was unauthenticated;
the full run reuses the cache in offline mode.

Verified account class_cse57382398fall2026; public partition; class QoS.
The full run requests 2 CPUs, 4 GiB, and 15 minutes, using batches of 16.
It uses the unchanged model sentence-transformers/multi-qa-mpnet-base-cos-v1,
revision d51b22a1dfa8184e9258074e56e2875e50612dca. No installation is needed.

## Windows PowerShell, from the repository

```powershell
scp data/chunks/expanded_chunks.jsonl hpc/sol_generate_embeddings.slurm psavjani@sol.asu.edu:trustmed-sol/
```

## Sol login shell

```bash
project=/data/courses/class_cse57382398fall2026/trustmedai
cp "$HOME/trustmed-sol/expanded_chunks.jsonl" "$project/chunks/expanded-${USER}.jsonl"
wc -l "$project/chunks/expanded-${USER}.jsonl"
```

Expect 205 lines. If that matches, submit:

```bash
sbatch --output="$project/logs/%x-%j.out" --error="$project/logs/%x-%j.err" "$HOME/trustmed-sol/sol_generate_embeddings.slurm"
```

Replace JOBID with the new batch job number:

```bash
job=JOBID
sacct -j "$job" --format=JobID,State,ExitCode,Elapsed,AllocCPUS,ReqMem
cat "$project/logs/trustmed-embed-full-$job.out"
cat "$project/logs/trustmed-embed-full-$job.err"
```

Expect COMPLETED, 0:0, and verified shape (205, 768). The job writes vectors.npy,
metadata.jsonl, and manifest.json under embeddings/expanded-USER-JOBID. The writer
checks file hashes and verifies row-to-chunk alignment on readback. If cached model
loading fails, share the error before resubmitting. This job generates artifacts;
the existing retrievers have not been changed to load them.


## Verified full-corpus run

Sol job **841469** completed on sc036 on November 9, 2026 (Arizona time),
with exit code 0:0 and elapsed time 00:04:48. The batch and extern steps also
completed. The stderr log showed the Mamba 2.9.0 banner and successful model
weight loading; no errors or warnings were observed. The output log confirmed
readable, finite vectors and row-to-chunk/document alignment for all 205 chunks.

| Item | Verified value |
| --- | --- |
| Slurm account | class_cse57382398fall2026 |
| Partition / QoS | public / class |
| Requested resources | 2 CPUs, 4 GiB, 15 minutes, no GPU |
| Smoke job | 840744, COMPLETED 0:0, 00:01:55, 4 x 768 |
| Full job | 841469, COMPLETED 0:0, 00:04:48, 205 x 768 |
| Environment | trustmed-embed, Python 3.12.16, NumPy 2.5.4, Torch 2.15.0+cpu |
| Encoder libraries | Sentence Transformers 5.7.0, Transformers 5.22.2 |
| Model | sentence-transformers/multi-qa-mpnet-base-cos-v1 |
| Revision | d51b22a1dfa8184e9258074e56e2875e50612dca |
| Vectors | normalized float32, CPU, batch size 16 |

The course directory was verified writable. The successful output directory is
`/data/courses/class_cse57382398fall2026/trustmedai/embeddings/expanded-psavjani-841469`.
It contains `vectors.npy`, `metadata.jsonl`, and `manifest.json`.
The input SHA-256 matches the Windows expanded chunk file:
`7631f689f430cad84d7d8ceea4eb036795c618d07f733055697c669158f35e05`.
The stdout and stderr logs are in the project logs directory as
`trustmed-embed-full-841469.out` and `trustmed-embed-full-841469.err`.

Milestone 15 is complete. The next recommended milestone is a verified loader
for persisted corpus vectors in Dense/Hybrid: check input, model revision, and
row IDs before use, then compare on-demand versus precomputed rankings on the
same frozen development data. BM25 continues to use the original chunk text.
No changes to runtime retrieval are included in this run.
