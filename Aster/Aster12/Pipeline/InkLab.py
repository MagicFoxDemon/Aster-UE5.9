"""Generate the pre-DOF ink material and assign UV0 L8 widths to current Laseta parents."""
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
    out=m.hlsl('Silhouette | foreground coverage and palette',(here/'Ink09.ush').read_text(encoding='utf-8'),args,-665,-496)
    m.out(out,'EMISSIVE_COLOR')
    parent=m.finish()
    inst=m.asset('MI_Ink',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew,D)
    M.set_material_instance_parent(inst,parent)
    M.update_material_instance(inst)
    A.save_loaded_asset(inst,False)
    u.log('ASTER_INK_POST '+str(parent))
    return inst

def import_map(n):
    path=D+'/Widths'
    if not A.does_asset_exist(path+'/'+n):
        src=list((here/'InkMaps').glob('*/'+n+'.png'))
        assert len(src)==1,src
        task=p(u.AssetImportTask(),filename=str(src[0]),destination_path=path,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([task])
    t=A.load_asset(path+'/'+n)
    assert t,n
    p(t,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
       filter=u.TextureFilter.TF_BILINEAR,never_stream=True,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    A.save_loaded_asset(t,False)
    return t

def surfaces():
    mesh=A.load_asset('/Game/Laseta/Laseta_A')
    slots=mesh.get_editor_property('materials')
    group={}
    for slot in slots:
        key=str(slot.get_editor_property('material_slot_name'))
        inst=slot.get_editor_property('material_interface')
        assert isinstance(inst,u.MaterialInstanceConstant),key
        parent=inst.get_editor_property('parent')
        group.setdefault(parent,[]).append((key,inst,import_map(key)))
    assert len(slots)==15
    for parent,rows in group.items():
        m.mat=parent
        if 'InkWidthMap' not in [str(n) for n in M.get_texture_parameter_names(parent)]:
            tex=m.node('TextureSampleParameter2D',-2897,2625,texture=rows[0][-1],parameter_name='InkWidthMap',sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
            scale=m.scalar('InkWidthScale',1.,-2326,2975)
            encoded=m.hlsl('Aster line width | zero forbids ink','return -1.-saturate(Coverage.r*max(WidthScale,0.));',
               dict(Coverage=tex,WidthScale=scale),-1568,2640,1)
            assert u.AsterTools.wire_zero(parent,encoded)
            m.finish()
        for key,inst,tex in rows:
            assert M.set_material_instance_texture_parameter_value(inst,'InkWidthMap',tex),key
            M.update_material_instance(inst)
            A.save_loaded_asset(inst,False)
            u.log('ASTER_INK_SLOT '+key+' '+parent.get_name()+' '+tex.get_path_name())

def install(inst):
    E=u.get_editor_subsystem(u.EditorActorSubsystem)
    L=u.get_editor_subsystem(u.LevelEditorSubsystem)
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_name()!='Terrace':
        assert L.load_level('/Game/Maps/Terrace')
    volumes=[v for v in E.get_all_level_actors() if isinstance(v,u.PostProcessVolume) and 'AsterInk09' in [str(n) for n in v.tags]]
    assert len(volumes)<2
    v=volumes[0] if volumes else E.spawn_actor_from_class(u.PostProcessVolume,u.Vector(0,0,-500))
    v.set_actor_label('Aster · Ink 09')
    p(v,unbound=True,priority=90.,blend_weight=1.,tags=['AsterInk09'])
    st=v.get_editor_property('settings')
    blend=p(u.WeightedBlendable(),weight=1.,object=inst)
    p(st,weighted_blendables=p(u.WeightedBlendables(),array=[blend]))
    p(v,settings=st)
    assert L.save_current_level()
    u.log('ASTER_INK_READY '+v.get_path_name())
inst=post()
if 'InkPostOnly' not in u.SystemLibrary.get_command_line():
    surfaces()
    install(inst)
