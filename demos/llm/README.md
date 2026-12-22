# Ollama a Pi

V obou terminálech spusť z kořene projektu `nix develop`. Pro chat, temperature
a volání nástroje přes API stačí Qwen3 4B ve formátu Q4 (2,6 GB).

V prvním terminálu spusť server.

```sh
OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

Ve druhém terminálu stáhni model.

```sh
ollama pull qwen3:4b-q4_K_M
ollama list
```

Pokud už běží Ollama.app a `ollama list` funguje, použij stávající server.

- `ollama ps` vypíše modely načtené v paměti.
- `ollama stop <model>` zastaví model a uvolní paměť. Za `<model>` dosaď název ze sloupce `NAME`.

## CLI a HTTP

```sh
ollama run qwen3:4b-q4_K_M --think=false
```

Zadej „Invent a final boss for a school cafeteria game.“ Chat ukončíš příkazem `/bye`.

### Co posílá aplikace modelu?

Pošli stejnou zprávu přes HTTP. `curl` pošle na lokální server JSON za `-d`.
Pole `model` vybírá model a `messages` obsahuje konverzaci. `num_ctx` nastaví velikost kontextu na 4096 tokenů
a `num_predict` omezí odpověď na 100 tokenů. `jq` výsledek přehledně vypíše.

```sh
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
  "model": "qwen3:4b-q4_K_M",
  "messages": [{"role":"user",
    "content":"Invent a final boss for a school cafeteria game."}],
  "stream": false, "think": false,
  "options": {"num_ctx":4096, "num_predict":100}
}' | jq .
```

Najdi v odpovědi `message.content`. Pak změň `"stream": false` na `"stream": true`
a místo `curl` použij `curl -N`. Uvidíš jednotlivé části odpovědi už během generování.
V posledním záznamu najdeš `done: true`, počty tokenů a časy.

### Kdo si pamatuje bosse?

Nejdřív pošli jen poslední zprávu. Co může model z tohoto requestu zjistit?

```sh
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
  "model": "qwen3:4b-q4_K_M",
  "messages": [
    {"role":"user",
     "content":"Who is our final boss? Answer in one sentence."}
  ],
  "stream": false, "think": false,
  "options": {"temperature":0, "num_ctx":4096, "num_predict":32}
}' | jq -r '.message.content'
```

Teď přidej dvě zprávy. Odpověď s rolí `assistant` jsme si vymysleli sami.

```sh
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
  "model": "qwen3:4b-q4_K_M",
  "messages": [
    {"role":"user",
     "content":"Invent a final boss for a school cafeteria game."},
    {"role":"assistant",
     "content":"The boss is a radioactive schnitzel."},
    {"role":"user",
     "content":"Who is our final boss? Answer in one sentence."}
  ],
  "stream": false, "think": false,
  "options": {"temperature":0, "num_ctx":4096, "num_predict":32}
}' | jq -r '.message.content'
```

Přepiš v odpovědi asistenta „a radioactive schnitzel“ na „a Wi-Fi dumpling“.
Poslední zprávu nech stejnou a porovnej výsledky.

## Temperature

Každý požadavek posíláme samostatně. Zprávou s rolí `system` připomeneme,
kdo je boss naší hry. V další zprávě (`user`) ho požádáme o hlášku před útokem.

```sh
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
  "model": "qwen3:4b-q4_K_M",
  "messages": [{"role":"system",
    "content":"In our game, the boss is a radioactive schnitzel."},
    {"role":"user",
     "content":"Write one funny battle cry. Max 5 words."}],
  "stream": false, "think": false,
  "options": {
    "temperature": 0, "seed": 17,
    "top_k": 40, "top_p": 0.95,
    "num_ctx": 4096, "num_predict": 32
  }
}' | jq -r '.message.content'
```

Změň jen `temperature` z `0` na `0.9`. Pak pro obě hodnoty vyzkoušej
`seed` 17, 29 a 42. Stejných šest požadavků můžeš zopakovat funkcí
[`temperature()`](demo.py).

```sh
python3 demos/llm/demo.py temperature
```

Řízek má před útokem pronést krátkou hlášku. Skript porovná tři seedy
při temperature 0 a 0,9. Při nule čekej shodu napříč seedy, při 0,9 se mohou
návrhy lišit. Shoda dvou výsledků při nenulové hodnotě je také možná. Model,
prompt, top-k a top-p jsou ve všech bězích stejné.

## Kvantizace a rychlost

Pro porovnání stáhni ještě variantu FP16 (8,1 GB).

```sh
ollama pull qwen3:4b-fp16
```

Pošli stejné zadání oběma variantám. Při druhém běhu přepiš jen `model`
na `qwen3:4b-fp16`. Ollama vrací čas v nanosekundách, takže pro výpočet
tokenů za sekundu násobíme počet tokenů miliardou.

```sh
curl http://127.0.0.1:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "qwen3:4b-q4_K_M",
    "messages": [{"role":"system",
      "content":"In our game, the boss is a radioactive schnitzel."},
      {"role":"user",
       "content":"Invent 8 food-themed attacks. Names only."}],
    "stream": false, "think": false,
    "options": {"temperature":0, "seed":42,
                "num_ctx":4096, "num_predict":128}
  }' | jq '{attacks: .message.content, eval_count, eval_duration, tokens_per_second: (.eval_count * 1000000000 / .eval_duration)}'
