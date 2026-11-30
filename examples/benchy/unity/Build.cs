// Builds the whole scene: sun, sky, clouds, ocean, the boat with an HDRP Lit material, camera.
// Run it in an open Editor: unity command script run --file AgentScripts/Build.cs --entry Build.All
// Sun angle, boat height and camera position are plain numbers below.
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
        sunGo.transform.rotation = Quaternion.Euler(6f, -100f, 0f);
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
        fog.meanFreePath.Override(700f);
        fog.baseHeight.Override(0f);
        fog.maximumHeight.Override(300f);
        fog.enableVolumetricFog.Override(true);

        var water = Add<WaterRendering>(prof);
        water.enable.Override(true);

        var exp = Add<Exposure>(prof);
        exp.mode.Override(ExposureMode.Fixed);
        exp.fixedExposure.Override(10.8f);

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
        boat.transform.position = new Vector3(0f, 2.2f, 0f);
        boat.transform.rotation = Quaternion.Euler(0.5f, 0f, 2.5f);

        var fl = boat.AddComponent<BoatFloat>();
        fl.water = ocean;

        // Camera
        var camGo = new GameObject("Main Camera");
        camGo.tag = "MainCamera";
        var cam = camGo.AddComponent<Camera>();
        var hdc = camGo.AddComponent<HDAdditionalCameraData>();
        hdc.antialiasing = HDAdditionalCameraData.AntialiasingMode.TemporalAntialiasing;
        cam.fieldOfView = 30f;
        cam.nearClipPlane = 0.1f; cam.farClipPlane = 20000f;
        camGo.transform.position = new Vector3(11.5f, 1.0f, 13.5f);
        camGo.transform.LookAt(new Vector3(-2f, 2.3f, 1.7f));

        camGo.AddComponent<FrameRecorder>();

        EditorSceneManager.SaveScene(scene, "Assets/Scenes/BenchyRender.unity");
        AssetDatabase.SaveAssets();
        log.AppendLine("ok");
        return log.ToString();
    }
}
