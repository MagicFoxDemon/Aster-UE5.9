"""Import the original FBX without changing its weights, UVs or the source directory."""
import unreal as u, json, os
from pathlib import Path
base = Path(__file__).resolve().parent
src = base/'Import'
A = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
def setp(obj,**options):
    for k,v in options.items(): obj.set_editor_property(k,v)
    return obj
def task(file,path,opts=None):
    t=setp(u.AssetImportTask(),filename=str(file), destination_path=path,automated=True, replace_existing=False,save=True)
    if opts: setp(t,options=opts,factory=u.FbxFactory())
    return t
opt=setp(u.FbxImportUI(),automated_import_should_detect_type=False, mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,import_mesh=True,import_as_skeletal=True,import_animations=False,import_materials=False,import_textures=False,create_physics_asset=False)
sk=setp(opt.get_editor_property("skeletal_mesh_import_data"), import_morph_targets=True,import_mesh_lods=False, convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
path='/Game/Laseta'
file=src/'Laseta_A.fbx'
if not A.does_asset_exist(path+'/Laseta_A_Skeleton'):
    item=task(file,path,opt)
    setp(item,replace_existing=True)
    tools.import_asset_tasks([item])
    A.save_directory(path,True,True)
    u.log("ASTER FBX " + str(item.get_editor_property("imported_object_paths")))
texpath=path+'/Textures'
jobs=[task(p,texpath) for p in sorted((src/'Textures').glob('*.png')) if not A.does_asset_exist(texpath+'/'+p.stem)]
for work in jobs: tools.import_asset_tasks([work])
A.save_directory(path,True,True)
out={}
for p in A.list_assets(path):
    obj=A.load_asset(p)
    typ=obj.get_class().get_name()
    data=dict(type=typ)
    if isinstance(obj,u.Texture2D):
        if obj.get_name().endswith(('SDF_16bit','FaceMask')):
            setp(obj,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP)
            A.save_loaded_asset(obj,False)
        data.update(srgb=obj.get_editor_property('srgb'),mode=str(obj.get_editor_property('compression_settings')))
    elif isinstance(obj,u.SkeletalMesh):
        data['skel']=str(obj.get_editor_property('skeleton'))
        data['slots']=[str(m.get_editor_property("material_slot_name")) for m in obj.get_editor_property("materials")]
        try:
            bounds=obj.get_bounds()
            data['bounds']=str(bounds)
        except Exception: pass
        data['morphs']=[t.get_name() for t in obj.get_editor_property("morph_targets")] if hasattr(obj,'morph_targets') else []
    out[p]=data
(base/'assets.json').write_text(json.dumps(out,indent=2))
u.log("ASTER IMPORT DONE "+str(list(out)))
