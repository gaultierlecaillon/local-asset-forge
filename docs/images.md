# Images

`forge.py image jobs.json` draws pictures with FLUX.2 klein 4B, the distilled 4-step model. On an RTX 5070 Ti a 1024 x 1024 picture takes 1.5 seconds from text, and 3.5 to 9 seconds with reference pictures.

## A job

```json
{
  "name": "water_pump",
  "prompt": "a small portable water pump machine, ..., single object, three-quarter view, plain white background",
  "refs": ["sheets/style_sheet.png"],
  "w": 1024, "h": 1024,
  "seeds": [1, 2, 3, 4]
}
```

| Field | Meaning | Default |
|---|---|---|
| `name` | file prefix | required |
| `prompt` | what to draw | required |
| `refs` | up to 3 reference pictures, relative to `[paths] refs` or absolute | none |
| `w`, `h` | size in pixels, multiples of 16 | 1024 x 1024 |
| `seeds` | one picture per seed | `[1, 2, 3, 4]` |
| `lora` | a LoRA in ComfyUI's `loras` folder; `""` turns it off for this job | `[image] lora` |
| `lora_strength`, `trigger`, `steps` | as in `[image]` | |

Pictures are saved as `NAME_sSEED.png` in `[paths] images`.

## Reference pictures

klein reads reference pictures as "image 1", "image 2" and "image 3", in the order of `refs`. Say what each is for:

- a new object in an existing look: *"one new machine painted exactly like the machines in image 1, with the same painted panels, seams and bolts: a ..."*
- a known character in a new scene: give its front, side and back views and write *"the robot from image 1, image 2 and image 3: ..."*, then describe it again in words.

Transparent pictures are flattened onto white before upload. Sent as they are, they arrive on black with a glow around the subject.

## What we found

- **A style LoRA and reference pictures each fall short alone; together they hold.** The LoRA carries the paint and the palette, the references carry the exact subject. See [style-lora.md](style-lora.md).
- **Do not give a scene as a reference for a landscape.** Its composition gets copied. Landscapes, textures and decals work best from text and the LoRA alone.
- **A character drifts without its reference views.** Small details (ear shapes, markings) change from picture to picture.
- **Unusual shapes described only in words come out wrong.** A Y-shaped splitter came out as a T; a pump placed in a landscape became a kiosk. Draw several seeds, or sketch the shape and pass the sketch as a reference.
- **For a picture that will become a 3D model:** one object, three-quarter view, plain white background, nothing cropped.
- **The GPU is shared.** With a game editor in play mode, both slow down.

Not tested: seamless tiling textures.
