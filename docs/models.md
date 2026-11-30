# 3D models

`forge.py model jobs.json` turns one picture of an object into a textured GLB at the triangle count you ask for, with TRELLIS.2. It suits props, machines, buildings, rocks, plants and items. It does not rig.

## A job

```json
{
  "name": "water_pump",
  "image": "out/images/water_pump_s1.png",
  "faces": 8000,
  "tex": 2048,
  "maps": "color",
  "shape_res": 1024,
  "seeds": [1]
}
```

| Field | Meaning | Default |
|---|---|---|
| `name` | file prefix | required |
| `image` | one view of the object, relative to `[paths] refs` or absolute | required |
| `faces` | triangle budget after decimation | 10000 |
| `tex` | texture size in pixels | 2048 |
| `maps` | `color`: base colour only. `full`: also metal/roughness, a normal map and ambient occlusion | `color` |
| `shape_res` | shape resolution, from 1024 to 2048 | 1536 |
| `tex_cfg` | texture guidance; 1 is off | 1 |
| `tex_steps` | texture sampling steps | 12 |
| `seeds` | one model per seed | `[1]` |
| `model` | `trellis2` or `pixal3d` (see below) | `trellis2` |

Models are saved as `NAME_trellis2_sSEED.glb` in `[paths] models`, maps embedded. `forge.py glbstat FILE.glb` prints triangles, vertices and texture sizes.

## The picture to give it

One object, whole, on a white or transparent background, in flat neutral light. A three-quarter view gives the model the most to work with. The background is cut out for you (BiRefNet) and the object is cropped and centred.

## What happens

The chain follows ComfyUI's "Pixal3D & TRELLIS.2: Image to Model" template:

1. background removal, then DINOv3 image conditioning;
2. sparse structure, then shape at low and high resolution;
3. texture voxels;
4. a game mesh: remesh (768, solid), QEM decimation to your budget, UV unwrap, and a bake of the colour (and the other maps with `maps: full`).

## What we found

Three assets that already had models from a paid cloud generator were rebuilt locally at the same triangle counts (5.6k to 9.6k) and texture size, and compared side by side in the game under the same light.

| | Cloud generator | TRELLIS.2, local | Pixal3D, local |
|---|---|---|---|
| Faithful to the picture | good | as good or better (rivets, rollers, bark lines) | good from the picture's angle |
| Unseen sides | clean | clean and plausible | lumpy, broken panels |
| Orientation | upright, front on +Z | upright; the front may point either way along the object's length | keeps the picture's camera tilt, different each time; floats |
| Time | on their servers | 1 to 6 min | 1 to 6 min |
| Cost | credits per model | none | none |

- **Time depends on free graphics memory.** With the GPU to itself and `shape_res: 1024`, a model takes about a minute. At 1536 with a game editor open, 2 to 6 minutes. Once, memory spilled into system RAM and a model took 19 minutes.
- **The shape decode can ask for 9 to 10 GB.** If something else holds part of the GPU it fails. Use `shape_res: 1024` for small pieces, stop your game's play mode during a batch, and run `forge.py free` afterwards.
- **A strong flat colour can drift.** A bright orange boat came out salmon: the shape was right, the hue was not. Compare the model with the picture, and correct the texture's colour if it matters.
- **The facing direction is not stable.** Models come out upright, but the same job run twice gave a boat pointing one way, then the other. Check it when you import.
- **Small coloured parts drift.** Amber lamps came out red; a red body came out slightly darker than the picture. Check them against the picture; another seed usually fixes it.
- **`maps: full` rarely pays off on a matte, painted look.** Normal and occlusion maps gave slightly crisper edges, not worth three more textures per model for us. On a shiny or realistic look it may be different.
- **Pixal3D is kept for comparison only.** It needs two more weight files (`pixal3d_int8_convrot` and MoGe-2) that `setup` does not download; ComfyUI's template offers them.

Not tested: several views of the same object as input.

## Tuning the texture

The 3D step does not paste your picture onto the mesh. It generates its own coarse colour data from the picture and bakes that into the texture, which is where detail is lost. We rebuilt one model, a weathered grey warship with a white "01" on its bow, eleven times from the same picture and seed, changing one setting at a time.

| Change | Effect on the surface | Cost |
|---|---|---|
| `"tex_cfg": 1.5` (texture guidance) | **the best single change**: defined paint chips and rust, and the only build with a readable "01" | a longer texture stage |
| `"tex_cfg": 2` or `3` | sharper still, then etched and harsh, with white specks; lettering breaks up again | the same |
| `"tex_steps": 30` | cleaner colour and lettering; a small gain alone, worth it with guidance | a longer texture stage |
| `"shape_res": 2048` | finer detail everywhere, slightly truer colour | 2.5 times the build time (10 minutes) |
| `"faces": 60000` | nothing visible on the surface | a larger file |
| `"tex": 4096` | nothing visible: the colour data behind it is no finer | a file three times larger |
| `forge.py recolor` | removes the colour cast | a second, no rebuild |

What we use for a realistic surface: `"maps": "full", "tex_cfg": 1.5, "tex_steps": 30`, then `recolor`. That build took 5 to 8 minutes against about 4 for the defaults. The defaults stay at guidance off and 12 steps, as in ComfyUI's template; set the two values in `[model]` of `forge.toml` to change them for a whole project.

Triangles and texture size are for the shape and the file, not for texture quality: raise them when edges look faceted, not when the paint looks soft.

**Colour.** The colour drifts: in every one of those builds the grey paint came out darker than in the picture, and greenish. `forge.py recolor MODEL.glb PICTURE.png` finds a neutral area (grey or white paint) in both and multiplies the texture by one factor per channel. By default it removes the cast and keeps the brightness: the picture is lit, and a texture matched to a lit picture looks washed out once the scene lights it again. `--strength 0.5` or `1` moves toward the picture's brightness too. It needs a neutral area to anchor on, so it refuses a plain orange object, and it was tuned on one model: look at the result.

**What no setting fixed.** Small lettering is generated, not copied: guidance made the "01" readable once, and other values gave other characters. Projecting the picture onto the mesh would fix the visible side, and the kit does not do that yet.

The job files for this model are in [examples/benchy](../examples/benchy/).
