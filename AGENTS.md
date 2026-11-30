# For coding agents

This kit generates game assets on the user's own graphics card. You drive it by writing a JSON jobs file and running one command. Nothing here costs money, but everything shares one GPU with whatever else the user is running.

## Before the first job

1. Run `forge.ps1 doctor` (or `python forge.py doctor`). It exits 0 when every tool is ready and names what is missing otherwise.
2. If ComfyUI is not running, run `forge.ps1 start`. It returns once ComfyUI answers.
3. If weights are missing, tell the user the size from `forge.ps1 setup --list` and ask before downloading: it is several gigabytes.

Settings come from `forge.toml`, looked up from the current folder upward. Run from inside the user's project so the right one is found. Paths in jobs files are relative to the folders in its `[paths]` section.

## Commands

| Command | Reads | Writes |
|---|---|---|
| `image jobs.json` | prompt, up to 3 `refs` | `NAME_sSEED.png` in `[paths] images` |
| `model jobs.json` | one `image` of one object | `NAME_trellis2_sSEED.glb` in `[paths] models` |
| `sound jobs.json` | prompt, `seconds` | `NAME_sSEED.flac` in `[paths] takes` |
| `measure NAME ...` | the takes of a sound job | a table: hits, start, length, peak, brightness, sway, clicks |
| `cut cuts.json` | chosen takes | 16-bit WAV in `[paths] sounds` |
| `glbstat FILE.glb` | a model | triangles, vertices, texture sizes |
| `recolor MODEL.glb PICTURE` | a model and the picture it came from | `NAME_recolor.glb`, with the colour cast removed |
| `free` | | unloads ComfyUI's models, frees graphics memory |

`forge.ps1 COMMAND --help` lists every field of the jobs file. `--out DIR` overrides the output folder. `--config FILE` picks a config.

## How to work

- **Look at what you make.** Open every picture you generate before using it. Check a model's picture against the object you asked for, and run `glbstat` on the GLB.
- **Few seeds first.** Two to four seeds of one job, look, then decide. A batch of fifty that nobody inspects is waste.
- **You cannot hear.** `measure` and a spectrogram (`ffmpeg -i take.flac -lavfi showspectrumpic out.png`) tell you how many hits a take has, where the silence is and whether a loop is steady. They do not tell you whether it sounds good. Make two or three sounds, have the user listen, then continue. Never accept a batch of sounds on measurements alone.
- **Soft or smudged texture on a model:** set `"tex_cfg": 1.5, "tex_steps": 30` in the job, not more triangles or a bigger texture. See "Tuning the texture" in `docs/models.md`.
- **Check which way a model faces** when you place it: the front can point either way along its length.
- **One object, plain white background** for any picture that will become a 3D model. Three-quarter view works well.
- **Name reference pictures in the prompt** as "image 1", "image 2", "image 3", in the order of `refs`.
- **Share the GPU.** A game editor in play mode and a 3D job together can overflow graphics memory: the job then takes several times longer or fails. Use `shape_res: 1024` for small props, and run `free` when a batch is done.
- **Outputs are drafts.** Write into the generated folders, then copy what the user approves into the project proper.
- **Licences are the user's call.** Do not tell the user a generated asset is cleared for release; point them at `docs/licences.md`.

## When something fails

| Message | Do |
|---|---|
| `ComfyUI is not reachable` | `forge.ps1 start` |
| `HTTP 400 ... value_not_in_list` | a weight file is missing: `forge.ps1 doctor` |
| `ComfyUI has no node ...` in doctor | ComfyUI is too old: ask the user to update it |
| a model job fails or crawls | graphics memory: `free`, close the game's play mode, lower `shape_res` |
| `start` says ComfyUI stopped at once | read the log path it printed |
