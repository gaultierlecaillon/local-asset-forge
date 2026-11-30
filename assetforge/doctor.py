"""Checks that this machine can run each tool, and says what is missing.

    forge.py doctor

For each tool it builds the graph the tool would send, then asks ComfyUI whether it knows every node in it and
has every model file the graph names. So the check follows the code: nothing here lists nodes or files by hand.
"""
import shutil
import sys

from . import comfy, config, image, install, model, sound

TESTED = "0.44.0"


def choices(spec):
    """The allowed values of a node input, when ComfyUI lists them; else None."""
    if not isinstance(spec, list) or not spec:
        return None
    if isinstance(spec[0], list):
        return spec[0]
    if spec[0] == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict):
        return spec[1].get("options")
    return None


def problems(info, graph):
    found = []
    for node in graph.values():
        cls = node["class_type"]
        if cls not in info:
            found.append("ComfyUI has no node %s" % cls)
            continue
        if cls == "LoadImage":
            continue  # the picture is uploaded by the job
        known = {}
        for group in ("required", "optional"):
            known.update(info[cls].get("input", {}).get(group, {}))
        for name, value in node["inputs"].items():
            allowed = choices(known.get(name))
            if isinstance(value, str) and allowed is not None and value not in allowed:
                kind = "model file" if "." in value else "choice"
                found.append("%s: %s %s is not there" % (cls, kind, value))
    return found


def main(cfg, args):
    ok = True
    print("Config        %s" % (cfg["file"] or "none found: defaults (copy forge.example.toml to forge.toml)"))
    print("Python        %s" % sys.version.split()[0])
    for mod, use in (("PIL", "reference pictures and the model tool"), ("numpy", "measure and cut")):
        try:
            __import__(mod)
            print("%-13s yes" % ("Pillow" if mod == "PIL" else mod))
        except ImportError:
            print("%-13s MISSING: needed for %s" % ("Pillow" if mod == "PIL" else mod, use))
            ok = False
    print("ffmpeg        %s" % ("yes" if shutil.which("ffmpeg") else "MISSING: needed for measure and cut"))
    print("ComfyUI found %s" % (install.install_folder(cfg) or "no install found (fine if you start it yourself)"))
    print("Models folder %s" % (install.models_folder(cfg) or "not found: set [comfy] models to use setup"))

    ui = comfy.Comfy(cfg)
    if not ui.alive():
        print("ComfyUI       NOT RUNNING at %s: run `forge.py start`, then doctor again" % ui.url)
        raise SystemExit(1)
    stats = ui.stats()
    version = stats["system"].get("comfyui_version", "?")
    note = "" if version == TESTED else "  (the kit was tested on %s; newer versions may rename nodes)" % TESTED
    print("ComfyUI       %s at %s%s" % (version, ui.url, note))
    for d in stats.get("devices", []):
        print("GPU           %s, %.1f of %.1f GB free" % (
            d.get("name", "?").split(" : ")[0], d.get("vram_free", 0) / 2 ** 30, d.get("vram_total", 0) / 2 ** 30))
        if d.get("vram_total", 0) < 15 * 2 ** 30:
            print("              under 16 GB: the model tool may need shape_res 1024, or may not fit")

    info = ui.info()
    c = cfg["image"]
    graphs = {
        "image": image.build(cfg, {"name": "x", "prompt": "x"}, 1, ["x.png"], "x"),
        "model": model.build(cfg, {"name": "x", "maps": "full"}, 1, "x.png", "x"),
        "sound": sound.build(cfg, {"name": "x", "prompt": "x"}, 1, "x"),
    }
    print()
    for tool, graph in graphs.items():
        found = problems(info, graph)
        extra = "  (style LoRA: %s)" % c["lora"] if tool == "image" and c["lora"] and not found else ""
        print("%-6s %s%s" % (tool, "ready" if not found else "NOT READY", extra))
        for line in found:
            print("         " + line)
        ok = ok and not found
    if not ok:
        print("\nMissing model files: `forge.py setup`. Missing nodes: update ComfyUI.")
        raise SystemExit(1)
