#!/bin/bash
#SBATCH --job-name=trustmed-qwen
#SBATCH --account=class_cse57382398fall2026
#SBATCH --partition=public
#SBATCH --qos=class
#SBATCH --nodes=1
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=01:00:00

set -euo pipefail
cache="/scratch/$USER/trustmed-hf"
mkdir -p "$cache"
echo "Job $SLURM_JOB_ID on $(hostname)"
nvidia-smi --query-gpu=name,memory.total --format=csv
exec apptainer run --nv --bind /scratch --env "HF_HOME=$cache" \
  /packages/apps/simg/vllm-cu129-nightly-0426.sif \
  Qwen/Qwen3-30B-A3B-Instruct-2507 --revision 0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe \
  --tensor-parallel-size 1 --max-model-len 4096 --max-num-seqs 1 \
  --gpu-memory-utilization 0.92 --enforce-eager --host 127.0.0.1 --port 8765
