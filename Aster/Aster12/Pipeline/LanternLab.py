"""Rebuild only the surface form inputs and the existing before-DOF pass."""
from pathlib import Path
import sys,unreal as u
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import materials as m
import Nocturne
A,M=m.A,m.M
def update(path,label,code):
    a=A.load_asset('/Game/'+path)
    node,=[n for n in M.get_material_expressions(a) if isinstance(n,u.MaterialExpressionCustom) and n.get_editor_property('description')==label]
    if node.get_editor_property('code').replace(chr(13),'').strip()!=code.strip():
        node.set_editor_property('code',code)
        M.recompile_material(a)
        assert A.save_loaded_asset(a,False)
    assert node.get_editor_property('code').replace(chr(13),'').strip()==code.strip()
    wires=M.get_inputs_for_material_expression(a,node)
    assert all(wires) and len(wires)==len(node.get_editor_property('inputs'))
if '-OnlyLampPost' not in u.SystemLibrary.get_command_line():
    update('AO051/M_AO_Petal','Petal | skin and AO',(here/'AO/PetalAO.ush').read_text('utf8'))
    silk=(here/'AO/SilkAO.ush').read_text('utf8').split('// Let the envelope')[0]+(here/'Silk/LockLight.ush').read_text('utf8')
    update('Silk/M_SilkLocks','Silk | crown and strand lights',silk)
Nocturne.install()
u.log('LANTERN_READY')
