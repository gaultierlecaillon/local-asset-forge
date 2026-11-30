"""Sound effects and loops from text: Stable Audio 3.

    forge.py sound jobs.json [--out DIR]

jobs.json is a list of jobs:
    name      file prefix
    prompt    what is heard, in plain words: the source, the material, how many hits, the place
    seconds   length of the take (default 5); the sound may end sooner and leave silence
    seeds     one take per seed (default [1, 2, 3, 4, 5, 6])
    model     a checkpoint in ComfyUI's checkpoints folder (default: [sound] checkpoint)
    steps     default 8 (the distilled models); the "_base" models want about 50
    cfg       default 1 (the distilled models); the "_base" models want about 7
    negative  only heard by the "_base" models

Takes are saved as NAME_sSEED.flac (44.1 kHz stereo) in [paths] takes.
Sort them with `forge.py measure`, then cut, level and loop the chosen ones with `forge.py cut`.
"""
import os
import time

from . import comfy, config


def build(cfg, job, seed, prefix):
    c = cfg["sound"]
    return {
        "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": job.get("model", c["checkpoint"])}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": c["clip"], "type": "stable_audio", "device": "default"}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": job["prompt"], "clip": ["clip", 0]}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": job.get("negative", ""), "clip": ["clip", 0]}},
        "latent": {"class_type": "EmptyLatentAudio", "inputs": {
            "seconds": float(job.get("seconds", c["seconds"])), "batch_size": 1}},
        "sample": {"class_type": "KSampler", "inputs": {
            "model": ["ckpt", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["latent", 0],
            "seed": seed, "steps": job.get("steps", c["steps"]), "cfg": job.get("cfg", c["cfg"]),
            "sampler_name": "lcm", "scheduler": "simple", "denoise": 1.0}},
        "decode": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["sample", 0], "vae": ["ckpt", 2]}},
        "save": {"class_type": "SaveAudio", "inputs": {
            "audio": ["decode", 0], "filename_prefix": "%s/%s_s%d" % (prefix, job["name"], seed)}},
    }


def main(cfg, args):
    ui = comfy.Comfy(cfg)
    out = os.path.abspath(args.out) if args.out else config.folder(cfg, "takes")
    for job in comfy.jobs(args.jobs):
        for seed in job.get("seeds", cfg["sound"]["seeds"]):
            t0 = time.time()
            files = ui.run(build(cfg, job, seed, ui.prefix), "%s seed %d" % (job["name"], seed), poll=0.3)
            for item in files:
                dest = os.path.join(out, "%s_s%d.flac" % (job["name"], seed))
                comfy.save(dest, ui.fetch(item))
                print("%5.1fs  %s" % (time.time() - t0, dest), flush=True)
