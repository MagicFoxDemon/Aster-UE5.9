"""Assemble a local coastal lookout with instanced architecture and one skinned actor."""
from pathlib import Path
import unreal as u, math, json, random, sys, importlib
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import materials as m
importlib.reload(m)
A=m.A
p=m.prop
V=u.Vector
C=u.LinearColor
world=u.get_editor_subsystem(u.UnrealEditorSubsystem)
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
E=u.get_editor_subsystem(u.EditorActorSubsystem)
def rot(pitch=0,yaw=0,roll=0): return u.Rotator(pitch=pitch,yaw=yaw,roll=roll)
def actor(cls,name,loc=(0,0,0),angles=(0,0,0),folder='Sunroom'):
    o=E.spawn_actor_from_class(cls,V(*loc),rot(*angles))
    if not o: raise ValueError(cls)
    o.set_actor_label(name)
    o.set_folder_path(folder)
    p(o,tags=[u.Name(name)])
    return o
def optional(o,**kwargs):
    for k,v in kwargs.items():
        try:p(o,**{k:v})
        except Exception as err:u.log_warning('Aster property '+k+' '+str(err))
def cam(i,pos,look,fov):
    target=V(*look)
    view=actor(u.CameraActor,'View'+str(i),pos,folder='Cameras')
    view.get_editor_property('root_component').set_mobility(u.ComponentMobility.MOVABLE)
    view.set_actor_rotation(u.MathLibrary.find_look_at_rotation(V(*pos),target),False)
    cc=view.get_component_by_class(u.CameraComponent)
    p(cc,constrain_aspect_ratio=False,field_of_view=float(fov))
    post=cc.get_editor_property('post_process_settings')
    for k,v in {'depth_of_field_focal_distance':[321.,136.,396.][i], 'depth_of_field_fstop':[4.2,6.3,6.8][i], 'depth_of_field_sensor_width':36.}.items():
        p(post,**{'override_'+k:True,k:v})
    cc.set_editor_property('post_process_settings',post)
    return view
def layout():
    hero=actor(u.SkeletalMeshActor,'Hero',(0,0,0),(0,-90,0),'Laseta')
    hero.set_actor_scale3d(V(1.5,1.5,1.5))
    sk=hero.get_component_by_class(u.SkeletalMeshComponent)
    sk.set_skeletal_mesh_asset(A.load_asset('/Game/Laseta/Laseta_A'))
    for index,key in enumerate(sk.get_material_slot_names()):
        mi=A.load_asset('/Game/Laseta/Materials/MI_'+str(key))
        assert mi
        if sk.get_material(index)!=mi: sk.set_material(index,mi)
    u.log('ASTER slots '+str([o.get_name() for o in sk.get_materials()]))
    sk.set_default_custom_primitive_data_vector3(16,V(1,0,0))
    sk.set_default_custom_primitive_data_vector3(20,V(0,-1,0))
    sk.set_default_custom_primitive_data_float(24,0.)
    sk.set_default_custom_primitive_data_float(25,0.)
    bones={str(sk.get_bone_name(i)):str(sk.get_socket_location(sk.get_bone_name(i))) for i in range(sk.get_num_bones())}
    (base/'bones.json').write_text(json.dumps(bones,indent=2))
    u.log('ASTER head '+str(bones.get('J_Bip_C_Head')))
    camera=cam(0,(328,-64,103),(0,0,83),54)
    cam(1,(146,12,138),(0,0,135),45)
    cam(2,(311,-256,84),(-65,215,109),64)
    sun=actor(u.DirectionalLight,'Key',(0,0,500),(-24,-136,0))
    light=sun.get_component_by_class(u.DirectionalLightComponent)
    light.set_mobility(u.ComponentMobility.MOVABLE)
    light.set_intensity(5.1)
    light.set_light_color(C(1.,.932,.86,1))
    light.set_atmosphere_sun_light(True)
    light.set_light_source_angle(1.45)
    optional(light,shadow_bias=.5,shadow_slope_bias=.55,cast_cloud_shadows=False)
    air=actor(u.SkyAtmosphere,'Air').get_component_by_class(u.SkyAtmosphereComponent)
    optional(air,sky_luminance_factor=C(1.18,1.46,1.95,1),aerial_pespective_view_distance_scale=2.0)
    sky=actor(u.SkyLight,'Sky',(0,0,550)).get_component_by_class(u.SkyLightComponent)
    sky.set_mobility(u.ComponentMobility.MOVABLE)
    sky.set_intensity(.61)
    optional(sky,real_time_capture=True,lower_hemisphere_is_black=False)
    import sky as skydome
    importlib.reload(skydome)
    skydome.build(actor)
    # The precomputed field replaces volumetric ray marching in this map.
    fog=actor(u.ExponentialHeightFog,'Haze',(0,0,-730)).get_component_by_class(u.ExponentialHeightFogComponent)
    optional(fog,fog_density=.026,fog_height_falloff=.10,start_distance=600.)
    volume=actor(u.PostProcessVolume,'Grade',(0,0,300))
    p(volume,unbound=True)
    pp=volume.get_editor_property('settings')
    for key,value in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,
        auto_exposure_bias=.41,bloom_intensity=.39,vignette_intensity=.17,lens_flare_intensity=0.,motion_blur_amount=0.,
        color_saturation=u.Vector4(1.03,1.025,1.04,1.035)).items():
        optional(pp,**{'override_'+key:True,key:value})
    p(volume,settings=pp)
    return camera
def build():
    path='/Game/Maps/Terrace'
    if A.does_asset_exist(path):
        assert L.load_level(path)
        u.log('ASTER refreshing Terrace')
        for item in E.get_all_level_actors():
            if str(item.get_folder_path()) in ['Sunroom','Laseta','Cameras','Architecture']: E.destroy_actor(item)
    else: assert L.new_level(path)
    c=layout()
    import city
    importlib.reload(city)
    city.build(actor)
    E.set_selected_level_actors([])
    world.set_level_viewport_camera_info(c.get_actor_location(),c.get_actor_rotation())
    assert L.save_current_level()
    u.log('ASTER_TERRACE_OK')
if __name__=='__main__': build()
