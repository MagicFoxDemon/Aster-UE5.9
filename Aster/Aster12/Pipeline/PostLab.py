"""Aster 0.12 | Rebuild just the single post material on the saved map."""
from pathlib import Path
import sys,unreal as u
sys.path.insert(0,str(Path(__file__).resolve().parent))
import CoastInk
assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_name()=='Terrace'
inst=CoastInk.post()
for key in ('WorldGrade','ArtistGrade','AirColor','Diffusion','SolarVeil'):
    value=u.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(inst,key)
    assert value>0,(key,value)
    u.log('AFTERLIGHT '+key+' '+str(value))
u.log('ASTER12_POST_READY')

# Physical test fixture for the Chroma review only.
if '-ChromaRig' in u.SystemLibrary.get_command_line():
    import materials as m
    path=Path(__file__).parent/'Chroma'/'Gobo.ush'
    m.mat=m.asset('M_Gobo',u.Material,u.MaterialFactoryNew,'/Game/Chroma')
    m.M.delete_all_material_expressions(m.mat)
    m.prop(m.mat,shading_model=u.MaterialShadingModel.MSM_DEFAULT_LIT,
        blend_mode=u.BlendMode.BLEND_MASKED,two_sided=True,opacity_mask_clip_value=.5)
    mask=m.hlsl('Shadow card | leaf gaps and shutters',path.read_text(encoding='utf8'),
        dict(Position=m.node('WorldPosition',-1520,-400),
             Anchor=m.vec('Origin',(0,0,0),-1590,-225,use_custom_primitive_data=True,primitive_data_index=0),
             Rig=m.scalar('Filter',1.,-1590,160,use_custom_primitive_data=True,primitive_data_index=4)),-660,-250,1)
    m.out(mask,'OPACITY_MASK')
    m.finish()
    u.log('CHROMA GOBO SAVED')
