"""Triangle count, vertex count and embedded texture sizes of GLB files.

    forge.py glbstat a.glb [b.glb ...]
"""
import json
import struct


def stat(path):
    with open(path, "rb") as f:
        data = f.read()
    length = struct.unpack_from("<I", data, 12)[0]
    gl = json.loads(data[20:20 + length])
    tris = verts = 0
    for mesh in gl.get("meshes", []):
        for p in mesh["primitives"]:
            count = gl["accessors"][p["attributes"]["POSITION"]]["count"]
            verts += count
            tris += (gl["accessors"][p["indices"]]["count"] if "indices" in p else count) // 3
    sizes = []
    binstart = 20 + length + 8
    for img in gl.get("images", []):
        bv = gl["bufferViews"][img["bufferView"]]
        blob = data[binstart + bv.get("byteOffset", 0): binstart + bv.get("byteOffset", 0) + bv["byteLength"]]
        if blob[:8] == b"\x89PNG\r\n\x1a\n":
            sizes.append("%dx%d" % struct.unpack(">II", blob[16:24]))
        else:  # JPEG: scan for a start-of-frame marker
            i = 2
            while i < len(blob):
                marker, seglen = blob[i + 1], struct.unpack(">H", blob[i + 2:i + 4])[0]
                if marker in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack(">HH", blob[i + 5:i + 9])
                    sizes.append("%dx%d" % (w, h))
                    break
                i += 2 + seglen
    print("%-60s tris %7d  verts %7d  materials %d  textures %s  %.1f MB" % (
        path[-60:], tris, verts, len(gl.get("materials", [])), ",".join(sizes) or "-", len(data) / 1e6))


def main(cfg, args):
    for p in args.glb:
        stat(p)
