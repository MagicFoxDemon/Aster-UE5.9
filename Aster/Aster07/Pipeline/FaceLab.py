"""Build independent portrait materials. The old Laseta materials remain available for B."""
import sys,json,unreal as u
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import materials as m
A=m.A
M=m.M
p=m.prop
node=m.node
wire=m.wire
out=m.out
val=m.scalar
D='/Game/Face03'
m.matdir=D
def new(name):
    m.mat=m.asset(name,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,two_sided=False,used_with_skeletal_mesh=True,used_with_morph_targets=True)
def input_map(name,gray):
    path=D+'/'+name
    if not A.does_asset_exist(path):
        t=p(u.AssetImportTask(),filename=str(base/'Fringe'/(name+'.png')),destination_path=D,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([t])
    tex=A.load_asset(path)
    assert tex
    p(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE if gray else u.TextureCompressionSettings.TC_BC7,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,never_stream=True)
    if gray:p(tex,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,filter=u.TextureFilter.TF_NEAREST)
    A.save_loaded_asset(tex,False)
    return tex
def swizzle(expr,alpha,x,y):
    sw=node('ComponentMask',x,y,r=not alpha,g=not alpha,b=not alpha,a=alpha)
    wire(expr,sw)
    return sw
def sample(name,tex,x,y,st=u.MaterialSamplerType.SAMPLERTYPE_COLOR,obj=False):
    return node('TextureObjectParameter' if obj else 'TextureSampleParameter2D',x,y,texture=tex,parameter_name=name,sampler_type=st)
def flag(name,n,x,y):
    return val(name,0,x,y,use_custom_primitive_data=True,primitive_data_index=n)
def base_params(rough,spec,metal=0):
    for i,(key,f) in enumerate([('Metallic',metal),('Specular',spec),('Roughness',rough)]):
        out(val(key,f,-310,-760+i*155),key.upper())
    assert u.AsterTools.wire_zero(m.mat,node('Constant',-250,540,r=0.))
def mark(role,ctrl,old=False):
    sig=173 if old else 185
    tag=m.hlsl("Paint | portrait group",f'''float3 tag=float3({sig}./255.,{19+31*role}./255.,saturate(Value));
return Skip>.5 ? float3(0.,0.,0.) : tag*tag;''',dict(Value=ctrl,Skip=flag("OverrideOff",24,-905,650)),-490,295)
    out(tag,'SUBSURFACE_COLOR')
def make(face):
    new('M_Petal' if face else 'M_Prism')
    inp=dict(Atlas=sample('Paint',m.txt('LS_Face'),-2430,-780),
        UV0=node('TextureCoordinate',-2400,-405),
        AxisF=m.vec('HeadFront',(1,0,0),-2380,-227,use_custom_primitive_data=True,primitive_data_index=16),
        AxisR=m.vec('HeadRight',(0,-1,0),-2380,30,use_custom_primitive_data=True,primitive_data_index=20),
        SunDir=node('SkyAtmosphereLightDirection',-2390,335),CameraRay=node('CameraVectorWS',-2380,515))
    if face:
        gray=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
        inp.update(NormalWS=node("PixelNormalWS",-2380,671),
            SdfTex=sample('DistanceField',m.txt('LS_FaceSDF_16bit'),-2160,880,gray,True),
            SkinArea=sample('SkinMask',m.txt('LS_FaceMask'),-2120,1250,gray),
            Bangs=sample('FringeField',field,-1740,1080,u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,True),
            FringeOff=flag('FringeOff',26,-1720,1610),SdfOff=flag('SdfOff',25,-1710,1800),
            FringeTint=m.vec('CastTint',(.748,.45,.604),-1740,2000))
        sliders=dict(FringeDepth=.80,FringeHeight=.0045,FringeSoftness=.081,LiftBaked=.82,Rose=.89,Highlights=1.,Strokes=.93,Waterline=.75,UseSDF=1.,LightBias=-.004,Feather=.014)
        code='PetalFace.ush'
    else:
        inp.update(EyeOff=flag('EyeOff',27,-2210,755),ClosedLips=flag('ClosedMouth',28,-2190,950))
        sliders=dict(Parallax=.113,IrisThread=.92,IrisLight=1.,LashInk=1.,Details=1.,CatchLight=.84)
        code='PrismEye.ush'
    for i,(k,f) in enumerate(sliders.items()):inp[k]=val(k,f,-1790+(i//8)*314,-690+(i%8)*182)
    pack=m.hlsl("Petal | skin and coverage" if face else "Prism | iris and glints",(base/code).read_text(encoding='utf-8'),inp,-1340,-545,4)
    paint=swizzle(pack,False,-873,-595)
    alpha=swizzle(pack,True,-889,127)
    out(paint,'BASE_COLOR')
    gain=val('ArtFill',.224 if face else .241,-886,-184)
    if not face:
        add=node('Add',-649,-92)
        wire(gain,add,'A');wire(alpha,add,'B')
        gain=add
    emit=node('Multiply',-370,-128)
    wire(paint,emit,'A');wire(gain,emit,'B')
    out(emit,'EMISSIVE_COLOR')
    if face:ctrl=alpha
    else:ctrl=m.hlsl('Eyes | skylight balance','return saturate(.74+.27*dot(Sun,Fwd));',dict(Fwd=inp['AxisF'],Sun=inp['SunDir']),-925,355,1)
    mark(0 if face else 4,ctrl)
    base_params(.79 if face else .595,.11 if face else .16)
    return m.finish()
def hair():
    new('M_FringeCaster')
    p(m.mat,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.5)
    paint=sample('Paint',m.txt('LH_Hair'),-1330,-700)
    out(paint,'BASE_COLOR')
    mask=sample('FringeSections',caster,-1320,555,u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    carve=m.hlsl('Suppress real fringe projection','return GetShadowReplaceState() ? (1.-Coverage.r) : 1.;',dict(Coverage=mask),-800,930,1)
    out(carve,'OPACITY_MASK')
    glow=node('Multiply',-380,-250)
    wire(paint,glow,'A');wire(val("ArtFill",.07,-850,-240),glow,'B')
    out(glow,'EMISSIVE_COLOR')
    mark(2,val('ToonWeight',.94,-1130,80),True)
    base_params(.49,.35,.01)
    return m.finish()
def mi(key,parent,vals={},colors={},maps={}):
    return m.instance('F03_'+key,parent,vals,colors,maps,D)
field=input_map('LS_Bangs03_SDF',False)
caster=input_map('BangCaster',True)
f=make(True)
e=make(False)
h=hair()
old=A.load_asset('/Game/Aster/M_AsterSurface')
mats=dict(LS_Face=mi('LS_Face',f),LS_Features=mi('LS_Features',e),LH_Hair=mi('LH_Hair',h),
    LS_Nose=mi('LS_Nose',old,dict(Region=1,Metallic=0,Roughness=.85,Specular=.045,ArtFill=.18,ToonWeight=1.),dict(Pigment=(.264,.073,.084)),dict(Paint=A.load_asset('/Engine/EngineResources/WhiteSquareTexture'))))
mesh=A.load_asset('/Game/Laseta/Laseta_A')
slots=mesh.get_editor_property('materials')
for i,s in enumerate(slots):
    key=str(s.get_editor_property("material_slot_name"))
    if key in mats:
        s.set_editor_property('material_interface',mats[key])
        slots[i]=s
mesh.set_editor_property('materials',slots)
assert A.save_loaded_asset(mesh,False)
u.log("ASTER_PORTRAIT_READY "+str([s.get_editor_property('material_interface').get_name() for s in slots]))