ollama ps
```

V [demo.py](demo.py) najdeš funkci `benchmark_sample()` pro podrobnější
měření s delším promptem a předem načtenými váhami:

```sh
python3 demos/llm/demo.py benchmark
python3 demos/llm/demo.py benchmark --runs 3
```

První příkaz provede jeden běh pro každý formát. Druhý vypíše mediány tří
běhů. Před měřením skript vyloží z paměti a znovu načte daný model, aby
se předchozí prompt nepoužil z KV cache. Potom odešle stejný požadavek pro
oba formáty. TTFT měří klient od požadavku po první viditelný text. Prefill
a decode počítá z časů a počtů tokenů hlášených Ollamou. Všechna měření
používají vypnutý thinking, kontext 4096 tokenů a limit 128 výstupních
tokenů.

Pokud porovnáváš výsledky s ostatními, poznamenej si hardware, verzi Ollamy
a výstup `ollama ps`. Během měření pozastav generování v ComfyUI.
Jde o orientační měření rychlosti inference. Kvalita odpovědí se musí
ověřovat na samostatné sadě úloh.

## Tool calling

Přečti si [otázku](event-prompt.txt) a [popis funkce](tool.json).
Příkaz `jq` z nich sestaví JSON pro Ollamu. Když příkaz ukončíš před
`| curl`, uvidíš přesně to, co modelu posíláš.

```sh
jq -n --slurpfile tool demos/llm/tool.json \
  --rawfile prompt demos/llm/event-prompt.txt '{
    model: "qwen3:4b-q4_K_M",
    messages: [{role:"user", content:$prompt}],
    tools: [{type:"function", function:$tool[0]}],
    stream: false, think: false,
    options: {temperature:0, seed:42,
              num_ctx:4096, num_predict:180}
  }' | curl http://127.0.0.1:11434/api/chat \
    -H 'Content-Type: application/json' -d @- | jq '.message'
```

V `tool_calls` najdi jméno funkce a argument `id`. Pokud model navrhl
`get_event` s ID `playtest`, vyhledej si odpovídající záznam v [programu](schedule.json).

```sh
jq '.playtest' demos/llm/schedule.json
```

Teď už máš čas a místnost. Jak je dostaneš do kontextu modelu?
V [demo.py](demo.py) funkce `run_tool()` ověří argumenty a sestaví zprávu
s rolí `tool`. Funkce `tools_demo()` přidá do historie návrh modelu i výsledek
a pošle další request. Ve výpisu sleduj, kdy se poprvé objeví místnost B-12.

```sh
python3 demos/llm/demo.py tools
```

### Stejný nástroj v Pi

[Spouštěcí skript](pi.sh) připojí Ollamu podle [models.json](models.json)
a přes `--extension` načte [implementaci nástroje](event.ts).
Přepínačem `--tools get_event` omezí výběr na jedinou funkci.

Před prvním spuštěním použij `setup`. Přes npm nainstaluje
Pi 1.10.0 do `.runtime/pi`.

```sh
bash demos/llm/pi.sh setup
bash demos/llm/pi.sh
```

Pi používá stejnou otázku i program game jamu. S Ollamou komunikuje přes
lokální endpoint `/v1`. Hodnota `apiKey` v konfiguraci je zástupná.

Pro strojově čitelný záznam z Pi můžeš použít JSON mode.

```sh
bash demos/llm/pi.sh --json | jq -c 'select(.type == "tool_execution_start" or .type == "tool_execution_end")'
```

Zkus v `schedule.json` změnit místnost a ověř, že se změna projeví v odpovědi.
I bez spuštěné Ollamy si můžeš projít celou výměnu zpráv. Příkaz `replay`
simuluje odpovědi modelu a volá skutečný nástroj nad tvým souborem.

```sh
python3 demos/llm/demo.py replay
```

Kód používá veřejné rozhraní popsané v [Ollama Tool Calling](https://docs.ollama.com/capabilities/tool-calling), [Ollama OpenAI Compatibility](https://docs.ollama.com/api/openai-compatibility) a [Pi CLI](https://github.com/earendil-works/pi/blob/v1.10.0/packages/coding-agent/docs/cli.md).
