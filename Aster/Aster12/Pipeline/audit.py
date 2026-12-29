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
prior=json.loads((Path(__file__).resolve().parents[1]/'Logs/before09.json').read_text(encoding='utf-8'))
wardrobe=["LA_Breastplate","LA_Pauldron","LA_Trim","LA_Pleats","LL_Gauntlet_Boot","LS_Lining"]
expected={'LS_Features':'MI_AsterEye_Laseta','LH_Hair':'MI_Ribbon_Pearl','LD_Wings':'MI_SunsetWing','LD_Ridge':'MI_HoneyRidge','LD_Scales':'MI_LacquerScale','LD_Gold':'MI_GildedBlade'}
assert len(mats)==15 and set(slots)==set(prior['sections'])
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
assert 'BodyAO' in textures and 'LS_Skin' in textures,textures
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
silk=A.load_asset('/Game/Silk/M_SilkLocks')
drake={}
for slot,parent,field,mat in [('LD_Wings','M_SunsetWing','WingField','LD_Wings'),('LH_Hair','M_SilkLocks','HornField','LH_Hair')]:
    obj=comp.get_material(slots.index(slot))
    p=A.load_asset(('/Game/Silk/' if slot=='LH_Hair' else '/Game/Drake07/')+parent)
    assert obj.get_editor_property('parent')==p
    t=A.load_asset('/Game/Drake07/'+field)
    assert not t.get_editor_property('srgb') and t.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_BC7
    assert not t.get_editor_property('compression_no_alpha')
    assert p.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_CLOTH
    maps=[v.get_name() for v in u.MaterialEditingLibrary.get_used_textures(p)]
    assert field in maps and mat in maps
    if slot=='LD_Wings':
        assert p.get_editor_property('blend_mode')==u.BlendMode.BLEND_OPAQUE and not p.get_editor_property('two_sided')
    else:assert 'HairAO' in maps and 'HairFlow' in maps and 'BangCaster' in maps
    drake[slot]=dict(maps=maps,parent=parent,inst=obj.get_name(),mode=str(p.get_editor_property('blend_mode')))

flow=A.load_asset('/Game/Hair04/HairFlow')
assert not flow.get_editor_property('srgb') and flow.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_BC7
assert silk.get_editor_property("blend_mode")==u.BlendMode.BLEND_MASKED
assert ink.get_editor_property("blend_mode")==u.BlendMode.BLEND_TRANSLUCENT and ink.get_editor_property("disable_depth_test")
assert len(mats)==15 and len(mesh.get_editor_property('morph_targets'))==24
cams=[o.get_actor_label() for o in actors if isinstance(o,u.CameraActor)]
assert sorted(cams)==['View0','View1','View2']
flags={slots[sub.get_lod_material_slot(mesh,0,i)]:sub.get_section_cast_shadow(mesh,0,i) for i in range(sub.get_num_sections(mesh,0))}
assert sorted(k for k,v in flags.items() if not v)==['LS_Face','LS_Features','LS_Nose']
physical=A.load_asset('/Game/Wardrobe06/M_Wardrobe')
assert physical.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_CLOTH
shaderInputs={}
for plug in ('BASE_COLOR','ROUGHNESS','METALLIC','SPECULAR','NORMAL','AMBIENT_OCCLUSION','EMISSIVE_COLOR','SUBSURFACE_COLOR'):
    expr=u.MaterialEditingLibrary.get_material_property_input_node(physical,getattr(u.MaterialProperty,'MP_'+plug))
    assert expr,plug
    shaderInputs[plug]=expr.get_name()
wardrobeMaps={}
for i,key in enumerate(wardrobe):
    inst=comp.get_material(slots.index(key))
    assert inst.get_editor_property('parent')==physical,key
    assert u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(inst,'Atlas')==float(i)
    wardrobeMaps[key]={}
    for param,suffix in [('Paint',''),('Regions','ID'),('SelfAO','AO')]:
        tex=u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(inst,param)
        assert tex and tex.get_name()==key+suffix,(key,param)
        if suffix:assert not tex.get_editor_property('srgb') and tex.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_GRAYSCALE
        if suffix=='ID':assert tex.get_editor_property('filter')==u.TextureFilter.TF_NEAREST and tex.get_editor_property('mip_gen_settings')==u.TextureMipGenSettings.TMGS_NO_MIPMAPS
        wardrobeMaps[key][param]=tex.get_name()
