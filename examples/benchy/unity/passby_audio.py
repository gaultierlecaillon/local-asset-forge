"""Mix an ambience bed with an engine that passes the camera: pitch drop, swell and left-to-right pan.

    python passby_audio.py AMBIENCE ENGINE OUT.wav

The Doppler shift is exaggerated on purpose. At the real 2.6 m/s and 36 m from the camera
the pitch would change by well under 1 %, which nobody hears. Here the engine is treated as
passing 8 m from the microphone at 13 m/s, which gives about 4 % up, then 4 % down.
Needs numpy and ffmpeg.
"""
import subprocess
import sys
import wave

import numpy as np

RATE = 48000
SECONDS = 10.0
PASS_AT = 5.0          # the boat crosses the middle of the frame here
AUDIO_SPEED = 13.0     # m/s, exaggerated
MIC_DISTANCE = 8.0     # m, closest approach of the virtual microphone
SOUND_SPEED = 343.0
VISUAL_SPEED = 2.6     # m/s, as in the scene
HALF_FRAME = 17.0      # m from the middle of the frame to its edge at the boat's distance


def decode(path, channels):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(channels), "-ar", str(RATE), "-"],
        check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, channels).astype(np.float64)


def main(ambience_path, engine_path, out_path):
    n = int(RATE * SECONDS)
    t = np.arange(n) / RATE

    ambience = decode(ambience_path, 2)[:n]
    engine = decode(engine_path, 1)[:, 0]

    along = (t - PASS_AT) * AUDIO_SPEED
    distance = np.sqrt(along ** 2 + MIC_DISTANCE ** 2)
    radial = AUDIO_SPEED * along / distance             # positive once it moves away
    pitch = 1.0 / (1.0 + radial / SOUND_SPEED)

    position = np.cumsum(pitch)                          # where to read the engine, in samples
    position = position % (len(engine) - 1)
    lo = position.astype(np.int64)
    frac = position - lo
    passing = engine[lo] * (1 - frac) + engine[lo + 1] * frac

    passing *= (MIC_DISTANCE / distance) ** 0.6          # swell as it comes close

    pan = np.clip((t - PASS_AT) * VISUAL_SPEED / HALF_FRAME, -1, 1) * 0.8
    angle = (pan + 1) * np.pi / 4
    stereo = np.stack([passing * np.cos(angle), passing * np.sin(angle)], axis=1)

    stereo *= 0.7 / np.max(np.abs(stereo))
    ambience = ambience * (0.35 / np.max(np.abs(ambience)))
    mix = ambience + stereo
    mix *= 0.8 / np.max(np.abs(mix))

    fade_in, fade_out = int(0.5 * RATE), int(0.7 * RATE)
    mix[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    mix[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]

    with wave.open(out_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print(f"pitch {pitch.max():.3f} to {pitch.min():.3f}, wrote {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
