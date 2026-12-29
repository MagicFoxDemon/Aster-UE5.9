"""Install the saved defaults on this sample; do not touch unrelated slots or volumes."""
import unreal as u

HAIR='/Game/Silk/MI_Ribbon_Pearl'
INK='/Game/Silk/MI_SilkInk'
MASK=(1<<29)|(1<<19)  # Chroma + Nocturne, unless overridden by an archival camera.
NO_EDGE=1<<30

def install():
    lib=u.EditorAssetLibrary
    mesh=lib.load_asset('/Game/Laseta/Laseta_A')
    hair,ink=lib.load_asset(HAIR),lib.load_asset(INK)
    assert mesh and hair and ink
    level=u.get_editor_subsystem(u.LevelEditorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name()=='Terrace'
    actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    volumes=[a for a in actors if isinstance(a,u.PostProcessVolume) and 'AsterInk09' in map(str,a.tags)]
    assert len(volumes)==1
    volume=volumes[0]
    st=volume.get_editor_property('settings')
    old=st.get_editor_property('weighted_blendables').get_editor_property('array')
    assert len(old)==1 and old[0].get_editor_property('object').get_name() in ('MI_Ink','MI_SilkInk')
    flags=st.get_editor_property('user_flags')
    current=bool(st.get_editor_property('override_user_flags'))
    wanted=(flags|MASK)&~NO_EDGE
    slots=mesh.get_editor_property('materials')
    idx,=[i for i,s in enumerate(slots) if str(s.get_editor_property('material_slot_name'))=='LH_Hair']
    previous=slots[idx].get_editor_property('material_interface')
    assert previous.get_name() in ('MI_EmberHorn','MI_Ribbon_Pearl','MI_Ribbon_Amber','MI_Ribbon_Violet')
    if previous!=hair:
        slot=slots[idx]
        slot.set_editor_property('material_interface',hair)
        slots[idx]=slot
        mesh.set_editor_property('materials',slots)
        assert lib.save_loaded_asset(mesh,False)
    if old[0].get_editor_property('object')!=ink or old[0].get_editor_property('weight')!=1.0 or not current or wanted!=flags:
        blend=u.WeightedBlendable()
        blend.set_editor_property('weight',1.0)
        blend.set_editor_property('object',ink)
        stack=u.WeightedBlendables()
        stack.set_editor_property('array',[blend])
        st.set_editor_property('weighted_blendables',stack)
        st.set_editor_property('override_user_flags',True)
        st.set_editor_property('user_flags',wanted)
        volume.set_editor_property('settings',st)
        assert level.save_current_level()
    u.log('ASTER_DEFAULTS_SAVED '+hair.get_name()+' '+ink.get_name()+' flags='+str(wanted))
