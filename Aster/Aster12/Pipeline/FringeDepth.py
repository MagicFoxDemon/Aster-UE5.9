"""Update only the Petal custom node; retain existing ink, AO and eye bindings."""
from pathlib import Path
import sys,unreal as u
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import materials as m
A,M=m.A,m.M
asset='/Game/AO051/'
parent=A.load_asset(asset+'M_AO_Petal')
inst=A.load_asset(asset+'MI_AO_Petal')
assert parent and inst and inst.get_editor_property('parent')==parent
hero=A.load_asset('/Game/Laseta/Laseta_A')
assert [s.get_editor_property('material_interface') for s in hero.get_editor_property('materials')
        if str(s.get_editor_property('material_slot_name'))=='LS_Face']==[inst]
tex=lambda k:M.get_material_instance_texture_parameter_value(inst,k)
keys=['SelfAO','Paint','FringeField','SkinMask','DistanceField','InkWidthMap']
before={k:tex(k).get_path_name() for k in keys}
name='FringeShadowDepth'
src=(here/'AO/PetalAO.ush').read_text('utf8')
get=M.get_material_instance_scalar_parameter_value
nodes=M.get_material_expressions(parent)
custom,=[v for v in nodes if isinstance(v,u.MaterialExpressionCustom) and
         str(v.get_editor_property('description'))=='Petal | skin and AO']
def verify():
    assert custom.get_editor_property('code').replace(chr(13),'').strip()==src.strip()
    pins=custom.get_editor_property('inputs')
    wires=M.get_inputs_for_material_expression(parent,custom)
    assert len(wires)==len(pins) and all(wires)
    assert before=={k:tex(k).get_path_name() for k in keys}
    for k in [name,'FringeDepth','FringeHeight','FringeSoftness']:
        u.log('FRINGE VALUE %s %.6f'%(k,get(inst,k)))
    depth=get(inst,name)
    assert 1.<=depth<=1.25
    if '-VerifyFringe' in u.SystemLibrary.get_command_line():
        defaults={name:1.15,'FringeDepth':.80,'FringeHeight':.0045,'FringeSoftness':.081}
        for k,v in defaults.items():
            assert abs(get(inst,k)-v)<.0001,(k,v,get(inst,k))
if '-VerifyFringe' not in u.SystemLibrary.get_command_line():
    m.mat=parent
    if name not in [str(v.get_editor_property('input_name')) for v in custom.get_editor_property('inputs')]:
        value=m.scalar(name,1.15,-1476,1900,slider_min=1.,slider_max=1.25)
        M.add_custom_input(custom,name)
        m.wire(value,custom,name)
    else:
        value,=[p for p in nodes if isinstance(p,u.MaterialExpressionScalarParameter)
                and str(p.get_editor_property('parameter_name'))==name]
        value.set_editor_property('default_value',1.15)
    custom.set_editor_property('code',src)
    M.recompile_material(parent)
    M.update_material_instance(inst)
    verify()
    assert A.save_loaded_asset(parent,False)
    u.log('FRINGE UPDATED '+parent.get_name())
else:
    verify()
    u.log('FRINGE VERIFIED '+inst.get_name())
