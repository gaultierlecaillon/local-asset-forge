"""Finds the ComfyUI on this machine, starts and stops a headless one, and downloads the model weights.

    forge.py start            start ComfyUI without a window, on the port of [comfy] url
    forge.py stop             stop the ComfyUI that `start` started
    forge.py free             keep ComfyUI running, but unload its models and give the graphics memory back
    forge.py setup [SET ...]  download the weights of the sets named (image, model, sound, train); default:
                              image, model and sound. --list only shows what is there and what is missing.
"""
import glob
import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from . import comfy

HUB = "https://huggingface.co/%s/resolve/main/%s"

# set, folder inside ComfyUI's models folder, file name there, repository, path in it, size in MB, licence
WEIGHTS = [
    ("image", "diffusion_models", "flux-2-klein-4b-fp8.safetensors",
     "black-forest-labs/FLUX.2-klein-4b-fp8", "flux-2-klein-4b-fp8.safetensors", 4071, "Apache 2.0"),
    ("image", "text_encoders", "qwen_3_4b.safetensors",
     "Comfy-Org/flux2-klein-4B", "split_files/text_encoders/qwen_3_4b.safetensors", 8045, "Apache 2.0"),
    ("image", "vae", "flux2-klein-4b-vae.safetensors",
     "black-forest-labs/FLUX.2-klein-4B", "vae/diffusion_pytorch_model.safetensors", 168, "Apache 2.0"),
    ("model", "diffusion_models", "trellis_2_int8_convrot.safetensors",
     "Comfy-Org/TRELLIS.2", "diffusion_models/trellis_2_int8_convrot.safetensors", 5253, "MIT"),
    ("model", "vae", "trellis_2_shape_vae_bf16.safetensors",
     "Comfy-Org/TRELLIS.2", "vae/trellis_2_shape_vae_bf16.safetensors", 1096, "MIT"),
    ("model", "vae", "trellis_2_texture_vae_bf16.safetensors",
     "Comfy-Org/TRELLIS.2", "vae/trellis_2_texture_vae_bf16.safetensors", 948, "MIT"),
    ("model", "clip_vision", "dino_v3_L_naf_fp32.safetensors",
     "Comfy-Org/Pixal3D", "clip_vision/dino_v3_L_naf_fp32.safetensors", 1215, "DINOv3 License"),
    ("model", "background_removal", "birefnet.safetensors",
     "Comfy-Org/BiRefNet", "background_removal/birefnet.safetensors", 444, "MIT"),
    ("sound", "checkpoints", "stable_audio_3_small_sfx.safetensors",
     "Comfy-Org/stable-audio-3", "checkpoints/stable_audio_3_small_sfx.safetensors", 2270,
     "Stability AI Community License"),
    ("sound", "text_encoders", "t5gemma_b_b_ul2.safetensors",
     "Comfy-Org/stable-audio-3", "text_encoders/t5gemma_b_b_ul2.safetensors", 1187,
     "Stability AI Community License"),
    ("train", "diffusion_models", "flux-2-klein-base-4b.safetensors",
     "black-forest-labs/FLUX.2-klein-base-4B", "flux-2-klein-base-4b.safetensors", 7751, "Apache 2.0"),
]
SETS = ("image", "model", "sound", "train")
NOTICES = {
    "sound": "Stable Audio 3 is under the Stability AI Community License: free for commercial use only while your "
             "yearly revenue is under 1 million US dollars. Read it before you ship a sound: "
             "https://stability.ai/license",
    "model": "DINOv3, the image encoder TRELLIS.2 uses, is under Meta's DINOv3 License. Read it before you ship a "
             "model: https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m",
}


# ---- where things are ----------------------------------------------------------------------------------------

def desktop_install():
    """Comfy Desktop's ComfyUI on Windows, or None."""
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        return None
    path = os.path.join(local, "Comfy-Desktop", "ComfyUI-Installs", "ComfyUI", "ComfyUI")
    return path if os.path.isfile(os.path.join(path, "main.py")) else None


