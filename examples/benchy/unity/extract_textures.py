"""Pull the three textures out of a forge GLB as PNG files for a Unity HDRP Lit material.

    python extract_textures.py MODEL.glb OUT_DIR

Writes warship_color.png, warship_normal.png and warship_mask.png into OUT_DIR.
The mask is repacked the way HDRP reads it: metal in red, occlusion in green,
smoothness (1 - roughness) in alpha. glTF stores occlusion, roughness, metal in R, G, B.
Needs Pillow.
"""
import io
import json
import struct
import sys
from pathlib import Path

from PIL import Image, ImageChops


def main(glb, out_dir):
    with open(glb, "rb") as f:
        f.read(12)
        size, _ = struct.unpack("<I4s", f.read(8))
        doc = json.loads(f.read(size))
        size, _ = struct.unpack("<I4s", f.read(8))
        blob = f.read(size)

    def image(texture_index):
        view = doc["bufferViews"][doc["images"][doc["textures"][texture_index]["source"]]["bufferView"]]
        start = view.get("byteOffset", 0)
        return Image.open(io.BytesIO(blob[start:start + view["byteLength"]])).convert("RGB")

    material = doc["materials"][0]
    pbr = material["pbrMetallicRoughness"]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    image(pbr["baseColorTexture"]["index"]).save(out / "warship_color.png")
    image(material["normalTexture"]["index"]).save(out / "warship_normal.png")

    occlusion, roughness, metal = image(pbr["metallicRoughnessTexture"]["index"]).split()
    empty = Image.new("L", metal.size, 0)
    Image.merge("RGBA", (metal, occlusion, empty, ImageChops.invert(roughness))).save(out / "warship_mask.png")
    print(f"wrote 3 textures to {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
