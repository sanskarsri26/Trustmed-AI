#!/bin/bash
#SBATCH --job-name=trustmed-grounded-drafts
#SBATCH --account=class_cse57382398fall2026
#SBATCH --partition=public
#SBATCH --qos=class
#SBATCH --nodes=1
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=01:00:00

set -eo pipefail
if [[ $# -ne 4 ]]; then
  echo "Usage: sbatch $0 CODE_DIR MAMBA_ENV INPUT_JSONL OUTPUT_JSONL" >&2
  exit 2
fi
module load mamba/latest
set -u
code="$1"
bash "$code/hpc/qwen/serve_qwen.slurm" &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT
until curl -fsS --max-time 5 http://127.0.0.1:8765/health >/dev/null 2>&1; do
  kill -0 "$server_pid" || { echo "Sol vLLM exited during startup" >&2; exit 1; }
  sleep 5
done
cd "$code"
export PYTHONPATH="$code/src"
mamba run -n "$2" python -m scripts.run_grounded_generation --input "$3" --output "$4"
