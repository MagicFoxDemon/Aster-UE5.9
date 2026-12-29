"""Aster 0.11 coastal water. Build only the material, leave its assignment to the level."""
from pathlib import Path
import sys
import unreal as u

here=Path(__file__).resolve().parent
if str(here.parent) not in sys.path:
    sys.path.insert(0,str(here.parent))
import materials as m

D='/Game/Coast11'

def source(stem):
    return (here/(stem+'.ush')).read_text(encoding='utf-8')

def texture(name,asset,x,y):
    tex=m.A.load_asset('/Game/Sky10/'+asset)
    assert tex and not tex.get_editor_property('srgb'),asset
    return m.node('TextureObjectParameter',x,y,texture=tex,parameter_name=name,
                  sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

def build():
    material=m.asset('M_Sea',u.Material,u.MaterialFactoryNew,D)
    previous=getattr(m,'mat',None)
    m.mat=material
    try:
        m.M.delete_all_material_expressions(material)
        m.prop(material,blend_mode=u.BlendMode.BLEND_OPAQUE,
               shading_model=u.MaterialShadingModel.MSM_DEFAULT_LIT,
               tangent_space_normal=False,two_sided=False,used_with_instanced_static_meshes=True)
        pos=m.node('WorldPosition',-3600,-640)
        wind=texture('WindMap','Cirrus',-3600,-1080)
        cloud=texture('Tower','Tower',-2020,820)
        clock=m.scalar('Pulse',0.,-3600,-352)
        viewer=m.node('CameraVectorWS',-2280,8)
        solar=m.vec('SolarAxis',(-.26,.726,.646),-2340,259)
        lunar=m.vec('LunarAxis',(-.82,.39,.416),-2340,488)
        sea=m.hlsl('World waves | slopes, shelf, foam',source('Surface'),
                 dict(Position=pos,WindMap=wind,Pulse=clock,WaveScale=m.scalar('WaveScale',1.29,-3600,-154),
                 FoamScale=m.scalar('FoamScale',1.,-3600,30),
                 ShelfWidth=m.scalar('ShelfWidth',48.,-3600,220)),-2930,-805,4)
        normal=m.hlsl('World-space micro-normal',
                    'return normalize(float3(Sea.rg,1.));',dict(Sea=sea),-814,100)
        m.out(normal,'NORMAL')
        body=m.hlsl('Lagoon | light under the ripples',source('Pigment'),
                    dict(Position=pos,WindMap=wind,Pulse=clock,Sea=sea,SolarAxis=solar,
                         ViewRay=viewer,DeepTone=m.vec('DeepTone',(.004,.054,.169),-2170,-1160),
                         ReefTone=m.vec('ReefTone',(.005,.244,.388),-2170,-941),
                         ShallowTone=m.vec('ShallowTone',(.039,.53,.437),-2170,-718),
                         Lace=m.scalar('Caustics',1.,-2160,-487)),-1450,-931,4)
        rgb=m.node('ComponentMask',-710,-863,r=True,g=True,b=True,a=False)
        m.wire(body,rgb)
        m.out(rgb,'BASE_COLOR')
        rough=m.node('ComponentMask',-710,-614,r=False,g=False,b=False,a=True)
        m.wire(body,rough)
        m.out(rough,'ROUGHNESS')
        m.out(m.scalar('WaterSpecular',.153,-720,-393),'SPECULAR')
        m.out(m.node('Constant',-735,-216,r=0.),'METALLIC')
        shimmer=m.hlsl('Sky tint | silver path and lunar reflections',source('Glints'),
                    dict(Position=pos,ViewRay=viewer,Sea=sea,Tower=cloud,WindMap=wind,
                         SolarAxis=solar,LunarAxis=lunar,Pulse=clock,
                         Advection=m.scalar('Advection',0.,-1780,871),
                         ClockHour=m.scalar('ClockHour',15.5,-1780,1057),
                         Lantern=m.scalar('Lantern',0.,-1780,1244),
                         GlintGain=m.scalar('GlintGain',.836,-1780,1430),
                         SkyWash=m.scalar('SkyWash',1.,-1780,1613)),-1050,456)
        m.out(shimmer,'EMISSIVE_COLOR')
        parent=m.finish()
        inst=m.asset('MI_Sea',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew,D)
        m.M.set_material_instance_parent(inst,parent)
        m.M.update_material_instance(inst)
        m.A.save_loaded_asset(inst,False)
        u.log('ASTER_SEA_READY '+inst.get_path_name())
        return inst
    finally:
        m.mat=previous
