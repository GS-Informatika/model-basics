#!/usr/bin/env bash
set -euo pipefail

demo_dir="$(cd "$(dirname "$0")" && pwd)"
state_dir="$demo_dir/../../.demo-state/comfy"
comfy_dir="$state_dir/ComfyUI"
python3_path="$(command -v python3)"
comfy_version=v0.3.76
comfy_commit=30c259cac8c08ff8d015f9aff3151cb525c9b702

mkdir -p "$state_dir"
rm -f "$state_dir/setup-complete"
export UV_CACHE_DIR="$state_dir/uv-cache"

if [[ ! -d "$comfy_dir/.git" ]]; then
    git clone --depth 1 --branch "$comfy_version" https://github.com/Comfy-Org/ComfyUI.git "$comfy_dir"
fi
if [[ "$(git -C "$comfy_dir" rev-parse HEAD)" != "$comfy_commit" ]]; then
    printf 'ComfyUI v %s musí být na revizi %s.\n' "$comfy_dir" "$comfy_version" >&2
    exit 1
fi

if [[ ! -x "$state_dir/venv/bin/python" ]]; then
    uv venv --no-python-downloads --python "$python3_path" "$state_dir/venv"
fi
uv pip install --only-binary=:all: --python "$state_dir/venv/bin/python" \
    -r "$comfy_dir/requirements.txt" -c "$demo_dir/constraints.txt"
uv pip check --python "$state_dir/venv/bin/python"

download_model() {
    local category="$1" repo="$2" revision="$3" file="$4" sha256="$5"
    local target="$comfy_dir/models/$category/$file"

    if [[ -f "$target" ]]; then
        return
    fi

    mkdir -p "$(dirname "$target")"
    curl --fail --location --retry 3 --output "$target.part" "https://huggingface.co/$repo/resolve/$revision/$file"
    if [[ "$("$python3_path" -c 'from hashlib import file_digest; import sys; print(file_digest(open(sys.argv[1], "rb"), "sha256").hexdigest())' "$target.part")" != "$sha256" ]]; then
        printf 'Kontrolní součet nesouhlasí pro %s.\n' "$file" >&2
        exit 1
    fi
    mv "$target.part" "$target"
}

download_model checkpoints Comfy-Org/stable-diffusion-1.5 4fddeb7f9096623f1b77f4708feb96126a08a0cf \
    v1-5-pruned-emaonly-fp16.safetensors \
    e9476a13728cd75d8279f6ec8bad753a66a1957ca375a1464dc63b37db6e3916
download_model controlnet comfyanonymous/ControlNet-v1-1_fp16_safetensors ab830a51c5c573a5b85bfdbaa3ae0ab7e1baf5f7 \
    control_lora_rank128_v11p_sd15_canny_fp16.safetensors \
    45053d341ac36d8559ad301438fc08b320421e782a5ec8888ab8af16b7763c6b
download_model loras artificialguybr/pixelartredmond-1-5v-pixel-art-loras-for-sd-1-5 ab43d9e2cf8c9240189f01e9cdc4ca341362500c \
    PixelArtRedmond15V-PixelArt-PIXARFK.safetensors \
    b770d01002510180cd03b5f8c8199fdb41d924c51d4980fc86298d0e4cdf7953

mkdir -p "$comfy_dir/input"
cp "$demo_dir/input/boss.png" "$comfy_dir/input/"
touch "$state_dir/setup-complete"