def desktop_model_paths():
    """The file in which Comfy Desktop tells ComfyUI where its shared models are, or None."""
    roaming = os.environ.get("APPDATA")
    found = sorted(glob.glob(os.path.join(roaming, "Comfy Desktop", "instance-model-paths", "*.yaml"))) if roaming else []
    return found[0] if found else None


def install_folder(cfg):
    given = os.path.expandvars(os.path.expanduser(cfg["comfy"]["install"]))
    if given:
        if not os.path.isfile(os.path.join(given, "main.py")):
            raise SystemExit("[comfy] install = %s holds no main.py" % given)
        return given
    return desktop_install()


def comfy_python(cfg, install):
    given = os.path.expandvars(os.path.expanduser(cfg["comfy"]["python"]))
    if given:
        return given
    for rel in (".venv/Scripts/python.exe", "venv/Scripts/python.exe", ".venv/bin/python", "venv/bin/python",
                "../python_embeded/python.exe"):
        path = os.path.normpath(os.path.join(install, rel))
        if os.path.isfile(path):
            return path
    return sys.executable


def models_folder(cfg):
    given = os.path.expandvars(os.path.expanduser(cfg["comfy"]["models"]))
    if given:
        return given
    yaml = desktop_model_paths()
    if yaml and not cfg["comfy"]["install"]:
        with open(yaml, encoding="utf-8") as f:
            m = re.search(r"^\s*base_path:\s*['\"]?(.+?)['\"]?\s*$", f.read(), re.M)
        if m and os.path.isdir(m.group(1)):
            return m.group(1)
    install = install_folder(cfg)
    return os.path.join(install, "models") if install else None


def data_folder(cfg):
    given = os.path.expandvars(os.path.expanduser(cfg["comfy"]["data"]))
    if given:
        return given
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "local-asset-forge", "comfy")


# ---- start, stop, free ---------------------------------------------------------------------------------------

def start(cfg, args):
    ui = comfy.Comfy(cfg)
    if ui.alive():
        print("ComfyUI already answers at %s." % ui.url)
        return
    install = install_folder(cfg)
    if not install:
        raise SystemExit("No ComfyUI found. Install Comfy Desktop, or set [comfy] install in forge.toml to the "
                         "folder that holds ComfyUI's main.py.")
    url = urllib.parse.urlparse(ui.url)
    if url.hostname not in ("127.0.0.1", "localhost"):
        raise SystemExit("[comfy] url points at another machine (%s): start ComfyUI there." % url.hostname)
    data = data_folder(cfg)
    for sub in ("user", "input", "output"):
        os.makedirs(os.path.join(data, sub), exist_ok=True)
    cmd = [comfy_python(cfg, install), "main.py", "--port", str(url.port or 8188), "--disable-auto-launch",
           "--user-directory", os.path.join(data, "user"), "--input-directory", os.path.join(data, "input"),
           "--output-directory", os.path.join(data, "output")]
    yaml = desktop_model_paths()
    if yaml and install == desktop_install():
        cmd += ["--extra-model-paths-config", yaml]
    cmd += [str(a) for a in cfg["comfy"]["extra_args"]]
    log = open(os.path.join(data, "comfy.log"), "ab")
    flags = (subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0
    p = subprocess.Popen(cmd, cwd=install, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         creationflags=flags, start_new_session=os.name != "nt")
    with open(os.path.join(data, "comfy.pid"), "w") as f:
        f.write(str(p.pid))
    print("Starting ComfyUI (pid %d), log in %s" % (p.pid, os.path.join(data, "comfy.log")), flush=True)
    deadline = time.time() + args.wait
    while time.time() < deadline:
        if ui.alive():
            print("ComfyUI %s answers at %s." % (ui.stats()["system"].get("comfyui_version", "?"), ui.url))
            return
        if p.poll() is not None:
            raise SystemExit("ComfyUI stopped at once (exit code %s). Read the log." % p.returncode)
        time.sleep(1)
    raise SystemExit("ComfyUI did not answer within %d seconds. Read the log." % args.wait)


def stop(cfg, args):
    pidfile = os.path.join(data_folder(cfg), "comfy.pid")
    if not os.path.isfile(pidfile):
        raise SystemExit("No ComfyUI started by `forge.py start` is on record (%s is missing)." % pidfile)
    with open(pidfile) as f:
        pid = int(f.read().strip())
    if os.name == "nt":
        done = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, text=True)
        print("Stopped ComfyUI (pid %d)." % pid if done.returncode == 0 else "ComfyUI (pid %d) was not running." % pid)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
            print("Stopped ComfyUI (pid %d)." % pid)
        except ProcessLookupError:
            print("ComfyUI (pid %d) was not running." % pid)
    os.remove(pidfile)


