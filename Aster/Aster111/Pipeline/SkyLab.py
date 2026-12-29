"""Aster 0.10 | install daylight and nighttime sky response. Keep the original mesh."""
from pathlib import Path
import sys,unreal as u
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import materials as m
A,M,p=m.A,m.M,m.prop
D='/Game/Ink09'
def enum(cls,key):
    names=[n for n in dir(cls) if n.replace('_','').upper()==key.replace('_','').upper()]
    assert names,(key,dir(cls))
    return getattr(cls,names[0])

def post():
    m.mat=m.asset('M_Ink',u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,material_domain=u.MaterialDomain.MD_POST_PROCESS,
        blendable_location=enum(u.BlendableLocation,'BL_SCENE_COLOR_BEFORE_DOF'),blendable_priority=7)
    args={}
    for i,(name,channel) in enumerate([('InputScene','PPI_POST_PROCESS_INPUT0'),('DepthPort','PPI_SCENE_DEPTH'),('NormalPort','PPI_WORLD_NORMAL'),('ClothPort','PPI_SUBSURFACE_COLOR')]):
        args[name]=m.node('SceneTexture',-2350,-920+i*277,scene_texture_id=enum(u.SceneTextureId,channel),filtered=False)
    for i,(name,v) in enumerate(dict(LinePixels=2.86,Interior=.81,LightTaper=.82,LineOpacity=.965,AlbedoMix=.267).items()):
        args[name]=m.scalar(name,v,-1780,-870+i*188)
    for i,(name,v) in enumerate(dict(SkinInk=(.155,.027,.029),HairInk=(.100,.007,.041),SteelInk=(.018,.024,.055),
       FabricInk=(.122,.054,.061),AmberInk=(.139,.034,.009),ScaleInk=(.083,.006,.031)).items()):
        args[name]=m.vec(name,v,-1390,-911+i*216)
    out=m.hlsl('Silhouette | foreground coverage and palette',(here/'SkyInk.ush').read_text(encoding='utf-8'),args,-665,-496)
    m.out(out,'EMISSIVE_COLOR')
    parent=m.finish()
    inst=m.asset('MI_Ink',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew,D)
    M.set_material_instance_parent(inst,parent)
    M.update_material_instance(inst)
    A.save_loaded_asset(inst,False)
    u.log('ASTER_INK_POST '+str(parent))
    return inst

short='SkyOnly' in u.SystemLibrary.get_command_line()
if not short:post()
D='/Game/Sky10'
def material(name,model):
    m.mat=m.asset(name,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=getattr(u.MaterialShadingModel,'MSM_'+model),two_sided=False)
def module(name):
    return (here/(name+'.ush')).read_text(encoding='utf-8')
def field(name):
    path=D+'/'+name
    if not A.does_asset_exist(path) or 'RefreshClouds' in u.SystemLibrary.get_command_line():
        source=here/('Cirrus' if name=='Cirrus' else 'Cumulus')/(name+'.tga')
        assert source.is_file()
        task=p(u.AssetImportTask(),filename=str(source),destination_path=D,automated=True,replace_existing=True,replace_existing_settings=False,save=True)
        m.tools.import_asset_tasks([task])
    t=A.load_asset(path)
    assert t,path
    p(t,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,never_stream=True,
        mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,address_x=u.TextureAddress.TA_WRAP,
        address_y=u.TextureAddress.TA_WRAP if name=='Cirrus' else u.TextureAddress.TA_CLAMP)
    A.save_loaded_asset(t,False)
    return t
material('M_Sky10','UNLIT')
p(m.mat,is_sky=True,two_sided=True)
args=dict(CameraRay=m.node('CameraVectorWS',-2150,-1010),SolarAxis=m.vec('SolarAxis',(-.26,.726,.646),-2150,-760),
    LunarAxis=m.vec('LunarAxis',(-.82,.39,.416),-2150,-462))
for i,(k,v) in enumerate(dict(Advection=0.,ClockHour=15.5,Exposure=.862,Density=1.,Veil=.965,Trail=1.).items()):
    args[k]=m.scalar(k,v,-1450,-780+i*183)
