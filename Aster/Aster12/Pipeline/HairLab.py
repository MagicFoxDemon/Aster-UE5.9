"""Aster 0.4. Generate the two parent materials in /Game/Hair04."""
import sys,json,unreal as u
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import materials as m
A=m.A
M=m.M
p=m.prop
node=m.node
wire=m.wire
out=m.out
val=m.scalar
D='/Game/Hair04'
m.matdir=D
def new(name):
    m.mat=m.asset(name,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,two_sided=False,used_with_skeletal_mesh=True,used_with_morph_targets=True)
def input_map(name,gray):
    path=D+'/'+name
    if not A.does_asset_exist(path):
        t=p(u.AssetImportTask(),filename=str(base/'Flow'/(name+'.png')),destination_path=D,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([t])
    tex=A.load_asset(path)
    assert tex
    p(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE if gray else u.TextureCompressionSettings.TC_BC7,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,never_stream=True)
    if gray:p(tex,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,filter=u.TextureFilter.TF_NEAREST)
    A.save_loaded_asset(tex,False)
    return tex
def swizzle(expr,alpha,x,y):
    sw=node('ComponentMask',x,y,r=not alpha,g=not alpha,b=not alpha,a=alpha)
    wire(expr,sw)
    return sw
def sample(name,tex,x,y,st=u.MaterialSamplerType.SAMPLERTYPE_COLOR,obj=False):
    return node('TextureObjectParameter' if obj else 'TextureSampleParameter2D',x,y,texture=tex,parameter_name=name,sampler_type=st)
def flag(name,n,x,y):
    return val(name,0,x,y,use_custom_primitive_data=True,primitive_data_index=n)
def base_params(rough,spec,metal=0):
    for i,(key,f) in enumerate([('Metallic',metal),('Specular',spec),('Roughness',rough)]):
        out(val(key,f,-310,-760+i*155),key.upper())
    assert u.AsterTools.wire_zero(m.mat,node('Constant',-250,540,r=0.))
lin=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
gray=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
def sliders(inp,vals):
    for i,(k,v) in enumerate(vals.items()):
        inp[k]=val(k,v,-2280+(i//9)*275,-750+161*(i%9))
def shared(tex):
    return dict(Atlas=sample('Paint',m.txt(tex),-3100,-1060),
        CameraRay=node('CameraVectorWS',-3100,-687),SunDir=node('SkyAtmosphereLightDirection',-3100,-527),
        AxisF=m.vec('HeadFront',(1,0,0),-3100,-340,use_custom_primitive_data=True,primitive_data_index=16))
def hair():
    tex=input_map('HairFlow',False)
    caster=A.load_asset('/Game/Face03/BangCaster')
    new('M_Silk')
    p(m.mat,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.5)
    field=sample('FlowAtlas',tex,-3110,327,lin)
    alpha=node('ComponentMask',-2540,425,r=False,g=False,b=False,a=True)
    wire(field,alpha,'','RGBA')
    inp=shared('LH_Hair')
    inp.update(Flow=field,HairID=alpha,NormalWS=node('PixelNormalWS',-3100,743),Pos=node('WorldPosition',-3090,891),
        AxisR=m.vec('HeadRight',(0,-1,0),-3100,-38,use_custom_primitive_data=True,primitive_data_index=20),
        Center=m.vec('HeadCenter',(0,0,140.475),-3100,1146,use_custom_primitive_data=True,primitive_data_index=0),
        NoGlint=flag('NoGlint',29,-2540,734))
    sliders(inp,dict(HeadSize=12.,Rounding=.71,Border=.135,Feather=.138,PaintLift=.36,Tips=.83,
        RingLevel=.555,RingWidth=.083,Gloss=1.00,Rim=1.,Lines=.96))
    pack=m.hlsl('Silk | crown and strand lights',(base/'Silk.ush').read_text(encoding='utf-8'),inp,-1510,-759,4)
    color=swizzle(pack,False,-1050,-705)
    key=swizzle(pack,True,-1090,-466)
    out(color,'BASE_COLOR')
    glow=m.hlsl('Silk | ambient wash',
      'float3 c=Color; float boost=saturate((c.g-.46)*2.); return c*(Hair<.5?.07:Fill+boost*Shine);',
      dict(Color=color,Hair=alpha,Fill=val('ArtFill',.124,-999,-283),Shine=val('Bloom',.091,-993,-104)),-590,-280)
    out(glow,'EMISSIVE_COLOR')
    tag=m.hlsl('Hair | custom data',"""float t=smoothstep(Start,End,Flow.r)*saturate(Flow.b)*Strength;
float3 tag=Hair<.5 ? float3(173./255.,81./255.,.94) : float3(197./255.,(32.+191.*saturate(Key))/255.,saturate(t));
return Skip>.5 ? float3(0.,0.,0.) : tag*tag;""",
        dict(Hair=alpha,Key=key,Flow=field,Skip=flag("OverrideOff",24,-1480,249),
             Start=val('VeilStart',.36,-1310,520),End=val('VeilEnd',.97,-1310,690),
             Strength=val('Veil',1.,-1310,857)),-682,180)
    out(tag,'SUBSURFACE_COLOR')
    mask=sample('FringeSections',caster,-1460,1100,gray)
    carve=m.hlsl('Shadow pass only','return GetShadowReplaceState() ? (1.-Coverage.r) : 1.;',dict(Coverage=mask),-702,891,1)
    out(carve,'OPACITY_MASK')
    base_params(.49,.35,.01)
    return m.instance('Silk',m.finish(),{},folder=D)
def ink():
    new('M_BrowInk')
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_UNLIT,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
        disable_depth_test=True,translucency_pass=u.MaterialTranslucencyPass.MTP_BEFORE_DOF)
    inp=shared('LS_Face')
    inp.update(Behind=node('SceneColor',-3100,1286),Data=node('SceneTexture',-3090,40,scene_texture_id=u.SceneTextureId.PPI_SUBSURFACE_COLOR),
        Surface=node('SceneTexture',-3100,500,scene_texture_id=u.SceneTextureId.PPI_SCENE_DEPTH),
        Depth=node('PixelDepth',-3100,847),UV0=node('TextureCoordinate',-3090,1025),
        BlinkL=flag('BlinkL',30,-2790,837),BlinkR=flag('BlinkR',31,-2790,1057))
    sliders(inp,dict(Brow=.75,Line=.61,Iris=.34,White=.135,MaxGap=10.5))
    pack=m.hlsl('Ink | local transmission',(base/'Ink.ush').read_text(encoding='utf-8'),inp,-1480,-608,4)
    out(swizzle(pack,False,-747,-508),'EMISSIVE_COLOR')
    out(swizzle(pack,True,-740,14),'OPACITY')
    return m.instance('BrowInk',m.finish(),{},folder=D)
hi=hair()
bi=ink()
mesh=A.load_asset('/Game/Laseta/Laseta_A')
slots=mesh.get_editor_property('materials')
for i,s in enumerate(slots):
    if str(s.get_editor_property("material_slot_name"))=='LH_Hair':
        s.set_editor_property('material_interface',hi)
        slots[i]=s
mesh.set_editor_property('materials',slots)
assert A.save_loaded_asset(mesh,False)
u.log('ASTER_SILK_READY '+str([hi.get_name(),bi.get_name()]))
