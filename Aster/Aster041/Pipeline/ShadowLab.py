"""Refresh only the two affected shader nodes, leaving all MI values intact."""
from pathlib import Path
import unreal as u
base=Path(__file__).resolve().parent
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
for target,file in [('/Game/Face03/M_Petal','PetalFace.ush'),('/Game/Hair04/M_Silk','Silk.ush')]:
    mat=A.load_asset(target)
    rgb=M.get_material_property_input_node(mat,u.MaterialProperty.MP_BASE_COLOR)
    pack=M.get_inputs_for_material_expression(mat,rgb)[0]
    assert isinstance(pack,u.MaterialExpressionCustom),str(pack)
    pack.set_editor_property('code',(base/file).read_text(encoding='utf-8'))
    M.recompile_material(mat)
    assert A.save_loaded_asset(mat,False)
    u.log('ASTER_JOINED '+file)
u.log('ASTER_SHADOW_READY')
