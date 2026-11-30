# The Benchy, as a warship

One photo of a 3D-printed Benchy, one sentence, and the kit's three tools. These are the exact job files and settings behind the result below; the settings were chosen after eleven test builds, described in [the 3D guide](../../docs/models.md#tuning-the-texture).

<img src="../../docs/media/warship_final.jpg" width="820" alt="The generated warship model from four angles">

*19,974 triangles, three 2048 textures (colour, metal and roughness, relief), 8.9 MB.*

Run these from the root of the kit, with a `forge.toml` there (a copy of `forge.example.toml` is enough).

## 1. The picture

```powershell
.\forge.ps1 image examples\benchy\1_image.json
```

Four repaints of the photo, about 4 seconds each, in `out\images\`. We kept seed 4, `warship_s4.png`. Look at all four: the image model keeps the idea of the boat, not its exact proportions, and each seed differs.

## 2. The model

```powershell
.\forge.ps1 model examples\benchy\2_model.json
.\forge.ps1 recolor out\models\warship_trellis2_s1.glb out\images\warship_s4.png
```

The job turns on the full set of maps, texture guidance at 1.5 and 30 texture steps. The build took 5 to 8 minutes on an RTX 5070 Ti. `recolor` then removes the green cast the 3D step gives to grey paint, in about a second, and writes `warship_trellis2_s1_recolor.glb`.

## 3. The sound

```powershell
.\forge.ps1 sound examples\benchy\3_sound.json
.\forge.ps1 measure water_lap
.\forge.ps1 cut examples\benchy\4_cuts.json
```

Three takes of water lapping against a hull, then an 8-second loop without a seam from take 3. Listen to the takes before you trust the choice: `measure` cannot tell a pleasant sound from an unpleasant one.

## What to expect if you run it

- The picture step reproduces exactly with the same seed. The 3D step is close but not identical from run to run, and the boat may come out facing either way along its length.
- The hull number is the hard part. With these settings it reads as "01"; with the defaults it is a smudge.
- `benchy_photo.png` is the input photo. The Benchy design is in the public domain.
