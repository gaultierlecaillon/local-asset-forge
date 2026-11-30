"""A textured 3D model from one picture: TRELLIS.2 (or Pixal3D), then a game-ready mesh.

    forge.py model jobs.json [--out DIR]

jobs.json is a list of jobs:
    name       file prefix
    image      one view of the object, relative to [paths] refs (or absolute); white or transparent background
    model      "trellis2" (default) or "pixal3d". TRELLIS.2 comes out upright, facing front and clean on the
               unseen sides; Pixal3D keeps the picture's camera tilt, floats, and invents messy backs. Pixal3D is
               kept for comparison only, and `setup` does not download it.
    faces      triangle budget after decimation (default 10000)
    tex        texture size in pixels (default 2048)
    maps       "color" (default): base colour only; "full": also metal/roughness, a normal map and ambient
               occlusion baked from the remeshed surface
    seeds      one model per seed (default [1])
    shape_res  shape resolution (default 1536). 1024 is plenty for a small piece and needs far less memory: the
               shape decode can ask for 9 to 10 GB and fails when something else holds part of the GPU
    tex_cfg    texture guidance (default 1, which is off). 1.5 gives a clearly sharper, more faithful texture;
               3 looks etched. Doubles the work of the texture stage.
    tex_steps  texture sampling steps (default 12). 30 gives cleaner colour and lettering.

The chain follows ComfyUI's "Pixal3D & TRELLIS.2: Image to Model" template: background removal, sparse
structure, shape, texture voxels, then remesh (768, solid), QEM decimation to the budget, unwrap, and bake.
One GLB per seed, maps embedded, saved as NAME_MODEL_sSEED.glb in [paths] models.
`forge.py glbstat` prints a GLB's triangles and texture sizes. `forge.py recolor` removes a colour cast.
"""
import os
import time

from . import comfy, config


def n(cls, **inputs):
    return {"class_type": cls, "inputs": inputs}


