"""UE 5.9. Run after Wardrobe and Ink. Keep the character's original slot intact.
Build an ivory production instance and a matched indigo control/test pair.
"""
from pathlib import Path
import unreal as u

M, A = u.MaterialEditingLibrary, u.EditorAssetLibrary
here = Path(__file__).resolve().parent
folder = '/Game/Bloom/Weave/'
source = '/Game/Wardrobe06/'
slot = 'LA_Pleats'


def prop(obj, **items):
    for key, value in items.items():
        obj.set_editor_property(key, value)
    return obj


def get(path):
    obj = A.load_asset(path)
    assert obj, path
    return obj


def fork(asset, name):
    path = folder+name
    result = get(path) if A.does_asset_exist(path) else A.duplicate_asset(source+asset, path)
    assert result and result != get(source+asset), path
    return result


def controls(mat):
    return {str(e.get_editor_property('description')): e
            for e in M.get_material_expressions(mat) if isinstance(e, u.MaterialExpressionCustom)}


def build():
    if not A.does_directory_exist(folder):
        A.make_directory(folder)
    original = get(source+'M_Wardrobe')
    base = get(source+'MI_W06_'+slot)
    assert base.get_editor_property('parent') == original
    slots = get('/Game/Laseta/Laseta_A').get_editor_property('materials')
    assigned = [s.get_editor_property('material_interface') for s in slots
                if str(s.get_editor_property('material_slot_name')) == slot]
    assert assigned == [base], 'Unexpected Laseta skirt source'
    src = controls(original)
    assert 'Aster line width | zero forbids ink' in src, 'Rebuild Ink before Weave'
    task = prop(u.AssetImportTask(), filename=str(here/'T_LasetaPleats.png'),
                destination_path=folder.rstrip('/'), automated=True, replace_existing=True, save=True)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    field = get(folder+'T_LasetaPleats')
    prop(field, srgb=False, never_stream=True, compression_settings=u.TextureCompressionSettings.TC_BC7,
         address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP,
         mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    assert A.save_loaded_asset(field, False)
    parent = fork('M_Wardrobe', 'M_Weave_Pleats')
    graph = controls(parent)
    relief = 'Weave | skirt relief'
    normal = 'Tangent relief'
    surface = 'Wardrobe | albedo & roughness'

    def new(kind, x, y, **kw):
        return prop(M.create_material_expression(parent, getattr(u, 'MaterialExpression'+kind), x, y), **kw)

    def connect(expr, dest, pin):
        if not any(str(p.get_editor_property('input_name')) == pin for p in dest.get_editor_property('inputs')):
            M.add_custom_input(dest, pin)
        assert M.connect_material_expressions(expr, '', dest, pin), pin

    def param(name, value, y):
        return new('ScalarParameter', -5390, y, parameter_name=name, default_value=value,
                   group='Aster | Weave', slider_min=0., slider_max=1.)

    if relief not in graph:
        graph[relief] = new('Custom', -3950, 2050, description=relief,
                            inputs=[prop(u.CustomInput(), input_name=p) for p in
                                    ('UV0','Surface','CameraRay','SunDir','Cover','Paint','Mode',
                                     'Detail','Bypass','InkDye','FoldDepth','FoldMap')],
                            output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
        # Reuse the source nodes. No PixelNormalWS dependency on the normal output.
        node = graph[surface]
        pins = [str(pin.get_editor_property('input_name')) for pin in node.get_editor_property('inputs')]
        links = dict(zip(pins, M.get_inputs_for_material_expression(parent, node), strict=True))
        for pin in ('UV0','Surface','CameraRay','SunDir','Cover','Paint','Mode','Detail'):
            connect(links[pin], graph[relief], pin)
        off = next(e for e in M.get_material_expressions(parent)
                   if isinstance(e,u.MaterialExpressionScalarParameter)
                   and str(e.get_editor_property('parameter_name')) == 'OverrideOff')
        connect(off, graph[relief], 'Bypass')
        dye = param('InkDye', 0., 2070)
        connect(dye, graph[relief], 'InkDye')
        connect(dye, graph[surface], 'InkDye')
        connect(param('FoldDepth', 1., 2240), graph[relief], 'FoldDepth')
        mask = new('TextureSampleParameter2D', -5420, 2430, parameter_name='CreaseField',
                   texture=field, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        connect(mask, graph[relief], 'FoldMap')
        for target in [normal, surface]:
            connect(graph[relief], graph[target], 'Pleat')

    graph[relief].set_editor_property('code', (here/'Pleats.ush').read_text('utf-8'))
    def patch(key, old, replacement):
        code = src[key].get_editor_property('code').replace('\r','')
        assert code.count(old)==1, key
        graph[key].set_editor_property('code',code.replace(old,replacement))
    patch(normal, 'Micro.rg*(Mode==3.?0.:Amount)', 'Micro.rg*(Mode==3.?0.:Amount)+Pleat.rg')
    patch(surface, 'rough=.774+.059*grain;', '''rough=.774+.059*grain;
    // Optional dye for the matched dark-reference pair. Preserve the hem
    // thread and the original green marking, belt and armour.
    float densityP = saturate(InkDye)*(1.-green);
    float toneP = saturate(dot(color,float3(.2126,.7152,.0722)));
    float3 inkP = lerp(float3(.009,.006,.026),float3(.054,.047,.153),toneP*toneP);
    color = lerp(color,inkP*(1.+.11*grain),densityP);
    rough -= .181*Pleat.b;
    color *= 1.+float3(.209,.223,.266)*max(0.,Pleat.b);''')
    for key in [relief, normal, surface, 'Aster line width | zero forbids ink', 'Self AO | cavities']:
        ins = M.get_inputs_for_material_expression(parent, graph[key])
        assert all(ins) and len(ins)==len(graph[key].get_editor_property('inputs')), key
    M.recompile_material(parent)
    assert A.save_loaded_asset(parent, False)
    for suffix, depth, dye in [('Pleats',1.,0.), ('InkBase',0.,1.), ('Ink',1.,1.)]:
        inst = fork('MI_W06_'+slot,'MI_Weave_'+suffix)
        M.set_material_instance_parent(inst,parent)
        for key,value in [('FoldDepth',depth), ('InkDye',dye)]:
            assert M.set_material_instance_scalar_parameter_value(inst,key,value), key
        assert M.set_material_instance_texture_parameter_value(inst,'CreaseField',field)
        M.update_material_instance(inst)
        assert A.save_loaded_asset(inst,False)
        for key in ('Paint','InkWidthMap','SelfAO','Regions'):
            tex = M.get_material_instance_texture_parameter_value(inst,key)
            assert tex and tex==M.get_material_instance_texture_parameter_value(base,key), (suffix,key)
        assert M.get_material_instance_texture_parameter_value(inst,'CreaseField')==field
        for key,value in [('FoldDepth',depth),('InkDye',dye),('Atlas',3.)]:
            assert abs(M.get_material_instance_scalar_parameter_value(inst,key)-value)<.0001,(suffix,key)
        u.log('WEAVE_INSTANCE '+inst.get_path_name()+' InkDye='+str(dye)+' FoldDepth='+str(depth))
    u.log('WEAVE_PLEATS_READY '+parent.get_path_name())

build()
