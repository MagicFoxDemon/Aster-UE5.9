"""Aster 0.6, Laseta. Six regions of the existing mesh share one physical material parent."""
from pathlib import Path
import sys,unreal as u
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import materials as m
A,M,p=m.A,m.M,m.prop
D='/Game/Wardrobe06'
data=base/'Wardrobe'
keys=["LA_Breastplate","LA_Pauldron","LA_Trim","LA_Pleats","LL_Gauntlet_Boot","LS_Lining"]
def load_map(key,kind):
    name=key+kind
    path=D+'/'+name
    if not A.does_asset_exist(path):
        f=base/('Costume'+kind)/(name+'.png')
        assert f.is_file(),f
        task=p(u.AssetImportTask(),filename=str(f),destination_path=D,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([task])
    tex=A.load_asset(path)
    assert tex,name
    p(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP)
    if kind=='ID':
        p(tex,never_stream=True,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,filter=u.TextureFilter.TF_NEAREST)
    else:
        p(tex,mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,filter=u.TextureFilter.TF_DEFAULT)
    A.save_loaded_asset(tex,False)
    return tex
maps={k:dict(Paint=m.txt(k),Regions=load_map(k,'ID'),SelfAO=load_map(k,'AO')) for k in keys}
m.mat=m.asset('M_Wardrobe',u.Material,u.MaterialFactoryNew,D)
M.delete_all_material_expressions(m.mat)
p(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,blend_mode=u.BlendMode.BLEND_OPAQUE,two_sided=False,used_with_skeletal_mesh=True,used_with_morph_targets=True)
def read(file):return (data/(file+'.ush')).read_text(encoding='utf-8')
def texture(n,y):
    st=u.MaterialSamplerType.SAMPLERTYPE_COLOR if n=='Paint' else u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
    return m.node('TextureSampleParameter2D',-4890,y,texture=maps[keys[0]][n],parameter_name=n,sampler_type=st)
def flag(s,n,y):return m.scalar(s,0,-4030,y,use_custom_primitive_data=True,primitive_data_index=n)
def take(expr,a,x,y):
    sw=m.node('ComponentMask',x,y,r=not a,g=not a,b=not a,a=a)
    m.wire(expr,sw)
    return sw
s=m.scalar;h=m.hlsl
uv=m.node('TextureCoordinate',-4680,645)
paint=texture('Paint',-1300)
region=h('Physical group','return clamp(round(Mask.r*255./32.),1.,7.);',dict(Mask=texture('Regions',-775)),-4110,-675,1)
mode=flag('WardrobeReview',6,565)
switch=flag('CompareAO',5,720)
bypass=flag('OverrideOff',24,920)
detail=s('Detail',1.,-3520,591)
normal=m.node('PixelNormalWS',-3020,-592)
cam=m.node('CameraVectorWS',-3020,-391)
sun=m.node('SkyAtmosphereLightDirection',-3030,-95)
ctrl=h('Self AO | cavities',"""float t=clamp(round(4.-SwitchAO),0.,4.);
float amount=(t>0. && Mode!=4.)?saturate((1.-Map.r)*Strength):0.;
return amount;""",dict(Map=texture('SelfAO',-205),SwitchAO=switch,Mode=mode,Strength=s('AO_Strength',.975,-4100,1270)),-3240,214,1)
occ=h('Lumen | material AO',"""float t=clamp(round(4.-SwitchAO),0.,4.);
return saturate(1.-Cover*Indirect*(t==3.?1.:(t==4.?.72:0.)));""",dict(SwitchAO=switch,Cover=ctrl,Indirect=s('AO_Indirect',.61,-2710,1232)),-1240,1324,1)
m.out(occ,'AMBIENT_OCCLUSION')
micro=h('Finish | grain, weave, brushing',read('Micro'),dict(UV0=uv,Surface=region),-3620,-998,4)
perturb=h('Tangent relief','return normalize(float3(Micro.rg*(Mode==3.?0.:Amount),1.));',dict(Micro=micro,Mode=mode,Amount=detail),-1322,380)
m.out(perturb,'NORMAL')
args=dict(UV0=uv,Surface=region,Paint=paint,Micro=micro,Cover=ctrl,NormalWS=normal,CameraRay=cam,SunDir=sun,Mode=mode,Detail=detail)
for i,(key,v) in enumerate(dict(Atlas=0.,AlloyRough=0.,HideRough=0.,FabricRough=0.,GemRough=0.).items()):
    args[key]=s(key,v,-2570,-1530+163*i)
packed=h('Wardrobe | albedo & roughness',read('Surface'),args,-2100,-1447,4)
m.out(take(packed,False,-770,-1190),'BASE_COLOR')
m.out(take(packed,True,-820,-651),'ROUGHNESS')
metal=h('Metalness',"""return Surface==1.?Steel:(Surface==2.?.91:(Surface==6.?.95:0.));""",
    dict(Surface=region,Steel=s('SteelMetallic',.785,-1680,-985)),-781,-968,1)
spec=h('Dielectric F0 control','return Surface==4.?.253:(Surface==3.?.469:(Surface==5.?.624:(Surface==7.?.262:.5)));',dict(Surface=region),-731,-813,1)
m.out(metal,'METALLIC')
m.out(spec,'SPECULAR')
shine=h('Reflection | painted sky and amber',read('Finish'),dict(Packed=packed,NormalWS=normal,CameraRay=cam,SunDir=sun,UV0=uv,Surface=region,Cover=ctrl,Mode=mode,Bypass=bypass,
    Studio=s('Studio',.93,-1680,982),Fire=s('Fire',.951,-1680,1150)),-847,-351)
m.out(shine,'EMISSIVE_COLOR')
tag=h('Aster | wardrobe tag',"""float t=clamp(round(4.-SwitchAO),0.,4.);
float response=t==4.?.79:(t==2.?1.:(t==3.?.52:0.));
float3 data=float3(226./255.,(14.+27.*Surface)/255.,1.-Cover*response);
return (Mode==2.||Bypass>.5)?0.xxx:data*data;""",dict(Surface=region,Cover=ctrl,SwitchAO=switch,Mode=mode,Bypass=bypass),-701,433)
m.out(tag,'SUBSURFACE_COLOR')
assert u.AsterTools.wire_zero(m.mat,m.node('Constant',-400,805,r=0.))
parent=m.finish()
new={}
for idx,key in enumerate(keys):
    new[key]=m.instance('W06_'+key,parent,dict(Atlas=float(idx)),textures=maps[key],folder=D)
mesh=A.load_asset('/Game/Laseta/Laseta_A')
slots=mesh.get_editor_property('materials')
changed=[]
for idx,slot in enumerate(slots):
    key=str(slot.get_editor_property('material_slot_name'))
    if key in new:
        slot.set_editor_property('material_interface',new[key])
        slots[idx]=slot
        changed.append(key)
assert sorted(changed)==sorted(keys)
mesh.set_editor_property('materials',slots)
assert A.save_loaded_asset(mesh,False)
u.log('ASTER_WARDROBE_READY '+str(changed))
