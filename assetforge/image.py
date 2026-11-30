"""Images from text, with up to three reference pictures and an optional style LoRA: FLUX.2 klein 4B.

    forge.py image jobs.json [--out DIR]

jobs.json is a list of jobs:
    name      file prefix
    prompt    what to draw; the trigger phrase of [image] is added while a LoRA is on
    refs      up to 3 reference pictures, relative to [paths] refs (or absolute); name them in the prompt
              as "image 1", "image 2", "image 3"
    w, h      size in pixels, multiples of 16 (default 1024 x 1024)
    seeds     one picture per seed (default [1, 2, 3, 4])
    lora      a LoRA file in ComfyUI's loras folder; "" turns it off (default: [image] lora)
    lora_strength, trigger, steps    as in [image]

Pictures are saved as NAME_sSEED.png in [paths] images.
"""
import os
import time

from . import comfy, config


def build(cfg, job, seed, refs, prefix):
    c = cfg["image"]
    w, h = job.get("w", c["w"]), job.get("h", c["h"])
    lora = job.get("lora", c["lora"])
    trigger = job.get("trigger", c["trigger"])
    prompt = job["prompt"]
    if lora and trigger and trigger not in prompt:
        prompt = trigger + ", " + prompt
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": c["unet"], "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": c["clip"], "type": "flux2", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": c["vae"]}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["clip", 0]}},
        "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
    }
    model = ["unet", 0]
    if lora:
        g["lora"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": model, "lora_name": lora, "strength_model": job.get("lora_strength", c["lora_strength"])}}
        model = ["lora", 0]
    pos, neg = ["pos", 0], ["neg", 0]
    for i, ref in enumerate(refs):
        g["img%d" % i] = {"class_type": "LoadImage", "inputs": {"image": ref}}
        g["scl%d" % i] = {"class_type": "ImageScaleToTotalPixels", "inputs": {
            "image": ["img%d" % i, 0], "upscale_method": "lanczos", "megapixels": 1.0, "resolution_steps": 16}}
        g["enc%d" % i] = {"class_type": "VAEEncode", "inputs": {"pixels": ["scl%d" % i, 0], "vae": ["vae", 0]}}
        g["rp%d" % i] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": pos, "latent": ["enc%d" % i, 0]}}
        g["rn%d" % i] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": neg, "latent": ["enc%d" % i, 0]}}
        pos, neg = ["rp%d" % i, 0], ["rn%d" % i, 0]
    g.update({
        "guider": {"class_type": "CFGGuider", "inputs": {"model": model, "positive": pos, "negative": neg, "cfg": 1.0}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "sigmas": {"class_type": "Flux2Scheduler", "inputs": {
            "steps": job.get("steps", c["steps"]), "width": w, "height": h}},
        "latent": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "sample": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0],
            "sigmas": ["sigmas", 0], "latent_image": ["latent", 0]}},
        "decode": {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {
            "images": ["decode", 0], "filename_prefix": "%s/%s_s%d" % (prefix, job["name"], seed)}},
    })
    return g


def main(cfg, args):
    ui = comfy.Comfy(cfg)
    out = os.path.abspath(args.out) if args.out else config.folder(cfg, "images")
    refs_root = config.folder(cfg, "refs")
    for job in comfy.jobs(args.jobs):
        refs = [ui.upload(config.inside(cfg, "refs", r), refs_root) for r in job.get("refs", [])]
        if len(refs) > 3:
            raise SystemExit("%s: at most 3 reference pictures" % job["name"])
        for seed in job.get("seeds", cfg["image"]["seeds"]):
            t0 = time.time()
            files = ui.run(build(cfg, job, seed, refs, ui.prefix), "%s seed %d" % (job["name"], seed), poll=0.3)
            for item in files:
                dest = os.path.join(out, "%s_s%d.png" % (job["name"], seed))
                comfy.save(dest, ui.fetch(item))
                print("%5.1fs  %s" % (time.time() - t0, dest), flush=True)
