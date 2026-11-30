// Builds the whole scene: sun, sky, clouds, ocean, the boat under way with exhaust smoke, a fixed camera.
// Run it in an open Editor: unity command script run --file AgentScripts/Build.cs --entry Build.All
// Sun angle, boat speed and camera position are plain numbers below.
using UnityEngine; using UnityEditor; using UnityEditor.SceneManagement;
using UnityEngine.Rendering; using UnityEngine.Rendering.HighDefinition;
using System.Text;

public static class Build
{
    static T Add<T>(VolumeProfile p) where T : VolumeComponent
    {
        var c = p.Add<T>(true);
        c.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
        AssetDatabase.AddObjectToAsset(c, p);
        return c;
    }

    public static string All()
    {
        var log = new StringBuilder();

        // Water, clouds: switch the features on in every HDRP asset of the project.
        foreach (var guid in AssetDatabase.FindAssets("t:HDRenderPipelineAsset"))
        {
            var a = AssetDatabase.LoadAssetAtPath<HDRenderPipelineAsset>(AssetDatabase.GUIDToAssetPath(guid));
            var so = new SerializedObject(a);
            foreach (var n in new[] { "supportWater", "supportWaterExclusion", "supportVolumetricClouds", "supportSSR", "supportSSRTransparent", "supportSSGI", "supportSSAO" })
            {
                var p = so.FindProperty("m_RenderPipelineSettings." + n);
                if (p != null) p.boolValue = true; else log.AppendLine("no prop " + n);
            }
            so.ApplyModifiedProperties();
            EditorUtility.SetDirty(a);
        }

        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        // Sun
        var sunGo = new GameObject("Sun");
        var sun = sunGo.AddComponent<Light>();
        sun.type = LightType.Directional;
        sunGo.AddComponent<HDAdditionalLightData>();
        sun.lightUnit = LightUnit.Lux;
        sun.intensity = 110000f;
        sun.useColorTemperature = true;
        sun.colorTemperature = 5600f;
        sun.shadows = LightShadows.Soft;
        sunGo.transform.rotation = Quaternion.Euler(52f, -105f, 0f);
        var hdl = sunGo.GetComponent<HDAdditionalLightData>();
        hdl.angularDiameter = 0.53f;

        // Sky, clouds, fog, grading
        const string profPath = "Assets/Benchy/RenderProfile.asset";
        AssetDatabase.DeleteAsset(profPath);
        var prof = ScriptableObject.CreateInstance<VolumeProfile>();
        AssetDatabase.CreateAsset(prof, profPath);

        var env = Add<VisualEnvironment>(prof);
        env.skyType.Override((int)SkyType.PhysicallyBased);
        env.skyAmbientMode.Override(SkyAmbientMode.Dynamic);

        Add<PhysicallyBasedSky>(prof);

        var clouds = Add<VolumetricClouds>(prof);
        clouds.enable.Override(true);
        clouds.shadows.Override(false);
        clouds.cloudPreset = VolumetricClouds.CloudPresets.Cloudy;

        var fog = Add<Fog>(prof);
        fog.enabled.Override(true);
        fog.meanFreePath.Override(1200f);
        fog.baseHeight.Override(0f);
        fog.maximumHeight.Override(300f);
        fog.enableVolumetricFog.Override(true);

        var water = Add<WaterRendering>(prof);
        water.enable.Override(true);

        var exp = Add<Exposure>(prof);
        exp.mode.Override(ExposureMode.Fixed);
        exp.fixedExposure.Override(12.5f);

        var tone = Add<Tonemapping>(prof);
        tone.mode.Override(TonemappingMode.ACES);

        var bloom = Add<Bloom>(prof);
        bloom.intensity.Override(0.25f);
        bloom.threshold.Override(1f);

        var ssr = Add<ScreenSpaceReflection>(prof);
        ssr.enabled.Override(true);
        ssr.enabledTransparent.Override(true);

        var ca = Add<ColorAdjustments>(prof);
        ca.contrast.Override(8f);
        ca.saturation.Override(6f);

        var ao = Add<ScreenSpaceAmbientOcclusion>(prof);
        ao.intensity.Override(1.2f);
        ao.radius.Override(1.5f);
        var cs = Add<ContactShadows>(prof);
        cs.enable.Override(true);
        cs.length.Override(0.15f);
        var gi = Add<GlobalIllumination>(prof);
        gi.enable.Override(true);
        var grain = Add<FilmGrain>(prof);
        grain.type.Override(FilmGrainLookup.Medium1);
        grain.intensity.Override(0.18f);
        var chroma = Add<ChromaticAberration>(prof);
        chroma.intensity.Override(0.08f);

        var dof = Add<DepthOfField>(prof);
        dof.focusMode.Override(DepthOfFieldMode.Off);
        var mb = Add<MotionBlur>(prof);
        mb.intensity.Override(0.5f);

        var vig = Add<Vignette>(prof);
        vig.intensity.Override(0.22f);
        vig.smoothness.Override(0.5f);

        EditorUtility.SetDirty(prof);

        var volGo = new GameObject("Sky and Grading");
        var vol = volGo.AddComponent<Volume>();
        vol.isGlobal = true;
        vol.sharedProfile = prof;

        // Ocean
        var oceanGo = new GameObject("Ocean");
        var ocean = oceanGo.AddComponent<WaterSurface>();
        ocean.surfaceType = WaterSurfaceType.OceanSeaLake;
        ocean.geometryType = WaterGeometryType.Infinite;
        ocean.largeWindSpeed = 22f;
        ocean.ripplesWindSpeed = 15f;
        ocean.simulationFoamAmount = 0.6f;
        ocean.largeOrientationValue = 70f;

        ocean.foam = true;
        ocean.timeMultiplier = 1f; // 0 freezes the water for a sharp still
        ocean.scriptInteractions = true;

        // Boat: the model is 1 unit long along Z; make it a 9 m boat.
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Benchy/warship_final.glb");
        var boat = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
        boat.name = "Benchy";
        AssetDatabase.Refresh();
        var ti = (TextureImporter)AssetImporter.GetAtPath("Assets/Benchy/warship_normal.png");
        if (ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; ti.SaveAndReimport(); }
        ti = (TextureImporter)AssetImporter.GetAtPath("Assets/Benchy/warship_mask.png");
        if (ti.sRGBTexture) { ti.sRGBTexture = false; ti.SaveAndReimport(); }
        const string matPath = "Assets/Benchy/Warship.mat";
        var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
        if (mat == null) { mat = new Material(Shader.Find("HDRP/Lit")); AssetDatabase.CreateAsset(mat, matPath); }
        mat.SetTexture("_BaseColorMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Benchy/warship_color.png"));
        mat.SetTexture("_NormalMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Benchy/warship_normal.png"));
        mat.SetTexture("_MaskMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Benchy/warship_mask.png"));
        mat.SetColor("_BaseColor", Color.white);
        mat.SetFloat("_Metallic", 1f);
        mat.SetFloat("_SmoothnessRemapMin", 0.12f); mat.SetFloat("_SmoothnessRemapMax", 1f);
        mat.SetFloat("_DoubleSidedEnable", 1f);
        HDMaterial.ValidateMaterial(mat);
        EditorUtility.SetDirty(mat);
        foreach (var r in boat.GetComponentsInChildren<Renderer>()) r.sharedMaterial = mat;
        boat.transform.localScale = Vector3.one * 9f;
        boat.transform.position = new Vector3(0f, 2.4f, -20.8f); // 3 s of warm-up brings it to the left edge
        boat.transform.rotation = Quaternion.Euler(0.5f, 0f, 2.5f);

        var fl = boat.AddComponent<BoatFloat>();
        fl.water = ocean;
        fl.velocity = new Vector3(0f, 0f, 2.6f); // about 5 knots, bow first

        // Exhaust smoke from the chimney top. World-space particles, so the trail stays behind.
        const string smokeMatPath = "Assets/Benchy/Smoke.mat";
        var smokeMat = AssetDatabase.LoadAssetAtPath<Material>(smokeMatPath);
        if (smokeMat == null) { smokeMat = new Material(Shader.Find("Benchy/Smoke")); AssetDatabase.CreateAsset(smokeMat, smokeMatPath); }
        var smokeGo = new GameObject("Smoke");
        smokeGo.transform.SetParent(boat.transform, false);
        smokeGo.transform.localPosition = new Vector3(-0.0027f, 0.425f, -0.086f);
        smokeGo.transform.localRotation = Quaternion.Euler(-90f, 0f, 0f);
        smokeGo.transform.localScale = Vector3.one / 9f;
        var ps = smokeGo.AddComponent<ParticleSystem>();
        var main = ps.main;
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        main.scalingMode = ParticleSystemScalingMode.Hierarchy;
        main.startLifetime = new ParticleSystem.MinMaxCurve(3.5f, 5.5f);
        main.startSpeed = new ParticleSystem.MinMaxCurve(1.6f, 2.6f);
        main.startSize = new ParticleSystem.MinMaxCurve(0.55f, 0.9f);
        main.startRotation = new ParticleSystem.MinMaxCurve(0f, 6.28f);
        main.startColor = new ParticleSystem.MinMaxGradient(new Color(0.10f, 0.10f, 0.11f, 1f), new Color(0.22f, 0.22f, 0.23f, 1f));
        main.maxParticles = 1500;
        var em = ps.emission; em.rateOverTime = 45f;
        var sh = ps.shape; sh.shapeType = ParticleSystemShapeType.Cone; sh.angle = 7f; sh.radius = 0.2f;
        var sol = ps.sizeOverLifetime; sol.enabled = true;
        sol.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, 1f), new Keyframe(1f, 4.5f)));
        var col = ps.colorOverLifetime; col.enabled = true;
        var grad = new Gradient();
        grad.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                     new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(0.55f, 0.08f), new GradientAlphaKey(0.25f, 0.5f), new GradientAlphaKey(0f, 1f) });
        col.color = grad;
        var lim = ps.limitVelocityOverLifetime; lim.enabled = true; lim.dampen = 0.06f; lim.limit = 0.6f;
        var force = ps.forceOverLifetime; force.enabled = true; force.space = ParticleSystemSimulationSpace.World;
        force.x = -0.25f; force.y = 0.25f; force.z = -0.5f;
        var noise = ps.noise; noise.enabled = true; noise.strength = 0.35f; noise.frequency = 0.5f; noise.scrollSpeed = 0.3f;
        var rol = ps.rotationOverLifetime; rol.enabled = true; rol.z = new ParticleSystem.MinMaxCurve(-0.4f, 0.4f);
        var psr = smokeGo.GetComponent<ParticleSystemRenderer>();
        psr.sharedMaterial = smokeMat;
        psr.sortMode = ParticleSystemSortMode.Distance;
        psr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;

        // Camera
        var camGo = new GameObject("Main Camera");
        camGo.tag = "MainCamera";
        var cam = camGo.AddComponent<Camera>();
        var hdc = camGo.AddComponent<HDAdditionalCameraData>();
        hdc.antialiasing = HDAdditionalCameraData.AntialiasingMode.TemporalAntialiasing;
        cam.fieldOfView = 30f;
        cam.nearClipPlane = 0.1f; cam.farClipPlane = 20000f;
        camGo.transform.position = new Vector3(36f, 2.0f, 0f); // side-on: the boat crosses left to right
        camGo.transform.LookAt(new Vector3(0f, 4.6f, 0f));

        camGo.AddComponent<FrameRecorder>().sway = 0f;

        EditorSceneManager.SaveScene(scene, "Assets/Scenes/BenchyRender.unity");
        AssetDatabase.SaveAssets();
        log.AppendLine("ok");
        return log.ToString();
    }
}
