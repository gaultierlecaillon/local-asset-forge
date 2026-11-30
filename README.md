<div align="center">

# local-asset-forge

**Tell your coding agent what your game needs.<br>It makes the picture, the 3D model and the sound on your own graphics card.**

No credits. No cloud. No account.

![licence MIT](https://img.shields.io/badge/licence-MIT-2ea44f)
![runs on your GPU](https://img.shields.io/badge/runs%20on-your%20GPU-f59e0b)
![ComfyUI 0.44+](https://img.shields.io/badge/ComfyUI-0.44%2B-3b82f6)
![agent ready](https://img.shields.io/badge/agent-ready-8b5cf6)

<img src="docs/media/warship_float.gif" width="640" alt="A weathered grey warship version of the Benchy boat crossing the frame on open sea, smoke trailing from its chimney">

*One photo and one sentence in. A textured 3D model out, under way in a game engine. [Watch it with sound](docs/media/warship_float.mp4).*

</div>

---

## The Benchy test

3D printing has [3DBenchy](https://www.3dbenchy.com), the little boat everyone prints first to see what their printer gets wrong. We ran it through the kit for the same reason, and asked for more than a copy: the same boat, as a rusty warship.

### 1. One photo, one sentence

<img src="docs/media/benchy_input.jpg" width="360" alt="A photo of an orange 3D-printed Benchy boat">

A single photo of a printed Benchy is the reference. The prompt names it as "image 1" and says what to change:

```json
[{"name": "warship", "refs": ["examples/benchy/benchy_photo.png"], "seeds": [1, 2, 3, 4],
  "prompt": "the boat from image 1, exactly the same shape, proportions and camera angle, repainted as a realistic weathered warship: matte grey naval paint on the hull and cabin, a dark red anti-fouling band below the waterline, rust streaks running down from the seams and the hawsehole, chipped paint on the edges, a white hull number 01 painted on the bow, a soot-blackened chimney top, worn steel deck, photorealistic scale model, single object, plain white background, soft even studio light"}]
```

```powershell
.\forge.ps1 image examples\benchy\1_image.json
```

### 2. The picture

<img src="docs/media/warship_picture.jpg" width="420" alt="The generated picture: the same boat repainted grey with rust, a red waterline band and a white 01 on the bow">

Four repaints in about 4 seconds each. This is seed 4. The image model keeps the idea of the boat, not its exact proportions, so look at all four before choosing.

### 3. The 3D model

```json
[{"name": "warship", "image": "out/images/warship_s4.png", "faces": 20000, "tex": 2048,
  "maps": "full", "tex_cfg": 1.5, "tex_steps": 30, "seeds": [1]}]
```

```powershell
.\forge.ps1 model examples\benchy\2_model.json
.\forge.ps1 recolor out\models\warship_trellis2_s1.glb out\images\warship_s4.png
```

<img src="docs/media/warship_final.jpg" width="820" alt="The generated warship model from four angles">

19,974 triangles, three 2048 textures (colour, metal and roughness, relief), an 8.9 MB GLB, in 5 to 8 minutes. The back and the deck, which the picture never showed, are invented. `recolor` removes the green cast the 3D step gives to grey paint.

### 4. In the engine

<img src="docs/media/warship_unity.jpg" width="820" alt="The warship model crossing an ocean under a midday sky, smoke trailing from its chimney, rendered in Unity">

The GLB dropped into a Unity HDRP scene: an ocean, a midday sky, a script that makes the hull ride the swell while it moves, and exhaust smoke from the chimney. The clip at the top of this page is ten seconds of that scene, filmed by a fixed camera. The scene scripts and the steps are in [examples/benchy](examples/benchy/#5-the-unity-scene); Unity is not part of the kit, and any engine that reads GLB would do.

**The sound part of the kit does not work well yet.** The example includes a water loop made with it (`3_sound.json`, `4_cuts.json`), but it was not good enough for the clip. What you hear in the clip is not from the kit: the sea ambience and the diesel engine are two free samples we downloaded from Freesound, and the engine's drop in pitch as the boat passes is added in the mix and exaggerated.

---

```mermaid
flowchart LR
    P([your prompt]) --> I["<b>image</b><br>FLUX.2 klein 4B<br>1.5 s"]
    I --> M["<b>model</b><br>TRELLIS.2<br>1 to 6 min"]
    M --> G([GLB in your engine])
    P --> S["<b>sound</b><br>Stable Audio 3<br>under 1 s"]
    S --> C["<b>measure</b> and <b>cut</b>"]
    C --> W([WAV in your engine])
```

## Start with your agent

Open your game project in Claude Code, Cursor, Codex or any agent that can run commands, and paste this:

```text
Set up https://github.com/gaultierlecaillon/local-asset-forge for this project.
Clone it next to the project and read its AGENTS.md first.
Run its doctor command and tell me what is missing.
Before downloading any model weights, tell me the size and wait for my yes.
Then write a forge.toml at the root of this project and generate the example
water pump picture to prove it works. Show me the picture.
```

The agent finds everything it needs in [AGENTS.md](AGENTS.md): the commands, how to check its own work, and what to ask you before doing. Claude Code loads it by itself through `CLAUDE.md`.

After that, you just ask:

> *"Draw four versions of a rusty mailbox on a white background. I'll pick one, then make it a 6,000-triangle model."*

> *"I need a short metal clink for picking up a coin. Make three, I'll listen."*

> *"Same style as `Art/style_sheet.png`: a lantern post, a bench and a signpost."*

## What it makes

| Command | You give | You get | Time on an RTX 5070 Ti |
|---|---|---|---|
| `image` | a prompt, up to 3 reference pictures, your own style LoRA if you have one | PNG | 1.5 s (3.5 to 9 s with references) |
| `model` | one picture of an object | a textured GLB at your triangle budget | 1 to 6 min |
| `sound` | a prompt | FLAC takes, then cut and looped WAV | under 1 s a take |

Under it is a local [ComfyUI](https://github.com/Comfy-Org/ComfyUI), driven over its HTTP API. Every node the kit uses ships with ComfyUI: no custom node pack, no compiled extension, no Blender.

## Why agents get on with it

- **Jobs are JSON files, results are files.** Nothing to click, nothing to parse from a web page.
- **`doctor` exits 0 or says exactly what is missing.** It builds the graph each tool would send and asks ComfyUI whether it has every node and every model file in it.
- **Errors say what to do next**, in one line.
- **One `forge.toml` at your project root** sets where references are read and where assets land. The kit finds it from any folder inside the project.
- **`free` gives the graphics memory back** to your game engine when a batch is done.
- **It keeps the agent honest.** An agent cannot hear, and it cannot tell a good sound from an ugly one by numbers. AGENTS.md tells it to make a few, show or play them to you, and only then go on.

## What you need

| | |
|---|---|
| **Graphics card** | NVIDIA with 16 GB of memory. Images and sound need less; the 3D model is the hungry one. |
| **ComfyUI** | 0.44 or newer. [Comfy Desktop](https://www.comfy.org/download) is found automatically. |
| **Disk** | about 25 GB of model weights, downloaded once: 12.3 GB for images, 9.0 GB for models, 3.5 GB for sound. Install one tool or all three. |
| **ffmpeg** | on your PATH, for `measure` and `cut` only. |
| **Python** | 3.11 or newer with Pillow and numpy. ComfyUI's own Python has all of it, and `forge.ps1` uses it for you. |

Built and tested on one machine: Windows 11, RTX 5070 Ti, 32 GB of RAM. Linux and macOS are untested; the Python is plain standard library and should run, but set `[comfy]` in `forge.toml` by hand.

<details>
<summary><b>Set it up by hand</b></summary>

```powershell
git clone https://github.com/gaultierlecaillon/local-asset-forge.git
cd local-asset-forge
Copy-Item forge.example.toml forge.toml   # your settings; every line is optional

.\forge.ps1 setup          # downloads the weights (asks ComfyUI what is already there)
.\forge.ps1 start          # runs ComfyUI without a window on port 8199
.\forge.ps1 doctor         # says which tools are ready, and what is missing
```

`setup image`, `setup model` or `setup sound` installs one tool. `setup --list` downloads nothing. A download that stops is resumed by the next run. Without PowerShell, call `python forge.py ...` with any Python 3.11+ that has Pillow and numpy.

`doctor` should end like this:

```
image  ready
model  ready
sound  ready
```

Then the whole chain, from the examples:

```powershell
.\forge.ps1 image examples\image_jobs.json     # out\images\water_pump_s1.png, ...
.\forge.ps1 model examples\model_jobs.json     # out\models\water_pump_trellis2_s1.glb
.\forge.ps1 glbstat out\models\water_pump_trellis2_s1.glb

.\forge.ps1 sound examples\sound_jobs.json     # out\takes\bar_clink_s1.flac, ...
.\forge.ps1 measure bar_clink motor_hum        # sort the takes by numbers, then listen
.\forge.ps1 cut examples\cuts.json             # out\sounds\bar_clink_1.wav, motor_hum_loop.wav

.\forge.ps1 free                               # give the graphics memory back
```

</details>

<details>
<summary><b>What a jobs file looks like</b></summary>

A JSON list, one entry per asset. `.\forge.ps1 image --help` lists every field.

```json
[
  {
    "name": "water_pump",
    "seeds": [1, 2],
    "prompt": "a small portable water pump machine, ..., single object, three-quarter view, plain white background"
  }
]
```

</details>

<details>
<summary><b>Use it in your game project</b></summary>

Put a `forge.toml` at the root of your project. Relative paths in it start at that folder.

```toml
[paths]
refs = "Art"                    # reference pictures in jobs files are relative to this
images = "Art/generated"
models = "Art/generated3d"
takes = "Art/takes"
sounds = "Assets/Audio"

[image]
lora = "my_style_v1.safetensors"
trigger = "mystyle style"
```

Then call the kit by its path, or add it to your project as a git submodule:

```powershell
C:\tools\local-asset-forge\forge.ps1 image Art\jobs\props.json
```

</details>

## One art style across the whole game

Out of the box the pictures are in the model's own taste. To get every prop, scene and texture in *your* look, train a small style LoRA on your concept art: about 60 pictures and two hours on the same graphics card. [The guide](docs/style-lora.md) has the settings that worked and the mistakes to skip.

## What it does not do

We would rather you know now.

- **Rigging and animation.** Characters still need another route.
- **Music and voices.** Only short effects and loops were tried.
- **Judge quality.** `measure` tells one hit from three and a steady loop from a pulsing one. We once kept 54 sounds by numbers alone and threw all of them away after one listen.
- **Exact shapes from words.** An unusual shape described only in a prompt often comes out wrong. Draw several seeds, or give a sketch as a reference.

## Guides

| | |
|---|---|
| [Images](docs/images.md) | prompts, reference pictures, what goes wrong |
| [3D models](docs/models.md) | what picture to feed it, budgets, maps, memory, texture tuning from eleven test builds |
| [The Benchy as a warship](examples/benchy/) | a full worked example: photo, prompt, model, sound and a Unity scene, with the job files and scripts |
| [Sound](docs/sound.md) | prompts, sorting takes, loops, and why your ear still decides |
| [Your own style LoRA](docs/style-lora.md) | keeping every picture in one art style |
| [Licences](docs/licences.md) | what each model allows; read it before you ship |
| [AGENTS.md](AGENTS.md) | how a coding agent should drive the kit |

## Licence

The kit is MIT. The models are not ours and each has its own licence: the kit downloads them from their publishers and ships none of them. One of them, the sound model, is free for commercial use only under a revenue limit. See [docs/licences.md](docs/licences.md).
