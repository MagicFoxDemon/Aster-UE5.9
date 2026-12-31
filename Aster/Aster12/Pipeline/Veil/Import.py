from pathlib import Path
import unreal as u
A=u.EditorAssetLibrary
root=Path(__file__).resolve().parent
def p(obj,**kw):
    for k,v in kw.items():obj.set_editor_property(k,v)
    return obj
args=u.SystemLibrary.get_command_line()
targets=['VLining'] if '-OnlyLining' in args else ['VOld','VNew','VLining']
for name in targets:
    loc='/Game/Veil/'+name
    lining=name=='VLining'
    opt=p(u.FbxImportUI(),automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,
          import_mesh=True,import_as_skeletal=True,import_animations=not lining,import_materials=False,import_textures=False,create_physics_asset=False)
    p(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=not lining,import_mesh_lods=False,convert_scene=True,
      convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    p(opt.get_editor_property('anim_sequence_import_data'),convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,
      use_default_sample_rate=True,import_bone_tracks=True,import_custom_attribute=True)
    task=p(u.AssetImportTask(),filename=str(root/(name+'.fbx')),destination_path=loc,automated=True,replace_existing=True,save=True,options=opt,factory=u.FbxFactory())
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    A.save_directory(loc,True,True)
    u.log('VEIL_PATH '+str(task.get_editor_property('imported_object_paths')))
    mesh=A.load_asset(loc+'/'+name)
    assert mesh
    slots=[str(x.get_editor_property('material_slot_name')) for x in mesh.get_editor_property('materials')]
    u.log('VEIL_MODEL '+name+' '+str(mesh.get_bounds())+' '+str(slots))
    if not lining:
        anim=A.load_asset(loc+'/'+name+'_Anim')
        assert anim and abs(anim.get_play_length()-6)<.05
        u.log('VEIL_DURATION '+str(anim.get_play_length()))
u.log('VEIL_IMPORT_OK')
