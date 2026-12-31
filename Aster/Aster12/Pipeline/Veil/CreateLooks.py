"""Build the private Aster Veil material family. Plain has no wet or second-layer inputs."""
from pathlib import Path
import unreal as u, sys, json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent))
import materials as m
A,M,p=m.A,m.M,m.prop
D='/Game/Veil/Looks'
args=u.SystemLibrary.get_command_line()
if not A.does_directory_exist(D):A.make_directory(D)
def load(n):
    o=A.load_asset(n)
    assert o,n
    return o
def getmap(f,linear=False):
    key='/Game/Veil/Maps/'+f.stem
    if '-ReimportVeil' in args or not A.does_asset_exist(key):
        task=p(u.AssetImportTask(),filename=str(f),destination_path='/Game/Veil/Maps',automated=True,replace_existing=True,save=True)
        m.tools.import_asset_tasks([task])
        tex=load(key)
        p(tex,srgb=not linear,never_stream=True,compression_settings=u.TextureCompressionSettings.TC_BC7,
          address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
        assert A.save_loaded_asset(tex,False)
    return load(key)
T={f.stem[4:]:getmap(f) for f in sorted((root/'Color').glob('T_V_*.png'))}
field,lining=[getmap(root/(n+'.png'),True) for n in ['T_VeilField','T_VeilLining']]
under_col=getmap(root/'T_VeilUnderColor.png',False)
under_dat=getmap(root/'T_VeilUnderData.png',True)
def openmat(n,unlit=False):
    m.mat=m.asset('M_V_'+n,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_UNLIT if unlit else u.MaterialShadingModel.MSM_CLOTH,
      blend_mode=u.BlendMode.BLEND_MASKED,two_sided=True,opacity_mask_clip_value=.38,used_with_skeletal_mesh=True,used_with_morph_targets=True)
def s(k,v,y,x=-3700):return m.scalar(k,v,x,y,group='Veil')
def h(title,code,pins,x,y,size=3):return m.hlsl(title,code,pins,x,y,size)
def sample(key,tex,y):return m.node('TextureSampleParameter2D',-4300,y,parameter_name=key,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
def obj(key,tex,y):return m.node('TextureObjectParameter',-4370,y,parameter_name=key,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
def packout(src):
    for alpha,name in [(False,'BASE_COLOR'),(True,'ROUGHNESS')]:
        mask=m.node('ComponentMask',-530,50 if alpha else -170,r=not alpha,g=not alpha,b=not alpha,a=alpha)
        m.wire(src,mask);m.out(mask,name)
def ink(code,pins):
    line=h('Aster | stroke and eyes',code,pins,-690,670,1)
    assert u.AsterTools.wire_zero(m.mat,line)
def inst(name,master,scalars={},colors={},textures={}):
    o=m.instance('V_'+name,master,scalars,colors,textures,folder=D)
    assert o
    return o
def save(name):
    parent=m.finish()
    u.log('VEIL_MASTER '+parent.get_path_name())
    return parent
def read(n):return (root/(n+'.ush')).read_text('utf8')
def outalpha(t,threshold=None):
    if threshold is None:m.out(t,'OPACITY_MASK','A')
    else:
        x=m.node('Multiply',-2050,-1490);m.wire(t,x,'A','A');m.wire(threshold,x,'B');m.out(x,'OPACITY_MASK')
def body():
    openmat('Costume')
    paint=sample('Paint',T['Face'],-2100)
    mask=sample('Coverage',T['Face'],-1580)
    role=s('Part',0,-1050)
    kind=s('EyeID',0,-880)
    n=m.node('PixelNormalWS',-3900,210)
    sun=m.node('SkyAtmosphereLightDirection',-3600,510)
    vec=lambda k,i,v,y:m.vec(k,v,-4100,y,use_custom_primitive_data=True,primitive_data_index=i)
    front=vec('Forward',16,(1.,0.,0.),710);right=vec('Side',20,(0.,-1.,0.),1030)
    hd=vec('Center',0,(0.,0.,143.),1360)
    pos=m.node('WorldPosition',-4100,1740)
    clip=m.node('Multiply',-1320,-1540)
    m.wire(mask,clip,'A','A');m.wire(h('Caster and coverage','return Gain*(GetShadowReplaceState()?1.-Skip:1.);',dict(Gain=s('Gain',1.,-1640),Skip=s('SkipShadow',0,-1840)),-2110,-1860,1),clip,'B')
    m.out(clip,'OPACITY_MASK')
    pnt=h('Palette and cloth response',read('Costume'),dict(Atlas=paint,Part=role,EyeID=kind,Ns=n,Ray=m.node('CameraVectorWS',-3850,0),L=sun),-1600,-929,4)
    packout(pnt)
    tag=h('Aster receiver',read('Receiver'),dict(Part=role,Ns=n,L=sun,Fwd=front,Rgt=right,Center=hd,PositionWS=pos),-1580,344)
    m.out(tag,'SUBSURFACE_COLOR')
    ink('return -1.-(EyeID>.5?(24.+EyeID)/31.:saturate(Ink));',dict(EyeID=kind,Ink=s('Stroke',.38,2170)))
    m.out(s('Dielectric',.19,2420),'SPECULAR')
    parent=save('Costume')
    roles={'Mouth':(1,0,0),'Iris':(1,2,0),'Highlight':(1,4,0),'Face':(0,0,.33),'White':(1,1,0),
           'Brow':(1,0,0),'Eyeline':(1,0,0),'BodyOld':(3,0,.31),'BodyNew':(3,0,.31),'Shoes':(5,0,.46),
           'Tie':(4,0,.395),'Bottoms':(4,0,.41),**{'Hair'+str(i):(2,0,.39) for i in range(1,5)}}
    for k,(r,e,w) in roles.items():
        tex=T[k]
        inst(k,parent,dict(Part=r,EyeID=e,Stroke=w,SkipShadow=float(r in [0,1,2]),Gain=1.85 if r==1 else 1.,Dielectric=.06 if r in (0,1) else .19),textures={'Paint':tex,'Coverage':T['BodyOld'] if k=='BodyNew' else tex})
    openmat('Proxy',True)
    p_tex=sample('Paint',T['BodyNew'],-600)
    is_skirt=s('IsSkirt',0,-180)
    rest_xz=m.node('TextureCoordinate',-1300,120,coordinate_index=1)
    proxy_mask=h('Inner body mask','''float x=(RestXZ.x-.5)*200.;
float z=(1.-RestXZ.y)*200.;
float keepBody=step(abs(x),54.5)*step(65.,z)*step(z,134.5);
return lerp(keepBody,1.,step(.5,IsSkirt))*PaintA;''',dict(RestXZ=rest_xz,IsSkirt=is_skirt),-680,140,1)
    proxy_mask.set_editor_property('inputs',list(proxy_mask.get_editor_property('inputs'))+[p(u.CustomInput(),input_name='PaintA')])
    m.wire(p_tex,proxy_mask,'PaintA','A')
    m.out(proxy_mask,'OPACITY_MASK')
    proxy_col=h('True inner color','''float3 c=max(0.xxx,Paint.rgb);
float braW=smoothstep(.03,.14,c.b-c.r)*smoothstep(.25,.55,c.b);
float3 skinC=c*float3(1.03,.90,.84);
float3 braC=pow(max(c,.001),float3(1.38,1.18,1.05))*float3(.70,.87,1.02);
float3 bodyOut=lerp(skinC,braC,braW);
float3 skirtOut=c*float3(.82,.84,.96);
return max(lerp(bodyOut,skirtOut,step(.5,IsSkirt)),float3(.008,.008,.008))*ResolvedView.OneOverPreExposure;''',dict(Paint=p_tex,IsSkirt=is_skirt),-680,-260)
    m.out(proxy_col,'EMISSIVE_COLOR')
    proxy=save('Proxy')
    inst('Liner',proxy,dict(IsSkirt=0.),textures={'Paint':T['BodyNew']})
    inst('SkirtID',proxy,dict(IsSkirt=1.),textures={'Paint':T['Bottoms']})
def shirt(name,mode):
    openmat(name)
    paint=sample('Paint',T['Tops'],-1310)
    outalpha(paint,s('MaskGain',.76,-955))
    uv=m.node('TextureCoordinate',-4050,-280)
    common=dict(UV0=uv,BaseTex=paint)
    if mode:
        common.update(Field=obj('FabricField',field,0),Lining=obj('BackingMap',lining,285),Water=obj('Moisture',lining,560),
                       Ns=m.node('PixelNormalWS',-3940,885),Ray=m.node('CameraVectorWS',-3940,1150),
                       SunDir=m.node('SkyAtmosphereLightDirection',-3840,1410))
        for i,(k,v) in enumerate([('DryTransfer',.37),('ThroughLight',.78),('PanelContrast',1.),('WetTransfer',.43),('AbsorbTint',.68),('VisibleSun',1.),('FilmLevel',1.),
                                  ('FilmGloss',.78),('Droplet',.68),('DepthRange',4.6),('FieldReady',0.),('DebugVeil',0.)]):
            common[k]=s(k,v,1640+170*i)
        for i,(k,c) in enumerate([('WetMix',(1,1,1)),('ZoneWet',(0,0,0)),('SleeveWet',(0,0,0)),
                                    ('UnderTint',(.20,.63,.76)),('BorderTint',(.082,.082,.19))]):
            common[k]=m.vec(k,c,-3980,3510+i*320)
        if mode==2:
            common['OuterDepth']=m.node('PixelDepth',-4270,5690)
            common['InnerPass']=obj('InnerBuffer',field,5290)
            common['InnerReady']=s('InnerReady',0.,5530)
    code=read('BaseFabric')
    if mode:
        legacy_layer='''float2 sampleV=saturate((Parameters.SvPosition.xy-View.ViewRectMin.xy)*View.ViewSizeAndInvSize.zw);
sampleV.y=saturate(.5+(sampleV.y-.5)*(1.6*View.ViewSizeAndInvSize.y*View.ViewSizeAndInvSize.z));
float2 measuredV=0.;
BRANCH if(InnerReady>.5){
  float4 pr=Texture2DSampleLevel(InnerPass,InnerPassSampler,sampleV,0.);
  float distV=pr.a-OuterDepth;
  float ok=step(.004,max(pr.r,max(pr.g,pr.b)))*step(.05,distV)*(1.-smoothstep(.74,max(1.,DepthRange),distV*max(.33,nvV)));
  float isSk=step(max(pr.r,pr.g),.25)*step(.01,pr.b);
  measuredV=float2(1.-isSk,isSk)*ok;
}
sourceV=measuredV*float2(.37+.14*backingV.r,.89);
if(DebugVeil>1.5)return float4(float3(measuredV.y,measuredV.x,0.),.76);'''
        code+='\n'+read('Veil').replace('/*TRANSFER*/',legacy_layer if mode==2 else '')
    else:code+='\nreturn float4(dryBase,roughV);'
    shade=h('Weave | '+name,code,common,-1950,-560,4)
    packout(shade)
    tagcode='float3 q=float3(226.,122.,248.)/255.;return q*q;'
    taginputs=dict(UV0=uv)
    if mode:
        tagcode='''float4 bank=Texture2DSample(Field,FieldSampler,UV0);
float amount=saturate(bank.g*Transmission*SunAccess);
float3 q=float3(226.,122.,239.+round(8.*amount))/255.;return q*q;'''
        taginputs.update(Field=common['Field'],Transmission=common['ThroughLight'],SunAccess=common['VisibleSun'])
    m.out(h('Single cel receiver',tagcode,taginputs,-1950,1045),'SUBSURFACE_COLOR')
    m.out(s('Specular',.253,960,-990),'SPECULAR')
    ink('return -1.-saturate(Width);',dict(Width=s('InkWidth',.366,1560,-1480)))
    parent=save(name)
    inst(name,parent)
if '-OnlyShirt' not in args:body()
for index,key in enumerate(('Plain','Single','Double')):shirt(key,index)
if '-OnlyShirt' not in args:
    for name in ('VOld','VNew','VLining'):
        mesh=load('/Game/Veil/'+name+'/'+name)
        slots=mesh.get_editor_property('materials')
        for i,slot in enumerate(slots):
            k=str(slot.get_editor_property('material_slot_name'))
            if name=='VLining':k='SkirtID' if k=='Bottoms' else 'Liner'
            elif k=='Body':k='BodyOld' if name=='VOld' else 'BodyNew'
            elif k=='Tops':k='Plain'
            slot.set_editor_property('material_interface',load(D+'/MI_V_'+k));slots[i]=slot
        mesh.set_editor_property('materials',slots)
        assert A.save_loaded_asset(mesh,False)
def buildpost():
    old='/Game/Bloom/Weave/'
    dst='/Game/Veil/Post/'
    if not A.does_directory_exist(dst):A.make_directory(dst)
    def clone(x):return load(dst+x) if A.does_asset_exist(dst+x) else A.duplicate_asset(old+x,dst+x)
    def output(x):return M.get_material_property_input_node(x,u.MaterialProperty.MP_EMISSIVE_COLOR)
    parent=clone('M_BloomInk')
    mi=clone('MI_BloomInk')
    node=output(parent)
    code=output(load(old+'M_BloomInk')).get_editor_property('code').replace(chr(13),'')
    anchor='float litPlane=0.;'
    assert code.count(anchor)==1
    node.set_editor_property('code',code.replace(anchor,read('VeilLight')+chr(10)+anchor))
    M.recompile_material(parent)
    assert A.save_loaded_asset(parent,False)
    M.set_material_instance_parent(mi,parent)
    M.update_material_instance(mi)
    assert A.save_loaded_asset(mi,False)
    assert M.get_material_instance_texture_parameter_value(mi,'CrowdBank')
    u.log('VEIL_POST_OK')
buildpost()
u.log('VEIL_MATERIAL_OK')
