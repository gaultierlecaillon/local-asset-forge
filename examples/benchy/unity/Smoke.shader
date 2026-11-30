// Soft, unlit smoke puff for HDRP particles. Fades with the vertex colour of each particle.
Shader "Benchy/Smoke"
{
    Properties { _Tint ("Tint", Color) = (1,1,1,1) }
    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" "Queue" = "Transparent" "RenderType" = "Transparent" }
        Pass
        {
            Name "ForwardOnly"
            Tags { "LightMode" = "ForwardOnly" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
            #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"

            float4 _Tint;

            struct Attributes { float3 positionOS : POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; };

            Varyings Vert(Attributes i)
            {
                Varyings o;
                o.positionCS = TransformWorldToHClip(TransformObjectToWorld(i.positionOS));
                o.color = i.color * _Tint;
                o.uv = i.uv;
                return o;
            }

            float Hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            float Noise(float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(lerp(Hash(i), Hash(i + float2(1, 0)), f.x), lerp(Hash(i + float2(0, 1)), Hash(i + float2(1, 1)), f.x), f.y);
            }

            float4 Frag(Varyings i) : SV_Target
            {
                float2 c = i.uv * 2.0 - 1.0;
                float n = Noise(i.uv * 4.0 + i.color.r * 37.0) * 0.6 + Noise(i.uv * 9.0) * 0.4;
                float r = length(c) + (n - 0.5) * 0.45;
                float a = saturate(1.0 - r);
                a = a * a * i.color.a;
                // Scene colour is pre-exposed in HDRP: light the puff roughly like a diffuse grey under the sky.
                float3 lit = i.color.rgb * 30000.0 * GetCurrentExposureMultiplier();
                return float4(lit, a);
            }
            ENDHLSL
        }
    }
}
