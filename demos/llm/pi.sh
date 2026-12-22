#!/usr/bin/env bash
set -euo pipefail

demo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pi_dir="$demo_dir/../../.runtime/pi"

if [[ "${1:-}" == setup ]]; then
    mkdir -p "$pi_dir"
    npm install --prefix "$pi_dir" --cache "$pi_dir/npm-cache" \
        --ignore-scripts --no-fund --no-audit @earendil-works/pi-coding-agent@1.10.0
    exit
fi

pi="$pi_dir/node_modules/.bin/pi"
if [[ ! -x "$pi" ]]; then
    echo "Nejdřív spusť bash demos/llm/pi.sh setup." >&2
    exit 1
fi

agent_dir="$(mktemp -d)"
trap 'rm -rf -- "$agent_dir"' EXIT

cp "$demo_dir/models.json" "$agent_dir/models.json"
cd "$agent_dir"

mode=()
case "${1:-}" in
    "") ;;
    --json) mode=(--mode json) ;;
    *)
        echo "Použití: bash demos/llm/pi.sh [setup|--json]" >&2
        exit 2
        ;;
esac

"$pi" --agent-dir "$agent_dir" --no-session --offline --no-approve \
    --no-extensions --no-mcp --no-skills --no-prompt-templates --no-context-files \
    --extension "$demo_dir/event.ts" --tools get_event \
    --provider ollama --model qwen3:4b-q4_K_M --thinking off \
    --system-prompt 'Help with the game jam schedule. Only use information returned by the tool.' \
    ${mode[@]+"${mode[@]}"} "$(<"$demo_dir/event-prompt.txt")"
