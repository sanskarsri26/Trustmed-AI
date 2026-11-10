# Sol embedding smoke test handoff

Verified from the login diagnostics: account class_cse57382398fall2026, QoS class,
CPU nodes in public, writable course storage, and mamba/latest 2.9.0. The module's
base Python 3.14.7 is not used for dependency installation. Code and cache stay
under the user's home; only test input, logs, and outputs use course storage.
The job requests two CPUs, 4 GiB, and 15 minutes, with no GPU allocation.
See [ASU Slurm guidance](https://docs.rc.asu.edu/partitions-and-qos/) and
[ASU Python guidance](https://docs.rc.asu.edu/python/).

## 1. Transfer

On Sol, create a home transfer directory:

```bash
mkdir -p "$HOME/trustmed-sol/code"
```

In a separate local PowerShell from the repository, upload the two generated files.
This transfer may prompt for Duo.

```powershell
scp data/hpc_transfer/sol_smoke.zip data/hpc_transfer/smoke.jsonl psavjani@sol.asu.edu:trustmed-sol/
```

Back on Sol, unpack and copy your smoke input:

```bash
module load mamba/latest
python -m zipfile -e "$HOME/trustmed-sol/sol_smoke.zip" "$HOME/trustmed-sol/code"
project=/data/courses/class_cse57382398fall2026/trustmedai
mkdir -p "$project/chunks" "$project/embeddings" "$project/logs"
cp "$HOME/trustmed-sol/smoke.jsonl" "$project/chunks/smoke-${USER}.jsonl"
```

Use the existing team project directory instead if your team already agreed on a
different location; in that case edit the project path in the job to match. No class
permission changes are needed. The bundle contains selected Python sources, the
embedding script, its config, project dependencies, and the smoke job. It contains
no environments, credentials, model weights, or full corpus.

## 2. Set up once, on a compute node

From the login shell:

```bash
srun --account=class_cse57382398fall2026 --partition=public --qos=class --cpus-per-task=2 --mem=8G --time=00:30:00 --pty bash -l
```

Wait until your shell is on a compute node. Then run the following one at a time,
stopping if a command errors. If trustmed-embed already exists, inspect and reuse it
rather than recreating it. The CPU wheel index is documented by
[PyTorch](https://pytorch.org/get-started/additional-platforms/).

```bash
hostname
module load mamba/latest
mamba create -n trustmed-embed --override-channels -c conda-forge python=3.12 pip numpy pydantic pyyaml -y
source activate trustmed-embed
python --version
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install "$HOME/trustmed-sol/code[embeddings]"
python -m pip check
python -m pip freeze > "$HOME/trustmed-sol/environment-freeze.txt"
exit
```

The last command returns you to the login shell. The model downloads on first job
use and is reused from the user cache at $HOME/.cache/trustmed-hf. If the compute
node cannot reach Hugging Face, stop and share the error; do not repeatedly submit.

## 3. Submit and collect evidence

On the login shell:

```bash
project=/data/courses/class_cse57382398fall2026/trustmedai
sbatch --output="$project/logs/%x-%j.out" --error="$project/logs/%x-%j.err" "$HOME/trustmed-sol/code/hpc/sol_embedding_smoke.slurm"
```

Replace JOBID below with the numeric ID printed by sbatch:

```bash
job=JOBID
sacct -j "$job" --format=JobID,State,ExitCode,Elapsed,AllocCPUS,ReqMem
cat "$project/logs/trustmed-embed-smoke-$job.out"
cat "$project/logs/trustmed-embed-smoke-$job.err"
ls -lh "$project/embeddings/smoke-${USER}-$job"
```

Wait for COMPLETED and exit code 0:0. Expected shape is (4, 768) for the pinned
MPNet model. The job reopens the artifacts, checks hashes, verifies finite values,
and checks every row's chunk/document ID against the input. The manifest records
the actual environment versions, revision, normalization and input SHA-256.
Paste the job state and both logs. Only then prepare the full-corpus job.

```text
Windows: code + four test chunks -> Sol home / course chunks
Sol login: submit -> Slurm compute: pinned encoder -> vectors + row IDs + hashes
                                                     -> validate before scale-up
```

Local development and retrieval experiments remain on Windows. Sol provides batch
compute, not a new TrustMedAI runtime layer. Each vector row maps to its chunk and
document IDs so future dense and hybrid experiments can compare the exact passages
searched by BM25. Existing retrievers are unchanged; this is artifact generation
and validation, not integration of a persisted index into retrieval.
