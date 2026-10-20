# Future ASU HPC work

Embeddings, biomedical model inference, clustering, and evaluation sweeps may later run
on ASU HPC via Slurm. Current ingestion and schema work should run locally on CPU.
The three job scripts are deliberately non-submittable templates, not implemented jobs.
Confirm ASU partition, account, resource requests, modules, environment, and commands
before replacing placeholders and removing the explicit exit guard. No GPU model or
module names are assumed.