def build(cfg, job, seed, image, prefix):
    c = cfg["model"]
    kind = job.get("model", "trellis2")
    if kind not in ("trellis2", "pixal3d"):
        raise SystemExit("%s: model must be trellis2 or pixal3d" % job["name"])
    faces = job.get("faces", c["faces"])
    tex = job.get("tex", c["tex"])
    g = {
        "img": n("LoadImage", image=image),
        "bgm": n("LoadBackgroundRemovalModel", bg_removal_name=c["birefnet"]),
        "mask": n("RemoveBackground", bg_removal_model=["bgm", 0], image=["img", 0]),
        "crop": n("ImageCropToMask", images=["img", 0], masks=["mask", 0], width=1024, height=1024,
                  pad_factor=1.1, grow_mask=0, background="#000000"),
        "dino": n("CLIPVisionLoader", clip_name=c["dino"]),
        "unet": n("UNETLoader", unet_name=c[kind], weight_dtype="default"),
        "svae": n("VAELoader", vae_name=c["shape_vae"]),
        "tvae": n("VAELoader", vae_name=c["texture_vae"]),
    }
    if kind == "pixal3d":
        g["moge"] = n("LoadMoGeModel", model_name=c["moge"])
        g["geo"] = n("MoGeInference", moge_model=["moge", 0], image=["crop", 0], resolution_level=9, fov_x_degrees=0.0,
                     batch_size=4, force_projection=True, apply_mask=True, refine_steps=3)
        g["fov"] = n("MoGeGeometryToFOV", moge_geometry=["geo", 0], axis="horizontal", unit="degrees")
        g["cond"] = n("Pixal3DConditioning", clip_vision_model=["dino", 0], image=["crop", 0], camera_angle_x=["fov", 0])
    else:
        g["cond"] = n("Trellis2Conditioning", clip_vision_model=["dino", 0], image=["crop", 0])
    pos, neg = ["cond", 0], ["cond", 1]
    g.update({
        # Guidance chain as in the template, to match the original pipeline's defaults.
        "m_s1": n("CFGOverride", model=["unet", 0], cfg=1.0, start_percent=0.667, end_percent=1.0),
        "m_s2": n("RescaleCFG", model=["m_s1", 0], multiplier=0.7),
        "m_s3": n("ModelSamplingSD3", model=["m_s2", 0], shift=5.0),
        "m_h1": n("CFGOverride", model=["unet", 0], cfg=1.0, start_percent=0.769, end_percent=1.0),
        "m_h2": n("RescaleCFG", model=["m_h1", 0], multiplier=0.5),
        # 1. sparse structure
        "lat0": n("EmptyTrellis2LatentStructure", batch_size=1),
        "ks_struct": n("KSampler", model=["m_s3", 0], seed=seed, steps=12, cfg=7.5, sampler_name="euler",
                       scheduler="normal", positive=pos, negative=neg, latent_image=["lat0", 0], denoise=1.0),
        "struct": n("VaeDecodeStructureTrellis2", samples=["ks_struct", 0], vae=["svae", 0], resolution="32"),
        # 2. shape, low then high resolution
        "shape": n("Trellis2ShapeStage", positive=pos, negative=neg, voxel=["struct", 0]),
        "ks_shape": n("KSampler", model=["m_h2", 0], seed=seed, steps=20, cfg=7.5, sampler_name="euler",
                      scheduler="normal", positive=["shape", 0], negative=["shape", 1], latent_image=["shape", 2],
                      denoise=1.0),
        "up": n("Trellis2UpsampleStage", positive=["shape", 0], negative=["shape", 1], shape_latent=["ks_shape", 0],
                vae=["svae", 0], target_resolution=job.get("shape_res", c["shape_res"])),
        "ks_up": n("KSampler", model=["m_h2", 0], seed=seed, steps=12, cfg=7.5, sampler_name="euler",
                   scheduler="simple", positive=["up", 0], negative=["up", 1], latent_image=["up", 2], denoise=1.0),
        "mesh": n("VaeDecodeShapeTrellis", samples=["ks_up", 0], vae=["svae", 0]),
        # 3. texture voxels
        "texs": n("Trellis2TextureStage", positive=["up", 0], negative=["up", 1], shape_latent=["ks_up", 0]),
        "ks_tex": n("KSampler", model=["unet", 0], seed=seed + 1, steps=job.get("tex_steps", c["tex_steps"]),
                    cfg=job.get("tex_cfg", c["tex_cfg"]), sampler_name="euler",
                    scheduler="normal", positive=["texs", 0], negative=["texs", 1], latent_image=["texs", 2],
                    denoise=1.0),
        "vox": n("VaeDecodeTextureTrellis", samples=["ks_tex", 0], vae=["tvae", 0], shape_subdivides=["mesh", 1]),
        # 4. game mesh: remesh, decimate to budget, unwrap, bake
        "remesh": n("RemeshMesh", **{"mesh": ["mesh", 0], "resolution": 768, "sign_mode": "solid",
                                     "sign_mode.fill": 20.0, "sign_mode.qef": False, "band": 1.0, "project_back": 0.0,
                                     "fix_poles": False, "smooth_iters": 20, "drop_small_components": 0.01,
                                     "precluster_max_verts": 20000000}),
        "deci": n("DecimateMesh", **{"mesh": ["remesh", 0], "target_face_count": faces, "placement_mode": "qem",
                                     "placement_mode.line_quadric_weight": 0.0,
                                     "placement_mode.feature_edge_quadric_weight": 0.0,
                                     "placement_mode.feature_edge_min_dihedral_deg": 30.0,
                                     "placement_mode.clamp_v_to_edge": True}),
        "smooth": n("MeshSmoothNormals", mesh=["deci", 0], crease_angle=180.0),
        "uv": n("UnwrapMesh", mesh=["smooth", 0], segmenter="pec", resolution=tex, padding=1, weld_distance=0.0002),
        "bake": n("BakeTextureFromVoxel", mesh=["uv", 0], voxel_colors=["vox", 0], texture_size=tex,
                  reference_mesh=["mesh", 0]),
        "tex": n("ApplyTextureToMesh", mesh=["uv", 0], base_color=["bake", 0]),
        "final": n("MeshSmoothNormals", mesh=["tex", 0], crease_angle=180.0),
        "save": n("SaveGLB", mesh=["final", 0], filename_prefix="%s3d/%s_%s_s%d" % (prefix, job["name"], kind, seed)),
    })
    if job.get("maps", c["maps"]) == "full":
        g["nrm"] = n("BakeNormalMapFromMesh", low_poly=["uv", 0], high_poly=["remesh", 0], resolution=tex,
                     cage_distance=0.05, ignore_backfaces=True)
        g["ao"] = n("BakeAmbientOcclusion", low_poly=["uv", 0], high_poly=["remesh", 0], resolution=max(512, tex // 2),
                    samples=64, max_distance=0.71, strength=1.0, bias=0.01)
        g["tex"]["inputs"].update(metallic=["bake", 1], roughness=["bake", 2], occlusion=["ao", 0], normal_map=["nrm", 0])
    return g


def main(cfg, args):
    ui = comfy.Comfy(cfg)
    out = os.path.abspath(args.out) if args.out else config.folder(cfg, "models")
    refs_root = config.folder(cfg, "refs")
    for job in comfy.jobs(args.jobs):
        image = ui.upload(config.inside(cfg, "refs", job["image"]), refs_root)
        kind = job.get("model", "trellis2")
        for seed in job.get("seeds", cfg["model"]["seeds"]):
            t0 = time.time()
            files = ui.run(build(cfg, job, seed, image, ui.prefix), "%s (%s) seed %d" % (job["name"], kind, seed),
                           poll=1)
            for item in files:
                if not item["filename"].endswith(".glb"):
                    continue
                data = ui.fetch(item)
                dest = os.path.join(out, "%s_%s_s%d.glb" % (job["name"], kind, seed))
                comfy.save(dest, data)
                print("%6.1fs  %s  (%.1f MB)" % (time.time() - t0, dest, len(data) / 1e6), flush=True)
