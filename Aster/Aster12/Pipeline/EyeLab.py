"""Install Aster Eye on Laseta only. Keep old parent and instance available for comparisons."""
from pathlib import Path
import sys,unreal as u
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import materials as m
import AsterEye as eye
import CoastInk
A,M=m.A,m.M
target=eye.DIR+'/LasetaEyeID'
if not A.does_asset_exist(target):
    task=m.prop(u.AssetImportTask(),filename=str(eye.HERE/'LasetaEyeID.png'),destination_path=eye.DIR,
                automated=True,replace_existing=False,save=True)
    m.tools.import_asset_tasks([task])
mask=A.load_asset(target)
assert mask
m.prop(mask,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,
       filter=u.TextureFilter.TF_NEAREST,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,
       never_stream=True,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP)
A.save_loaded_asset(mask,False)
width=A.load_asset('/Game/Ink09/Widths/LS_Features')
paint=m.txt('LS_Face')
parent=eye.build(paint,mask,width,(root/'PrismEye.ush').read_text(encoding='utf8'))
name='AsterEye_Laseta'
# Never clear a hand-tuned instance on rebuild.
if A.does_asset_exist(eye.DIR+'/MI_'+name):
    instance=A.load_asset(eye.DIR+'/MI_'+name)
    assert instance.get_editor_property('parent')==parent
else:
    instance=m.instance(name,parent,{},textures=dict(Paint=paint,EyeID=mask,InkWidthMap=width),folder=eye.DIR)
post=CoastInk.post()
mesh=A.load_asset('/Game/Laseta/Laseta_A')
slots=mesh.get_editor_property('materials')
indices=[i for i,s in enumerate(slots) if str(s.get_editor_property('material_slot_name'))=='LS_Features']
assert len(indices)==1
i=indices[0]
slot=slots[i]
assert slot.get_editor_property('material_interface').get_name() in ('MI_F03_LS_Features','MI_AsterEye_Laseta')
if slot.get_editor_property('material_interface')!=instance:
    slot.set_editor_property('material_interface',instance)
    slots[i]=slot
    mesh.set_editor_property('materials',slots)
    assert A.save_loaded_asset(mesh,False)
for key in ['EyeBalance','EyeGlint']:
    assert M.get_material_instance_scalar_parameter_value(post,key)>0,key
assert M.get_material_instance_texture_parameter_value(instance,'EyeID')==mask
u.log('ASTER_EYE_READY '+instance.get_path_name()+' slot='+str(i))
