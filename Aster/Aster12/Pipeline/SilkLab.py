"""Reusable scalar-only portrait instances. No edit to the shared horn/hair parent."""
from pathlib import Path
import json,sys,unreal as u
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import materials as m
A,M=m.A,m.M
D='/Game/Silk'
src=A.load_asset('/Game/Drake07/MI_EmberHorn')
assert src and src.get_editor_property('parent').get_name()=='M_EmberHorn'
profiles=json.loads((here/'Silk/Presets.json').read_text('utf8'))
get=M.get_material_instance_scalar_parameter_value
def profile(parent,name,settings,textures=None):
    inst=m.instance(name,parent,settings,textures=textures or {},folder=D)
    for k,v in settings.items():
        assert abs(get(inst,k)-v)<.0002,(name,k,get(inst,k))
    for param in ('InkWidthMap','SelfAO','Paint','FlowAtlas','OpticalField','FringeSections'):
        a=M.get_material_instance_texture_parameter_value(src,param)
        b=M.get_material_instance_texture_parameter_value(inst,param)
        assert a and a==b,(param,a,b)
    u.log('SILK MI '+inst.get_path_name())
    return inst
record={'origin':{k:get(src,k) for k in profiles['Pearl']}}
for key,params in profiles.items():
    child=profile(src,'Tune_'+key,params)
    record[key]={k:get(child,k) for k in params}
(here.parent/'Logs/silk-params.json').write_text(json.dumps(record,indent=2),encoding='utf8')
u.log('SILK PARAMETERS READY')
if '-TuneOnly' not in u.SystemLibrary.get_command_line():
    def clone(source,name):
        path=D+'/'+name
        mat=A.load_asset(path) if A.does_asset_exist(path) else A.duplicate_asset(source,path)
        assert mat and mat.get_path_name().startswith(D+'/'),name
        return mat
    def patch(mat,label,inputs,newcode):
        m.mat=mat
        name_is_post=mat.get_name()=='M_SilkInk'
        nodes=[v for v in M.get_material_expressions(mat) if isinstance(v,u.MaterialExpressionCustom) and v.get_editor_property('description')==label]
        assert len(nodes)==1,(label,nodes)
        node=nodes[0]
        pins={str(v.get_editor_property('input_name')) for v in node.get_editor_property('inputs')}
        for i,(key,default) in enumerate(inputs.items()):
            if key in pins:continue
            if default is None:
                value=m.node('TextureCoordinate',-2520,2590)
            elif name_is_post:
                value=Nocturne.make_control(m,key,default,-2280,2680+i*215)
            else:
                value=m.scalar(key,default,-2280,2680+i*150)
            M.add_custom_input(node,key)
            m.wire(value,node,key)
        node.set_editor_property('code',newcode)
        M.recompile_material(mat)
        assert A.save_loaded_asset(mat,False)
        u.log('SILK built '+mat.get_path_name())
    mat=clone('/Game/Drake07/M_EmberHorn','M_SilkLocks')
    base=(here/'AO/SilkAO.ush').read_text('utf8')
    anchor='// Let the envelope'
    assert base.count(anchor)==1
    shader=base.split(anchor)[0]+(here/'Silk/LockLight.ush').read_text('utf8')
    patch(mat,'Silk | crown and strand lights',dict(ChartUV=None,GridPhase=1.,Petals=1.,CounterLight=1.),shader)
    maps={k:M.get_material_instance_texture_parameter_value(src,k) for k in ('InkWidthMap','SelfAO','Paint','FlowAtlas','OpticalField','FringeSections')}
    for key,params in profiles.items():
        extras=json.loads((here/'Silk/Finish.json').read_text('utf8'))[key]
        inst=profile(mat,'Ribbon_'+key,dict(**params,**extras),maps)

    post=clone('/Game/Ink09/M_Ink','M_SilkInk')
    original=A.load_asset('/Game/Ink09/M_Ink')
    hdr=M.get_material_property_input_node(original,u.MaterialProperty.MP_EMISSIVE_COLOR)
    import Nocturne
    patch(post,hdr.get_editor_property('description'),Nocturne.PARAMS,
          Nocturne.compose(hdr.get_editor_property('code')))
    m.instance('SilkInk',post,dict(HoneyScatter=1.,ReflectedHue=1.),folder=D)
    import SilkDefaults
    SilkDefaults.install()
    u.log('SILK ART READY')
