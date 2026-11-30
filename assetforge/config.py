"""Finds and reads forge.toml. Every setting has a default, so the file only holds what differs."""
import copy
import os
import tomllib

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULTS = {
    "comfy": {
        "url": "http://127.0.0.1:8199",
        "install": "",      # folder that holds ComfyUI's main.py; empty: Comfy Desktop's install, if there is one
        "python": "",       # the Python that runs ComfyUI; empty: the virtual environment inside the install
        "models": "",       # models folder, for `setup`; empty: Comfy Desktop's shared folder, or <install>/models
        "data": "",         # user, input and output folders of the instance `start` runs; empty: a per-user folder
        "prefix": "forge",  # subfolder used inside ComfyUI's input and output folders
        "extra_args": [],   # more arguments for ComfyUI's main.py
    },
    "paths": {              # relative paths start at the folder that holds forge.toml
        "refs": ".",        # where reference images named in a jobs file are looked up
        "images": "out/images",
        "models": "out/models",
        "takes": "out/takes",
        "sounds": "out/sounds",
    },
    "image": {
        "unet": "flux-2-klein-4b-fp8.safetensors",
        "clip": "qwen_3_4b.safetensors",
        "vae": "flux2-klein-4b-vae.safetensors",
        "lora": "",         # a style LoRA in ComfyUI's loras folder; empty: none
        "lora_strength": 1.0,
        "trigger": "",      # put in front of every prompt while the LoRA is on
        "steps": 4,
        "w": 1024,
        "h": 1024,
        "seeds": [1, 2, 3, 4],
    },
    "model": {
        "trellis2": "trellis_2_int8_convrot.safetensors",
        "pixal3d": "pixal3d_int8_convrot.safetensors",
        "dino": "dino_v3_L_naf_fp32.safetensors",
        "shape_vae": "trellis_2_shape_vae_bf16.safetensors",
        "texture_vae": "trellis_2_texture_vae_bf16.safetensors",
        "moge": "moge_2_vitl_normal_fp16.safetensors",
        "birefnet": "birefnet.safetensors",
        "faces": 10000,
        "tex": 2048,
        "maps": "color",
        "shape_res": 1536,
        "tex_cfg": 1.0,     # texture guidance; 1 is off
        "tex_steps": 12,
        "seeds": [1],
    },
    "sound": {
        "checkpoint": "stable_audio_3_small_sfx.safetensors",
        "clip": "t5gemma_b_b_ul2.safetensors",
        "seconds": 5,
        "steps": 8,
        "cfg": 1.0,
        "seeds": [1, 2, 3, 4, 5, 6],
    },
}


def find(explicit=None):
    """The config file to use, or None: --config, then FORGE_CONFIG, then forge.toml in the current folder or
    any folder above it, then forge.toml beside forge.py."""
    for given in (explicit, os.environ.get("FORGE_CONFIG")):
        if given:
            if not os.path.isfile(given):
                raise SystemExit("Config file not found: %s" % given)
            return os.path.abspath(given)
    folder = os.getcwd()
    while True:
        candidate = os.path.join(folder, "forge.toml")
        if os.path.isfile(candidate):
            return candidate
        parent = os.path.dirname(folder)
        if parent == folder:
            break
        folder = parent
    candidate = os.path.join(KIT, "forge.toml")
    return candidate if os.path.isfile(candidate) else None


def load(explicit=None):
    cfg = copy.deepcopy(DEFAULTS)
    path = find(explicit)
    if path:
        with open(path, "rb") as f:
            given = tomllib.load(f)
        for section, values in given.items():
            if section not in cfg or not isinstance(values, dict):
                raise SystemExit("%s: unknown section [%s]" % (path, section))
            for key, value in values.items():
                if key not in cfg[section]:
                    raise SystemExit("%s: unknown setting %s in [%s]" % (path, key, section))
                cfg[section][key] = value
    cfg["file"] = path
    cfg["root"] = os.path.dirname(path) if path else os.getcwd()
    return cfg


def folder(cfg, name):
    """One of the [paths] folders, absolute."""
    return os.path.normpath(os.path.join(cfg["root"], os.path.expandvars(os.path.expanduser(cfg["paths"][name]))))


def inside(cfg, name, path):
    """A path from a jobs file: absolute as it is, relative inside the named [paths] folder."""
    return path if os.path.isabs(path) else os.path.normpath(os.path.join(folder(cfg, name), path))
