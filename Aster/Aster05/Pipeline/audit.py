"""Read-only editor audit of the saved map. Run with -ExecutePythonScript."""
from pathlib import Path
import unreal as u, json
A=u.EditorAssetLibrary
E=u.get_editor_subsystem(u.EditorActorSubsystem)
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if w.get_name()!='Terrace':
    assert L.load_level('/Game/Maps/Terrace')
actors=E.get_all_level_actors()
meshes=[o for o in actors if isinstance(o,u.SkeletalMeshActor)]
assert len(meshes)==1
comp=meshes[0].get_component_by_class(u.SkeletalMeshComponent)
mesh=comp.get_skeletal_mesh_asset()
slots=[str(m) for m in comp.get_material_slot_names()]
mats=[o.get_name() for o in comp.get_materials()]
portrait={'LS_Face','LS_Nose','LH_Hair','LS_Features'}
assert ['MI_BlossomSkin' if name=='LS_Skin' else 'MI_Silk' if name=='LH_Hair' else ('MI_F03_' if name in portrait else 'MI_')+name for name in slots]==mats,mats
for id in ('BangCaster','LS_Bangs03_SDF'):
    tex=A.load_asset('/Game/Face03/'+id)
    assert not tex.get_editor_property("srgb")
assert A.load_asset('/Game/Face03/M_FringeCaster').get_editor_property("blend_mode")==u.BlendMode.BLEND_MASKED
skin=A.load_asset('/Game/Skin05/M_BlossomSkin')
assert skin.get_editor_property("blend_mode")==u.BlendMode.BLEND_OPAQUE
assert skin.get_editor_property("shading_model")==u.MaterialShadingModel.MSM_CLOTH
source=Path(__file__).resolve().parent
assert 'Texture2D' not in (source/'BlossomSkin.ush').read_text()
assert 'TextureSample' not in (source/'SkinLab.py').read_text()
textures=[x.get_name() for x in u.MaterialEditingLibrary.get_used_textures(skin)]
assert not textures,textures
ink=A.load_asset('/Game/Hair04/M_BrowInk')
silk=A.load_asset('/Game/Hair04/M_Silk')
flow=A.load_asset('/Game/Hair04/HairFlow')
assert not flow.get_editor_property('srgb') and flow.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_BC7
assert silk.get_editor_property("blend_mode")==u.BlendMode.BLEND_MASKED
assert ink.get_editor_property("blend_mode")==u.BlendMode.BLEND_TRANSLUCENT and ink.get_editor_property("disable_depth_test")
assert len(mats)==15 and len(mesh.get_editor_property('morph_targets'))==24
cams=[o.get_actor_label() for o in actors if isinstance(o,u.CameraActor)]
assert sorted(cams)==['View0','View1','View2']
flags={slots[sub.get_lod_material_slot(mesh,0,i)]:sub.get_section_cast_shadow(mesh,0,i) for i in range(sub.get_num_sections(mesh,0))}
assert sorted(k for k,v in flags.items() if not v)==['LS_Face','LS_Features','LS_Nose']
report=dict(skin=skin.get_name(),skinTextures=textures,hair=silk.get_name(),ink=ink.get_name(),ink_pass=str(ink.get_editor_property('translucency_pass')),flow=str(flow.get_editor_property('compression_settings')),engine=u.Paths.convert_relative_path_to_full(u.Paths.engine_dir()),version=u.SystemLibrary.get_engine_version(),
    skinnedActors=len(meshes),bones=comp.get_num_bones(),mesh=mesh.get_name(),cameras=cams,sections=flags,materials=mats,
    morphs=[m.get_name() for m in mesh.get_editor_property('morph_targets')])
for k,v in {'r.DynamicGlobalIlluminationMethod':1,'r.ReflectionMethod':1,'r.Substrate':0,'r.Shadow.Virtual.Enable':1,'r.RayTracing':0,'r.GenerateMeshDistanceFields':1,'r.ForwardShading':0}.items():
    report[k]=u.SystemLibrary.get_console_variable_int_value(k)
    assert report[k]==v,(k,report[k])
(Path(__file__).resolve().parents[1]/'Review/Stats/editor.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('ASTER_EDITOR_READBACK_OK')
