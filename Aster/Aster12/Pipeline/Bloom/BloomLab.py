"""Build an opt-in set. Keep the original mesh slots, actors, level and MIs intact."""
from pathlib import Path
import sys, unreal as u
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
import materials as m
import bloom_shader as bs
A,M=m.A,m.M
D='/Game/Bloom'
p=m.prop
if not A.does_directory_exist(D):
    A.make_directory(D)

def get(path):
    obj=A.load_asset(path)
    assert obj,path
    return obj
def duplicate(key,name):
    return get(D+'/'+name) if A.does_asset_exist(D+'/'+name) else A.duplicate_asset('/Game/'+key,D+'/'+name)
def build(pair,name):
    folder,source=pair.split('/')
    orig=get('/Game/'+folder+'/M_'+source)
    post=duplicate(folder+'/M_'+source,'M_'+name)
    child=duplicate(folder+'/MI_'+source,'MI_'+name)
    assert orig and post and child and post!=orig
    m.mat=post
    M.set_material_instance_parent(child,post)
    return orig,post,child
def custom(parent,label):
    items=[n for n in M.get_material_expressions(parent) if isinstance(n,u.MaterialExpressionCustom)]
    if label:
        items=[n for n in items if n.get_editor_property('description')==label]
    assert len(items)==1,(parent,label,[v.get_editor_property('description') for v in items])
    return items[0]
def add(node,name,value):
    pins=[str(pin.get_editor_property('input_name')) for pin in node.get_editor_property('inputs')]
    if name not in pins:
        M.add_custom_input(node,name)
        m.wire(value(),node,name)
def scalar(node,name,val,x,y,hi=2.):
    add(node,name,lambda:m.scalar(name,val,x,y,slider_min=0.,slider_max=hi,group='Bloom Skin'))
def finish(parent,child,edits,values):
    for node,src in edits:
        node.set_editor_property('code',src)
        inputs=M.get_inputs_for_material_expression(parent,node)
        assert len(inputs)==len(node.get_editor_property('inputs')) and all(inputs)
    M.recompile_material(parent)
    assert A.save_loaded_asset(parent,False)
    for k,v in values.items():
        assert M.set_material_instance_scalar_parameter_value(child,k,v),k
    M.update_material_instance(child)
    assert A.save_loaded_asset(child,False)
    for k,v in values.items():
        assert abs(M.get_material_instance_scalar_parameter_value(child,k)-v)<.0001,k
    u.log('BLOOM_READY '+child.get_name()+' '+str(values))
def original(obj,label):
    return custom(obj,label).get_editor_property('code').replace('\r','')
if '-BloomPostOnly' not in u.SystemLibrary.get_command_line():
    T=D+'/SkinControl'
    if not A.does_asset_exist(T) or '-BloomReimport' in u.SystemLibrary.get_command_line():
        task=p(u.AssetImportTask(),filename=str(here/'SkinControl.png'),automated=True,
               destination_path=D,replace_existing=True,save=True)
        m.tools.import_asset_tasks([task])
    data=get(T)
    p(data,srgb=False,compression_settings=u.TextureCompressionSettings.TC_BC7,compression_no_alpha=False,
      address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
      mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    assert A.save_loaded_asset(data,False)
    assert not data.get_editor_property('srgb') and not data.get_editor_property('compression_no_alpha')
    T=D+'/OutfitTouch'
    if not A.does_asset_exist(T) or '-BloomReimport' in u.SystemLibrary.get_command_line():
        task=p(u.AssetImportTask(),filename=str(here/'OutfitTouch.png'),automated=True,
               destination_path=D,replace_existing=True,save=True)
        m.tools.import_asset_tasks([task])
    pressure=get(T)
    p(pressure,srgb=False,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE,
      address_x=u.TextureAddress.TA_CLAMP,address_y=u.TextureAddress.TA_CLAMP,
      mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    assert A.save_loaded_asset(pressure,False)
    src,body,child=build('AO051/AO_BlossomSkin','BloomSkin')
    col=custom(body,'Skin | neutral pigment and joint warmth')
    lab='Skin | dynamic lighting controls'
    tag=custom(body,lab)
    def control():
        return m.node('TextureSampleParameter2D',-3150,105,texture=data,parameter_name='SkinControl',
          sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    add(col,'ControlMap',control)
    add(col,'OutfitTouch',lambda:m.node('TextureSampleParameter2D',-3160,630,texture=pressure,
           parameter_name='OutfitTouch',sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE))
    scalar(col,'GarmentWarmth',0.,-2620,1400,1.)
    def alpha():
        tex,=[e for e in M.get_material_expressions(body) if isinstance(e,u.MaterialExpressionTextureSampleParameter2D)
                     and str(e.get_editor_property('parameter_name'))=='SkinControl']
        mask=m.node('ComponentMask',-2640,548,r=False,g=False,b=False,a=True)
        m.wire(tex,mask,'','RGBA')
        return mask
    add(tag,'BandMap',alpha)
    add(col,'Solar0',lambda:m.node('SkyAtmosphereLightDirection',-2490,813))
    scalar(col,'Anatomy',1.,-2660,960)
    scalar(col,'LowerTone',.08,-2660,1150,.25)
    scalar(tag,'SoftnessMap',.12,-1350,1150,.32)
    finish(body,child,[(col,bs.read('BloomPigment')),(tag,bs.ramp(original(src,lab)))],
           dict(Anatomy=1.72,LowerTone=.08,SoftnessMap=.14,Rose=1.17,Sheen=1.04,Lines=.78,GarmentWarmth=.52))
    for name in ('SkinControl','InkWidthMap','SelfAO','OutfitTouch'):
        assert M.get_material_instance_texture_parameter_value(child,name),name
    src,face,child=build('AO051/AO_Petal','BloomPetal')
    lab='Petal | skin and AO'
    petal=custom(face,lab)
    scalar(petal,'JawShadow',.63,-1920,2530,1.)
    finish(face,child,[(petal,bs.jaw(original(src,lab)))],dict(JawShadow=.63))
    assert abs(M.get_material_instance_scalar_parameter_value(child,'FringeShadowDepth')-1.15)<.001
src,post,child=build('Silk/SilkInk','BloomInk')
node=lambda a:M.get_material_property_input_node(a,u.MaterialProperty.MP_EMISSIVE_COLOR)
hdr=node(post)
scalar(hdr,'BloomRolloff',1.,-2460,12140,1.)
scalar(hdr,'BloomLustre',1.,-2460,12340)
code=bs.post(node(src).get_editor_property('code').replace('\r',''))
finish(post,child,[(hdr,code)],dict(BloomRolloff=1.,BloomLustre=1.))
assert M.get_material_instance_texture_parameter_value(child,'CrowdBank')
u.log('BLOOM_MATERIALS_COMPLETE')
