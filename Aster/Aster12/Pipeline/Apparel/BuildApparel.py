"""Build universal Stylized PBR apparel master material /Game/Veil/Looks/M_Aster_Apparel.
Supports standard PBR maps (Normal + ORM) straight-through AND zero-map procedural micro relief.
Also softens Laseta Wardrobe06 breastplate/pauldron legacy Studio sky band to match upgraded AsterLighting.ush."""
from pathlib import Path
import sys
import unreal as u

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
import materials as m

A, M, p = m.A, m.M, m.prop
D = '/Game/Veil/Looks'
if not A.does_directory_exist(D):
    A.make_directory(D)

def load(path):
    o = A.load_asset(path)
    assert o, f'Missing asset: {path}'
    return o

def read(name):
    return (root / (name + '.ush')).read_text('utf8')

def find_default_normal():
    for cand in (
        '/Engine/EngineMaterials/DefaultNormal',
        '/Engine/EngineResources/DefaultNormal',
        '/Engine/EngineMaterials/FlatNormal',
    ):
        if A.does_asset_exist(cand):
            return A.load_asset(cand)
    return None

def build_apparel_master():
    white_srgb = load('/Engine/EngineResources/WhiteSquareTexture')
    white_lin = A.load_asset('/Game/Veil/Maps/T_VeilWhiteMask') or white_srgb
    norm_tex = find_default_normal()
    assert norm_tex, 'Could not locate engine DefaultNormal texture'

    m.mat = m.asset('M_Aster_Apparel', u.Material, u.MaterialFactoryNew, D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,
      shading_model=u.MaterialShadingModel.MSM_CLOTH,
      blend_mode=u.BlendMode.BLEND_MASKED,
      two_sided=True,
      opacity_mask_clip_value=0.38,
      used_with_skeletal_mesh=True,
      used_with_morph_targets=True)

    s = lambda k, v, y, x=-3400, grp='Apparel': m.scalar(k, v, x, y, group=grp)
    h = lambda title, code, pins, x, y, size=3: m.hlsl(title, code, pins, x, y, size)

    uv = m.node('TextureCoordinate', -4200, 0)
    paint = m.node('TextureSampleParameter2D', -4200, -900,
                   parameter_name='Paint', texture=white_srgb,
                   sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    tint = m.vec('Tint', (1., 1., 1.), -3800, -1080, group='Apparel')
    norm_samp = m.node('TextureSampleParameter2D', -4200, -300,
                       parameter_name='NormalMap', texture=norm_tex,
                       sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    orm_samp = m.node('TextureSampleParameter2D', -4200, 300,
                      parameter_name='ORMMap', texture=white_lin,
                      sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

    use_norm = s('UseNormalMap', 0.0, -560)
    use_orm = s('UseORMMap', 0.0, -400)
    base_rough = s('BaseRoughness', 0.78, -240)
    base_metal = s('BaseMetallic', 0.0, -80)
    ao_strength = s('AOStrength', 0.75, 80)
    surface_id = s('SurfaceId', 4.0, 240)
    flatness = s('StylizeFlatness', 0.35, 400)
    micro_preset = s('MicroPreset', 1.0, 560)
    micro_scale = s('MicroScale', 1.0, 720)
    micro_str = s('MicroStrength', 0.55, 880)
    mask_gain = s('MaskGain', 1.0, 1040)
    ink_w = s('InkWidth', 0.38, 1200)
    vis_sun = s('VisibleSun', 1.0, 1360)

    # Opacity mask
    op_mask = h('Mask clip', 'return PaintA * Gain;', dict(Gain=mask_gain), -2400, -1100, 1)
    op_mask.set_editor_property('inputs', list(op_mask.get_editor_property('inputs')) + [p(u.CustomInput(), input_name='PaintA')])
    m.wire(paint, op_mask, 'PaintA', 'A')
    m.out(op_mask, 'OPACITY_MASK')

    # Micro-surface relief fallback
    micro = h('Apparel | micro relief', read('ApparelMicro'),
              dict(UV0=uv, MicroPreset=micro_preset, MicroScale=micro_scale, MicroStrength=micro_str),
              -2800, 560, 4)

    # Normal output (straight-through NormalMap or procedural micro relief)
    norm_out = h('Apparel | tangent normal',
                 'float3 n = UseNormalMap > .5 ? normalize(NormalSample + float3(Micro.rg * .55, 0.)) : normalize(float3(Micro.rg, 1.)); return n;',
                 dict(UseNormalMap=use_norm, NormalSample=norm_samp, Micro=micro),
                 -1600, -280, 3)
    m.out(norm_out, 'NORMAL')

    # BaseColor & Roughness
    packed = h('Apparel | base & roughness', read('ApparelSurface'),
               dict(Paint=paint, Tint=tint, UseNormalMap=use_norm, UseORMMap=use_orm,
                    ORMSample=orm_samp, BaseRoughness=base_rough, SurfaceId=surface_id,
                    StylizeFlatness=flatness, Micro=micro),
               -1600, -760, 4)
    col_mask = m.node('ComponentMask', -900, -820, r=True, g=True, b=True, a=False)
    rgh_mask = m.node('ComponentMask', -900, -580, r=False, g=False, b=False, a=True)
    m.wire(packed, col_mask)
    m.wire(packed, rgh_mask)
    m.out(col_mask, 'BASE_COLOR')
    m.out(rgh_mask, 'ROUGHNESS')

    # Metallic
    met_out = h('Apparel | metallic',
                'return UseORMMap > .5 ? saturate(ORMSample.b * BaseMetallic) : saturate(BaseMetallic);',
                dict(UseORMMap=use_orm, ORMSample=orm_samp, BaseMetallic=base_metal),
                -1200, -100, 1)
    m.out(met_out, 'METALLIC')

    # Dielectric F0 specular
    spec_out = h('Apparel | specular F0',
                 'float id = round(SurfaceId); return id == 4. ? .253 : (id == 3. ? .469 : (id == 5. ? .624 : (id == 7. ? .262 : .5)));',
                 dict(SurfaceId=surface_id),
                 -1200, 80, 1)
    m.out(spec_out, 'SPECULAR')

    # Ambient occlusion
    ao_out = h('Apparel | AO',
               'return UseORMMap > .5 ? lerp(1., ORMSample.r, saturate(AOStrength)) : 1.;',
               dict(UseORMMap=use_orm, ORMSample=orm_samp, AOStrength=ao_strength),
               -1200, 260, 1)
    m.out(ao_out, 'AMBIENT_OCCLUSION')

    # Subtle light-gated rim/sheen (pure black in unlit dark rooms)
    n_ws = m.node('PixelNormalWS', -2200, 1080)
    cam_v = m.node('CameraVectorWS', -2200, 1260)
    sun_v = m.node('SkyAtmosphereLightDirection', -2200, 1440)
    emissive = h('Apparel | light-gated sheen', '''float id = round(SurfaceId);
float sun = saturate(dot(View.AtmosphereLightIlluminanceOnGroundPostTransmittance[0].rgb, float3(.2126, .7152, .0722)));
float local = saturate(GetPrimitiveData(Parameters).CustomPrimitiveData[3].z);
float gate = sun * saturate(VisibleSun) + local * .32;
if (gate <= .001) return 0.xxx;
float3 n = normalize(Ns + .00001);
float3 v = normalize(Ray + .00001);
float3 l = normalize(SunDir + .00001);
float nv = saturate(abs(dot(n, v)));
float rim = pow(1. - nv, 2.8) * smoothstep(-.15, .65, dot(n, l));
float3 tintC = (id == 1. || id == 2. || id == 6.)
    ? (id == 6. ? float3(1., .68, .28) : float3(.78, .86, 1.)) * .065
    : (id == 4. ? Packed.rgb * .038 : Packed.rgb * .028);
return tintC * rim * gate;''',
                 dict(SurfaceId=surface_id, VisibleSun=vis_sun, Ns=n_ws, Ray=cam_v, SunDir=sun_v, Packed=packed),
                 -1200, 560, 3)
    m.out(emissive, 'EMISSIVE_COLOR')

    # Aster wardrobe tag (R8=226, G8=14+27*SurfaceId, B8=aoVis)
    tag = h('Aster | apparel tag', '''float id = clamp(round(SurfaceId), 1., 7.);
float aoVis = UseORMMap > .5 ? lerp(1., ORMSample.r, saturate(AOStrength)) : 1.;
float3 q = float3(226. / 255., (14. + 27. * id) / 255., saturate(aoVis));
return q * q;''',
            dict(SurfaceId=surface_id, UseORMMap=use_orm, ORMSample=orm_samp, AOStrength=ao_strength),
            -1200, 820, 3)
    m.out(tag, 'SUBSURFACE_COLOR')

    # Clean Aster outline width encoding
    line = h('Aster | stroke', 'return -1. - saturate(Width);', dict(Width=ink_w), -900, 1080, 1)
    assert u.AsterTools.wire_zero(m.mat, line)

    parent = m.finish()
    u.log('APPAREL_MASTER_OK ' + parent.get_path_name())

def soften_laseta_metal_studio():
    for path in (
        '/Game/Wardrobe06/MI_W06_LA_Breastplate',
        '/Game/Wardrobe06/MI_W06_LA_Pauldron',
    ):
        if A.does_asset_exist(path):
            mi = A.load_asset(path)
            old_v = M.get_material_instance_scalar_parameter_value(mi, 'Studio')
            M.set_material_instance_scalar_parameter_value(mi, 'Studio', 0.52)
            M.update_material_instance(mi)
            assert A.save_loaded_asset(mi, False)
            u.log(f'LASETA_STUDIO_UPDATED {path}: {old_v} -> 0.52')
        else:
            u.log(f'LASETA_STUDIO_SKIP {path}')

build_apparel_master()
soften_laseta_metal_studio()
u.log('BUILD_APPAREL_DONE')
