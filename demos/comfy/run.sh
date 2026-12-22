#!/usr/bin/env bash
set -euo pipefail

demo_dir="$(cd "$(dirname "$0")" && pwd)"
state_dir="$demo_dir/../../.demo-state/comfy"

if [[ ! -f "$state_dir/setup-complete" ]]; then
    printf 'Nejdřív spusťte %s/setup.sh v nix develop.\n' "$demo_dir" >&2
    exit 1
fi

cd "$state_dir/ComfyUI"
export PYTORCH_ENABLE_MPS_FALLBACK=1
exec "$state_dir/venv/bin/python" main.py \
    --listen 127.0.0.1 --port 8188 --disable-api-nodes --disable-all-custom-nodes \
    --preview-method latent2rgb "$@"
