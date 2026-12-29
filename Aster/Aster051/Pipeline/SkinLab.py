"""0.5: new independent, texture-free body material. Only writes LS_Skin."""
from pathlib import Path
import sys,unreal as u
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import materials as m
D='/Game/Skin05'
A,M=m.A,m.M
m.mat=m.asset('M_BlossomSkin',u.Material,u.MaterialFactoryNew,D)
M.delete_all_material_expressions(m.mat)
m.prop(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,two_sided=False,
    used_with_skeletal_mesh=True,used_with_morph_targets=True,blend_mode=u.BlendMode.BLEND_OPAQUE)
uv=m.node('TextureCoordinate',-2320,-750)
skip=m.scalar('OverrideOff',0,-1200,980,use_custom_primitive_data=True,primitive_data_index=24)
params=dict(UV0=uv,DetailOff=m.scalar('DetailOff',0,-2240,-502,use_custom_primitive_data=True,primitive_data_index=4),
    Tint=m.vec('Tint',(1.,.733,.655),-2240,-228))
for idx,(name,value) in enumerate(dict(Rose=1.08,Sheen=.84,Details=1.,Lines=.90).items()):
    params[name]=m.scalar(name,value,-2230,35+idx*163)
pack=m.hlsl('Skin | neutral pigment and joint warmth',(base/'BlossomSkin.ush').read_text(encoding='utf-8'),params,-1770,-512,4)
def take(a,y):
    sw=m.node('ComponentMask',-1350,y,r=not a,g=not a,b=not a,a=a)
    m.wire(pack,sw)
    return sw
color=take(False,-513)
sheen=take(True,49)
m.out(color,'BASE_COLOR')
tag=m.hlsl('Skin | dynamic lighting controls',"""float region=step(.26,abs(UV0.x-.5));
float neck=lerp(smoothstep(.010,.056,UV0.y),1.,region);
float bias=round(clamp(BreakPoint*neck*50.,0.,11.));
float band=round(clamp((lerp(.085,Softness,neck)-.055)*100.,0.,15.));
float3 data=float3(209./255.,(32.+16.*bias+band)/255.,saturate(Sheen));
return Skip>.5 ? 0.xxx : data*data;""",
    dict(UV0=uv,Skip=skip,Sheen=sheen,BreakPoint=m.scalar('BreakPoint',.12,-1200,404),
        Softness=m.scalar('Softness',.135,-1200,595)),-710,170)
m.out(tag,'SUBSURFACE_COLOR')
glow=m.hlsl('Skin | neck match',"""float body=lerp(smoothstep(.010,.056,UV0.y),1.,step(.26,abs(UV0.x-.5)));
return Pigment*lerp(.224,ArtFill,body);""",dict(UV0=uv,Pigment=color,ArtFill=m.scalar('ArtFill',.187,-1265,-281)),-717,-268)
m.out(glow,'EMISSIVE_COLOR')
for i,(k,v) in enumerate([('Roughness',.79),('Specular',.11),('Metallic',0.)]):
    m.out(m.scalar(k,v,-380,-818+i*151),k.upper())
assert u.AsterTools.wire_zero(m.mat,m.node('Constant',-325,580,r=0.))
parent=m.finish()
mi=m.instance('BlossomSkin',parent,{},folder=D)
mesh=A.load_asset('/Game/Laseta/Laseta_A')
slots=mesh.get_editor_property('materials')
changed=[]
for i,s in enumerate(slots):
    if str(s.get_editor_property('material_slot_name'))=='LS_Skin':
        changed.append(i)
        s.set_editor_property('material_interface',mi)
        slots[i]=s
assert len(changed)==1,changed
mesh.set_editor_property('materials',slots)
assert A.save_loaded_asset(mesh,False)
u.log('ASTER_SKIN_READY '+str(changed)+' '+str(mi.get_name()))
