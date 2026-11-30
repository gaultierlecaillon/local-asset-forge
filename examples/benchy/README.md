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

## 5. The Unity scene

<img src="../../docs/media/warship_unity.jpg" width="820" alt="The warship on an ocean at golden hour, rendered in Unity">

*[The ten-second clip](../../docs/media/warship_float.mp4), recorded from this scene.*

The files in [unity/](unity/) rebuild the scene behind the clip. It was made with Unity 6000.6.11f1, HDRP 17.6 and the glTFast package 6.21.0, driven from the Unity CLI with the Pipeline package; other versions are untested.

| File | What it does |
|---|---|
| `extract_textures.py` | pulls the three textures out of the GLB and repacks the mask the way HDRP reads it |
| `Build.cs` | builds the whole scene: sun, sky, clouds, ocean, boat material, camera |
| `BoatFloat.cs` | makes the hull follow the wave height at bow, stern and both sides |
| `FrameRecorder.cs` | records 300 frames at 30 per second in play mode, then stops |

1. Create a project from the High Definition 3D template and add `com.unity.cloud.gltfast` to it.
2. Copy the model to `Assets/Benchy/warship_final.glb`, and `BoatFloat.cs` and `FrameRecorder.cs` to `Assets/Benchy/`.
3. Extract the textures beside it:

   ```powershell
   python examples\benchy\unity\extract_textures.py out\models\warship_trellis2_s1_recolor.glb MyProject\Assets\Benchy
   ```

4. Copy `Build.cs` to `AgentScripts/` in the project (outside `Assets`), open the project, and run it:

   ```powershell
   unity command script run --file AgentScripts/Build.cs --entry Build.All
   ```

5. Enter play mode. The frames land in `Recordings/frames`. Join them with a soundtrack:

   ```powershell
   ffmpeg -framerate 30 -i Recordings/frames/f_%04d.jpg -i ambience.mp3 -t 10 -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac clip.mp4
   ```

Why the textures are extracted: the material glTFast gives the model rendered see-through in HDRP here, so `Build.cs` puts the textures on a standard HDRP Lit material instead.

For a still, set `timeMultiplier` to 0 in `Build.cs`: frozen water gives a sharper frame.

What the scene does not have: foam or a wake around the hull, and a shadow or reflection of the boat on the water. The boat is placed on the waves by the script, not by physics.

The soundtrack of the published clip is a sailing-boat ambience recorded by the Freesound community, not the water loop from step 3. Check the licence of any recording you use.

## What to expect if you run it

- The picture step reproduces exactly with the same seed. The 3D step is close but not identical from run to run, and the boat may come out facing either way along its length.
- The hull number is the hard part. With these settings it reads as "01"; with the defaults it is a smudge.
- `benchy_photo.png` is the input photo. The Benchy design is in the public domain.
