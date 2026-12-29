"""Apply the Aster09 ink transport to the isolated UE 5.9 branch once."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
assert root.name=='Aster09'
def patch(name,marker,code,after=False):
    p=root/'UE/Engine/Shaders/Private'/name
    s=p.read_bytes()
    if b'Aster 0.9 | ink' in s: return
    assert s.count(marker)==1
    code=code.replace('\n','\r\n' if b'\r\n' in s else '\n').encode()
    p.write_bytes(s.replace(marker,(marker+code if after else code+marker)))
patch('BasePassPixelShader.usf',b'\t\t\tEncodeGBufferToMRT(Out, GBuffer, QuantizationBias);', """
            // Aster 0.9 | ink. Negative custom data leaves the Cloth BRDF and
            // indirect diffuse unchanged. Only the final MRT carries line width.
#if MATERIAL_SHADINGMODEL_CLOTH && !SUBSTRATE_ENABLED && !SHADING_PATH_MOBILE
            if (GBuffer.ShadingModelID == SHADINGMODELID_CLOTH)
            {
                float asterInput = GetMaterialCustomData0(PixelMaterialInputs);
                if(asterInput <= -1.0 && GBuffer.CustomData.r > .65)
                {
                    GBuffer.CustomData.a = (160. + round(31. * saturate(-asterInput - 1.))) / 255.;
                }
            }
#endif
""")
patch('GBufferHelpers.ush',b'Ret.CustomData = HasCustomGBufferData(Ret.ShadingModelID) ? Ret.CustomData : half(0.0f);',"""
    // Aster 0.9 | ink. The post material reads the raw data texture, but
    // lighting, reflection and virtual shadow receivers get the original value.
#if !SUBSTRATE_ENABLED && !SHADING_PATH_MOBILE
    BRANCH if(Ret.ShadingModelID==SHADINGMODELID_CLOTH && Ret.CustomData.a>159.5/255. && Ret.CustomData.a<191.5/255.)
    {
        float2 k=round(Ret.CustomData.rg*255.);
        bool portrait=(k.x==185. && (k.y==19. || k.y==143.)) || (k.x==173. && (k.y==50. || k.y==81. || k.y==143. || k.y==19.));
        bool skinHair=(k.x==197.||k.x==209.||k.x==210.) && k.y>=32. && k.y<=223.;
        bool gear=k.x==226. && k.y>=41. && k.y<=203. && 14.+round((k.y-14.)/27.)*27.==k.y;
        bool wing=(k.x==238.||k.x==239.) && ((k.y>=10.&&k.y<=70.)||(k.y>=90.&&k.y<=160.)||k.y==172.||k.y==191.);
        bool tail=((k.x==245.||k.x==246.) && k.y>=90.&&k.y<=160.) ||
            (k.x==244. && (k.y==11.||k.y==22.||k.y==33.||k.y==44.||k.y==55.));
        if(portrait || skinHair || gear || wing || tail) Ret.CustomData.a=0.;
    }
#endif""",True)
