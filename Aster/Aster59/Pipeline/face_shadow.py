"""Only on the Aster test mesh. Keep shadow receivers and the hair caster."""
import unreal as u
def configure(face_cast=False):
    A=u.EditorAssetLibrary
    mesh=A.load_asset('/Game/Laseta/Laseta_A')
    sk=u.get_editor_subsystem(u.SkeletalMeshEditorSubsystem)
    slots=[str(m.get_editor_property("material_slot_name")) for m in mesh.get_editor_property("materials")]
    section_count=sk.get_num_sections(mesh,0)
    assert section_count==15
    for ix in range(section_count):
        mat=slots[sk.get_lod_material_slot(mesh,0,ix)]
        if mat in ("LS_Face","LS_Features","LS_Nose"):
            assert sk.set_section_cast_shadow(mesh,0,ix,face_cast),mat
            u.log("ASTER_CAST %s %s"%(mat,sk.get_section_cast_shadow(mesh,0,ix)))
    assert A.save_loaded_asset(mesh,False)
    u.log("ASTER_CAST_READY")
if __name__=="__main__": configure()
