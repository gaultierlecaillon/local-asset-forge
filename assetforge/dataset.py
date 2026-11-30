"""Builds a style LoRA training set from your own pictures and one caption each.

    forge.py dataset captions.json --out DIR --trigger "xyz style" [--src DIR] [--size 1536]

captions.json maps each picture (relative to --src, default: the folder of captions.json) to a caption that says
what is in the picture and nothing about the style: the trigger phrase carries the style.

Each picture is flattened onto white if it is transparent, shrunk to --size on its long side, and saved in --out
beside a .txt file holding "TRIGGER, caption". A contact sheet (dataset_check.jpg) is written next to --out so
the flattening can be looked at before hours of training.
"""
import json
import os


def main(cfg, args):
    try:
        from PIL import Image
    except ImportError:
        raise SystemExit("This command needs Pillow: run with ComfyUI's Python, or `pip install pillow`.")
    with open(args.captions, encoding="utf-8") as f:
        captions = json.load(f)
    src = os.path.abspath(args.src) if args.src else os.path.dirname(os.path.abspath(args.captions))
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    thumbs = []
    for rel, caption in captions.items():
        im = Image.open(os.path.join(src, rel))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im)
        im = im.convert("RGB")
        if max(im.size) > args.size:
            im.thumbnail((args.size, args.size), Image.LANCZOS)
        name = os.path.splitext(rel)[0].replace("\\", "_").replace("/", "_").replace("..", "x")
        im.save(os.path.join(out, name + ".png"))
        with open(os.path.join(out, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(args.trigger + ", " + caption)
        if len(thumbs) < 24:
            t = im.copy()
            t.thumbnail((320, 320))
            thumbs.append(t)
    cols = 6
    sheet = Image.new("RGB", (cols * 320, ((len(thumbs) + cols - 1) // cols) * 320), (128, 128, 128))
    for k, t in enumerate(thumbs):
        sheet.paste(t, ((k % cols) * 320, (k // cols) * 320))
    check = os.path.join(os.path.dirname(out), "dataset_check.jpg")
    sheet.save(check, quality=85)
    print("%d pictures in %s; look at %s" % (len(captions), out, check))
