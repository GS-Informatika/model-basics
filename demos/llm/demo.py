#!/usr/bin/env python3
import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OLLAMA = "http://127.0.0.1:11434"
Q4 = "qwen3:4b-q4_K_M"
FP16 = "qwen3:4b-fp16"
TOOL = json.loads((ROOT / "tool.json").read_text(encoding="utf-8"))
SCHEDULE = json.loads((ROOT / "schedule.json").read_text(encoding="utf-8"))
EVENT_PROMPT = (ROOT / "event-prompt.txt").read_text(encoding="utf-8").strip()
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def request(path, payload):
    req = urllib.request.Request(
        OLLAMA + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        return OPENER.open(req, timeout=120)
    except urllib.error.HTTPError as error:
        body = error.read().decode(errors="replace")
        raise RuntimeError(f"Ollama HTTP {error.code}: {body}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Ollama na {OLLAMA}: {error.reason}") from error


def chat_payload(messages, model=Q4, *, stream=False, num_predict=120, **options):
    return {
        "model": model,
        "messages": messages,
        "stream": stream,
        "think": False,
        "options": {"num_ctx": 4096, "num_predict": num_predict, **options},
    }


def chat(payload):
    with request("/api/chat", payload) as response:
        return json.load(response)["message"]


def temperature():
    messages = [
        {"role": "system", "content": "In our game, the boss is a radioactive schnitzel."},
        {"role": "user", "content": "Write one funny battle cry. Max 5 words."},
    ]
    for message in messages:
        print(f"{message['role']}: {message['content']}", flush=True)
    for value in (0, 0.9):
        for seed in (17, 29, 42):
            payload = chat_payload(
                messages, num_predict=32, temperature=value, seed=seed, top_k=40, top_p=0.95
            )
            result = chat(payload)
            print(f"temperature={value:<3} seed={seed:<2}  {result['content'].strip()}", flush=True)


def tokens_per_second(data, phase):
    duration = data.get(f"{phase}_duration", 0)
    return data[f"{phase}_count"] * 1_000_000_000 / duration if duration else 0


def benchmark_sample(model, messages):
    # Reset prompt history, then load weights before timing the streamed request.
    for keep_alive in (0, "5m"):
        with request("/api/generate", {
            "model": model, "keep_alive": keep_alive, "stream": False,
            "options": {"num_ctx": 4096},
        }) as response:
            response.read()

    payload = chat_payload(messages, model, stream=True, num_predict=128, temperature=0, seed=42)
    started = time.perf_counter()
    ttft = None
    with request("/api/chat", payload) as response:
        for line in response:
            chunk = json.loads(line)
            if "error" in chunk:
                raise RuntimeError(chunk["error"])
            if ttft is None and chunk.get("message", {}).get("content"):
                ttft = time.perf_counter() - started
            if chunk.get("done") and ttft is not None:
                return (
                    ttft, tokens_per_second(chunk, "prompt_eval"),
                    tokens_per_second(chunk, "eval"), chunk["eval_count"],
                )
    raise RuntimeError("Stream neobsahoval text a závěrečné statistiky.")


def benchmark(runs):
    messages = [{
        "role": "user",
        "content": (
            "We are making a school cafeteria game for a game jam. "
            "The final boss is a radioactive schnitzel. It carries a giant fork, "
            "glows green and splits into two smaller portions when hit. "
            "The player has only a lunch tray and a cup of tea. Spilled soup "
            "makes the floor slippery. Each round, a bell rings and the lunch "
            "line moves forward one spot. Invent eight different attacks for "
            "the schnitzel. Give each attack a name, a warning sign the player "
            "can spot and a way to dodge it."
        ),
    }]
    print(f"{'model':<21} {'TTFT ms':>9} {'prefill t/s':>13} {'decode t/s':>12} {'tokenů':>8}", flush=True)
    for model in (Q4, FP16):
        samples = []
        for _ in range(runs):
            ttft, prefill, decode, tokens = benchmark_sample(model, messages)
            samples.append((ttft * 1000, prefill, decode, tokens))
        ttft, prefill, decode, tokens = map(statistics.median, zip(*samples))
        print(f"{model:<21} {ttft:9.1f} {prefill:13.1f} {decode:12.1f} {tokens:8.0f}", flush=True)


def run_tool(call):
    function = call.get("function", {})
    args = function.get("arguments")
    if function.get("name") != TOOL["name"]:
        result = {"error": "Unknown tool."}
    elif not isinstance(args, dict) or set(args) != {"id"} or not isinstance(args["id"], str):
        result = {"error": "Expected a single string argument named id."}
    else:
        result = SCHEDULE.get(args["id"], {"error": "Unknown event ID."})
    return {
        "role": "tool",
        "tool_name": function.get("name", ""),
        "content": json.dumps(result, ensure_ascii=False),
    }


def trace(label, value):
    print(f"\n{label}\n{json.dumps(value, ensure_ascii=False, indent=2)}", flush=True)


def tools_demo(get_reply):
    tool_schema = [{"type": "function", "function": TOOL}]
    messages = [{"role": "user", "content": EVENT_PROMPT}]
    trace("Klient → model (messages a tools)", {"messages": messages, "tools": tool_schema})
    for _ in range(4):
        payload = chat_payload(messages, temperature=0, seed=42, num_predict=180)
        payload["tools"] = tool_schema
        assistant = get_reply(payload)
        trace("Model → klient (assistant message)", assistant)
        calls = assistant.get("tool_calls") or []
        if not calls:
            return
        messages.append(assistant)
        for call in calls:
            result = run_tool(call)
            trace("Klient → model (výsledek nástroje přidaný do messages)", result)
            messages.append(result)
    raise RuntimeError("Model nedokončil odpověď během čtyř požadavků.")


def replay():
    print("Simulovaná odpověď modelu. Nástroj čte skutečná data z ukázky.")

    def scripted_reply(payload):
        if payload["messages"][-1]["role"] == "user":
            return {
                "role": "assistant", "content": "",
                "tool_calls": [{"function": {"name": TOOL["name"], "arguments": {"id": "playtest"}}}],
            }
        data = json.loads(payload["messages"][-1]["content"])
        return {
            "role": "assistant",
            "content": f"The {data['title']} starts at {data['time']} in room {data['room']}.",
        }

    tools_demo(scripted_reply)


def main():
    parser = argparse.ArgumentParser(description="Lokální ukázky Ollama")
    commands = parser.add_subparsers(dest="demo", required=True)
    commands.add_parser("temperature")
    performance = commands.add_parser("benchmark")
    performance.add_argument("--runs", type=int, default=1)
    commands.add_parser("tools")
    commands.add_parser("replay")
    args = parser.parse_args()

    if args.demo == "benchmark" and args.runs < 1:
        performance.error("--runs musí být alespoň 1")
    try:
        if args.demo == "temperature":
            temperature()
        elif args.demo == "benchmark":
            benchmark(args.runs)
        elif args.demo == "tools":
            tools_demo(chat)
        elif args.demo == "replay":
            replay()
    except (RuntimeError, TimeoutError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
