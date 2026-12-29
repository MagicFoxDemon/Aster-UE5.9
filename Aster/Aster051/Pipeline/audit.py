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
prior=json.loads((Path(__file__).resolve().parents[1]/'Logs/before-ao.json').read_text(encoding='utf-8'))
expected={'LS_Face':'MI_AO_Petal','LS_Skin':'MI_AO_BlossomSkin','LH_Hair':'MI_AO_Silk'}
assert slots==list(prior['sections'].keys()) or len(mats)==15
assert [expected.get(name,prior['materials'][i]) for i,name in enumerate(slots)]==mats,mats
for id in ('BangCaster','LS_Bangs03_SDF'):
    tex=A.load_asset('/Game/Face03/'+id)
    assert not tex.get_editor_property("srgb")
assert A.load_asset('/Game/Face03/M_FringeCaster').get_editor_property("blend_mode")==u.BlendMode.BLEND_MASKED
skin=A.load_asset('/Game/AO051/M_AO_BlossomSkin')
assert skin.get_editor_property("blend_mode")==u.BlendMode.BLEND_OPAQUE
assert skin.get_editor_property("shading_model")==u.MaterialShadingModel.MSM_CLOTH
source=Path(__file__).resolve().parent
assert 'Texture2D' not in (source/'BlossomSkin.ush').read_text()
assert 'TextureSample' not in (source/'SkinLab.py').read_text()
textures=[x.get_name() for x in u.MaterialEditingLibrary.get_used_textures(skin)]
assert textures==['BodyAO'],textures
sources={}
for key,channel in [('M_AO_BlossomSkin','BodyAO'),('M_AO_Silk','HairAO'),('M_AO_Petal','FaceAO')]:
    p=A.load_asset('/Game/AO051/'+key)
    t=A.load_asset('/Game/AO051/'+channel)
    assert not t.get_editor_property('srgb') and t.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_GRAYSCALE
    sources[key]=[v.get_name() for v in u.MaterialEditingLibrary.get_used_textures(p)]
    assert channel in sources[key]
    assert u.MaterialEditingLibrary.get_material_property_input_node(p,u.MaterialProperty.MP_AMBIENT_OCCLUSION)
assert prior['morphs']==[m.get_name() for m in mesh.get_editor_property('morph_targets')]
assert prior['bones']==comp.get_num_bones()
ink=A.load_asset('/Game/Hair04/M_BrowInk')
silk=A.load_asset('/Game/AO051/M_AO_Silk')
flow=A.load_asset('/Game/Hair04/HairFlow')
assert not flow.get_editor_property('srgb') and flow.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_BC7
assert silk.get_editor_property("blend_mode")==u.BlendMode.BLEND_MASKED
assert ink.get_editor_property("blend_mode")==u.BlendMode.BLEND_TRANSLUCENT and ink.get_editor_property("disable_depth_test")
assert len(mats)==15 and len(mesh.get_editor_property('morph_targets'))==24
cams=[o.get_actor_label() for o in actors if isinstance(o,u.CameraActor)]
assert sorted(cams)==['View0','View1','View2']
flags={slots[sub.get_lod_material_slot(mesh,0,i)]:sub.get_section_cast_shadow(mesh,0,i) for i in range(sub.get_num_sections(mesh,0))}
assert sorted(k for k,v in flags.items() if not v)==['LS_Face','LS_Features','LS_Nose']
report=dict(aoSources=sources,skin=skin.get_name(),skinTextures=textures,hair=silk.get_name(),ink=ink.get_name(),ink_pass=str(ink.get_editor_property('translucency_pass')),flow=str(flow.get_editor_property('compression_settings')),engine=u.Paths.convert_relative_path_to_full(u.Paths.engine_dir()),version=u.SystemLibrary.get_engine_version(),
    skinnedActors=len(meshes),bones=comp.get_num_bones(),mesh=mesh.get_name(),cameras=cams,sections=flags,materials=mats,
    morphs=[m.get_name() for m in mesh.get_editor_property('morph_targets')])
for k,v in {'r.DynamicGlobalIlluminationMethod':1,'r.ReflectionMethod':1,'r.Substrate':0,'r.Shadow.Virtual.Enable':1,'r.RayTracing':0,'r.GenerateMeshDistanceFields':1,'r.ForwardShading':0}.items():
    report[k]=u.SystemLibrary.get_console_variable_int_value(k)
    assert report[k]==v,(k,report[k])
(Path(__file__).resolve().parents[1]/'Review/Stats/editor.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('ASTER_EDITOR_READBACK_OK')
