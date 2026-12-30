"""Rebuild two optional Bloom Layers parents using the installed first edition.
No changes to the Petal/eye slots or the serialized Laseta model are necessary."""
import sys
from pathlib import Path
import unreal as u
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent),str(here.parent.parent)]
import materials as m
import bloom_shader as bs
A,M=m.A,m.M
root='/Game/Bloom/'
out=root+'Layers'
if not A.does_directory_exist(out):A.make_directory(out)
args=u.SystemLibrary.get_command_line()
def get(path):
    obj=A.load_asset(path)
    assert obj,path
    return obj
def pair(source,name):
    global current
    def copy(prefix):
        target=out+'/'+prefix+name
        return get(target) if A.does_asset_exist(target) else A.duplicate_asset(root+prefix+source,target)
    orig=get(root+'M_'+source)
    parent=copy('M_')
    child=copy('MI_')
    assert orig!=parent and child and parent
    M.set_material_instance_parent(child,parent)
    m.mat=parent
    return orig,parent,child

def set_input(node,key,fn):
    if not any(str(i.get_editor_property('input_name'))==key for i in node.get_editor_property('inputs')):
        value=fn()
        M.add_custom_input(node,key)
        m.wire(value,node,key)

def finish(node,code,parent,child,parameters):
    node.set_editor_property('code',code)
    pins=M.get_inputs_for_material_expression(parent,node)
    assert all(pins) and len(pins)==len(node.get_editor_property('inputs'))
    M.recompile_material(parent)
    assert A.save_loaded_asset(parent,False)
    for k,v in parameters.items():
        assert M.set_material_instance_scalar_parameter_value(child,k,v),k
    M.update_material_instance(child)
    assert A.save_loaded_asset(child,False)
    for k,v in parameters.items():
        assert abs(M.get_material_instance_scalar_parameter_value(child,k)-v)<.0002
    u.log('LAYERS_READY '+child.get_path_name()+' '+str(parameters))

def read(name):
    return (here/(name+'.ush')).read_text('utf8').strip()
if '-LayersPostOnly' not in args:
    path=out+'/SkinLayers'
    if '-LayersReimport' in args or not A.does_asset_exist(path):
        task=m.prop(u.AssetImportTask(),filename=str(here/'SkinLayers.png'),destination_path=out,automated=True,replace_existing=True,save=True)
        m.tools.import_asset_tasks([task])
    tex=get(path)
    m.prop(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,
        address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
        mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    assert A.save_loaded_asset(tex,False)
    src,skin,inst=pair('BloomSkin','BloomLayers')
    nodes=M.get_material_expressions(skin)
    col,=[n for n in nodes if isinstance(n,u.MaterialExpressionCustom) and n.get_editor_property('description')=='Skin | neutral pigment and joint warmth']
    atlas,=[n for n in nodes if isinstance(n,u.MaterialExpressionTextureSampleParameter2D) and str(n.get_editor_property('parameter_name'))=='SkinControl']
    atlas.set_editor_property('texture',tex)
    set_input(col,'PlaneNormal',lambda:m.node('PixelNormalWS',-2170,1580))
    set_input(col,'ShadeDetail',lambda:m.scalar('ShadeDetail',.52,-2170,1800,group='Bloom Skin',slider_min=0.,slider_max=1.))
    assert M.set_material_instance_texture_parameter_value(inst,'SkinControl',tex)
    finish(col,read('LayerPigment'),skin,inst,dict(Rose=1.05,Anatomy=1.65,Sheen=1.02,SoftnessMap=.116,Details=.94,
          Lines=.86,GarmentWarmth=.45,ShadeDetail=.52))
    assert M.get_material_instance_texture_parameter_value(inst,'SkinControl')==tex
    for k in ('OutfitTouch','InkWidthMap','SelfAO'):
        assert M.get_material_instance_texture_parameter_value(inst,k),k
src,post,inst=pair('BloomInk','BloomInk')
node=lambda a:M.get_material_property_input_node(a,u.MaterialProperty.MP_EMISSIVE_COLOR)
code=node(src).get_editor_property('code').replace('\r','')
hook='q13=toneB+float3(1.,.913,.809)*accentB*min(1.52,valueB)*(1.-.61*farB);'
code=bs.change(code,hook,hook+'\n'+read('LayerDay'))
hook='finishK=lerp(shadeK,scene,directK);'
code=bs.change(code,hook,read('LayerLocal')+'\n'+hook)
finish(node(post),code,post,inst,dict(BloomRolloff=1.,BloomLustre=.92))
assert M.get_material_instance_texture_parameter_value(inst,'CrowdBank')
u.log('BLOOM_LAYERS_COMPLETE')