def free(cfg, args):
    comfy.Comfy(cfg).free()
    print("ComfyUI unloaded its models.")


# ---- weights -------------------------------------------------------------------------------------------------

def remote_size(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=30) as r:
        return int(r.headers.get("Content-Length") or 0)


def download(url, dest):
    """Downloads to dest, picking up a part file left by an earlier run."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    req = urllib.request.Request(url, headers={"Range": "bytes=%d-" % have} if have else {})
    try:
        r = urllib.request.urlopen(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 416 and have:  # the part file is already whole
            os.replace(part, dest)
            return
        raise
    with r:
        if have and r.status != 206:  # the server sent the whole file again
            have = 0
        total = have + int(r.headers.get("Content-Length") or 0)
        t0 = shown = time.time()
        got = 0
        with open(part, "ab" if have else "wb") as f:
            while True:
                block = r.read(1 << 20)
                if not block:
                    break
                f.write(block)
                got += len(block)
                if time.time() - shown > 5:
                    shown = time.time()
                    print("    %5.1f %%  %6.0f of %.0f MB  %5.1f MB/s" % (
                        100 * (have + got) / max(total, 1), (have + got) / 1e6, total / 1e6,
                        got / 1e6 / max(shown - t0, 1e-3)), flush=True)
    if total and os.path.getsize(part) != total:
        raise SystemExit("    The download stopped early. Run setup again: it resumes.")
    os.replace(part, dest)


def setup(cfg, args):
    sets = args.sets or ["image", "model", "sound"]
    for s in sets:
        if s not in SETS:
            raise SystemExit("Unknown set %s: choose from %s" % (s, ", ".join(SETS)))
    models = models_folder(cfg)
    if not models:
        raise SystemExit("No ComfyUI models folder found. Set [comfy] models in forge.toml.")
    print("Models folder: %s" % models)
    wanted = [w for w in WEIGHTS if w[0] in sets]
    missing = []
    # A running ComfyUI may read more than one models folder: ask it what it has, so nothing is fetched twice.
    ui, listed = comfy.Comfy(cfg), {}
    if ui.alive():
        for folder in {w[1] for w in wanted}:
            try:
                listed[folder] = set(json.loads(urllib.request.urlopen(
                    "%s/models/%s" % (ui.url, folder), timeout=10).read()))
            except (urllib.error.URLError, OSError, ValueError):
                pass
    for w in wanted:
        s, folder, name, repo, path, mb, licence = w
        there = os.path.isfile(os.path.join(models, folder, name)) or name in listed.get(folder, ())
        print("  %-7s %-7s %6d MB  %s/%s  (%s, %s)" % ("present" if there else "missing", s, mb, folder, name, repo, licence))
        if not there:
            missing.append(w)
    print("To download: %.1f GB in %d files." % (sum(w[5] for w in missing) / 1000, len(missing)))
    for s in sets:
        if s in NOTICES:
            print("Note: " + NOTICES[s])
    if args.list or not missing:
        return
    for s, folder, name, repo, path, mb, licence in missing:
        url = HUB % (repo, urllib.parse.quote(path))
        print("  %s/%s" % (folder, name), flush=True)
        try:
            download(url, os.path.join(models, folder, name))
        except urllib.error.HTTPError as e:
            raise SystemExit("    HTTP %s on %s\n    If the page asks you to accept terms, download the file in a "
                             "browser and put it in %s" % (e.code, url, os.path.join(models, folder)))
    print("Done. Restart ComfyUI if it was running, then run `forge.py doctor`.")
