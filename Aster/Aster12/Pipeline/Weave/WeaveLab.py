"""UE 5.9. Rebuild the optional Weave assets from the published Balance and Wardrobe masters."""
from pathlib import Path
import sys
import unreal as u

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import materials as m

A, M = m.A, m.M
src = '/Game/Bloom/Balance/'
dst = '/Game/Bloom/Weave/'
if not A.does_directory_exist(dst):
    A.make_directory(dst)


def load(name):
    obj = A.load_asset(name)
    assert obj, name
    return obj


def derive(name):
    if A.does_asset_exist(dst + name):
        return load(dst + name)
    return A.duplicate_asset(src + name, dst + name)


def post(obj):
    return M.get_material_property_input_node(obj, u.MaterialProperty.MP_EMISSIVE_COLOR)


def read(file):
    return (here / (file + '.ush')).read_text('utf8').strip()


def change(key, replacement):
    global code
    if code.count(key) != 1:
        raise RuntimeError('Unexpected Balance input: ' + key)
    code = code.replace(key, replacement)


def before(key, snippet):
    change(key, snippet + '\n' + key)


parent = derive('M_BloomInk')
inst = derive('MI_BloomInk')
assert parent and inst and parent != load(src + 'M_BloomInk')
M.set_material_instance_parent(inst, parent)
m.mat = parent
node = post(parent)
code = post(load(src + 'M_BloomInk')).get_editor_property('code').replace('\r', '')
# Preserve all previous material branches and the one active blendable.
before('BRANCH if(owner_data>0u)', 'float ownerSpanS=0.,ownerBaseS=0.;')
change('FillAxis=CrowdBank.Load(int3(3,indexC,0)).xyz;', '''float4 otherDirS=CrowdBank.Load(int3(3,indexC,0));
    FillAxis=otherDirS.xyz;
    ownerSpanS=otherDirS.w;''')
change('AzureMasks=CrowdBank.Load(int3(4,indexC,0)).xyz;', '''float4 masksS=CrowdBank.Load(int3(4,indexC,0));
    AzureMasks=masksS.xyz;
    ownerBaseS=masksS.z;''')
anchor = 'finishK=lerp(shadeK,scene,directK);'
change(anchor, anchor + '\n' + read('ChromaticSkin'))
before('float litPlane=0.;', read('Weft'))
before('float gain=0.;', 'float wrapWeightT=0.; int2 wrapCoordT=p;')
before('gain=max(gain,weight*opacityAtEdge);', '''if(wrapPermissionT>0. && !other && owner_b==0u && diff>42. && weight>wrapWeightT)
        {
            wrapWeightT=weight;
            wrapCoordT=q;
        }''')
before('gain*=1.-.42*litPlane;', read('Wrap'))
assert 'data.a>=185. && data.a<=188.' in code and 'owner_t==owner_data' in code
pins = {'FabricReturn': 1., 'FabricNap': 1., 'FabricWrap': 1., 'SkinChroma': 1., 'SkinFocus': 1.}
for index, (key, default) in enumerate(pins.items()):
    if not any(str(inp.get_editor_property('input_name')) == key for inp in node.get_editor_property('inputs')):
        scalar = m.scalar(key, default, -2460, 13300 + 180 * index, group='Aster | Weave',
                          slider_min=0., slider_max=1.)
        M.add_custom_input(node, key)
        m.wire(scalar, node, key)
node.set_editor_property('code', code)
connected = M.get_inputs_for_material_expression(parent, node)
assert all(connected) and len(connected) == len(node.get_editor_property('inputs'))
M.recompile_material(parent)
assert A.save_loaded_asset(parent, False)
for key, default in pins.items():
    assert M.set_material_instance_scalar_parameter_value(inst, key, default)
M.update_material_instance(inst)
assert A.save_loaded_asset(inst, False)
assert M.get_material_instance_texture_parameter_value(inst, 'CrowdBank')
for key, default in {**pins, 'LowSunAlloy': 1., 'LampShape': 1., 'PairSkin': 1.,
                     'EyeBalance': 1., 'EyeGlint': 1.}.items():
    assert abs(M.get_material_instance_scalar_parameter_value(inst, key) - default) < .0001, key
u.log('WEAVE_POST_READY ' + inst.get_path_name())
if '-WeavePostOnly' not in u.SystemLibrary.get_command_line():
    path = here / 'BuildPleats.py'
    exec(compile(path.read_text('utf8'), str(path), 'exec'), {'__file__': str(path), '__name__': '__main__'})
