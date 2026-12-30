"""Rebuild the Aster lighting adjustments from the published Layers master.
Recipe only changes the separate Balance post. Rebuild this after Layers.
"""
import sys
from pathlib import Path
import unreal as u
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent))
import materials as m
A,M=m.A,m.M
dest='/Game/Bloom/Balance/'
source='/Game/Bloom/Layers/'
if not A.does_directory_exist(dest):A.make_directory(dest)
def get(name):
    asset=A.load_asset(name)
    assert asset,name
    return asset
def derive(name):
    return get(dest+name) if A.does_asset_exist(dest+name) else A.duplicate_asset(source+name,dest+name)
def post(obj):
    return M.get_material_property_input_node(obj,u.MaterialProperty.MP_EMISSIVE_COLOR)
src=get(source+'M_BloomInk')
parent=derive('M_BloomInk')
inst=derive('MI_BloomInk')
assert src!=parent and inst and parent
M.set_material_instance_parent(inst,parent)
m.mat=parent
node=post(parent)
def read(key):return (here/(key+'.ush')).read_text('utf8').strip()
code=post(src).get_editor_property('code').replace('\r','')
def replace(a,b):
    global code
    if code.count(a)!=1:raise RuntimeError('Unexpected Layers source at '+a)
    code=code.replace(a,b)
def insert(at,block):replace(at,read(block)+'\n'+at)
insert('float litPlane=0.;','Alloy')
insert('float3 brightK=lerp(1.xxx,keyK,','Key')
replace('float formB=smoothstep(midB-bandB,midB+bandB,tiltK);',
    '''midB+=.365*bodyAB;
    bandB=lerp(bandB,clamp(bandB+.012,.091,.175),bodyAB);
    float formB=smoothstep(midB-bandB,midB+bandB,tiltK);''')
replace('float3 toneK=lerp(penumbraK,brightK,coreK);',
    '''penumbraK=lerp(penumbraK,float3(.69,.407,.520),bodyAB*.68);
    float3 toneK=lerp(penumbraK,brightK,coreK);''')
replace('lerp(.39,.465,bloomBody)','lerp(lerp(.39,.465,bloomBody),.411,pairAB)')
replace('lerp(.039,.128,bloomBody)','lerp(lerp(.039,.128,bloomBody),.052,pairAB)')
replace('float partA=lerp(1.,.85,bloomBody);','float partA=lerp(lerp(1.,.85,bloomBody),.922,pairAB);')
replace('float tint15=(1.-bloomBody)*','float tint15=(1.-pairAB*.72)*(1.-bloomBody)*')
replace('cyanK*float3(.00,.060,.079)*coreK*(1.-bloomBody);','cyanK*float3(.00,.060,.079)*coreK*(1.-bloomBody)*(1.-pairAB*.84);')
insert('finishK=lerp(shadeK,scene,directK);','Local')
pins=['LowSunAlloy','LampShape','PairSkin']
for index,key in enumerate(pins):
    if not any(str(pin.get_editor_property('input_name'))==key for pin in node.get_editor_property('inputs')):
        scalar=m.scalar(key,1.,-2460,12600+index*195,group='Aster | Light balance',slider_min=0.,slider_max=1.)
        M.add_custom_input(node,key)
        m.wire(scalar,node,key)
node.set_editor_property('code',code)
inputs=M.get_inputs_for_material_expression(parent,node)
assert all(inputs) and len(inputs)==len(node.get_editor_property('inputs'))
M.recompile_material(parent)
assert A.save_loaded_asset(parent,False)
for k in pins:assert M.set_material_instance_scalar_parameter_value(inst,k,1.)
M.update_material_instance(inst)
assert A.save_loaded_asset(inst,False)
for k in pins:assert abs(M.get_material_instance_scalar_parameter_value(inst,k)-1.)<.001
assert M.get_material_instance_texture_parameter_value(inst,'CrowdBank')
u.log('BALANCE_INK_READY '+inst.get_path_name())