assert prior['sections']==flags
tail={}
for slot,name,tex in [('LD_Scales','LacquerScale','ScaleField'),('LD_Ridge','HoneyRidge','RidgeField'),('LD_Gold','GildedBlade','GoldField')]:
    obj=comp.get_material(slots.index(slot))
    p=A.load_asset('/Game/Tail08/M_'+name)
    assert obj.get_editor_property('parent')==p
    assert p.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_CLOTH
    assert p.get_editor_property('blend_mode')==u.BlendMode.BLEND_OPAQUE and not p.get_editor_property('two_sided')
    maps=[t.get_name() for t in u.MaterialEditingLibrary.get_used_textures(p)]
    assert tex in maps and slot in maps
    for field in ([tex,'ScalesAO'] if slot=='LD_Scales' else [tex]):
        t=A.load_asset('/Game/Tail08/'+field)
        assert field in maps
        assert not t.get_editor_property('srgb')
        assert t.get_editor_property('compression_settings')==(u.TextureCompressionSettings.TC_GRAYSCALE if field=='ScalesAO' else u.TextureCompressionSettings.TC_BC7)
        if field!='ScalesAO':assert not t.get_editor_property('compression_no_alpha')
    plugs=['BASE_COLOR','ROUGHNESS','METALLIC','SPECULAR','AMBIENT_OCCLUSION','EMISSIVE_COLOR','SUBSURFACE_COLOR']
    if slot=='LD_Scales':plugs.append('NORMAL')
    for plug in plugs:
        assert u.MaterialEditingLibrary.get_material_property_input_node(p,getattr(u.MaterialProperty,'MP_'+plug)),plug
    tail[slot]=dict(maps=maps,parent=p.get_name(),inst=obj.get_name(),mode=str(p.get_editor_property('blend_mode')),verifiedInputs=plugs)
assert [expected.get(key,v) for key,v in zip(slots,prior['materials'])]==mats
eye=comp.get_material(slots.index('LS_Features'))
eyeparent=eye.get_editor_property('parent')
assert eyeparent.get_path_name()=='/Game/AsterEye/M_AsterEye.M_AsterEye'
assert eyeparent.get_editor_property('blend_mode')==u.BlendMode.BLEND_MASKED
assert eyeparent.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_CLOTH
assert u.MaterialEditingLibrary.get_material_property_input_node(eyeparent,u.MaterialProperty.MP_OPACITY_MASK)
assert not u.MaterialEditingLibrary.get_material_property_input_node(eyeparent,u.MaterialProperty.MP_EMISSIVE_COLOR)
eyeMap=u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(eye,'EyeID')
assert eyeMap.get_name()=='LasetaEyeID' and not eyeMap.get_editor_property('srgb')
assert eyeMap.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_BC7
assert not eyeMap.get_editor_property('compression_no_alpha')
assert eyeMap.get_editor_property('filter')==u.TextureFilter.TF_NEAREST
assert eyeMap.get_editor_property('mip_gen_settings')==u.TextureMipGenSettings.TMGS_NO_MIPMAPS
assert A.does_asset_exist('/Game/Face03/MI_F03_LS_Features')
plates=[v for v in actors if isinstance(v,u.PostProcessVolume) and 'AsterInk09' in [str(n) for n in v.tags]]
assert len(plates)==1
pp=plates[0]
assert pp.get_editor_property('unbound')
blend=pp.get_editor_property('settings').get_editor_property('weighted_blendables').get_editor_property('array')
assert len(blend)==1 and blend[0].get_editor_property('weight')==1
post=blend[0].get_editor_property('object')
assert post.get_name()=='MI_SilkInk'
assert post.get_editor_property('parent').get_name()=='M_SilkInk'
settings=pp.get_editor_property('settings')
bits=settings.get_editor_property('user_flags')
assert settings.get_editor_property('override_user_flags') and bits & (1<<29) and bits & (1<<19) and not bits & (1<<30)
pearl=comp.get_material(slots.index('LH_Hair'))
for config in ('Presets','Finish'):
    expected_values=json.loads((source/'Silk'/(config+'.json')).read_text('utf-8'))['Pearl']
    for key,value in expected_values.items():
        assert abs(u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(pearl,key)-value)<.0001,key
