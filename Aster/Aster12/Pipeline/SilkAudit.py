"""Read back the generated presets and verify the serialized Pearl hair and Chroma post settings."""
from pathlib import Path
import sys,json,unreal as u
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import materials as m
A,M=m.A,m.M
get=M.get_material_instance_scalar_parameter_value
tex=M.get_material_instance_texture_parameter_value
D='/Game/Silk/'
source=A.load_asset('/Game/Drake07/MI_EmberHorn')
hero=A.load_asset('/Game/Laseta/Laseta_A')
main=[k.get_editor_property('material_interface') for k in hero.get_editor_property('materials') if str(k.get_editor_property('material_slot_name'))=='LH_Hair']
assert main==[A.load_asset(D+'MI_Ribbon_Pearl')]
presets=json.loads((here/'Silk/Presets.json').read_text('utf8'))
more=json.loads((here/'Silk/Finish.json').read_text('utf8'))
profile={}
for recipe,entries in presets.items():
    for base in ('Tune','Ribbon'):
        key='MI_'+base+'_'+recipe
        v=A.load_asset(D+key)
        parent=v.get_editor_property('parent')
        assert parent.get_name()==('MI_EmberHorn' if base=='Tune' else 'M_SilkLocks')
        values=entries if base=='Tune' else dict(**entries,**more[recipe])
        for n,val in values.items():
            assert abs(get(v,n)-val)<.0001,(key,n)
        for n in ('Paint','SelfAO','InkWidthMap','FlowAtlas','OpticalField','FringeSections'):
            assert tex(v,n) and tex(source,n)==tex(v,n),(key,n)
        for n in ('Veil','VeilStart','VeilEnd','HornGrain','TipGain','CavityGain','AO_Glint','AO_Strength'):
            assert abs(get(v,n)-get(source,n))<.0001,(key,n)
        profile[key]=dict(parent=parent.get_name(),params=values)
post=A.load_asset(D+'MI_SilkInk')
assert post.get_editor_property('parent').get_name()=='M_SilkInk'
for n in ('HoneyScatter','ReflectedHue','ChromaStrength','EyeBalance','EyeGlint'):
    assert get(post,n)>.5,n
for name,code in [('M_SilkLocks','LockLight.ush'),('M_SilkInk','Honey.ush')]:
    expected=(here/'Silk'/code).read_text('utf8').strip()
    if name=='M_SilkInk':
        # Nocturne decodes the material IDs on Honey's neighbouring samples too.
        import Nocturne
        base=M.get_material_property_input_node(A.load_asset('/Game/Ink09/M_Ink'),u.MaterialProperty.MP_EMISSIVE_COLOR)
        expected=Nocturne.compose(base.get_editor_property('code')).replace(chr(13),'').strip()
        for param in Nocturne.PARAMS:
            assert abs(get(post,param)-1.)<.0002,param
    hits=[n for n in M.get_material_expressions(A.load_asset(D+name)) if isinstance(n,u.MaterialExpressionCustom) and expected in str(n.get_editor_property('code')).replace(chr(13),'')]
    assert len(hits)==1,name
    inputs=M.get_inputs_for_material_expression(A.load_asset(D+name),hits[0])
    assert len(inputs)==len(hits[0].get_editor_property('inputs')) and all(inputs),name
actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
volumes=[a for a in actors if isinstance(a,u.PostProcessVolume) and 'AsterInk09' in map(str,a.tags)]
assert len(volumes)==1
st=volumes[0].get_editor_property('settings')
stack=st.get_editor_property('weighted_blendables').get_editor_property('array')
assert len(stack)==1 and stack[0].get_editor_property('object')==post and stack[0].get_editor_property('weight')==1.
bits=st.get_editor_property('user_flags')
assert st.get_editor_property('override_user_flags') and bits & (1<<29) and bits & (1<<19) and not bits & (1<<30)
data=dict(defaultHair=main[0].get_name(),defaultChroma=True,defaultEdge=True,controlHair=source.get_name(),presets=profile,post=post.get_name(),sharedMapsVerified=True)
(here.parent/'Review/Silk/materials.json').write_text(json.dumps(data,indent=2),encoding='utf8',newline='\n')
u.log('SILK READBACK OK')
