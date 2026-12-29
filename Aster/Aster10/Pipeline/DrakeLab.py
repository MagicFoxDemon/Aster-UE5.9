"""Drake 0.7: two slot replacements and two physical control maps."""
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
D='/Game/Drake07'
m.matdir=D
def new(name):
    m.mat=m.asset(name,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,two_sided=False,used_with_skeletal_mesh=True,used_with_morph_targets=True)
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
lin=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR
gray=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
def sliders(inp,vals):
    for i,(k,v) in enumerate(vals.items()):
        inp[k]=val(k,v,-2280+(i//9)*275,-750+161*(i%9))
def shared(tex):
    return dict(Atlas=sample('Paint',m.txt(tex),-3100,-1060),
        CameraRay=node('CameraVectorWS',-3100,-687),SunDir=node('SkyAtmosphereLightDirection',-3100,-527),
        AxisF=m.vec('HeadFront',(1,0,0),-3100,-340,use_custom_primitive_data=True,primitive_data_index=16))
def tex(path):
    t=A.load_asset(path)
    assert t,path
    return t
def occlusion(group):
    name=group+'AO'
    path='/Game/AO051/'+name
    t=tex(path)
    inputs=dict(Map=sample('SelfAO',t,-4100,-950,gray),SwitchAO=flag('CompareAO',5,-4100,-512))
    defaults={'Hair':(1.,.62,.39,.95,.62,.77,.72),
              'Body':(3.2,.46,.15,.75,.46,.72,.72),
              'Face':(1.8,.23,.022,.40,.275,.50,.59)}
    for n,(key,value) in enumerate(zip(('Strength','Indirect','Threshold','Glint','Limit','MixBand','MixFill'),defaults[group])):
        inputs[key]=val('AO_'+key,value,-4100,-321+n*159)
    ctrl=m.hlsl(group+' | AO comparison',(base/'AO/Occlusion.ush').read_text(encoding='utf-8'),inputs,-3650,-577,4)
    red=node('ComponentMask',-902,1381,r=True,g=False,b=False,a=False)
    wire(ctrl,red)
    return ctrl,red
def control(part):
    name=part+'Field'
    path=D+'/'+name
    if not A.does_asset_exist(path):
        fp=base/'DrakeMaps'/part/(name+'.png')
        assert fp.is_file(),fp
        task=p(u.AssetImportTask(),filename=str(fp),destination_path=D,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([task])
    t=tex(path)
    p(t,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
        mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,never_stream=True,compression_no_alpha=False)
    A.save_loaded_asset(t,False)
    sm=sample('OpticalField',t,-3710,1450,lin)
    a=node('ComponentMask',-3200,1540,r=False,g=False,b=False,a=True)
    wire(sm,a,'','RGBA')
    mode=flag('DrakeReview',7,-3110,1930)
    cavity=m.hlsl('Cavity | near-field occlusion','return SwitchAO>3.5 ? 0. : saturate((1.-Map.r)*Amount);',dict(Map=sm,SwitchAO=flag('CompareAO',5,-3280,2140),Amount=val('CavityGain',.91,-3320,2360)),-2600,1680,1)
    return sm,a,mode,cavity
def finish_surface(rgh,specular):
    out(rgh,'ROUGHNESS')
    out(val('Specular',specular,-384,-741),'SPECULAR')
    out(val('Metallic',.01,-396,-922),'METALLIC')
    assert u.AsterTools.wire_zero(m.mat,node('Constant',-328,540,r=0.))
def module(name):
    return (base/'DrakeMaps'/(name+'.ush')).read_text(encoding='utf-8')
def hair():
    flowtex=tex('/Game/Hair04/HairFlow')
    caster=A.load_asset('/Game/Face03/BangCaster')
    new('M_EmberHorn')
    p(m.mat,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.5)
    field=sample('FlowAtlas',flowtex,-3110,327,lin)
    alpha=node('ComponentMask',-2540,425,r=False,g=False,b=False,a=True)
    wire(field,alpha,'','RGBA')
    inp=shared('LH_Hair')
    ao,hairAO=occlusion('Hair')
    inp.update(AOControl=ao,Flow=field,HairID=alpha,NormalWS=node('PixelNormalWS',-3100,743),Pos=node('WorldPosition',-3090,891),
        AxisR=m.vec('HeadRight',(0,-1,0),-3100,-38,use_custom_primitive_data=True,primitive_data_index=20),
        Center=m.vec('HeadCenter',(0,0,140.475),-3100,1146,use_custom_primitive_data=True,primitive_data_index=0),
        NoGlint=flag('NoGlint',29,-2540,734))
    sliders(inp,dict(HeadSize=12.,Rounding=.71,Border=.135,Feather=.138,PaintLift=.36,Tips=.83,
        RingLevel=.555,RingWidth=.083,Gloss=1.00,Rim=1.,Lines=.96))
    pack=m.hlsl('Silk | crown and strand lights',(base/'AO/SilkAO.ush').read_text(encoding='utf-8'),inp,-1510,-759,4)
    color=swizzle(pack,False,-1050,-705)
    key=swizzle(pack,True,-1090,-466)
    data,marker,mode,cv=control('Horn')
    uv=node('TextureCoordinate',-3240,1170)
    horn=m.hlsl('Isolate keratin from hair and ribbons',"""float2 p=UV0*4096.;
    return Hair<.5 && Mask>.5 && p.y>2057. && p.y<2721. && ((p.x>324.&&p.x<621.)||(p.x>639.&&p.x<936.))?1.:0.;""",dict(UV0=uv,Hair=alpha,Mask=marker),-2560,1210,1)
    polished=m.hlsl('Keratin | ridge and growth grain',module('Horn'),dict(SilkColor=color,BaseRough=val('Roughness',.49,-1300,1290),
        UV0=uv,NormalWS=inp['NormalWS'],CameraRay=inp['CameraRay'],SunDir=inp['SunDir'],Field=data,Mode=mode,Horn=horn,
        Cavity=cv,Detail=val('HornGrain',.96,-1750,1880)),-839,-1578,4)
    pigment=swizzle(polished,False,-512,-1345)
    out(pigment,'BASE_COLOR')
    finish_surface(swizzle(polished,True,-702,-880),.35)
    out(m.hlsl('Horn AO','return Horn>.5?1.-Cavity*.44:HairValue;',dict(Horn=horn,HairValue=hairAO,Cavity=cv),-751,1570,1),'AMBIENT_OCCLUSION')
    glow=m.hlsl('Silk and keratin fill',
        'float3 c=Color; float boost=saturate((c.g-.46)*2.); return c*(Horn>.5?HornFill:(Hair<.5?.07:Fill+boost*Shine));',
        dict(Color=pigment,Hair=alpha,Horn=horn,HornFill=val('HornFill',.055,-1322,1060),Fill=val('ArtFill',.124,-999,-283),Shine=val('Bloom',.091,-993,-104)),-590,-280)
    out(glow,'EMISSIVE_COLOR')
    tag=m.hlsl('Horn chord | tip transmission',"""float t=smoothstep(Start,End,Flow.r)*saturate(Flow.b)*Strength;
float3 tag=Hair<.5 ? float3(173./255.,81./255.,.94) : float3(197./255.,(32.+191.*saturate(Key))/255.,saturate(t));
if(Horn>.5)
{
    float mm=Field.g*45.;
    float tap=smoothstep(.46,.87,Field.b)*(1.-smoothstep(4.,28.,mm));
    float transmit=Mode==2.?0.:(Mode==3.?.43:tap)*TipGain;
    tag=float3(Mode==4.?239.:238.,90.+min(70.,round(1.5*(1.27*mm+2.1))),255.*saturate(transmit))/255.;
}
return Skip>.5 ? float3(0.,0.,0.) : tag*tag;""",
        dict(Hair=alpha,Key=key,Flow=field,Skip=flag("OverrideOff",24,-1480,249),Horn=horn,Field=data,Mode=mode,
             TipGain=val('TipGain',1.11,-1560,1650),Start=val('VeilStart',.36,-1310,520),End=val('VeilEnd',.97,-1310,690),
             Strength=val('Veil',1.,-1310,857)),-682,180)
    out(tag,'SUBSURFACE_COLOR')
    mask=sample('FringeSections',caster,-1460,1100,gray)
    carve=m.hlsl('Shadow pass only','return GetShadowReplaceState() ? (1.-Coverage.r) : 1.;',dict(Coverage=mask),-702,891,1)
    out(carve,'OPACITY_MASK')
    return m.instance('EmberHorn',m.finish(),{},folder=D)
def wing():
    new('M_SunsetWing')
    p(m.mat,blend_mode=u.BlendMode.BLEND_OPAQUE)
    data,mask,mode,cv=control('Wing')
    uv=node('TextureCoordinate',-3110,180)
    # Read precisely classified data at normal viewing distances. The
    # coordinate bounds protect the three classes when deep mips mix alpha.
    region=m.hlsl('Membrane, rib or hook',"""float2 p=UV0*4096.;
    float id=clamp(round(Mask*255./64.),1.,3.);
    float expected=p.x<2272.?1.:((p.x>3420.&&p.y>2508.)||(p.x>2716.&&p.y>2892.)?3.:2.);
    return (id!=expected)?expected:id;""",dict(UV0=uv,Mask=mask),-2495,-590,1)
    pack=m.hlsl('Drake | folded silk and ruby spars',module('Wing'),dict(Atlas=sample('Paint',m.txt('LD_Wings'),-2920,-1240),
        Kind=region,UV0=uv,Field=data,Cavity=cv,Mode=mode,Detail=val('Veins',1.,-2140,210),NormalWS=node('PixelNormalWS',-2480,-236),
        CameraRay=node('CameraVectorWS',-2510,15),SunDir=node('SkyAtmosphereLightDirection',-2480,228)),-1740,-915,4)
    color=swizzle(pack,False,-960,-911)
    out(color,'BASE_COLOR')
    finish_surface(swizzle(pack,True,-910,-613),.35)
    out(m.hlsl('Wing AO','return 1.-Cavity*(Kind==1.?.31:.54);',dict(Kind=region,Cavity=cv),-623,884,1),'AMBIENT_OCCLUSION')
    out(m.hlsl('Pigment fill','return Base*(Kind==1.?ClothFill:.055);',dict(Base=color,Kind=region,ClothFill=val('WingFill',.069,-1550,295)),-604,-384),'EMISSIVE_COLOR')
    tag=m.hlsl('Drake | optical path',"""float mm=clamp(Field.g*3.,1.,2.40);
float absorb=max(mm-1.22,0.);
float gate=lerp(.036,1.,pow(saturate(Field.b),1.23));
float u=UV0.x*4096.,v=UV0.y*4096.;
float4 rect=u<630.?float4(10,10,610,4076):(u<1264.?float4(640,10,614,4076):
        (v<2900.?float4(1274,10,988,2880):float4(1274,2910,988,1176)));
float2 panel=saturate((UV0*4096.-rect.xy)/rect.zw);
float s=panel.x,t=1.-abs(2.*panel.y-1.);
float curved=s+.028*sin(t*6.2+6.*s)+.015*sin(t*11.+s*17.);
float phase=curved*7.+.075*sin(curved*40.);
float footprint=clamp(fwidth(phase),.004,.18);
float fiber=1.-smoothstep(.005,.018+footprint*.65,abs(frac(phase+.5)-.5));
float taper=smoothstep(.11,.48,t)*(1.-smoothstep(.71,1.,t));
float fine=Mode==5.?0.:VeinGain;
float modulation=.053*sin(curved*27.+1.6*sin(t*4.))+.037*cos(11.*s-3.*t)-.28*fiber*(1.-smoothstep(.025,.137,footprint));
float clear=gate*(.045+.955*exp2(-Density*absorb))*(1.+fine*taper*modulation);
float passWeight=(Mode==2.?0.:(Mode==3.?.52:clear))*Gain;
float3 data=float3(238.,Kind==2.?172.:191.,255.*(1.-Cavity));
if(Kind==1.)data=float3(Mode==4.?239.:238.,10.+round(20.*mm),saturate(passWeight)*255.);
data/=255.;
return Skip>.5?0.xxx:data*data;""",dict(Mode=mode,Kind=region,Field=data,Cavity=cv,UV0=uv,VeinGain=val('VeinTransmission',.98,-1380,1340),Density=val('Density',3.67,-1610,956),
        Gain=val('Transmission',1.03,-1670,750),Skip=flag('OverrideOff',24,-1700,540)),-720,80)
    out(tag,'SUBSURFACE_COLOR')
    return m.instance('SunsetWing',m.finish(),{},folder=D)
mats={'LH_Hair':hair(),'LD_Wings':wing()}
mesh=tex('/Game/Laseta/Laseta_A')
slots=mesh.get_editor_property('materials')
changed=[]
for i,slot in enumerate(slots):
    name=str(slot.get_editor_property('material_slot_name'))
    if name in mats:
        slot.set_editor_property('material_interface',mats[name])
        slots[i]=slot
        changed.append(name)
assert sorted(changed)==sorted(mats),changed
mesh.set_editor_property('materials',slots)
assert A.save_loaded_asset(mesh,False)
u.log('ASTER_DRAKE_READY '+str(changed))
