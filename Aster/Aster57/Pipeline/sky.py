import unreal as u
import materials as m
from pathlib import Path
def build(actor):
    root=Path(__file__).resolve().parent/'Atmosphere'
    p='/Game/Harbour/AsterCloudField'
    if not m.A.does_asset_exist(p):
        task=m.prop(u.AssetImportTask(),filename=str(root/'AsterCloudField.tga'),destination_path='/Game/Harbour',automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([task])
    tex=m.A.load_asset(p)
    assert tex
    m.prop(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,never_stream=True,
           address_x=u.TextureAddress.TA_WRAP,address_y=u.TextureAddress.TA_CLAMP)
    m.A.save_loaded_asset(tex,False)
    m.start('M_Sky','UNLIT')
    m.prop(m.mat,is_sky=True,two_sided=True)
    inp=dict(CameraRay=m.node('CameraVectorWS',-1400,-450),
        SunDir=m.node('SkyAtmosphereLightDirection',-1400,-240),
        Clouds=m.node('TextureObjectParameter',-1400,0,parameter_name='Field',texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
        Exposure=m.scalar('Luminance',.83,-1400,380))
    m.out(m.hlsl('Sunlit cloud field',(root/'Sky.ush').read_text(),inp,-810,-200),'EMISSIVE_COLOR')
    master=m.finish()
    sky=actor(u.StaticMeshActor,'Cumulus')
    sc=sky.get_component_by_class(u.StaticMeshComponent)
    sc.set_mobility(u.ComponentMobility.MOVABLE)
    sc.set_static_mesh(m.A.load_asset('/Engine/BasicShapes/Sphere'))
    sc.set_cast_shadow(False)
    sc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    m.prop(sc,affect_distance_field_lighting=False,visible_in_ray_tracing=False)
    sc.set_material(0,master)
    sky.set_actor_scale3d(u.Vector(1800,1800,1800))
    u.log('ASTER_SKY_OK')
