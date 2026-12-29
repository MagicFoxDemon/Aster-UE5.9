// DXC isolation test for Aster. Deliberately small interface, separate from the in-engine test.
struct FDirectLighting { float3 Diffuse; float3 Specular; float3 Transmission; };
struct FGBufferData { float3 DiffuseColor; float4 CustomData; };
float3 Diffuse_Lambert(float3 x) { return x * 0.31830988618; }
#include "AsterLighting.ush"
float4 MainPS(float4 position:SV_Position,float3 n:NORMAL,float4 marker:TEXCOORD0,float3 sun:TEXCOORD1):SV_Target
{
    FDirectLighting light=(FDirectLighting)0;
    light.Specular=0.3;
    light.Diffuse=0.25;
    FGBufferData g;
    g.DiffuseColor=float3(.82,.39,.61);
    g.CustomData=marker;
    AsterSun(light,g,normalize(n),float3(0,0,1),normalize(sun));
    return float4(light.Diffuse+light.Specular,1);
}
