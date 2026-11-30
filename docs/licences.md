# Licences

The kit's own code is MIT. It contains no model. `forge.py setup` downloads each model from its publisher, and each model has its own licence, which binds you, not the kit.

This page is what we understood when we checked, in November 2026. It is not legal advice, and licences change: **read each one yourself before you release a game.**

| Model | Used by | Licence | What we understood |
|---|---|---|---|
| [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) (distilled and base), its VAE | `image`, LoRA training | Apache 2.0 | commercial use allowed |
| [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) text encoder, [ComfyUI repack](https://huggingface.co/Comfy-Org/flux2-klein-4B) | `image` | Apache 2.0 | commercial use allowed |
| [TRELLIS.2 4B](https://huggingface.co/microsoft/TRELLIS.2-4B), [ComfyUI repack](https://huggingface.co/Comfy-Org/TRELLIS.2) | `model` | MIT | commercial use allowed |
| [DINOv3 ViT-L](https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m) image encoder, [repack](https://huggingface.co/Comfy-Org/Pixal3D) | `model` | DINOv3 License | commercial use allowed, with conditions on redistributing the weights; read it |
| [BiRefNet](https://huggingface.co/ZhengPeng7/BiRefNet), [repack](https://huggingface.co/Comfy-Org/BiRefNet) | `model` (background removal) | MIT | commercial use allowed |
| [Stable Audio 3](https://huggingface.co/Comfy-Org/stable-audio-3) Small SFX and its text encoder | `sound` | [Stability AI Community License](https://stability.ai/license) | free for commercial use **only while your yearly revenue is under 1 million US dollars**; above that you need a paid licence |
| Pixal3D, MoGe-2 | `model` with `"model": "pixal3d"` (optional, not downloaded) | MIT | commercial use allowed |

Tools the kit runs but does not contain:

| Tool | Licence |
|---|---|
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | GPL-3.0. The kit talks to it over HTTP and includes none of its code. |
| [ai-toolkit](https://github.com/ostris/ai-toolkit), for LoRA training | MIT |
| [ffmpeg](https://ffmpeg.org) | LGPL or GPL, depending on the build |

## Two things to keep in mind

- **Ship what you generate, never the weights.** Your game contains pictures, meshes and sounds, not model files.
- **Who owns a generated asset is a question of law in your country,** not something a model licence settles. If it matters to your release, ask someone qualified.
