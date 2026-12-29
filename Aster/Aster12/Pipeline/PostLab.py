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
