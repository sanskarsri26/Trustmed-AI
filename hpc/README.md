# Future ASU HPC work

Embeddings, biomedical model inference, clustering, and evaluation sweeps may later run
on ASU HPC via Slurm. Current ingestion and schema work should run locally on CPU.
The three job scripts are deliberately non-submittable templates, not implemented jobs.
Confirm ASU partition, account, resource requests, modules, environment, and commands
before replacing placeholders and removing the explicit exit guard. No GPU model or
module names are assumed.

Dense embedding generation becomes a candidate for HPC when the corpus grows substantially.
The current five-document experiment runs on local CPU. The encoder adapter accepts CPU,
CUDA, or automatic device selection and batch size without changing the retrieval API.
No embedding index persistence or production dense Slurm job is implemented. The same
model/configuration can later be used by an ASU embedding job after resources are confirmed.
