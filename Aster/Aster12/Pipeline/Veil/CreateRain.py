"""Build the private Aster Veil material family. Plain has no wet or second-layer inputs.
Mother materials M_V_RainSingle / M_V_RainDouble default to UseBakedData=0, LegacyPlacket=0
for zero-asset universal colored cloth; VNew instances enable UseBakedData=1, LegacyPlacket=1."""
from pathlib import Path
import unreal as u, sys
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
import materials as m

A, M, p = m.A, m.M, m.prop
D = '/Game/Veil/Looks'
args = u.SystemLibrary.get_command_line()
if not A.does_directory_exist(D):
    A.make_directory(D)

def load(n):
    o = A.load_asset(n)
    assert o, n
    return o

def getmap(f, linear=False):
    key = '/Game/Veil/Maps/' + f.stem
    if (f.stem in ('T_VeilPull', 'T_VeilField', 'T_VeilUnderColor', 'T_VeilUnderData') and '-ReimportVeil' in args) or not A.does_asset_exist(key):
        task = p(u.AssetImportTask(), filename=str(f), destination_path='/Game/Veil/Maps', automated=True, replace_existing=True, save=True)
        m.tools.import_asset_tasks([task])
        tex = load(key)
        p(tex, srgb=not linear, never_stream=True, compression_settings=u.TextureCompressionSettings.TC_BC7,
          address_x=u.TextureAddress.TA_CLAMP, address_y=u.TextureAddress.TA_CLAMP, mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        assert A.save_loaded_asset(tex, False)
    return load(key)

T = {f.stem[4:]: getmap(f) for f in sorted((root / 'Color').glob('T_V_*.png'))}
field, lining = [getmap(root / (n + '.png'), True) for n in ['T_VeilField', 'T_VeilLining']]
under_col = getmap(root / 'T_VeilUnderColor.png', False)
under_dat = getmap(root / 'T_VeilUnderData.png', True)
white_mask = getmap(root / 'T_VeilWhiteMask.png', True)

def openmat(n, unlit=False):
    m.mat = m.asset('M_V_' + n, u.Material, u.MaterialFactoryNew, D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat, shading_model=u.MaterialShadingModel.MSM_UNLIT if unlit else u.MaterialShadingModel.MSM_CLOTH,
      blend_mode=u.BlendMode.BLEND_MASKED, two_sided=True, opacity_mask_clip_value=.38,
      used_with_skeletal_mesh=True, used_with_morph_targets=True)

def s(k, v, y, x=-3700):
    return m.scalar(k, v, x, y, group='Veil')

def h(title, code, pins, x, y, size=3):
    return m.hlsl(title, code, pins, x, y, size)

def sample(key, tex, y):
    return m.node('TextureSampleParameter2D', -4300, y, parameter_name=key, texture=tex, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)

def obj(key, tex, y):
    return m.node('TextureObjectParameter', -4370, y, parameter_name=key, texture=tex, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

def obj_srgb(key, tex, y):
    return m.node('TextureObjectParameter', -4370, y, parameter_name=key, texture=tex, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)

def packout(src):
    for alpha, name in [(False, 'BASE_COLOR'), (True, 'ROUGHNESS')]:
        mask = m.node('ComponentMask', -530, 50 if alpha else -170, r=not alpha, g=not alpha, b=not alpha, a=alpha)
        m.wire(src, mask)
        m.out(mask, name)

def ink(code, pins):
    line = h('Aster | stroke and eyes', code, pins, -690, 670, 1)
    assert u.AsterTools.wire_zero(m.mat, line)

def inst(name, master, scalars={}, colors={}, textures={}):
    o = m.instance('V_' + name, master, scalars, colors, textures, folder=D)
    assert o
    return o

def save(name):
    parent = m.finish()
    u.log('VEIL_MASTER ' + parent.get_path_name())
    return parent

def read(n):
    return (root / (n + '.ush')).read_text('utf8')

def outalpha(t, threshold=None):
    if threshold is None:
        m.out(t, 'OPACITY_MASK', 'A')
    else:
        x = m.node('Multiply', -2050, -1490)
        m.wire(t, x, 'A', 'A')
        m.wire(threshold, x, 'B')
        m.out(x, 'OPACITY_MASK')

def body():
    openmat('RainSkin')
    paint = sample('Paint', T['Face'], -2100)
    mask = sample('Coverage', T['Face'], -1580)
    role = s('Part', 0, -1050)
    kind = s('EyeID', 0, -880)
    n = m.node('PixelNormalWS', -3900, 210)
    sun = m.node('SkyAtmosphereLightDirection', -3600, 510)
    vec = lambda k, i, v, y: m.vec(k, v, -4100, y, use_custom_primitive_data=True, primitive_data_index=i)
    front = vec('Forward', 16, (1., 0., 0.), 710)
    right = vec('Side', 20, (0., -1., 0.), 1030)
    hd = vec('Center', 0, (0., 0., 143.), 1360)
    pos = m.node('WorldPosition', -4100, 1740)
    clip = m.node('Multiply', -1320, -1540)
    m.wire(mask, clip, 'A', 'A')
    m.wire(h('Caster and coverage', 'return Gain*(GetShadowReplaceState()?1.-Skip:1.);',
             dict(Gain=s('Gain', 1., -1640), Skip=s('SkipShadow', 0, -1840)), -2110, -1860, 1), clip, 'B')

    face = m.node('TextureCoordinate', -4600, -500, coordinate_index=1)
    depth = m.node('TextureCoordinate', -4600, 400, coordinate_index=2)
    occlusion = h('Covered arm guard',
                  'float arm=abs((RestXZ.x-.5)*200.);return Mask*(1.-ArmGuard*step(2.,Part)*step(19.,arm)*step(arm,48.)*step(.51,1.-RestXZ.y));',
                  dict(Mask=clip, Part=role, RestXZ=face, ArmGuard=s('ArmGuard', 1., -1520, -1180)), -1120, -1310, 1)
    m.out(occlusion, 'OPACITY_MASK')
    view = m.node('CameraVectorWS', -3850, 0)
    skin = h('Surface water | cheek and hand', read('RainSkin'), dict(
        Part=role, RestXZ=face, RestY=depth, Ns=n, Ray=view, L=sun,
        SkinWater=m.vec('SkinWater', (0, 0, 0), -4520, 2820),
        RainTime=m.vec('RainTime', (0, 0, 0), -4520, 3260),
        SkinGloss=s('SkinGloss', .78, 3600), SkinDrops=s('SkinDrops', .96, 3800)), -2650, 2700, 4)
    shade = read('Costume').replace('return float4(saturate(c),r);', read('RainTone'))
    pnt = h('Rain skin | keep original cel division', shade,
            dict(Atlas=paint, Part=role, EyeID=kind, Ns=n, Ray=view, L=sun, Mist=skin), -1600, -929, 4)
    m.out(h('Small reflected light', read('RainSkinLight'), dict(Mist=skin, L=sun), -1080, 2880), 'EMISSIVE_COLOR')
    packout(pnt)
    tag = h('Aster receiver', read('Receiver'),
            dict(Part=role, Ns=n, L=sun, Fwd=front, Rgt=right, Center=hd, PositionWS=pos), -1580, 344)
    m.out(tag, 'SUBSURFACE_COLOR')
    ink('return -1.-(EyeID>.5?(24.+EyeID)/31.:saturate(Ink));', dict(EyeID=kind, Ink=s('Stroke', .38, 2170)))
    m.out(s('Dielectric', .19, 2420), 'SPECULAR')
    parent = save('RainSkin')
    roles = {'Mouth': (1, 0, 0), 'Iris': (1, 2, 0), 'Highlight': (1, 4, 0), 'Face': (0, 0, .33), 'White': (1, 1, 0),
             'Brow': (1, 0, 0), 'Eyeline': (1, 0, 0), 'BodyOld': (3, 0, .31), 'BodyNew': (3, 0, .31), 'Shoes': (5, 0, .46),
             'Tie': (4, 0, .395), 'Bottoms': (4, 0, .41), **{'Hair' + str(i): (2, 0, .39) for i in range(1, 5)}}
    for k, (r, e, w) in roles.items():
        if k not in ['BodyOld', 'BodyNew', 'Face']:
            continue
        tex = T[k]
        inst('Rain' + k, parent,
             dict(Part=r, EyeID=e, Stroke=w, SkipShadow=float(r in [0, 1, 2]), Gain=1.85 if r == 1 else 1.,
                  Dielectric=.06 if r in (0, 1) else .19),
             textures={'Paint': tex, 'Coverage': T['BodyOld'] if k == 'BodyNew' else tex})

def shirt(name, mode):
    openmat(name)
    paint = sample('Paint', T['Tops'], -1310)
    outalpha(paint, s('MaskGain', .76, -955))
    uv = m.node('TextureCoordinate', -4050, -280)
    common = dict(UV0=uv, BaseTex=paint)
    live_probe = None
    wet_field = None
    if mode:
        field_obj = obj('FabricField', field, 0)
        lining_obj = obj('BackingMap', lining, 285)
        water_obj = obj('Moisture', lining, 560)
        under_col_obj = obj_srgb('UnderColor', under_col, 700)
        under_dat_obj = obj('UnderData', under_dat, 810)
        wet_mask_obj = obj('WetMask', white_mask, 960)
        ns_node = m.node('PixelNormalWS', -3940, 885)
        ray_node = m.node('CameraVectorWS', -3940, 1150)
        sun_node = m.node('SkyAtmosphereLightDirection', -3840, 1410)

        common.update(
            Field=field_obj, Lining=lining_obj, Water=water_obj,
            UnderColor=under_col_obj, UnderData=under_dat_obj,
            Ns=ns_node, Ray=ray_node, SunDir=sun_node,
        )
        scalar_defs = [
            ('DryTransfer', .30), ('ThroughLight', .96), ('PanelContrast', 1.), ('WetTransfer', .76),
            ('AbsorbTint', .38), ('VisibleSun', 1.), ('FilmLevel', 1.), ('FilmGloss', .82),
            ('Droplet', .52), ('DepthRange', 5.2), ('FieldReady', 0.), ('DebugVeil', 0.),
            ('UseBakedData', 0.), ('LegacyPlacket', 0.), ('ClothAllow', .92), ('ClothThinness', .78),
            ('DyeFilter', .82), ('Porosity', 0.), ('WetDeepen', .48), ('WetMaskMode', 0.),
        ]
        for i, (k, v) in enumerate(scalar_defs):
            common[k] = s(k, v, 1640 + 145 * i)

        vec_defs = [
            ('WetMix', (1, 1, 1)), ('ZoneWet', (0, 0, 0)), ('SleeveWet', (0, 0, 0)),
            ('UnderTint', (.20, .63, .76)), ('BorderTint', (.082, .082, .19)),
            ('WetParams', (.52, .72, 14.)),
        ]
        for i, (k, c) in enumerate(vec_defs):
            common[k] = m.vec(k, c, -3980, 4700 + i * 280)

        # Character-space nodes for unified procedural & grayscale WetMask evaluation
        vec_cpd = lambda k, i, v, y: m.vec(k, v, -4580, y, use_custom_primitive_data=True, primitive_data_index=i)
        pos_ws = m.node('WorldPosition', -4580, 1740)
        pos_ws_nooff = m.node('WorldPosition', -4580, 1900,
                              world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
        obj_pos = m.node('ObjectPositionWS', -4580, 2060)
        front = vec_cpd('Forward', 16, (1., 0., 0.), 2220)
        right = vec_cpd('Side', 20, (0., -1., 0.), 2540)
        hd = vec_cpd('Center', 0, (0., 0., 143.), 2860)

        # Shared unified WetField node (x=wetnessV, y=filmV, z=wetBorderV, w=noiseV)
        wet_field_pins = dict(
            UV0=uv, Lining=lining_obj, Water=water_obj, WetMask=wet_mask_obj,
            FieldReady=common['FieldReady'], UseBakedData=common['UseBakedData'],
            WetMaskMode=common['WetMaskMode'], WetParams=common['WetParams'],
            WetMix=common['WetMix'], ZoneWet=common['ZoneWet'],
            SleeveWet=common['SleeveWet'], FilmLevel=common['FilmLevel'],
            PosWS=pos_ws, ObjPosWS=obj_pos, Center=hd, Fwd=front, Rgt=right,
        )
        wet_field = h('WetField | unified grayscale mask', read('WetMask'), wet_field_pins, -2980, 3200, 4)
        common['WetField'] = wet_field

        common['PullMap'] = obj('PullMap', pull, 6500)
        common['TensionFold'] = s('TensionFold', .92, 6720)
        common['ClothPull'] = s('ClothPull', .92, 6880)

        sparks = {k: common[k] for k in ['UV0', 'Water', 'FieldReady', 'FilmLevel', 'Droplet', 'WetMix', 'DebugVeil']}
        sparks['DropSpark'] = s('DropSpark', .90, 7040)
        for i in range(6):
            k = 'Tip' + str(i)
            sparks[k] = m.vec(k, (0, 0, 0), -3920, 7200 + i * 280)
        tips = h('Gravity | tracked meniscus', read('RainTips'), sparks, -2380, 7100, 4)
        common['Beads'] = tips

        glint_pins = dict(
            Mist=tips, WetField=wet_field, Ns=ns_node, Ray=ray_node, SunDir=sun_node,
            FilmGloss=common['FilmGloss'], VisibleSun=common['VisibleSun'], DebugVeil=common['DebugVeil'],
        )
        m.out(h('Droplet caustic and wet sheen', read('RainGlint'), glint_pins, -1220, 5340), 'EMISSIVE_COLOR')

        w = dict(
            UV0=uv, Lining=lining_obj, Water=water_obj, PullMap=common['PullMap'], WetMask=wet_mask_obj,
            ClothPull=common['ClothPull'], FieldReady=common['FieldReady'], UseBakedData=common['UseBakedData'],
            WetMaskMode=common['WetMaskMode'], WetParams=common['WetParams'],
            SleeveWet=common['SleeveWet'], ZoneWet=common['ZoneWet'], WetMix=common['WetMix'],
            VertexN=m.node('VertexNormalWS', -4090, 9180),
            PosWS=pos_ws_nooff, ObjPosWS=obj_pos, Center=hd, Fwd=front, Rgt=right,
        )
        m.out(h('Contact | clearance in cm', read('RainOffset'), w, -1900, 8810), 'WORLD_POSITION_OFFSET')

        if mode == 2:
            common['OuterDepth'] = m.node('PixelDepth', -4270, 5690)
            common['InnerPass'] = obj('InnerBuffer', field, 5290)
            common['InnerReady'] = s('InnerReady', 0., 5530)
            common['CapProj'] = m.vec('CapProj', (2.506, 4.010, 0.), -3980, 5820)
            wet_r = m.node('ComponentMask', -2600, 4200, r=True, g=False, b=False, a=False)
            m.wire(wet_field, wet_r)
            probe_pins = {k: common[k] for k in ['UnderColor', 'UnderData', 'UV0', 'OuterDepth', 'InnerPass', 'InnerReady', 'CapProj', 'Ns', 'Ray', 'DepthRange']}
            probe_pins['Wetness'] = wet_r
            live_probe = h('InnerProbe | 13-tap adaptive silhouette', read('Layers'), probe_pins, -2350, 4200, 4)
            common['LiveUnder'] = live_probe

    code = read('BaseFabric')
    if mode:
        transfer_patch = '''underRGB=LiveUnder.rgb;
bodyCov=LiveUnder.a;
float2 _uvM=(Parameters.SvPosition.xy-View.ViewRectMin.xy)*View.ViewSizeAndInvSize.zw;
float2 _pR=float2(CapProj.x/max(.001,abs(View.ViewToClip[0][0])),CapProj.y/max(.001,abs(View.ViewToClip[1][1])));
float2 _sV=saturate(.5+(_uvM-.5)*_pR);
float4 _p0=Texture2DSampleLevel(InnerPass,InnerPassSampler,_sV,0.);
float _d0=_p0.a-OuterDepth;
if(InnerReady>.5 && max(_p0.r,max(_p0.g,_p0.b))>.004 && _d0>-.35 && _d0<max(6.5,DepthRange*2.2))
    gapCm=max(.05,_d0)*max(.38,nvV);'''
        code += '\n' + read('RainCloth').replace('/*TRANSFER*/', transfer_patch if mode == 2 else '')
    else:
        code += '\nreturn float4(dryBase,roughV);'
    shade = h('Weave | ' + name, code, common, -1750, -560, 4)
    packout(shade)

    tagcode = 'float3 q=float3(226.,122.,248.)/255.;return q*q;'
    taginputs = dict(UV0=uv)
    if mode:
        if mode == 2:
            cov_mask = m.node('ComponentMask', -2050, 1320, r=False, g=False, b=False, a=True)
            m.wire(live_probe, cov_mask)
            tagcode = '''float thinSrc=UseBakedData>.5?Texture2DSample(Field,FieldSampler,UV0).g:saturate(ClothThinness);
float vThin=smoothstep(.12,.72,thinSrc)*saturate(Transmission*SunAccess);
float airFactor=UseBakedData>.5?saturate(1.-BodyCov):0.;
float encoded=thinSrc<.14?0.:(airFactor>.45?round(lerp(5.,8.,vThin)):round(lerp(1.,4.,vThin)));
float3 q=float3(226.,122.,239.+encoded)/255.;return q*q;'''
            taginputs.update(Field=common['Field'], Transmission=common['ThroughLight'], SunAccess=common['VisibleSun'],
                             BodyCov=cov_mask, UseBakedData=common['UseBakedData'], ClothThinness=common['ClothThinness'])
        else:
            tagcode = '''float thinSrc=UseBakedData>.5?Texture2DSample(Field,FieldSampler,UV0).g:saturate(ClothThinness);
float vThin=smoothstep(.12,.72,thinSrc)*saturate(Transmission*SunAccess);
float bodyCov=UseBakedData>.5?Texture2DSampleLevel(UnderColor,UnderColorSampler,UV0,2.).a:.65;
float airFactor=UseBakedData>.5?saturate(1.-bodyCov):0.;
float encoded=thinSrc<.14?0.:(airFactor>.45?round(lerp(5.,8.,vThin)):round(lerp(1.,4.,vThin)));
float3 q=float3(226.,122.,239.+encoded)/255.;return q*q;'''
            taginputs.update(Field=common['Field'], UnderColor=common['UnderColor'], Transmission=common['ThroughLight'],
                             SunAccess=common['VisibleSun'], UseBakedData=common['UseBakedData'], ClothThinness=common['ClothThinness'])
    m.out(h('Single cel receiver', tagcode, taginputs, -1750, 1045), 'SUBSURFACE_COLOR')

    if mode:
        spec_dyn = h('Wet specular', 'return lerp(BaseSpec,.62,saturate(WetField.y*FilmGloss));',
                     dict(BaseSpec=s('Specular', .253, 960, -990), WetField=wet_field, FilmGloss=common['FilmGloss']),
                     -990, 1080, 1)
        m.out(spec_dyn, 'SPECULAR')
    else:
        m.out(s('Specular', .253, 960, -990), 'SPECULAR')
    ink('return -1.-saturate(Width);', dict(Width=s('InkWidth', .366, 1560, -1480)))
    parent = save(name)
    # VNew pre-baked instances keep UseBakedData=1 and LegacyPlacket=1;
    # arbitrary garments use the mother material directly (UseBakedData=0, LegacyPlacket=0).
    inst(name, parent, scalars=dict(UseBakedData=1.0, LegacyPlacket=1.0))

def buildpost():
    old = '/Game/Bloom/Weave/'
    dst = '/Game/Veil/Post/'
    if not A.does_directory_exist(dst):
        A.make_directory(dst)
    def clone(x):
        return load(dst + x) if A.does_asset_exist(dst + x) else A.duplicate_asset(old + x, dst + x)
    def output(x):
        return M.get_material_property_input_node(x, u.MaterialProperty.MP_EMISSIVE_COLOR)
    parent = clone('M_BloomInk')
    mi = clone('MI_BloomInk')
    node = output(parent)
    code = output(load(old + 'M_BloomInk')).get_editor_property('code').replace(chr(13), '')
    assert 'PairSkin' in code and 'EyeBalance' in code, 'Base M_BloomInk missing PairSkin/EyeBalance blocks!'
    anchor = 'float litPlane=0.;'
    assert code.count(anchor) == 1
    node.set_editor_property('code', code.replace(anchor, read('VeilLight') + chr(10) + read('RainSpec') + chr(10) + anchor))
    M.recompile_material(parent)
    assert A.save_loaded_asset(parent, False)
    M.set_material_instance_parent(mi, parent)
    M.update_material_instance(mi)
    check_keys = [
        'FabricReturn', 'FabricNap', 'FabricWrap', 'SkinChroma', 'SkinFocus',
        'PairSkin', 'LowSunAlloy', 'LampShape', 'EyeBalance', 'EyeGlint',
    ]
    dirty = False
    for k in check_keys:
        val = M.get_material_instance_scalar_parameter_value(mi, k)
        u.log(f'VEIL_POST_PARAM {k}={val}')
        if val < 0.99:
            if M.set_material_instance_scalar_parameter_value(mi, k, 1.0):
                dirty = True
    if dirty:
        M.update_material_instance(mi)
    assert A.save_loaded_asset(mi, False)
    assert M.get_material_instance_texture_parameter_value(mi, 'CrowdBank')
    u.log('VEIL_POST_OK')

buildpost()
pull = getmap(root / 'T_VeilPull.png', True)
if '-SkipSkin' not in args:
    body()
if '-SkipCloth' not in args:
    shirt('RainSingle', 1)
    shirt('RainDouble', 2)
u.log('RAIN_MATERIAL_OK')
