"""Independent Aster Eye surface + optional insertion into Aster's existing HDR pass."""
from pathlib import Path
import unreal as u
import materials as m

HERE=Path(__file__).resolve().parent
DIR='/Game/AsterEye'
M,A=m.M,m.A

def resolve():
    return (HERE/'Resolve.ush').read_text('utf8')

def build(atlas,mask,width,portrait_source=None):
    """Build a new skeletal parent. Optional artwork is a float4 expression like PrismEye."""
    m.mat=m.asset('M_AsterEye',u.Material,u.MaterialFactoryNew,DIR)
    M.delete_all_material_expressions(m.mat)
    m.prop(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,two_sided=False,
           blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.5,
           used_with_skeletal_mesh=True,used_with_morph_targets=True)
    def flag(name,i,y):
        return m.scalar(name,0.,-3750,y,use_custom_primitive_data=True,primitive_data_index=i)
    def mono(name,code,args,x,y):
        return m.hlsl('Aster Eye | '+name,code,args,x,y,1)
    gray=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
    uv=m.node('TextureCoordinate',-3790,-660)
    split=m.scalar('SplitU',.5,-3790,655)
    ids=m.node('TextureObjectParameter',-3740,925,parameter_name='EyeID',texture=mask,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    part=mono('R white, G iris, B pupil, A glint',"""
float4 channels=Texture2DSampleLevel(Field,FieldSampler,UV0,0.);
if(channels.a>.5)return 4.;
if(channels.b>.5)return 3.;
if(channels.g>.5)return 2.;
return channels.r>.5?1.:0.;
""",dict(Field=ids,UV0=uv),-2740,905)
    blink=mono('blink side','return saturate(UV0.x<SplitU?BlinkR:BlinkL);',
               dict(UV0=uv,SplitU=split,BlinkL=flag('BlinkL',30,1270),BlinkR=flag('BlinkR',31,1470)),-2740,1350)
    # Depth-safe closure guard for the independent eyeball parts only.
    m.out(mono('closed lid','return Part>.5 && Lid>=.973?0.:1.;',dict(Part=part,Lid=blink),-720,1060),'OPACITY_MASK')
    params=dict(Atlas=m.node('TextureSampleParameter2D',-3860,-1250,parameter_name='Paint',texture=atlas),UV0=uv,
        AxisF=m.vec('HeadFront',(1,0,0),-3780,-445,use_custom_primitive_data=True,primitive_data_index=16),
        AxisR=m.vec('HeadRight',(0,-1,0),-3780,-174,use_custom_primitive_data=True,primitive_data_index=20),
        SunDir=m.node('SkyAtmosphereLightDirection',-3780,104),CameraRay=m.node('CameraVectorWS',-3780,287))
    art=params['Atlas']
    if portrait_source:
        args=dict(**params,EyeOff=flag('EyeOff',27,1906),ClosedLips=flag('ClosedMouth',28,2096))
        for i,(key,value) in enumerate(dict(Parallax=.113,IrisThread=.92,IrisLight=1.,LashInk=1.,Details=1.,CatchLight=.84).items()):
            args[key]=m.scalar(key,value,-3240,-1440+i*175)
        art=m.hlsl('Portrait | authored iris and facial lines',portrait_source,args,-2420,-1250,4)
    surface=dict(**params,SplitU=split,Part=part,Lid=blink,Painted=art)
    for i,(key,value) in enumerate(dict(UsePortraitArt=float(bool(portrait_source)),LeftU=.088,RightU=.912,CenterV=.108,
        RadiusU=.0757762,RadiusV=.0965,WhiteLevel=1.,IrisLevel=1.,PupilLevel=.78,GlintLevel=1.,Sheen=.82).items()):
        surface[key]=m.scalar(key,value,-1910+(i//6)*278,-1630+i%6*164)
    color=m.hlsl('Aster Eye | pigments and cornea',(HERE/'Surface.ush').read_text('utf8'),surface,-935,-1230)
    m.out(color,'BASE_COLOR')
    for i,(key,f) in enumerate([('Metallic',0.),('Specular',.16),('Roughness',.595)]):
        m.out(m.scalar(key,f,-460,-857+i*146),key.upper())
    tag=m.hlsl('Aster Eye | head-space lighting',"""
float previous=saturate(.74+.27*dot(Sun,Fwd));
float cosine=dot(Sun,Fwd)+.12*dot(normalize(cross(Side,Fwd)+.00001),Sun);
float direct=lerp(.28,.72,smoothstep(-.52,.69,cosine));
float3 tag=float3(185./255.,143./255.,Part>.5?direct:previous);
return Skip>.5?0.xxx:tag*tag;
""",dict(Part=part,Sun=params['SunDir'],Fwd=params['AxisF'],Side=params['AxisR'],Skip=flag('OverrideOff',24,2328)),-931,50)
    m.out(tag,'SUBSURFACE_COLOR')
    width_tex=m.node('TextureSampleParameter2D',-2435,1945,parameter_name='InkWidthMap',texture=width,sampler_type=gray)
    encoded=mono('eye ID or ink width','return -1.-(Part>.5?(24.+Part)/31.:saturate(Coverage.r*max(WidthScale,0.))*23./31.);',
                 dict(Part=part,Coverage=width_tex,WidthScale=m.scalar('InkWidthScale',1.,-2435,2390)),-1280,1815)
    assert u.AsterTools.wire_zero(m.mat,encoded)
    return m.finish()
