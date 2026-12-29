"""Aster 0.11.1 | Only refresh the feature overlay and ink composite, then build the lighting stages."""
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
def swizzle(expr,alpha,x,y):
    sw=node('ComponentMask',x,y,r=not alpha,g=not alpha,b=not alpha,a=alpha)
    wire(expr,sw)
    return sw
def sample(name,tex,x,y,st=u.MaterialSamplerType.SAMPLERTYPE_COLOR,obj=False):
    return node('TextureObjectParameter' if obj else 'TextureSampleParameter2D',x,y,texture=tex,parameter_name=name,sampler_type=st)
def flag(name,n,x,y):
    return val(name,0,x,y,use_custom_primitive_data=True,primitive_data_index=n)
def sliders(inp,vals):
    for i,(k,v) in enumerate(vals.items()):
        inp[k]=val(k,v,-2280+(i//9)*275,-750+161*(i%9))
def shared(tex):
    return dict(Atlas=sample('Paint',m.txt(tex),-3100,-1060),
        CameraRay=node('CameraVectorWS',-3100,-687),SunDir=node('SkyAtmosphereLightDirection',-3100,-527),
        AxisF=m.vec('HeadFront',(1,0,0),-3100,-340,use_custom_primitive_data=True,primitive_data_index=16))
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

import CoastInk, LightRooms
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_name()=='Terrace'
CoastInk.post()
ink()
if '-PostOnly' not in u.SystemLibrary.get_command_line():
    LightRooms.build()
    assert L.save_current_level()
u.log('ASTER111_LIGHT_READY')