for i,(key,name) in enumerate([('Tower','Tower'),('Lobes','SunLobes'),('WindMap','Cirrus')]):
    args[key]=m.node('TextureObjectParameter',-2080,-160+i*345,parameter_name=name,texture=field(name),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
m.out(m.hlsl('Daybook | directional cumulus and high veil',module('Atmosphere'),args,-792,-480),'EMISSIVE_COLOR')
sky=m.finish()
mi=m.asset('MI_Sky10',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew,D)
M.set_material_instance_parent(mi,sky)
M.update_material_instance(mi)
A.save_loaded_asset(mi,False)
if not short:
    material('M_Coast','DEFAULT_LIT')

    p(m.mat,used_with_instanced_static_meshes=True)
    args=dict(Pigment=m.vec('Swatch',(.38,.458,.54),-2550,-925),Position=m.node('WorldPosition',-2550,-590),
        LightDir=m.node('SkyAtmosphereLightDirection',-2550,-315),ViewRay=m.node('CameraVectorWS',-2550,-137),Normal=m.node('PixelNormalWS',-2550,133),
        Lantern=m.scalar("Lantern",0.,-1990,165),Kind=m.scalar('Kind',0,-1950,-670))
    packed=m.hlsl('Fired tile, glass and painted metal',module('Ground'),args,-1510,-615,4)
    rgb=m.node('ComponentMask',-1000,-800,r=True,g=True,b=True,a=False)
    mask=m.node('ComponentMask',-1000,-518,r=False,g=False,b=False,a=True)
    m.wire(packed,rgb)
    m.wire(packed,mask)
    m.out(rgb,'BASE_COLOR')
    m.out(m.hlsl('Roughness variations','return clamp(Width+Noise,.118,.89);',dict(Width=m.scalar('Width',.49,-1070,-285),Noise=mask),-557,-377,1),'ROUGHNESS')
    m.out(m.scalar('Metal',.17,-479,-662),'METALLIC')
    m.out(m.hlsl('Tile highlights','return Kind==2.?.219:.5;',dict(Kind=args['Kind']),-552,-103,1),'SPECULAR')
    m.out(m.hlsl('Sun on glazing',module('Glaze'),args,-887,440),'EMISSIVE_COLOR')
    parent=m.finish()
    # Graphic palette, linear values.
    palette={
    'Enamel':((.042,.162,.219),.33,.34,1),'Lip':((.405,.744,.81),.251,.39,1),
    'Roof':((.283,.39,.477),.485,.028,2),'Concrete':((.438,.534,.616),.614,.016,3),
    'Porcelain':((.64,.746,.792),.397,.067,3),'Plaster':((.837,.823,.751),.64,.002,3),
    'Ink':((.04,.082,.149),.421,.24,1),'Cobalt':((.076,.215,.354),.309,.28,4),
    'Window':((.109,.309,.509),.205,.404,4),'Sunset':((.928,.218,.102),.42,.09,1),
    'Brass':((.908,.497,.163),.336,.29,1),'Lagoon':((.026,.306,.415),.126,.13,5),
    'Island':((.113,.256,.311),.79,0,3),'Cloudline':((.249,.402,.539),.671,.044,3)}
    for k,(col,w,metal,kind) in palette.items():
        m.instance('Coast_'+k,parent,dict(Width=w,Metal=metal,Kind=float(kind)),dict(Swatch=col),folder=D)
    u.log('SKY_MATERIALS_OK '+str(len(palette)))
    E=u.get_editor_subsystem(u.EditorActorSubsystem)
    L=u.get_editor_subsystem(u.LevelEditorSubsystem)
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_name()!='Terrace':assert L.load_level('/Game/Maps/Terrace')
    count=0
    for obj in E.get_all_level_actors():
        comp=obj.get_component_by_class(u.StaticMeshComponent)
        if not comp or not comp.get_material(0):continue
        old=comp.get_material(0)
        if 'Cumulus' in [str(k) for k in obj.tags]:
            new=mi
        elif old.get_path_name().startswith('/Game/Harbour/MI_'):
            new=A.load_asset(D+'/MI_Coast_'+old.get_name()[3:])
        elif old.get_path_name().startswith('/Game/Sky10/MI_Coast_'):
            count+=1
            continue
        else:continue
        assert new
        comp.modify()
        comp.set_material(0,new)
        count+=1
    assert count>=29,count
    import Waterfront
    Waterfront.build()
    assert L.save_current_level()
u.log('SKY_LAB_READY')
