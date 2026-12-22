# Informatika · jak fungují AI modely?

Vymysli finálního bosse školní jídelny, zjisti čas playtestu a vytvoř postavě pixelartovou podobu. V [prezentaci (PDF)](https://github.com/GS-Informatika/model-basics/releases/latest/download/model-basics.pdf) najdeš příklady požadavků na API i nastavení modelů.

## Jak začít

Pokud máš Python 3, můžeš si bez stahování modelů vyzkoušet trénování a simulaci volání nástroje. V terminálu spusť

```sh
git clone https://github.com/GS-Informatika/model-basics.git
cd model-basics
python3 demos/llm/train.py
python3 demos/llm/demo.py replay
```

## Sestavení PDF ze zdrojového kódu

Pro sestavení [prezentace](main.tex) a spuštění lokálních modelů podle návodů níže potřebuješ [Nix](https://nixos.org/download/) se zapnutými funkcemi `nix-command` a `flakes`. Příkazy spouštěj ze složky `model-basics`.

```sh
nix build
open result/model-basics.pdf  # macOS
```

`nix build` sestaví Beamer přes LuaLaTeX a vytvoří v této složce symlink `result`. Pro úpravy prezentace stačí `nix develop` a `latexmk`. Průběžný výstup je `main.pdf`.

## Dema

Z kořene projektu spusť `nix develop`. Shell obsahuje TeX, Ollamu, Python 3.12, uv a Node.js pro Pi. Příprava počítá s Apple Silicon a připojením k internetu. Samotné Ollama, Pi a ComfyUI ukázky po přípravě používají localhost. Váhy pro všechna dema dohromady zaberou zhruba 13 GB, k tomu je potřeba místo na runtimy a jejich závislosti.

1. [Ollama a Pi](demos/llm/README.md) · pro první chat stačí Qwen3 4B ve formátu Q4 (2,6 GB). FP16 využiješ při porovnání rychlosti a Pi při volání nástrojů.
2. [ComfyUI](demos/comfy/README.md) · spusť `./demos/comfy/setup.sh` a pak `./demos/comfy/run.sh`. Otevři `http://127.0.0.1:8188`. Grafy stačí přetáhnout na plátno v prohlížeči.
3. [Trénování modelu s jednou váhou](demos/llm/train.py) · spusť `python3 demos/llm/train.py`. V seznamu `drops` změň dvě mince na vidličky a zkus předpovědět, kam se po 20 krocích posune pravděpodobnost mince. Stačí Python.
4. [Mercury](https://www.inceptionlabs.ai/blog/introducing-inception-api#diffusing-mode) · otevři ukázku pod **Diffusing Mode**. Druhý slide o textové diffusion v příloze postup zobrazuje i bez připojení.
