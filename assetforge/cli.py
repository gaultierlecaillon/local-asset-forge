"""local-asset-forge: game assets made on your own graphics card, through a local ComfyUI.

    forge.py doctor                       what works on this machine, and what is missing
    forge.py setup [image model sound]    download the model weights
    forge.py start | stop | free          run ComfyUI without a window, stop it, or free the graphics memory
    forge.py image jobs.json              pictures from text, references and a style LoRA
    forge.py model jobs.json              a textured 3D model (GLB) from one picture
    forge.py sound jobs.json              sound takes from text
    forge.py measure PREFIX ...           sort sound takes by numbers
    forge.py cut cuts.json                trim, level and loop the chosen takes into WAV files
    forge.py glbstat FILE.glb ...         triangles and texture sizes
    forge.py recolor MODEL.glb PICTURE    remove a model's colour cast, using the picture it was built from
    forge.py dataset captions.json ...    build a training set for your own style LoRA

Settings come from forge.toml (see forge.example.toml), found in the current folder or above it.
`forge.py COMMAND --help` describes each command and its jobs file.
"""
import argparse

from . import audio, config, dataset, doctor, glbstat, image, install, model, recolor, sound


def main(argv=None):
    raw = argparse.RawDescriptionHelpFormatter
    top = argparse.ArgumentParser(prog="forge.py", description=__doc__, formatter_class=raw)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", help="the forge.toml to use")
    sub = top.add_subparsers(dest="command", metavar="COMMAND")

    def add(name, run, doc):
        p = sub.add_parser(name, parents=[common], description=doc, formatter_class=raw)
        p.set_defaults(run=run)
        return p

    add("doctor", doctor.main, doctor.__doc__)
    p = add("setup", install.setup, install.__doc__)
    p.add_argument("sets", nargs="*", help="image, model, sound, train")
    p.add_argument("--list", action="store_true", help="show what is present and missing; download nothing")
    p = add("start", install.start, install.__doc__)
    p.add_argument("--wait", type=int, default=180, help="seconds to wait for ComfyUI to answer (default 180)")
    add("stop", install.stop, install.__doc__)
    add("free", install.free, install.__doc__)
    for name, mod in (("image", image), ("model", model), ("sound", sound)):
        p = add(name, mod.main, mod.__doc__)
        p.add_argument("jobs", help="the jobs file")
        p.add_argument("--out", help="save here instead of the folder in [paths]")
    p = add("measure", audio.measure_main, audio.__doc__)
    p.add_argument("prefix", nargs="+", help="the name of a sound job")
    p = add("cut", audio.cut_main, audio.__doc__)
    p.add_argument("cuts", help="the cuts file")
    p = add("glbstat", glbstat.main, glbstat.__doc__)
    p.add_argument("glb", nargs="+")
    p = add("recolor", recolor.main, recolor.__doc__)
    p.add_argument("glb", help="the model")
    p.add_argument("picture", help="the picture the model was built from")
    p.add_argument("--strength", default="tint", help="tint (default), or a number from 0 to 1")
    p.add_argument("--out", help="the file to write (default: NAME_recolor.glb beside the model)")
    p = add("dataset", dataset.main, dataset.__doc__)
    p.add_argument("captions", help="captions.json")
    p.add_argument("--out", required=True, help="the dataset folder to write")
    p.add_argument("--trigger", required=True, help="the phrase that will stand for the style")
    p.add_argument("--src", help="where the pictures are (default: beside captions.json)")
    p.add_argument("--size", type=int, default=1536, help="longest side in pixels (default 1536)")

    args = top.parse_args(argv)
    if not args.command:
        top.print_help()
        return
    args.run(config.load(args.config), args)
