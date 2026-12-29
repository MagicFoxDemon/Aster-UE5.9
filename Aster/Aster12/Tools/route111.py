"""Apply 0.11.1 once to a clean, isolated Aster 0.11 shader checkout."""
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
src=root.parents[1]/'Engine/Shaders/Private'
def read(n):
    data=(src/n).read_bytes()
    assert b'Aster 0.11.1' not in data
    return data.decode().replace('\r\n','\n')
def write(n,s):
    p=src/n
    if b'\r\n' in p.read_bytes(): s=s.replace('\n','\r\n')
    p.write_bytes(s.encode())
def insert(n,k,s,before=False):
    a=read(n)
    assert a.count(k)==1,(n,k)
    write(n,a.replace(k,s+'\n'+k if before else k+'\n'+s))
n='AsterLighting.ush'
a=read(n)
pred=a[a.index('    float2 id=round'):a.index('\n}',a.index('    float2 id=round'))].replace('G.CustomData.rg','GBuffer.CustomData.rg').replace('return tail','bool isAster = tail')
for k,v in {
'    float sun=saturate(Visibility);':'''    float sun=saturate(Visibility);
    // Aster 0.11.1 | keep a little pigment in shade. Its main source is now GI.
    float reserve=(View.PostVolumeUserFlags & 128) != 0 ? 1. : .24;''',
'lerp(cold,':'lerp(cold*reserve,','lerp(shadow,bright,light)':'lerp(shadow*reserve,bright,light)',
'lerp(rose,pale,light)':'lerp(rose*reserve,pale,light)',
'lerp(float3(.43,.34,.41),float3(.73,.70,.73),light)':'lerp(float3(.43,.34,.41)*reserve,float3(.73,.70,.73),light)',
'lerp(float3(.327,.099,.194),float3(.755,.688,.653),light)':'lerp(float3(.327,.099,.194)*reserve,float3(.755,.688,.653),light)',
'lerp(shadow*mixK,lit,light)':'lerp(shadow*reserve*mixK,lit,light)',
}.items():
    assert k in a
    a=a.replace(k,v)
