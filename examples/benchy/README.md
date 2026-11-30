# The Benchy, as a warship

One photo of a 3D-printed Benchy, one sentence, and the kit's three tools. Then the model goes into a game engine and sails past the camera.

<img src="../../docs/media/warship_float.gif" width="640" alt="The warship version of the Benchy crossing the frame on open sea, smoke trailing from its chimney">

*[The clip with sound](../../docs/media/warship_float.mp4).*

This page goes through it step by step, with the exact job files and settings. Steps 1 to 4 are the kit. Step 5 is Unity, which is not part of the kit.

| Step | Tool | Time on an RTX 5070 Ti |
|---|---|---|
| [1. The photo](#1-the-photo) | a camera | |
| [2. The picture](#2-the-picture) | `image` | 4 to 7 s a picture |
| [3. The model](#3-the-model) | `model`, `recolor` | 5 to 8 min |
| [4. The sound](#4-the-sound) (not working well yet) | `sound`, `measure`, `cut` | 1 to 3 s a take |
| [5. The Unity scene](#5-the-unity-scene) | Unity HDRP | |

Run the commands from the root of the kit, with a `forge.toml` there (a copy of `forge.example.toml` is enough).

## 1. The photo

<img src="benchy_photo.png" width="360" alt="A photo of an orange 3D-printed Benchy boat against a blue backdrop">

`benchy_photo.png`: one photo of a printed Benchy, in three-quarter view. There is no other view and no measurement. The Benchy design is in the public domain.

## 2. The picture

The photo is the reference, and the prompt says what to change. The prompt names the reference as "image 1", in the order of `refs`.

```json
[
  {
    "name": "warship",
    "refs": ["examples/benchy/benchy_photo.png"],
    "seeds": [1, 2, 3, 4],
    "prompt": "the boat from image 1, exactly the same shape, proportions and camera angle, repainted as a realistic weathered warship: matte grey naval paint on the hull and cabin, a dark red anti-fouling band below the waterline, rust streaks running down from the seams and the hawsehole, chipped paint on the edges, a white hull number 01 painted on the bow, a soot-blackened chimney top, worn steel deck, photorealistic scale model, single object, plain white background, soft even studio light"
  }
]
```

```powershell
.\forge.ps1 image examples\benchy\1_image.json
```

<img src="../../docs/media/benchy/seeds.jpg" width="900" alt="Four generated pictures of the boat repainted as a grey warship, one per seed">

Four repaints land in `out\images\`. Look at all four before choosing: the image model keeps the idea of the boat, not its exact proportions. Seed 1 grew an antenna and seed 2 a longer, sharper bow. We kept seed 4, `warship_s4.png`, for its clean single object and readable hull number.

The prompt ends with "single object, plain white background" because the next step needs exactly that.

## 3. The model

```json
[
  {
    "name": "warship",
    "image": "out/images/warship_s4.png",
    "faces": 20000,
    "tex": 2048,
    "maps": "full",
    "tex_cfg": 1.5,
    "tex_steps": 30,
    "seeds": [1]
  }
]
```

```powershell
.\forge.ps1 model examples\benchy\2_model.json
.\forge.ps1 recolor out\models\warship_trellis2_s1.glb out\images\warship_s4.png
.\forge.ps1 glbstat out\models\warship_trellis2_s1_recolor.glb
```

<img src="../../docs/media/warship_final.jpg" width="820" alt="The generated warship model from four angles">

19,974 triangles and an 8.9 MB GLB. The back and the deck, which the picture never showed, are invented.

What the settings do:

- **`maps: "full"`** adds metal, roughness, relief and occlusion to the colour texture.
- **`tex_cfg: 1.5` and `tex_steps: 30`** sharpen the texture. With the defaults the hull number is a smudge; with these it reads as "01". They were chosen after eleven test builds, described in [the 3D guide](../../docs/models.md#tuning-the-texture).
- **`recolor`** removes the green cast the 3D step gives to grey paint, in about a second, and writes `warship_trellis2_s1_recolor.glb`.

<img src="../../docs/media/benchy/textures.jpg" width="820" alt="The three 2048 textures of the model: colour, normal map and mask">

The three 2048 textures inside the GLB. The mask is shown here as Unity's HDRP reads it, after the repacking in step 5.

## 4. The sound

> **This is the weak part of the kit.** The sound tool does not work well yet. The loop made here was not good enough for the clip, which uses free samples downloaded online instead (see [5.5](#55-the-soundtrack)). The step is kept to show how the tool is driven.

```json
[
  {
    "name": "water_lap",
    "seconds": 10,
    "seeds": [1, 2, 3],
    "prompt": "Gentle small waves lapping against the hull of a small boat on a calm lake, soft water slaps and ripples, steady, constant, continuous loop. Close, quiet, no wind, no birds, no voices, no music."
  }
]
```

```powershell
.\forge.ps1 sound examples\benchy\3_sound.json
.\forge.ps1 measure water_lap
.\forge.ps1 cut examples\benchy\4_cuts.json
```

`measure` prints one line per take:

```
take                   hits  start   long   peak  bright  sway clicks
water_lap_s1             23   0.01   9.91   -7.7    4047   8.7     17
water_lap_s2             23   0.00   9.84  -11.1    3793   7.8     15
water_lap_s3             13   0.03   9.82  -10.9    3890   7.6     14
```

<img src="../../docs/media/benchy/sound.jpg" width="820" alt="Spectrograms of the three takes and of the finished loop">

Spectrograms of the three takes, and of the loop. Time runs left to right; each bright column is a slap of water.

Take 3 has the lowest sway, so it is the steadiest of the three, and that is the one `4_cuts.json` turns into an 8-second loop without a seam. The numbers only narrow the choice. Listen to the takes before you trust it: `measure` cannot tell a pleasant sound from an unpleasant one.

## 5. The Unity scene

<img src="../../docs/media/warship_unity.jpg" width="820" alt="The warship crossing an ocean under a midday sky, smoke trailing from its chimney, rendered in Unity">

The files in [unity/](unity/) rebuild the scene behind the clip. It was made with Unity 6000.6.11f1, HDRP 17.6 and the glTFast package 6.21.0, driven from the Unity CLI with the Pipeline package; other versions are untested.

| File | What it does |
|---|---|
| `extract_textures.py` | pulls the three textures out of the GLB and repacks the mask the way HDRP reads it |
| `Build.cs` | builds the whole scene: sun, sky, clouds, ocean, boat material, smoke, camera |
| `BoatFloat.cs` | moves the boat forward and makes the hull follow the wave height at bow, stern and both sides |
| `Smoke.shader` | a soft, unlit puff for the exhaust particles |
| `FrameRecorder.cs` | records 300 frames at 30 per second in play mode, then stops |
| `passby_audio.py` | mixes an ambience with an engine that passes the camera: pitch drop, swell, left-to-right pan |

### 5.1 The project and the model

Create a project from the High Definition 3D template and add `com.unity.cloud.gltfast` to it, so Unity can read the GLB. Then copy in the model and the scripts:

| Copy | To |
|---|---|
| `out\models\warship_trellis2_s1_recolor.glb` | `Assets/Benchy/warship_final.glb` |
| `BoatFloat.cs`, `FrameRecorder.cs`, `Smoke.shader` | `Assets/Benchy/` |
| `Build.cs` | `AgentScripts/` (outside `Assets`) |

### 5.2 The material

```powershell
python examples\benchy\unity\extract_textures.py out\models\warship_trellis2_s1_recolor.glb MyProject\Assets\Benchy
```

<img src="../../docs/media/benchy/unity_material.jpg" width="900" alt="Left: the boat rendered see-through with the importer's material. Right: solid, with an HDRP Lit material">

The material glTFast gives the model rendered see-through in HDRP here: the clouds show through the hull. So the script writes the three textures as PNG files, and `Build.cs` puts them on a standard HDRP Lit material instead.

### 5.3 The scene

Open the project and run the builder:

```powershell
unity command script run --file AgentScripts/Build.cs --entry Build.All
```

It creates `Assets/Scenes/BenchyRender.unity` with a sun, a physically based sky, volumetric clouds, an ocean, the boat scaled to 9 m, the smoke and a camera. Every setting is a plain number in `Build.cs`, so a different shot is an edit and a rerun.

<img src="../../docs/media/benchy/unity_light.jpg" width="900" alt="The same scene with the sun 6 degrees and 52 degrees above the horizon">

The light is one of those numbers. The sun is 52 degrees up for the clip. At 6 degrees, with the exposure lowered to about 10.8, the sky model turns the same scene into a golden hour. These two frames are from an earlier, closer camera.

For a still picture, set `timeMultiplier` to 0: frozen water gives a sharper frame.

### 5.4 The shot

Enter play mode. `FrameRecorder.cs` waits 3 seconds for the water, clouds and smoke to settle, writes 300 frames to `Recordings/frames`, then leaves play mode.

<img src="../../docs/media/benchy/unity_frames.jpg" width="900" alt="Four frames of the clip: the boat enters on the left, crosses the frame and leaves on the right">

The camera stands still, 36 m to the side. The boat moves at 2.6 m/s, about 5 knots, and `BoatFloat.cs` lifts, pitches and rolls it with the swell. The smoke is a particle system on the chimney top that leaves its puffs behind in the air.

### 5.5 The soundtrack

```powershell
python examples\benchy\unity\passby_audio.py ambience.mp3 engine.mp3 passby.wav
ffmpeg -framerate 30 -i Recordings/frames/f_%04d.jpg -i passby.wav -t 10 -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac clip.mp4
```

The script lays an engine recording over an ambience. As the boat passes mid-frame the engine swells, drops in pitch and moves from the left speaker to the right.

The pitch drop is exaggerated. At 2.6 m/s and 36 m from the camera a real engine would shift by well under 1 %, which nobody hears, so the script treats it as passing 8 m from the microphone at 13 m/s. The numbers are at the top of the script.

The soundtrack of the published clip is not made by the kit. It is two free samples we downloaded from Freesound, a sailing-boat ambience and a diesel motor on a fishing boat, because the water loop from step 4 was not good enough. The samples are not in this repository. Check the licence of any recording you use.

## What to expect if you run it

- **Pictures:** a rerun of the same seed comes out close, not identical. Our second run of seed 4 gave the same boat with small differences in the roof and the deck.
- **Model:** the 3D step also varies a little from run to run, and the boat may come out facing either way along its length. Check before you set the direction of travel in `Build.cs`.
- **Hull number:** it is the hard part. With these settings it reads as "01"; with the defaults it is a smudge.
- **Sound:** the takes in the table above are from a rerun; yours will have other numbers.
- **The scene has no wake:** there is no foam around the hull, and no shadow or reflection of the boat on the water. The smoke is unlit. The boat is placed on the waves by the script, not by physics.
- **Unity steps:** they were written from the session that built the scene and have not been replayed in a fresh project.
