# Sound

Three commands: `sound` makes takes, `measure` sorts them, `cut` finishes the ones you chose. The model is Stable Audio 3 Small SFX; a take is made in under a second on an RTX 5070 Ti.

Read the licence note in [licences.md](licences.md) first: this model has a revenue limit.

## 1. Make takes

```json
[
  {"name": "bar_clink", "seconds": 1.5,
   "prompt": "Single metal clink, one hit, a steel bar tapped once against another steel bar, short ring."},
  {"name": "motor_hum", "seconds": 10,
   "prompt": "A small friendly electric motor humming steadily, soft warm servo whir, gentle and quiet, continuous steady loop. No beeps, no music."}
]
```

| Field | Meaning | Default |
|---|---|---|
| `name` | file prefix | required |
| `prompt` | what is heard | required |
| `seconds` | length of the take | 5 |
| `seeds` | one take per seed | `[1, 2, 3, 4, 5, 6]` |
| `model` | another checkpoint in ComfyUI's `checkpoints` folder | `[sound] checkpoint` |
| `steps`, `cfg`, `negative` | 8 and 1 for the distilled models; the `_base` models want about 50 and 7, and only they hear `negative` | |

Takes are FLAC, 44.1 kHz stereo, saved as `NAME_sSEED.flac` in `[paths] takes`.

**Prompts.** Plain words: the source, the material, how many hits, the place. "Single ... one hit" with a short length (1.5 s) gave one clean hit; "one-shot" in a 3-second take gave three hits in a row. For a loop: "steady, constant, continuous loop", 10 seconds.

## 2. Sort them

```
forge.py measure bar_clink motor_hum

take                   hits  start   long   peak  bright  sway clicks
bar_clink_s1              1   0.00   0.24   -2.6    4908  16.8      2
motor_hum_s4              1   0.00   9.91  -16.0    1173   0.6      0
```

| Column | Meaning |
|---|---|
| `hits` | separate sounds in the take; a "single hit" prompt should give 1 |
| `start`, `long` | seconds of silence before the sound, and how long the sound lasts |
| `peak` | loudest sample, dB |
| `bright` | where the sound's weight sits, Hz: low is dull and deep, high is bright or hissy |
| `sway` | for a loop, how much its level moves, dB: low is steady, high is pulsing |
| `clicks` | for a loop, sudden jumps in level that would be heard each time round |

Use it to drop takes with three hits where you wanted one, takes with a rumble, and loops that pulse. Then **listen**. The numbers say what a take is, not whether it is pleasant.

## 3. Cut the chosen ones

```json
[
  {"src": "bar_clink_s1.flac", "out": "bar_clink_1.wav", "tail": 0.1},
  {"src": "motor_hum_s4.flac", "out": "motor_hum_loop.wav", "kind": "loop", "start": 0.3, "end": 9.8, "peak": -6}
]
```

| Field | Meaning | Default |
|---|---|---|
| `src` | the take, relative to `[paths] takes` | required |
| `out` | the finished file, relative to `[paths] sounds`; 16-bit WAV, 44.1 kHz | required |
| `kind` | `shot`: silence trimmed, short fades. `loop`: the end is blended into the start | `shot` |
| `start`, `end` | seconds to keep from the take, before anything else | all |
| `mono` | `true` for a sound placed in the world | `true` |
| `peak` | loudest sample after levelling, dB | -1 |
| `quiet` | for a shot, what counts as silence, dB under the loudest sample | -45 |
| `tail` | for a shot, seconds of fade out | 0.05 |
| `blend` | for a loop, seconds of the end blended into the start | 1 |

Give a frequent sound three to five variants from different seeds, and vary pitch and volume a little in the engine.

## What we found

- **Measuring does not make a sound good.** A first set of five sounds, each listened to, was kept. A second pass of 54, chosen by `measure` alone, was thrown away whole after one listen. Make two or three, listen, then go on.
- **Long natural air is bad.** Wind and night-insect loops were rejected as horrible, though both measured as the steadiest of their takes.
- **A take is mostly silence after the sound.** Always cut.
- **Hums and rolling sounds differ a lot between seeds:** one drones low, one pulses, one is quiet and even. Six seeds are needed.

Not tried: music, voices and creature sounds, and the `_base` models.
