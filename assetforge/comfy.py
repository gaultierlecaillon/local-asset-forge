"""Talks to ComfyUI over its HTTP API: upload a picture, queue a graph, wait, fetch the files. Standard library only
(Pillow is needed only to upload a reference picture)."""
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


class Comfy:
    def __init__(self, cfg):
        self.cfg = cfg
        self.url = cfg["comfy"]["url"].rstrip("/")
        self.prefix = cfg["comfy"]["prefix"]
        self._info = None

    def call(self, path, data=None, headers=None, timeout=None):
        req = urllib.request.Request(self.url + path, data, headers or {})
        try:
            return urllib.request.urlopen(req, timeout=timeout).read()
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")[:3000]
            hint = "\nA model file or a node may be missing: run `forge.py doctor`." if e.code == 400 else ""
            raise SystemExit("HTTP %s on %s: %s%s" % (e.code, path, text, hint))
        except (urllib.error.URLError, OSError) as e:
            raise SystemExit("ComfyUI is not reachable at %s (%s). Run `forge.py start`, or set [comfy] url "
                             "in forge.toml." % (self.url, getattr(e, "reason", e)))

    def alive(self):
        try:
            urllib.request.urlopen(self.url + "/system_stats", timeout=3).read()
            return True
        except (urllib.error.URLError, OSError):
            return False

    def stats(self):
        return json.loads(self.call("/system_stats", timeout=10))

    def info(self):
        """Every node ComfyUI knows, with its inputs and their choices."""
        if self._info is None:
            self._info = json.loads(self.call("/object_info"))
        return self._info

    def upload(self, path, root):
        """Flattens a picture onto white (a transparent sheet arrives on black with a glow otherwise) and uploads it.
        Returns the name ComfyUI knows it by."""
        try:
            from PIL import Image
        except ImportError:
            raise SystemExit("Reference pictures need Pillow: run with ComfyUI's Python, or `pip install pillow`.")
        if not os.path.isfile(path):
            raise SystemExit("Reference picture not found: %s" % path)
        im = Image.open(path)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, (255, 255, 255, 255)), im)
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "PNG")
        try:
            name = os.path.relpath(path, root)
        except ValueError:  # another drive
            name = os.path.basename(path)
        name = name.replace(os.sep, "_").replace("/", "_").replace("..", "x")
        name = os.path.splitext(name)[0] + ".png"
        boundary = uuid.uuid4().hex
        body = b"".join([
            ("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\n"
             "Content-Type: image/png\r\n\r\n" % (boundary, name)).encode(),
            buf.getvalue(),
            ("\r\n--%s\r\nContent-Disposition: form-data; name=\"subfolder\"\r\n\r\n%s" % (boundary, self.prefix)).encode(),
            ("\r\n--%s\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--%s--\r\n"
             % (boundary, boundary)).encode(),
        ])
        r = json.loads(self.call("/upload/image", body, {"Content-Type": "multipart/form-data; boundary=" + boundary}))
        return (r.get("subfolder") + "/" if r.get("subfolder") else "") + r["name"]

    def run(self, graph, what, poll=0.5):
        """Queues a graph and waits for it. Returns the files it made, as ComfyUI describes them."""
        body = json.dumps({"prompt": graph}).encode()
        pid = json.loads(self.call("/prompt", body, {"Content-Type": "application/json"}))["prompt_id"]
        while True:
            hist = json.loads(self.call("/history/" + pid))
            if pid in hist:
                break
            time.sleep(poll)
        status = hist[pid]["status"]
        if status.get("status_str") != "success":
            for kind, detail in status.get("messages", []):
                if kind == "execution_error":
                    print("%s (node %s): %s" % (detail.get("exception_type"), detail.get("node_type"),
                                                str(detail.get("exception_message")).strip()[:2000]))
            raise SystemExit("%s failed" % what)
        found = []
        for node in hist[pid]["outputs"].values():
            for items in node.values():
                if isinstance(items, list):
                    found += [it for it in items if isinstance(it, dict) and it.get("filename")]
        return found

    def fetch(self, item):
        return self.call("/view?" + urllib.parse.urlencode({
            "filename": item["filename"], "subfolder": item.get("subfolder", ""), "type": item.get("type", "output")}))

    def free(self):
        """Asks ComfyUI to unload its models and give the graphics memory back."""
        self.call("/free", json.dumps({"unload_models": True, "free_memory": True}).encode(),
                  {"Content-Type": "application/json"})


def save(dest, data):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)


def jobs(path):
    with open(path, encoding="utf-8") as f:
        found = json.load(f)
    if not isinstance(found, list):
        raise SystemExit("%s must hold a list of jobs" % path)
    return found
