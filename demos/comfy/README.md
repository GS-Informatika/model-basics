# ComfyUI · radioaktivní řízek

## Jednorázová příprava

Z kořene repozitáře spusť:

```sh
nix develop
./demos/comfy/setup.sh
```

Setup stáhne ComfyUI, Pythonové závislosti a přibližně 2,3 GB vah. Uloží je do `.demo-state/comfy/` a ověří SHA-256 nově stažených vah.

## Přechod z Ollamy na ComfyUI

- `ollama ps` vypíše modely načtené v paměti.
- `ollama stop <model>` zastaví model a uvolní paměť. Za `<model>` dosaď název ze sloupce `NAME`.

Server Ollamy může běžet dál. Při příštím dotazu model automaticky načte.

## Spuštění

V terminálu s `nix develop` spusť z kořene projektu

```sh
./demos/comfy/run.sh
```

Po startu serveru otevři [ComfyUI](http://127.0.0.1:8188). Terminál nech otevřený, server ukončíš přes Ctrl+C. Na Apple Silicon hledej v logu `Device: mps`. Pro běh na CPU použij `./demos/comfy/run.sh --cpu`.

Do prohlížeče přetáhni soubor z `workflows/` a stiskni **Run**. Workflow používají vestavěné nody a pevný seed. Během samplingu se zobrazuje rychlý náhled z latentu. Hotový obrázek po VAE Decode se spolu s grafem uloží do PNG v `.demo-state/comfy/ComfyUI/output/`.

## Co si vyzkoušet

Boss školní jídelny je radioaktivní řízek se zelenýma očima a obří vidličkou. Zkus ho nejdřív vytvořit jen podle textu. Jak se výsledek změní, když modelu přidáš i náčrt?

| Workflow | Co sledovat |
| --- | --- |
| [01 · Text-to-image](workflows/01-text-to-image.json) | Prompt putuje do CLIP Text Encode. KSampler zpracuje zašuměný latent v 18 krocích. VAE Decode převede výsledek na obraz o velikosti 512 × 512 px. |
| [02 · ControlNet](workflows/02-controlnet.json) | Stejný prompt, seed i sampler. Canny z [náčrtu](input/boss.png) vytvoří mapu hran. ControlNet použije hrany jako další podmínku pro generování. Je vidlička vpravo? Sedí poloha očí? Když nastavíš `strength` na 0, vypneš vliv ControlNetu. |
| [03 · Image-to-image](workflows/03-image-to-image.json) | VAE Encode převede stejný náčrt do latentu. KSampler přidá šum a upraví obraz podle promptu. V promptu je navíc `Watercolor painting`. Porovnej varianty `denoise` 0,35 a 0,60. |
| [04 · LoRA](workflows/04-lora.json) | LoRA Loader připojí adaptér PixelArt Redmond. V obou variantách ponech v promptu `pixel art, PixArFK`. Při stejném promptu a seedu nastav nejdřív obě síly adaptéru na 0 a pak na 0,95. |

Pokud chceš pokračovat v úpravách, přetáhni uložené PNG zpátky do ComfyUI. Obnoví se tím graf i s nastavením.

## Modely

- [Stable Diffusion 1.5 FP16](https://huggingface.co/Comfy-Org/stable-diffusion-1.5) · 2,13 GB.
- [ControlNet 1.1 Canny pro SD 1.5](https://huggingface.co/comfyanonymous/ControlNet-v1-1_fp16_safetensors/blob/main/control_lora_rank128_v11p_sd15_canny_fp16.safetensors) · 136 MB. Komprimovaná varianta se načítá v ControlNet Loaderu.
- [PixelArt Redmond pro SD 1.5](https://huggingface.co/artificialguybr/pixelartredmond-1-5v-pixel-art-loras-for-sd-1-5) · 27 MB. Stylový adaptér se načítá v LoRA Loaderu.
