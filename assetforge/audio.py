"""Sorting and finishing sound takes. Needs numpy and ffmpeg.

    forge.py measure PREFIX [PREFIX ...]      every PREFIX_s*.flac in [paths] takes
    forge.py cut cuts.json

measure prints, for each take:
    hits     separate sounds in it (a "single hit" prompt should give 1)
    start    seconds before the first sound
    long     seconds from the first sound to the last
    peak     loudest sample, dB
    bright   where the sound's weight sits, Hz (low: dull and deep; high: bright or hissy)
    sway     for a loop: how much its level moves, dB (low: steady; high: pulsing or uneven)
    clicks   for a loop: sudden jumps in level, which would be heard each time round
This says what a take is, not whether it is pleasant: an ear decides that.

cuts.json is a list of cuts:
    src     the take, relative to [paths] takes (or absolute)
    out     the finished file, relative to [paths] sounds (or absolute); .wav, 16 bit, 44.1 kHz
    kind    "shot" (default): silence trimmed from both ends, a short fade in and a fade out
            "loop": the end is blended into the start so it repeats without a seam
    start, end   seconds to keep from the take, before anything else (default: all of it)
    mono    true (default) for a sound placed in the world; false keeps stereo
    peak    loudest sample after levelling, in dB (default -1)
    quiet   for a shot: what counts as silence, in dB under the loudest sample (default -45)
    tail    for a shot: seconds of fade out at the end (default 0.05)
    blend   for a loop: seconds of the end blended into the start (default 1)
"""
import glob
import json
import os
import re
import shutil
import subprocess
import wave

from . import config

RATE = 44100


def numpy():
    try:
        import numpy
        return numpy
    except ImportError:
        raise SystemExit("This command needs numpy: run with ComfyUI's Python, or `pip install numpy`.")


def read(path):
    np = numpy()
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg was not found on PATH.")
    if not os.path.isfile(path):
        raise SystemExit("Take not found: %s" % path)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def write(path, a):
    np = numpy()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as f:
        f.setnchannels(a.shape[1])
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def envelope(a, window=0.01):
    np = numpy()
    n = max(1, int(window * RATE))
    level = np.abs(a).max(axis=1)
    return np.convolve(level, np.ones(n) / n, mode="same")


def shot(a, quiet, tail):
    np = numpy()
    env = envelope(a)
    loud = np.nonzero(env > env.max() * 10 ** (quiet / 20))[0]
    a = a[max(0, loud[0] - int(0.005 * RATE)):min(len(a), loud[-1] + int(tail * RATE))]
    fade_in, fade_out = min(len(a), int(0.003 * RATE)), min(len(a), int(tail * RATE))
    a[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    if fade_out:
        a[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    return a


def loop(a, blend):
    np = numpy()
    x = int(blend * RATE)
    if len(a) < 3 * x:
        raise SystemExit("too short to loop with a %.1f s blend" % blend)
    # Equal-power blend of the take's end into its start; what follows the blend is the take's own body.
    t = np.linspace(0, np.pi / 2, x)[:, None]
    head = a[-x:] * np.cos(t) + a[:x] * np.sin(t)
    return np.concatenate([head, a[x:-x]])


def cut_main(cfg, args):
    np = numpy()
    with open(args.cuts, encoding="utf-8") as f:
        cuts = json.load(f)
    for cut in cuts:
        src = config.inside(cfg, "takes", cut["src"])
        out = config.inside(cfg, "sounds", cut["out"])
        a = read(src)
        a = a[int(cut.get("start", 0) * RATE):int(cut["end"] * RATE) if "end" in cut else len(a)].copy()
        if cut.get("mono", True):
            a = a.mean(axis=1, keepdims=True)
        a -= a.mean(axis=0)
        if cut.get("kind", "shot") == "loop":
            a = loop(a, cut.get("blend", 1.0))
        else:
            a = shot(a, cut.get("quiet", -45), cut.get("tail", 0.05))
        a *= 10 ** (cut.get("peak", -1) / 20) / np.abs(a).max()
        write(out, a)
        print("%5.2f s  %s" % (len(a) / RATE, out), flush=True)


def measure(path):
    np = numpy()
    a = read(path).mean(axis=1)
    peak = np.abs(a).max() + 1e-9
    env = envelope(a[:, None], 0.01)
    on = env > env.max() * 10 ** (-30 / 20)
    idx = np.nonzero(on)[0]
    start, end = idx[0], idx[-1]
    # A hit: the level climbs out of a quiet stretch of at least 80 ms.
    gap = int(0.08 * RATE)
    hits, quiet = 0, gap
    for i in range(0, len(on), 64):
        if on[i]:
            if quiet >= gap:
                hits += 1
            quiet = 0
        else:
            quiet += 64
    spec = np.abs(np.fft.rfft(a[start:end + 1] * np.hanning(end + 1 - start)))
    freq = np.fft.rfftfreq(end + 1 - start, 1 / RATE)
    bright = (spec * freq).sum() / (spec.sum() + 1e-9)
    win = int(0.2 * RATE)
    blocks = np.array([np.sqrt((a[i:i + win] ** 2).mean()) for i in range(0, len(a) - win, win)])
    db = 20 * np.log10(blocks + 1e-9)
    body = db[1:-1] if len(db) > 4 else db
    sway = body.std() if len(body) else 0
    clicks = int((np.abs(np.diff(body)) > 8).sum()) if len(body) > 1 else 0
    return hits, start / RATE, (end - start) / RATE, 20 * np.log10(peak), bright, sway, clicks


def measure_main(cfg, args):
    takes = config.folder(cfg, "takes")
    print("%-22s %4s %6s %6s %6s %7s %5s %6s" % ("take", "hits", "start", "long", "peak", "bright", "sway", "clicks"))
    for prefix in args.prefix:
        paths = glob.glob(os.path.join(takes, glob.escape(prefix) + "_s*.flac"))
        paths.sort(key=lambda p: int(re.search(r"_s(\d+)\.flac$", p).group(1)))
        if not paths:
            print("%-22s no takes in %s" % (prefix, takes))
        for p in paths:
            print("%-22s %4d %6.2f %6.2f %6.1f %7.0f %5.1f %6d" % ((os.path.basename(p)[:-5],) + measure(p)))
