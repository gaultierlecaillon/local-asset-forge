"""Removes the colour cast of a generated model, using the picture it was built from. No rebuild; about a second.

    forge.py recolor MODEL.glb PICTURE.png [--strength tint] [--out FILE.glb]

The 3D step drifts in colour: a neutral grey paint came out dark and greenish. This compares a neutral area (grey or
white paint) in the model's colour texture with the same kind of area in the picture, and multiplies the whole
texture by one factor per colour channel. Shape, UVs and the other maps are untouched.

    --strength tint   (default) remove the cast, keep the texture's brightness. A texture should hold the paint's
                      own colour; the picture is lit, so matching its brightness washes the model out.
    --strength 0..1   move this far toward the picture's colour and brightness (1: full match)

It needs a neutral area to anchor on: it stops if the model or the picture has almost none (a plain orange boat,
for example). Tested on one model; look at the result. Needs Pillow and numpy.
"""
import io
import json
import os
import struct
import time


def lin(a):
    import numpy as np
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(a):
    import numpy as np
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055) * 255.0


def neutral(rgb, what):
    """Median colour of the neutral, mid-bright pixels (grey or white paint)."""
    import numpy as np
    a = rgb.reshape(-1, 3).astype(float)
    mx, mn = a.max(axis=1), a.min(axis=1)
    keep = ((mx - mn) / np.maximum(mx, 1) < 0.22) & (mx > 70) & (mx < 235)
    if len(a) == 0 or keep.mean() < 0.05:
        raise SystemExit("recolor needs a grey or white area to anchor on; %s has almost none." % what)
    return np.median(a[keep], axis=0)


def main(cfg, args):
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        raise SystemExit("This command needs Pillow and numpy: run with ComfyUI's Python, or `pip install pillow numpy`.")
    t0 = time.time()
    with open(args.glb, "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20:20 + n])
    blob = data[20 + n + 8:]
    try:
        mat = g["materials"][0]["pbrMetallicRoughness"]
        view_index = g["images"][g["textures"][mat["baseColorTexture"]["index"]]["source"]]["bufferView"]
    except (KeyError, IndexError):
        raise SystemExit("%s has no base colour texture." % args.glb)
    bv = g["bufferViews"][view_index]
    tex = Image.open(io.BytesIO(blob[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]])).convert("RGB")
    pixels = np.asarray(tex)
    # Texels that belong to the model: everything but the atlas fill colour (the most common exact colour).
    vals, counts = np.unique(pixels.reshape(-1, 3)[::37], axis=0, return_counts=True)
    used = np.abs(pixels.astype(int) - vals[counts.argmax()]).sum(axis=2) > 6
    pic = np.asarray(Image.open(args.picture).convert("RGB")).astype(float)
    have = neutral(pixels[used], "the model's texture")
    want = neutral(pic[pic.min(axis=2) < 228], "the picture")       # the object, not a white background
    gain = lin(want) / lin(have)
    if args.strength == "tint":
        gain = gain / (gain * np.array([0.2126, 0.7152, 0.0722])).sum()
    else:
        gain = gain ** float(args.strength)
    buf = io.BytesIO()
    Image.fromarray(srgb(lin(pixels.astype(float)) * gain).round().astype(np.uint8)).save(buf, "PNG")
    png = buf.getvalue()
    # Rebuild the binary chunk with the new texture in place of the old one.
    parts, offset = [], 0
    for i in sorted(range(len(g["bufferViews"])), key=lambda i: g["bufferViews"][i].get("byteOffset", 0)):
        v = g["bufferViews"][i]
        chunk = png if i == view_index else blob[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
        pad = (-offset) % 4
        parts += [b"\0" * pad, chunk]
        v["byteOffset"], v["byteLength"] = offset + pad, len(chunk)
        offset += pad + len(chunk)
    binary = b"".join(parts)
    binary += b"\0" * ((-len(binary)) % 4)
    g["buffers"][0]["byteLength"] = len(binary)
    js = json.dumps(g, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    out = args.out or os.path.splitext(args.glb)[0] + "_recolor.glb"
    with open(out, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binary)))
        f.write(struct.pack("<I4s", len(js), b"JSON") + js)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0") + binary)
    print("neutral paint: model %s, picture %s; factors %s" % (have.round(), want.round(), gain.round(2)))
    print("%.1fs  %s" % (time.time() - t0, out))
