"""Build three isolated material parents from the 0.5 palette. Keep all other slots."""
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
D='/Game/AO051'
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
    path=D+'/'+name
    if not A.does_asset_exist(path):
        fp=base/'AO'/('Hair' if group=='Hair' else 'Skin')/(name+'.png')
        assert fp.is_file(),fp
        task=p(u.AssetImportTask(),filename=str(fp),destination_path=D,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([task])
    t=tex(path)
    p(t,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE,
      address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
      mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,filter=u.TextureFilter.TF_DEFAULT)
    A.save_loaded_asset(t,False)
    inputs=dict(Map=sample('SelfAO',t,-4100,-950,gray),SwitchAO=flag('CompareAO',5,-4100,-512))
    defaults={'Hair':(1.,.62,.39,.95,.62,.77,.72),
              'Body':(3.2,.46,.15,.75,.46,.72,.72),
              'Face':(1.8,.23,.022,.40,.275,.50,.59)}
    for n,(key,value) in enumerate(zip(('Strength','Indirect','Threshold','Glint','Limit','MixBand','MixFill'),defaults[group])):
        inputs[key]=val('AO_'+key,value,-4100,-321+n*159)
    ctrl=m.hlsl(group+' | AO comparison',(base/'AO/Occlusion.ush').read_text(encoding='utf-8'),inputs,-3650,-577,4)
    red=node('ComponentMask',-902,1381,r=True,g=False,b=False,a=False)
    wire(ctrl,red)
    out(red,'AMBIENT_OCCLUSION')
    return ctrl
def hair():
    flowtex=tex('/Game/Hair04/HairFlow')
    caster=A.load_asset('/Game/Face03/BangCaster')
    new('M_AO_Silk')
    p(m.mat,blend_mode=u.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.5)
    field=sample('FlowAtlas',flowtex,-3110,327,lin)
    alpha=node('ComponentMask',-2540,425,r=False,g=False,b=False,a=True)
    wire(field,alpha,'','RGBA')
    inp=shared('LH_Hair')
    inp.update(AOControl=occlusion('Hair'),Flow=field,HairID=alpha,NormalWS=node('PixelNormalWS',-3100,743),Pos=node('WorldPosition',-3090,891),
        AxisR=m.vec('HeadRight',(0,-1,0),-3100,-38,use_custom_primitive_data=True,primitive_data_index=20),
        Center=m.vec('HeadCenter',(0,0,140.475),-3100,1146,use_custom_primitive_data=True,primitive_data_index=0),
        NoGlint=flag('NoGlint',29,-2540,734))
    sliders(inp,dict(HeadSize=12.,Rounding=.71,Border=.135,Feather=.138,PaintLift=.36,Tips=.83,
        RingLevel=.555,RingWidth=.083,Gloss=1.00,Rim=1.,Lines=.96))
    pack=m.hlsl('Silk | crown and strand lights',(base/'AO/SilkAO.ush').read_text(encoding='utf-8'),inp,-1510,-759,4)
    color=swizzle(pack,False,-1050,-705)
    key=swizzle(pack,True,-1090,-466)
    out(color,'BASE_COLOR')
    glow=m.hlsl('Silk | ambient wash',
      'float3 c=Color; float boost=saturate((c.g-.46)*2.); return c*(Hair<.5?.07:Fill+boost*Shine);',
      dict(Color=color,Hair=alpha,Fill=val('ArtFill',.124,-999,-283),Shine=val('Bloom',.091,-993,-104)),-590,-280)
    out(glow,'EMISSIVE_COLOR')
    tag=m.hlsl('Hair | custom data',"""float t=smoothstep(Start,End,Flow.r)*saturate(Flow.b)*Strength;
float3 tag=Hair<.5 ? float3(173./255.,81./255.,.94) : float3(197./255.,(32.+191.*saturate(Key))/255.,saturate(t));
return Skip>.5 ? float3(0.,0.,0.) : tag*tag;""",
        dict(Hair=alpha,Key=key,Flow=field,Skip=flag("OverrideOff",24,-1480,249),
             Start=val('VeilStart',.36,-1310,520),End=val('VeilEnd',.97,-1310,690),
             Strength=val('Veil',1.,-1310,857)),-682,180)
    out(tag,'SUBSURFACE_COLOR')
    mask=sample('FringeSections',caster,-1460,1100,gray)
    carve=m.hlsl('Shadow pass only','return GetShadowReplaceState() ? (1.-Coverage.r) : 1.;',dict(Coverage=mask),-702,891,1)
    out(carve,'OPACITY_MASK')
    base_params(.49,.35,.01)
    return m.instance('AO_Silk',m.finish(),{},folder=D)
def mark(role,ctrl,old=False):
    sig=173 if old else 185
    tag=m.hlsl("Paint | portrait group",f'''float3 tag=float3({sig}./255.,{19+31*role}./255.,saturate(Value));
return Skip>.5 ? float3(0.,0.,0.) : tag*tag;''',dict(Value=ctrl,Skip=flag("OverrideOff",24,-905,650)),-490,295)
    out(tag,'SUBSURFACE_COLOR')
def petal():
    new('M_AO_Petal')
    field=tex('/Game/Face03/LS_Bangs03_SDF')
    inp=dict(AOControl=occlusion("Face"),Atlas=sample('Paint',m.txt('LS_Face'),-2430,-780),
        UV0=node('TextureCoordinate',-2400,-405),
        AxisF=m.vec('HeadFront',(1,0,0),-2380,-227,use_custom_primitive_data=True,primitive_data_index=16),
        AxisR=m.vec('HeadRight',(0,-1,0),-2380,30,use_custom_primitive_data=True,primitive_data_index=20),
        SunDir=node('SkyAtmosphereLightDirection',-2390,335),CameraRay=node('CameraVectorWS',-2380,515))
    gray=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
    inp.update(NormalWS=node("PixelNormalWS",-2380,671),
        SdfTex=sample('DistanceField',m.txt('LS_FaceSDF_16bit'),-2160,880,gray,True),
        SkinArea=sample('SkinMask',m.txt('LS_FaceMask'),-2120,1250,gray),
        Bangs=sample('FringeField',field,-1740,1080,u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,True),
        FringeOff=flag('FringeOff',26,-1720,1610),SdfOff=flag('SdfOff',25,-1710,1800),
        FringeTint=m.vec('CastTint',(.748,.45,.604),-1740,2000))
    sliders=dict(FringeDepth=.80,FringeHeight=.0045,FringeSoftness=.081,LiftBaked=.82,Rose=.89,Highlights=1.,Strokes=.93,Waterline=.75,UseSDF=1.,LightBias=-.004,Feather=.014)
    code='AO/PetalAO.ush'
    for i,(k,f) in enumerate(sliders.items()):inp[k]=val(k,f,-1790+(i//8)*314,-690+(i%8)*182)
    inp['FringeShadowDepth']=val('FringeShadowDepth',1.15,-1476,1900,slider_min=1.,slider_max=1.25)
    pack=m.hlsl("Petal | skin and AO",(base/code).read_text(encoding='utf-8'),inp,-1340,-545,4)
    paint=swizzle(pack,False,-873,-595)
    alpha=swizzle(pack,True,-889,127)
    out(paint,'BASE_COLOR')
    emit=node('Multiply',-370,-128)
    wire(paint,emit,'A');wire(val('ArtFill',.224,-886,-184),emit,'B')
    out(emit,'EMISSIVE_COLOR')
    mark(0,alpha)
    base_params(.79,.11)
    return m.instance('AO_Petal',m.finish(),{},folder=D)
def body():
    m.mat=m.asset('M_AO_BlossomSkin',u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    m.prop(m.mat,shading_model=u.MaterialShadingModel.MSM_CLOTH,two_sided=False,
        used_with_skeletal_mesh=True,used_with_morph_targets=True,blend_mode=u.BlendMode.BLEND_OPAQUE)
    uv=m.node('TextureCoordinate',-2320,-750)
    skip=m.scalar('OverrideOff',0,-1200,980,use_custom_primitive_data=True,primitive_data_index=24)
    params=dict(UV0=uv,DetailOff=m.scalar('DetailOff',0,-2240,-502,use_custom_primitive_data=True,primitive_data_index=4),
        Tint=m.vec('Tint',(1.,.733,.655),-2240,-228))
    for idx,(name,value) in enumerate(dict(Rose=1.08,Sheen=.84,Details=1.,Lines=.90).items()):
        params[name]=m.scalar(name,value,-2230,35+idx*163)
    pack=m.hlsl('Skin | neutral pigment and joint warmth',(base/'BlossomSkin.ush').read_text(encoding='utf-8'),params,-1770,-512,4)
    def take(a,y):
        sw=m.node('ComponentMask',-1350,y,r=not a,g=not a,b=not a,a=a)
        m.wire(pack,sw)
        return sw
    color=take(False,-513)
    sheen=take(True,49)
    m.out(color,'BASE_COLOR')
    tag=m.hlsl('Skin | dynamic lighting controls',"""float region=step(.26,abs(UV0.x-.5));
    float neck=lerp(smoothstep(.010,.056,UV0.y),1.,region);
    float bias=round(clamp((BreakPoint+AOControl.y*step(.999,neck))*neck*50.,0.,11.));
    float band=round(clamp((lerp(.085,Softness,neck)-.055)*100.,0.,15.));
    float3 data=float3(209./255.,(32.+16.*bias+band)/255.,saturate(Sheen*AOControl.z));
    float limit=round(31.*AOControl.w);
    if(limit<31.)
    {
        data.r=210./255.;
        data.b=(8.*limit+round(7.*saturate(Sheen)))/255.;
    }
    return Skip>.5 ? 0.xxx : data*data;""",
        dict(AOControl=occlusion('Body'),UV0=uv,Skip=skip,Sheen=sheen,BreakPoint=m.scalar('BreakPoint',.12,-1200,404),
            Softness=m.scalar('Softness',.135,-1200,595)),-710,170)
    m.out(tag,'SUBSURFACE_COLOR')
    glow=m.hlsl('Skin | neck match',"""float body=lerp(smoothstep(.010,.056,UV0.y),1.,step(.26,abs(UV0.x-.5)));
    return Pigment*lerp(.224,ArtFill,body);""",dict(UV0=uv,Pigment=color,ArtFill=m.scalar('ArtFill',.187,-1265,-281)),-717,-268)
    m.out(glow,'EMISSIVE_COLOR')
    for i,(k,v) in enumerate([('Roughness',.79),('Specular',.11),('Metallic',0.)]):
        m.out(m.scalar(k,v,-380,-818+i*151),k.upper())
    assert u.AsterTools.wire_zero(m.mat,m.node('Constant',-325,580,r=0.))
    parent=m.finish()
    return m.instance('AO_BlossomSkin',parent,{},folder=D)
mats={'LH_Hair':hair(),'LS_Face':petal(),'LS_Skin':body()}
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
u.log('ASTER_AO_READY '+str(changed))
