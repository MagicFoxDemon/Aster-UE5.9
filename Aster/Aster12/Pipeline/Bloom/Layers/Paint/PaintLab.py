"""Duplicate the body graph for an artist pigment layer, retaining all shader code."""
from pathlib import Path
import unreal as u
root=Path(__file__).resolve().parent
dst='/Game/Bloom/Paint'
source='/Game/Bloom/Layers/MI_BloomLayers'
A,M=u.EditorAssetLibrary,u.MaterialEditingLibrary
if not A.does_directory_exist(dst): A.make_directory(dst)

def prop(obj,**kw):
    for k,v in kw.items():obj.set_editor_property(k,v)
    return obj

def load(key):
    obj=A.load_asset(key)
    assert obj,key
    return obj

task=prop(u.AssetImportTask(),filename=str(root/'SkinPaint.png'),automated=True,
    destination_path=dst,replace_existing=True,save=True)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
tex=load(dst+'/SkinPaint')
prop(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,
     address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
     mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
assert A.save_loaded_asset(tex,False)
task=prop(u.AssetImportTask(),filename=str(root/'PaintAndContact.png'),automated=True,
    destination_path=dst,replace_existing=True,save=True)
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
ink=load(dst+'/PaintAndContact')
prop(ink,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,
     address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
     mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
assert A.save_loaded_asset(ink,False)
base=load(source)
parentPath=dst+'/M_BloomPaint'
parent=load(parentPath) if A.does_asset_exist(parentPath) else A.duplicate_asset('/Game/Bloom/Layers/M_BloomLayers',parentPath)
assert parent and parent!=base.get_editor_property('parent')
nodes=M.get_material_expressions(parent)
field,=[i for i in nodes if isinstance(i,u.MaterialExpressionTextureSampleParameter2D) and str(i.get_editor_property('parameter_name'))=='OutfitTouch']
prop(field,texture=ink,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
basepin=u.MaterialProperty.MP_BASE_COLOR
original=M.get_material_property_input_node(parent,basepin)
if not isinstance(original,u.MaterialExpressionMultiply):
    pigment=prop(M.create_material_expression(parent,u.MaterialExpressionComponentMask,-1780,2490),r=False,g=True,b=True,a=True)
    multiply=M.create_material_expression(parent,u.MaterialExpressionMultiply,-521,-495)
    assert M.connect_material_expressions(field,'RGBA',pigment,'')
    assert M.connect_material_expressions(pigment,'',multiply,'B')
    assert M.connect_material_expressions(original,'',multiply,'A')
    assert M.connect_material_property(multiply,'',basepin)
assert isinstance(M.get_material_property_input_node(parent,basepin),u.MaterialExpressionMultiply)
def custom(p):
    return sorted(n.get_editor_property('code') for n in M.get_material_expressions(p) if isinstance(n,u.MaterialExpressionCustom))
assert custom(parent)==custom(base.get_editor_property('parent'))
M.recompile_material(parent)
assert A.save_loaded_asset(parent,False)
path=dst+'/MI_BloomPaint'
inst=load(path) if A.does_asset_exist(path) else A.duplicate_asset(source,path)
assert inst and inst!=base
M.set_material_instance_parent(inst,parent)
params=dict(Details=0.,Lines=.37,Anatomy=1.28,Rose=1.065,Sheen=.97,GarmentWarmth=.284,ShadeDetail=.47)
assert M.set_material_instance_texture_parameter_value(inst,'SkinControl',tex)
assert M.set_material_instance_texture_parameter_value(inst,'OutfitTouch',ink)
for name,value in params.items():
    assert M.set_material_instance_scalar_parameter_value(inst,name,value),name
M.update_material_instance(inst)
assert A.save_loaded_asset(inst,False)
assert M.get_material_instance_texture_parameter_value(inst,'SkinControl')==tex
assert M.get_material_instance_texture_parameter_value(inst,'OutfitTouch')==ink
for name in ('InkWidthMap','SelfAO'):
    assert M.get_material_instance_texture_parameter_value(inst,name)==M.get_material_instance_texture_parameter_value(base,name)
for name,value in params.items():
    assert abs(M.get_material_instance_scalar_parameter_value(inst,name)-value)<.0001,name
u.log('PAINT_READY '+inst.get_path_name()+' parent='+inst.get_editor_property('parent').get_name()+' '+str(params))