parent=post.get_editor_property('parent')
assert parent.get_editor_property('material_domain')==u.MaterialDomain.MD_POST_PROCESS
where=str(parent.get_editor_property('blendable_location'))
assert 'BEFOREDOF' in where.upper().replace('_','')
assert u.MaterialEditingLibrary.get_material_property_input_node(parent,u.MaterialProperty.MP_EMISSIVE_COLOR)
lens={k:u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(post,k) for k in ('WorldGrade','ArtistGrade','AirColor','Diffusion','SolarVeil','EyeBalance','EyeGlint','ChromaStrength','AirPigment','ColorBody','HoneyRim','HoneyScatter','ReflectedHue')}
for key in ('NightComplexion','NightDensity','NightFabric','NightSilk'):
    lens[key]=u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(post,key)
assert all(v>0 for v in lens.values()),lens
assert (source/'Coast/Afterlight.ush').exists()
widths={}
for i,key in enumerate(slots):
    inst=comp.get_material(i)
    tex=u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(inst,'InkWidthMap')
    assert tex and tex.get_path_name()=='/Game/Ink09/Widths/'+key+'.'+key,key
    assert not tex.get_editor_property('srgb') and tex.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_GRAYSCALE
    assert tex.get_editor_property('mip_gen_settings')==u.TextureMipGenSettings.TMGS_NO_MIPMAPS
    assert tex.get_editor_property('filter')==u.TextureFilter.TF_BILINEAR
    scale=u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(inst,'InkWidthScale')
    assert scale>=0.
    widths[key]=dict(map=tex.get_path_name(),scale=scale)
assert len(widths)==15
outline=dict(post=post.get_path_name(),stage=where,widths=widths,actors=len(plates),customDepth=comp.get_editor_property('render_custom_depth'))
assert not outline['customDepth']

pano=[obj for obj in actors if 'Cumulus' in [str(i) for i in obj.tags]]
assert len(pano)==1
env=pano[0].get_component_by_class(u.StaticMeshComponent)
sky=env.get_material(0)
assert sky.get_name()=='MI_Sky10'
skyparent=sky.get_editor_property('parent')
assert skyparent.get_editor_property('is_sky') and skyparent.get_editor_property('two_sided')
assert skyparent.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_UNLIT
assert not env.get_editor_property('cast_shadow')
clouds={}
for n in ('Tower','SunLobes','Cirrus'):
    t=u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(sky,n)
    assert t.get_path_name()=='/Game/Sky10/'+n+'.'+n
    assert not t.get_editor_property('srgb') and not t.get_editor_property('compression_no_alpha')
    assert t.get_editor_property('address_x')==u.TextureAddress.TA_WRAP
    assert t.get_editor_property('address_y')==(u.TextureAddress.TA_WRAP if n=='Cirrus' else u.TextureAddress.TA_CLAMP)
    assert t.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_BC7
    clouds[n]=dict(path=t.get_path_name(),linear=True,compression='BC7',alpha=True)
waterfront=[obj for obj in actors if 'Waterfront10' in [str(i) for i in obj.tags]]
sunlight=[s for s in actors if s.get_component_by_class(u.DirectionalLightComponent)]
dome=[s.get_component_by_class(u.SkyLightComponent) for s in actors if 'Sky' in [str(i) for i in s.tags]]
assert len(sunlight)==1 and len(dome)==1 and dome[0].get_editor_property('real_time_capture')
assert len(waterfront)==15
assert (source/'Light.bin').stat().st_size==2048*256
environment=dict(material=sky.get_name(),data=clouds,skyLightRealtime=True,keys=len(sunlight),harbourGroups=len(waterfront))
coast={}
for obj in actors:
    if 'Tideway11' not in [str(t) for t in obj.tags]:continue
    c=obj.get_component_by_class(u.InstancedStaticMeshComponent)
    assert c,obj
    m0=c.get_material(0)
    assert m0.get_path_name().startswith('/Game/Coast11/'),m0
    assert c.get_instance_count()>0
    coast[obj.get_actor_label()]=dict(mesh=c.get_editor_property('static_mesh').get_name(),material=m0.get_name(),instances=c.get_instance_count())
