using System.Collections;
using System.IO;
using UnityEngine;

// Renders the camera at a fixed frame rate into numbered JPG files, then leaves play mode.
// Also gives the camera a slow handheld drift, as if filmed from another boat.
public class FrameRecorder : MonoBehaviour
{
    public int width = 1920, height = 1080, fps = 30;
    public int warmupFrames = 90, frames = 300;
    public string folder = "Recordings/frames";
    public float sway = 0.35f;   // 0 = fixed shot on a tripod

    RenderTexture rt; Texture2D tex; Quaternion baseRot; Vector3 basePos;

    IEnumerator Start()
    {
        Time.captureFramerate = fps;
        baseRot = transform.rotation; basePos = transform.position;
        var cam = GetComponent<Camera>();
        rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        cam.targetTexture = rt;
        tex = new Texture2D(width, height, TextureFormat.RGB24, false);
        if (Directory.Exists(folder)) Directory.Delete(folder, true);
        Directory.CreateDirectory(folder);

        for (int i = 0; i < warmupFrames + frames; i++)
        {
            yield return new WaitForEndOfFrame();
            if (i < warmupFrames) continue;
            RenderTexture.active = rt;
            tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            RenderTexture.active = null;
            File.WriteAllBytes(Path.Combine(folder, $"f_{i - warmupFrames:0000}.jpg"), tex.EncodeToJPG(95));
        }
        File.WriteAllText(Path.Combine(folder, "done.txt"), "done");
#if UNITY_EDITOR
        UnityEditor.EditorApplication.isPlaying = false;
#endif
    }

    void Update()
    {
        float t = Time.time;
        float px = (Mathf.PerlinNoise(t * 0.25f, 0.3f) - 0.5f) * 2f;
        float py = (Mathf.PerlinNoise(1.7f, t * 0.22f) - 0.5f) * 2f;
        float pr = (Mathf.PerlinNoise(t * 0.18f, 5.1f) - 0.5f) * 2f;
        transform.rotation = baseRot * Quaternion.Euler(px * sway, py * sway, pr * sway * 1.5f);
        transform.position = basePos + Vector3.up * (Mathf.Sin(t * 0.9f) * 0.17f * sway);
    }
}
