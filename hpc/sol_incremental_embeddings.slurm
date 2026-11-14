#!/bin/bash
#SBATCH --job-name=trustmed-embed-incremental
#SBATCH --partition=public
#SBATCH --qos=class
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G

set -eo pipefail
module load mamba/latest
set -u
if [[ $# -ne 5 ]]; then
    echo "Usage: sbatch $0 CODE CHUNKS OUTPUT PREVIOUS_CHUNKS PREVIOUS_EMBEDDINGS" >&2
    exit 2
fi
code=$1
export HF_HOME="${HF_HOME:-$HOME/.cache/trustmed-hf}"
export HF_HUB_OFFLINE=1
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export PYTHONPATH="$code/src"
export PYTHONUNBUFFERED=1
mamba run -n trustmed-embed python "$code/scripts/generate_embeddings.py" \
    --config "$code/configs/retrieval.yaml" --chunks "$2" --output "$3" \
    --previous-chunks "$4" --previous-embeddings "$5" --device "${TRUSTMED_EMBED_DEVICE:-cpu}"