assert len(coast)==57,len(coast)
assert sum(i['instances'] for i in coast.values())==6209
assert len([a for a in actors if a.get_component_by_class(u.StaticMeshComponent) and a.get_component_by_class(u.StaticMeshComponent).get_material(0) and a.get_component_by_class(u.StaticMeshComponent).get_material(0).get_name()=='MI_Sea'])==2
for key in ('Grain','Mineral'):
    field=A.load_asset('/Game/Coast11/'+key)
    assert not field.get_editor_property('srgb') and field.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_BC7
for key in ('Tree','Grass','Bush'):
    m0=A.load_asset('/Game/Coast11/SM_Grove'+key)
    assert len(m0.get_editor_property('static_materials'))==1
for key in ('M_Sea','M_Street','M_SeaGlass','M_Facade','M_Grove'):
    m0=A.load_asset('/Game/Coast11/'+key)
    assert m0 and m0.get_editor_property('used_with_instanced_static_meshes')
    assert u.MaterialEditingLibrary.get_material_property_input_node(m0,u.MaterialProperty.MP_BASE_COLOR)
    if key in ('M_Street','M_Sea','M_Grove'):assert u.MaterialEditingLibrary.get_material_property_input_node(m0,u.MaterialProperty.MP_NORMAL)
pos=meshes[0].get_actor_location()
assert abs(pos.x+22780.)<.1 and abs(pos.y)<.1 and abs(pos.z+1500.)<.1
rooms={}
for obj in actors:
    if 'Light111' not in [str(t) for t in obj.tags]:continue
    c=obj.get_component_by_class(u.InstancedStaticMeshComponent)
    name=obj.get_actor_label().split('_')[1]
    assert c and c.get_instance_count()>0
    mat=c.get_material(0)
    assert mat.get_path_name().startswith('/Game/Light111/')
    if name in ('Red','Blue','Green','Black','Torch'):
        assert u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mat,'Light')==0.
    rooms[name]=rooms.get(name,0)+c.get_instance_count()
assert rooms==dict(Red=39,Blue=39,Green=212,Window=279,Neon=200,Black=9,Torch=9,Eaves=238),rooms
shaders=source.parent/'ShaderMirror'
for rel,digest in json.loads((shaders/'manifest.json').read_text())['files'].items():
    import hashlib
    assert hashlib.sha256((shaders/'Private'/rel).read_bytes()).hexdigest()==digest
    assert (source.parents[2]/'Engine/Shaders/Private'/rel).read_bytes()==(shaders/'Private'/rel).read_bytes()
text=(shaders/'Private/AsterLighting.ush').read_text()
assert text.count('min(shape,sun)')>=4 and 'min(saturate(G.CustomData.b),sun)' in text
assert 'DirectVisibility = 1.;' in (shaders/'Private/DeferredLightingCommon.ush').read_text(encoding='utf-8')
report=dict(defaults=dict(chroma=True,pigment=True,nocturne=True,flags=bits,hair=pearl.get_name(),post=post.get_name()),eyes=dict(instance=eye.get_name(),mask=eyeMap.get_name(),parent=eyeparent.get_name()),grade=lens,lightRooms=rooms,coast=coast,heroLocation=[pos.x,pos.y,pos.z],environment=environment,outline=outline,tail=tail,drake=drake,wardrobeMaps=wardrobeMaps,wardrobeInputs=shaderInputs,aoSources=sources,skin=skin.get_name(),skinTextures=textures,hair=silk.get_name(),ink=ink.get_name(),ink_pass=str(ink.get_editor_property('translucency_pass')),flow=str(flow.get_editor_property('compression_settings')),engine='UE 5.9.0',version=u.SystemLibrary.get_engine_version(),
    skinnedActors=len(meshes),bones=comp.get_num_bones(),mesh=mesh.get_name(),cameras=cams,sections=flags,materials=mats,
    morphs=[m.get_name() for m in mesh.get_editor_property('morph_targets')])
for k,v in {'r.DynamicGlobalIlluminationMethod':1,'r.ReflectionMethod':1,'r.Substrate':0,'r.Shadow.Virtual.Enable':1,'r.RayTracing':0,'r.GenerateMeshDistanceFields':1,'r.ForwardShading':0}.items():
    report[k]=u.SystemLibrary.get_console_variable_int_value(k)
    assert report[k]==v,(k,report[k])
(Path(__file__).resolve().parents[1]/'Review/Stats/editor.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
u.log('ASTER_EDITOR_READBACK_OK')
