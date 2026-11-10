#!/bin/bash
#SBATCH --job-name=trustmed-embed-smoke
#SBATCH --account=class_cse57382398fall2026
#SBATCH --partition=public
#SBATCH --qos=class
#SBATCH --time=00:15:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G

set -eo pipefail
module load mamba/latest
set -u
project="/data/courses/class_cse57382398fall2026/trustmedai"
code="$HOME/trustmed-sol/code"
input="$project/chunks/smoke-${USER}.jsonl"
output="$project/embeddings/smoke-${USER}-${SLURM_JOB_ID}"
export HF_HOME="$HOME/.cache/trustmed-hf"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export PYTHONUNBUFFERED=1
echo "Job $SLURM_JOB_ID on $(hostname); input=$input output=$output"
mamba run -n trustmed-embed python --version
mamba run -n trustmed-embed python "$code/scripts/generate_embeddings.py" \
  --config "$code/configs/retrieval.yaml" --chunks "$input" --output "$output" \
  --batch-size 4 --device cpu
