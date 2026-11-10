# Future ASU HPC work

Embeddings, biomedical model inference, clustering, and evaluation sweeps may later run
on ASU HPC via Slurm. Current ingestion and schema work should run locally on CPU.
The three job scripts are deliberately non-submittable templates, not implemented jobs.
Confirm ASU partition, account, resource requests, modules, environment, and commands
before replacing placeholders and removing the explicit exit guard. No GPU model or
module names are assumed.


## Verified Sol smoke test

The smoke run used the CSE 573 Slurm account, class QoS, public CPU nodes, writable
course storage, and mamba/latest (2.9.0). The smoke job uses two CPUs, 4 GiB, and
15 minutes. Follow [the smoke handoff](../docs/sol_embedding_smoke.md) to transfer
the bundle, install in an isolated environment on a compute node, and submit.
Do not submit the older template jobs. Smoke job 840744 passed. See the
[full-corpus handoff](../docs/sol_full_embeddings.md) for the next batch job.
