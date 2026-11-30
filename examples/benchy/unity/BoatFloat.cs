using UnityEngine;
using UnityEngine.Rendering.HighDefinition;

// Rides the HDRP water surface: samples the wave height at bow, stern and both sides,
// then follows the mean height and the slopes with a little lag, like a heavy hull.
public class BoatFloat : MonoBehaviour
{
    public WaterSurface water;
    public float halfLength = 3.6f;
    public float halfWidth = 2.0f;
    public float follow = 0.85f;      // how much of the wave slope the hull takes
    public float response = 2.2f;     // higher = snappier
    public Vector3 velocity;          // metres per second, for a boat under way

    Vector3 basePos; Vector3 baseEuler;
    float y, pitch, roll;
    WaterSearchResult[] last = new WaterSearchResult[4];

    void Start()
    {
        basePos = transform.position;
        baseEuler = transform.eulerAngles;
        if (baseEuler.x > 180f) baseEuler.x -= 360f;
        if (baseEuler.z > 180f) baseEuler.z -= 360f;
    }

    float Height(int i, Vector3 p)
    {
        var sp = new WaterSearchParameters();
        sp.startPositionWS = last[i].candidateLocationWS;
        sp.targetPositionWS = p;
        sp.error = 0.01f;
        sp.maxIterations = 8;
        if (water.ProjectPointOnWaterSurface(sp, out var r)) { last[i] = r; return r.projectedPositionWS.y; }
        return 0f;
    }

    void Update()
    {
        if (water == null) return;
        basePos += velocity * Time.deltaTime;
        var c = new Vector3(basePos.x, 0f, basePos.z);
        float bow = Height(0, c + Vector3.forward * halfLength);
        float stern = Height(1, c - Vector3.forward * halfLength);
        float stbd = Height(2, c + Vector3.right * halfWidth);
        float port = Height(3, c - Vector3.right * halfWidth);

        float ty = (bow + stern + stbd + port) * 0.25f;
        float tp = Mathf.Atan2(stern - bow, 2f * halfLength) * Mathf.Rad2Deg * follow;
        float tr = Mathf.Atan2(stbd - port, 2f * halfWidth) * Mathf.Rad2Deg * follow;

        float k = 1f - Mathf.Exp(-response * Time.deltaTime);
        y = Mathf.Lerp(y, ty, k);
        pitch = Mathf.Lerp(pitch, tp, k);
        roll = Mathf.Lerp(roll, tr, k);

        transform.position = basePos + Vector3.up * y;
        transform.rotation = Quaternion.Euler(baseEuler.x + pitch, baseEuler.y, baseEuler.z + roll);
    }
}
