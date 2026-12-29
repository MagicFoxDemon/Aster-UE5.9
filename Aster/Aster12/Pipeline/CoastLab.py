"""Aster 0.11. Build materials before populating the isolated port scene."""
from pathlib import Path
import sys,unreal as u
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base),str(base/'Water')]
import materials as m
A,M,p=m.A,m.M,m.prop
D='/Game/Coast11'
m.mat=None
def load(name):
    obj=A.load_asset(D+'/'+name)
    assert obj,name
    return obj
def source(name):return (base/'Coast'/ (name+'.ush')).read_text(encoding='utf8')
def assets():
    import Sea,Grove
    sea=Sea.build()
    grove=Grove.build()
    return sea,grove
def begin(name):
    m.mat=m.asset('M_'+name,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_DEFAULT_LIT,used_with_instanced_static_meshes=True)
def field(name,here=True):
    folder=D if here else '/Game/Sky10'
    if here and not A.does_asset_exist(folder+'/'+name):
        task=p(u.AssetImportTask(),filename=str(base/'Coast'/(name+'.tga')),destination_path=D,automated=True,replace_existing=False,save=True)
        m.tools.import_asset_tasks([task])
    t=A.load_asset(folder+'/'+name)
    assert t,name
    if here:
        p(t,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,never_stream=True,
            mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,address_x=u.TextureAddress.TA_WRAP,address_y=u.TextureAddress.TA_WRAP)
        A.save_loaded_asset(t,False)
    return t