write(n,a)
insert('BasePassPixelShader.usf','\tEmissive = GetMaterialEmissive(PixelMaterialInputs);','''#if USES_GBUFFER && MATERIAL_SHADINGMODEL_CLOTH && !SHADING_PATH_MOBILE
    // Aster 0.11.1 | Tagged portrait materials use light-dependent fill.
    if ((View.PostVolumeUserFlags & 128)==0 && GBuffer.ShadingModelID==SHADINGMODELID_CLOTH &&
        GetMaterialCustomData0(PixelMaterialInputs)<=-1. && GBuffer.CustomData.r>.65)
        Emissive = 0.xxx;
#endif''')
insert('DiffuseIndirectComposite.usf','IndirectLighting.Diffuse = (DiffuseIndirectLighting * DiffuseColor + BackfaceDiffuseIndirectLighting) * Occlusion.DiffuseOcclusion * EnergyPreservationFactor + ShortRangeGI * DiffuseColor;', '''#if DIM_APPLY_DIFFUSE_INDIRECT == DIM_APPLY_DIFFUSE_INDIRECT_SCREEN_PROBE_GATHER && !SUBSTRATE_ENABLED
    // Aster 0.11.1 | Shape incident radiance *before* albedo. Preserve the
    // native Lumen occlusion, short-range contribution and specular response.
    BRANCH if (!bVisualizeDiffuseIndirect && (View.PostVolumeUserFlags & 128)==0 &&
        GBuffer.ShadingModelID==SHADINGMODELID_CLOTH && GBuffer.CustomData.a<.001)
    {
'''+pred+'''
        if(isAster)
        {
            bool face111=id.x==185.;
            bool eye111=face111 && id.y==143.;
            bool skin111=id.x==209. || id.x==210.;
            float body111=skin111?saturate(floor((id.y-32.)/16.)*.20):0.;
            float3 gi111=max(0.xxx,(DiffuseIndirectLighting*Occlusion.DiffuseOcclusion*EnergyPreservationFactor+ShortRangeGI)*View.OneOverPreExposure);
            const float3 lw111=float3(.2126,.7152,.0722);
            float y111=dot(gi111,lw111);
            float color111=(face111||skin111)?(eye111?.15:lerp(.245,.495,body111)):(id.x==197.?.76:.90);
            float3 hue111=lerp(1.xxx,clamp(gi111/max(y111,1.e-5),.35,1.84),color111);
            if(face111||skin111) hue111*=float3(1.046,.981,.995);
            float boost111=(face111||skin111)?(eye111?1.86:lerp(1.66,1.15,body111)):(id.x==197.?1.28:.82);
            float dim111=(face111||skin111)?lerp(3.2,1.27,body111):(id.x==197.?1.12:.52);
            // Faint, multi-bounce screen traces can see the previous portrait.
            // Approach unity gain near zero so residual light decays instead of feeding back.
            float toe111=smoothstep(.009,.053,y111);
            float value111=y111*(1.+toe111*(boost111/(1.+4.6*y111)+dim111/(1.+36.*y111)));
            value111/=(1.+.34*max(0.,value111-.72));
            IndirectLighting.Diffuse=DiffuseColor*hue111*(value111*View.PreExposure/max(.001,dot(hue111,lw111)));
        }
    }
#endif''')
insert('DeferredLightingCommon.ush','\t\t\tLightAccumulator_AddSplit( LightAccumulator, Lighting.Diffuse, Lighting.Specular, Lighting.Diffuse, MaskedLightColor * DirectVisibility, bNeedsSeparateSubsurfaceLightAccumulation );','''#if !SHADING_PATH_MOBILE && !SUBSTRATE_ENABLED
            // Aster 0.11.1 | Keep each real light's falloff, cookies and shadow.
            BRANCH if(LightData.bRadialLight && (View.PostVolumeUserFlags&128)==0 && AsterAcceptsUnion(GBuffer))
            {
                float2 id111=round(saturate(GBuffer.CustomData.rg)*255.);
                bool face111=id111.x==185.;
                bool skin111=id111.x==209. || id111.x==210.;
                float blend111=skin111?saturate(floor((id111.y-32.)/16.)*.20):0.;
                float gray111=dot(MaskedLightColor,float3(.2126,.7152,.0722));
                float sat111=(face111||skin111)?lerp(.39,.69,blend111):.89;
                MaskedLightColor=lerp(gray111.xxx,MaskedLightColor,sat111);
                // Compress the incoming source, never the painted darks. A per-pixel
                // clamp after albedo would bleach the iris and lash lines.
                if(!LightData.bRectLight)
                {
                    float fall111=LightData.bInverseSquared?rcp(1.+dot(ToLight,ToLight)):1.;
                    float peak111=max(MaskedLightColor.r,max(MaskedLightColor.g,MaskedLightColor.b))*fall111;
                    float knee111=face111?1.23:(skin111?1.82:2.25);
                    float over111=max(0.,peak111-knee111);
                    float curve111=min(peak111,knee111)+over111/(1.+over111*(face111?.49:.34));
                    MaskedLightColor*=(1.+.14/(1.+peak111))*curve111/max(peak111,.00001);
                    if(face111||skin111)
                    {
                        float wrap111=lerp(.695,.23,blend111);
                        float soft111=smoothstep(-wrap111,1.,dot(N,L));
                        float3 paint111=Diffuse_Lambert(GBuffer.DiffuseColor)*fall111*LightData.DiffuseScale;
                        Lighting.Diffuse=lerp(paint111*(.83*soft111),Lighting.Diffuse,.72*blend111);
                    }
                }
                Lighting.Specular*=(face111||skin111)?lerp(.035,.42,blend111):(id111.x==197.?.245:1.);
                float3 glint111=Lighting.Specular*MaskedLightColor;
                Lighting.Specular/=1.+1.31*max(glint111.r,max(glint111.g,glint111.b));
            }
#endif''',True)
