Shader "Foraging/FruitUnlit"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Main Texture", 2D) = "white" {}
        _NormalMap ("Normal Map", 2D) = "bump" {}
        _Tiling ("Tiling", Float) = 4.0
        _NormalStrength ("Normal Strength", Float) = 0.5
        _ColorPreservation ("Color Preservation", Range(0,1)) = 0.5
        _ShadingFloor ("Shading Floor", Range(0,1)) = 0.3
        _Brightness ("Brightness", Float) = 1
        _Gray ("Gray", Range(0,1)) = 0
        // Blend factors: the defaults (One, Zero) are plain opaque rendering, which is what every fruit uses. Only a bush's memory-aid fruit swaps in a material with SrcAlpha / OneMinusSrcAlpha while they fade in (Tree.RunMemoryAid).
        [HideInInspector] _SrcBlend ("Src Blend", Float) = 1
        [HideInInspector] _DstBlend ("Dst Blend", Float) = 0
    }

    SubShader
    {
        Tags
        {
            "RenderType"="Opaque"
            "Queue"="Geometry"
            "RenderPipeline"="UniversalPipeline"
        }

        Pass
        {
            Name "FruitLit"
            Tags { "LightMode"="UniversalForward" }

            Blend [_SrcBlend] [_DstBlend]
            ZWrite On
            Cull Back

            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _SHADOWS_SOFT
            #pragma multi_compile_fog

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);
            TEXTURE2D(_NormalMap);
            SAMPLER(sampler_NormalMap);

            CBUFFER_START(UnityPerMaterial)
                float4 _Color;
                float _Tiling;
                float _NormalStrength;
                float _ColorPreservation;
                float _ShadingFloor;
                float _Brightness;
                float _Gray;
            CBUFFER_END

            // Set each frame by SunController: the inverse of the post-exposure, so fruit keep their brightness through the day (0 = never set).
            float _FruitExposureComp;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS   : NORMAL;
                float4 tangentOS  : TANGENT;
                float2 uv         : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
                float3 positionWS  : TEXCOORD0;
                float3 normalWS    : TEXCOORD1;
                float3 tangentWS   : TEXCOORD2;
                float3 bitangentWS : TEXCOORD3;
                float4 shadowCoord : TEXCOORD4;
                float2 uv          : TEXCOORD5;
                float  fogCoord    : TEXCOORD6;
            };

            Varyings vert(Attributes v)
            {
                Varyings o;
                VertexPositionInputs posInputs = GetVertexPositionInputs(v.positionOS.xyz);
                VertexNormalInputs normInputs = GetVertexNormalInputs(v.normalOS, v.tangentOS);

                o.positionHCS = posInputs.positionCS;
                o.positionWS = posInputs.positionWS;
                o.normalWS = normInputs.normalWS;
                o.tangentWS = normInputs.tangentWS;
                o.bitangentWS = normInputs.bitangentWS;
                o.shadowCoord = TransformWorldToShadowCoord(posInputs.positionWS);
                o.uv = v.uv * _Tiling;
                o.fogCoord = ComputeFogFactor(o.positionHCS.z);
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                half3 albedo = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb * (half3)_Color.rgb;

                half3 tangentNormal = UnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, i.uv));
                tangentNormal = lerp(half3(0, 0, 1), tangentNormal, (half)_NormalStrength);

                float3x3 TBN = float3x3(i.tangentWS, i.bitangentWS, i.normalWS);
                float3 normalWS = normalize(mul(tangentNormal, TBN));

                Light mainLight = GetMainLight(i.shadowCoord);
                float3 lightDir = normalize(mainLight.direction);
                float3 viewDir = normalize(GetWorldSpaceViewDir(i.positionWS));

                half NdotL = saturate(dot((half3)normalWS, (half3)lightDir));
                half diffuse = (half)_ShadingFloor + (1.0h - (half)_ShadingFloor) * NdotL * mainLight.shadowAttenuation;

                float3 halfDir = normalize(lightDir + viewDir);
                half specTerm = pow(saturate(dot((half3)normalWS, (half3)halfDir)), 64.0h) * 0.5h * mainLight.shadowAttenuation;
                half3 specular = specTerm * (half3)mainLight.color.rgb;

                half3 ambient = (half3)unity_AmbientSky.rgb * 2.5h;
                ambient.r = max(ambient.r, 0.35h);
                ambient.g = max(ambient.g, 0.35h);
                ambient.b = max(ambient.b, 0.35h);

                half3 fullyLit = albedo * diffuse + specular;
                half3 colorPreserved = (half3)_Color.rgb * ambient;
                half3 lit = lerp(fullyLit, colorPreserved, (half)_ColorPreservation);
                half exposureComp = _FruitExposureComp > 0.0 ? (half)_FruitExposureComp : 1.0h;
                half4 color = half4(lit * (half)_Brightness * exposureComp, _Color.a);
                half grey = dot(color.rgb, half3(0.299h, 0.587h, 0.114h));          // _Gray fades the fruit to grayscale (a selection break), set per renderer
                color.rgb = lerp(color.rgb, grey.xxx, (half)_Gray);
                color.rgb = MixFog(color.rgb, i.fogCoord);
                return color;
            }
            ENDHLSL
        }
    }
}