def tex(name,t,y):
    return m.node('TextureObjectParameter',-3170,y,parameter_name=name,texture=t,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
def pack(expr):
    for i,key in enumerate(('BASE_COLOR','ROUGHNESS')):
        sw=m.node('ComponentMask',-909,-907+i*227,r=not i,g=not i,b=not i,a=bool(i))
        m.wire(expr,sw)
        m.out(sw,key)
def make(name,parent,colors=None,**params):
    return m.instance(name,parent,params,dict(Swatch=colors) if colors else {},folder=D)
def materials():
    a,b=field('Mineral'),field('Grain')
    begin('Facade')
    pos=m.node('WorldPosition',-2800,-992)
    color=m.vec('Swatch',(.4,.48,.52),-2156,-1053)
    normal=m.node('PixelNormalWS',-2800,-745)
    args=dict(Position=pos,Swatch=color,Normal=normal,Mineral=tex('Mineral',a,-466),Grain=tex('Grain',b,-106),
        Style=m.scalar('Kind',0,-1918,-562),Matte=m.scalar('Roughness',.49,-1880,-353))
    result=m.hlsl('Formwork | mineral, boards, salt',source('Facade'),args,-1380,-996,4)
    pack(result)
    m.out(m.scalar('Alloy',.04,-626,-455),'METALLIC')
    m.out(m.scalar('Specular',.361,-608,-271),'SPECULAR')
    glow=m.hlsl('Shop and pier lamps',"""
float power=ConstantGlow+Intensity*Lantern;
float3 tinted=Swatch*(power+Bounce);
return tinted;""",dict(Swatch=color,ConstantGlow=m.scalar('ConstantGlow',0,-1528,392),Intensity=m.scalar('Intensity',0,-1528,606),
     Lantern=m.scalar('Lantern',0,-1528,836),Bounce=m.scalar('Bounce',.006,-1528,1014)),-806,35)
    m.out(glow,'EMISSIVE_COLOR')
    parent=m.finish()
    palette={
     'Wall':((.485,.504,.519),.717,.00,1),'Stone':((.127,.177,.225),.69,.00,2),'Ivory':((.747,.754,.692),.572,.015,0),
     'Salt':((.527,.677,.77),.41,.064,0),'Sand':((.791,.559,.329),.48,.035,0),
     'Indigo':((.019,.049,.097),.358,.276,0),'Teal':((.024,.184,.207),.357,.285,0),
     'Zinc':((.413,.493,.52),.309,.673,0),'Steel':((.094,.134,.167),.353,.575,0),
     'Coral':((.732,.061,.023),.37,.121,0),'Yellow':((.929,.512,.059),.42,.052,0),
     'Wood':((.417,.175,.072),.48,.015,4),'Brick':((.484,.194,.102),.665,.01,3),
     'Lamp':((1.,.736,.439),.28,.04,0),'Beam':((1.,.76,.425),.167,.05,0),'Rubber':((.013,.021,.035),.67,.05,0),
     'Ceramic':((.251,.425,.489),.49,.02,3),'Blue':((.009,.166,.531),.41,.02,0),
     'Mint':((.273,.673,.541),.46,.03,0),'Wine':((.366,.034,.043),.461,.055,0)}
    surfaces={}
    for k,(sw,w,metal,st) in palette.items():
        surfaces[k]=make(k,parent,sw,Roughness=w,Alloy=metal,Kind=st,Intensity=(3.35 if k=='Lamp' else 0.),ConstantGlow=(3.608 if k=='Beam' else 0.))
    begin('SeaGlass')
    args=dict(Position=m.node('WorldPosition',-2520,-900),Normal=m.node('PixelNormalWS',-2380,-650),ViewRay=m.node('CameraVectorWS',-2350,-460),
        Tower=tex('Tower',field('Tower',False),-223),Tint=m.vec('SkyWash',(.92,1.,1.),-2161,-121),
        SolarAxis=m.vec('SolarAxis',(-.26,.726,.646),-2490,230),Advection=m.scalar('Advection',0,-1957,382),
        Lantern=m.scalar('Lantern',0,-1957,586),Occluded=m.scalar('Occluded',0,-1957,771))
    m.out(m.hlsl('Sky glass | cloud, room, blinds',source('Reflection'),args,-1307,-131),'EMISSIVE_COLOR')
    m.out(m.vec('Tint',(.043,.172,.259),-695,-900),'BASE_COLOR')
    m.out(m.scalar('Coating',.151,-723,-682),'ROUGHNESS')
    m.out(m.scalar('Metal',.401,-712,-468),'METALLIC')
    m.out(m.scalar('Specular',.315,-712,-318),'SPECULAR')
    glass=m.finish()
    surfaces['Glass']=make('Glass',glass)
    surfaces['BlueGlass']=m.instance('BlueGlass',glass,{'Coating':.217,'Metal':.36},dict(Tint=(.025,.088,.173),SkyWash=(.57,.72,.819)),folder=D)
    begin('Street')
    args=dict(Position=m.node('WorldPosition',-2680,-849),Swatch=m.vec('Swatch',(.106,.113,.141),-2290,-1000),
        Mineral=tex('Mineral',a,-556),Grain=tex('Grain',b,-105),Style=m.scalar('Kind',0,-2020,-475),Matte=m.scalar('Roughness',.657,-2030,-212))
    args['Wetness']=m.scalar('Wetness',1.,-2020,112)
    result=m.hlsl('Road | shallow rain and aggregate',source('Pavement'),args,-1508,-784,4)
    pack(result)
    m.out(m.scalar('Specular',.375,-712,-347),'SPECULAR')
    detail=dict(Position=args['Position'],Grain=args['Grain'],Surface=result,Micro=m.scalar('Relief',1,-1390,1072))
    m.out(m.hlsl('Texture slope | preserve puddle reflections',"""
float2 uv=Position.xy/185.;
float2 n=Texture2DSample(Grain,GrainSampler,uv-float2(-23000.,0.)/185.).rg*2.-1.;
float detail=smoothstep(.12,.68,Surface.a);
return normalize(float3(n*lerp(.009,.146,detail)*Micro,1.));""",detail,-703,222),'NORMAL')
    m.out(m.hlsl('Local contact | hero and road',"""
float2 d=Position.xy-Anchor.xy;
float nearShoe=exp2(-pow(abs(d.x-2.)/15.,2.)-pow(abs(abs(d.y)-10.)/6.,2.));
return 1.-.72*nearShoe;""",dict(Position=args['Position'],Anchor=m.vec('Anchor',(-22780.,0.,-1500.),-1452,703)),-664,535,1),'AMBIENT_OCCLUSION')
    street=m.finish()
    for k,st,c,w in [('Asphalt',0,(.083,.105,.146),.728),('Stripe',1,(.74,.748,.673),.595),('GoldStripe',1,(.898,.473,.057),.632),
                  ('Walk',2,(.469,.475,.445),.625),('Paver',2,(.397,.452,.497),.566)]:
        surfaces[k]=make(k,street,c,Kind=st,Roughness=w,Relief=.65 if st==2 else 1.)
    u.log('COAST_PALETTE '+str(len(surfaces)))
    return surfaces
def install():
    E=u.get_editor_subsystem(u.EditorActorSubsystem)
    L=u.get_editor_subsystem(u.LevelEditorSubsystem)
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_name()!='Terrace':
        assert L.load_level('/Game/Maps/Terrace')
    refresh='CoastRefresh' in u.SystemLibrary.get_command_line()
    if refresh:
        import CoastInk
        CoastInk.post()
        sea,plants=assets()
        surfaces=materials()
    else:
        sea=load('MI_Sea')
        plants={k:(load('SM_Grove'+k),load('MI_Grove'+k)) for k in ('Tree','Bush','Grass')}
        keys='Wall Stone Ivory Salt Sand Indigo Teal Zinc Steel Coral Yellow Wood Brick Lamp Beam Rubber Ceramic Blue Mint Wine Glass BlueGlass Asphalt Stripe GoldStripe Walk Paver'
        surfaces={k:load('MI_'+k) for k in keys.split()}
    count=0
    use={'Lagoon':sea,'Concrete':surfaces['Wall'],'Window':surfaces['Glass'],'Cobalt':surfaces['BlueGlass'],'Porcelain':surfaces['Ivory']}
    for obj in E.get_all_level_actors():
        comp=obj.get_component_by_class(u.StaticMeshComponent)
        if not comp or not comp.get_material(0):continue
        old=comp.get_material(0).get_name()
        if old.startswith('MI_Coast_') and old[9:] in use:
            comp.modify()
            comp.set_material(0,use[old[9:]])
            count+=1
    hero=next(o for o in E.get_all_level_actors() if 'Hero' in [str(t) for t in o.tags])
    hero.modify()
    hero.set_actor_location(u.Vector(-22780,0,-1500),False,True)
    sys.path.insert(0,str(base/'Coast'))
    import Quay
    Quay.build(surfaces,plants)
    u.get_editor_subsystem(u.UnrealEditorSubsystem).set_level_viewport_camera_info(u.Vector(-22244,-1220,-1381),u.Rotator(pitch=5,yaw=88,roll=0))
    E.set_selected_level_actors([])
    assert L.save_current_level()
    u.log('COAST_READY remapped='+str(count)+' pos='+str(hero.get_actor_location()))
if 'MakePalette' in u.SystemLibrary.get_command_line():
    materials()
else:
    install()
