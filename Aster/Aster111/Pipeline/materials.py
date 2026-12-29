"""Build the two reusable Aster parents and artist-tunable slot instances."""
from pathlib import Path
import unreal as u
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
root=Path(__file__).resolve().parent
matdir='/Game/Aster'
def prop(o,**kw):
    for k,v in kw.items(): o.set_editor_property(k,v)
    return o
def asset(name,cls,fac,folder=matdir):
    key=folder+'/'+name
    if A.does_asset_exist(key): return A.load_asset(key)
    return tools.create_asset(name,folder,cls,fac())
def txt(name):
    obj=A.load_asset('/Game/Laseta/Textures/'+name)
    if obj is None: raise ValueError(name)
    return obj
def node(t,x,y,**kw):
    return prop(M.create_material_expression(mat,getattr(u,'MaterialExpression'+t),x,y),**kw)
def scalar(name,v,x,y,**kw):
    return node("ScalarParameter",x,y,parameter_name=name,default_value=float(v),**kw)
def vec(name,v,x,y,**kw):
    return node("VectorParameter",x,y,parameter_name=name,default_value=u.LinearColor(*v,1.),**kw)
def wire(a,b,p='',pin=''):
    if not M.connect_material_expressions(a,pin,b,p): raise RuntimeError(str((a,b,p,pin)))
def out(a,p,pin=''):
    if not M.connect_material_property(a,pin,getattr(u.MaterialProperty,'MP_'+p)): raise ValueError(p)
def hlsl(name,code,args,x,y,n=3):
    custom=node("Custom",x,y,description=name,code=code,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(n)),
        inputs=[prop(u.CustomInput(),input_name=key) for key in args])
    for key,expr in args.items(): wire(expr,custom,key)
    return custom
def start(name,model):
    global mat
    mat=asset(name,u.Material,u.MaterialFactoryNew)
    M.delete_all_material_expressions(mat)
    prop(mat,shading_model=getattr(u.MaterialShadingModel,'MSM_'+model),two_sided=False)
def finish():
    M.recompile_material(mat)
    if not A.save_loaded_asset(mat,False): raise RuntimeError(mat.get_name())
    return mat
def master(face):
    start('M_AsterFace' if face else 'M_AsterSurface','CLOTH')
    prop(mat,used_with_skeletal_mesh=True,used_with_morph_targets=True)
    tex=node('TextureSampleParameter2D',-1180,-740,parameter_name="Paint",texture=txt('LS_Face' if face else 'LH_Hair'))
    tint=vec('Pigment',(1.,1.,1.),-1180,-370)
    color=node('Multiply',-680,-670)
    wire(tex,color,'A')
    wire(tint,color,'B')
    out(color,'BASE_COLOR')
    glow=node('Multiply',-345,-270)
    wire(color,glow,'A')
    wire(scalar("ArtFill",.04,-710,-260),glow,'B')
    out(glow,'EMISSIVE_COLOR')
    for row,(slot,val) in enumerate([("Metallic",0.0),("Specular",0.26),("Roughness",0.6)]):
        out(scalar(slot,val,-340,-790+155*row),slot.upper())
    zero=node('Constant',-320,460,r=0.)
    assert u.AsterTools.wire_zero(mat,zero)
    enabled=scalar("OverrideOff",0,-1030,330,use_custom_primitive_data=True,primitive_data_index=24)
    style=scalar("Region",0 if face else 2,-1030,140)
    if face:
        sg=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE
        inputs=dict(AxisF=vec('HeadFront',(1,0,0),-2250,40,use_custom_primitive_data=True,primitive_data_index=16),
            AxisR=vec('HeadRight',(0,-1,0),-2250,300,use_custom_primitive_data=True,primitive_data_index=20),
            SunDir=node('SkyAtmosphereLightDirection',-2250,550),NormalWS=node("PixelNormalWS",-2250,730),
            UV0=node('TextureCoordinate',-2250,850),
            SkinArea=node('TextureSample',-2260,1010,texture=txt("LS_FaceMask"),sampler_type=sg),
            SdfTex=node("TextureObjectParameter",-2260,1400,parameter_name="DistanceField",texture=txt("LS_FaceSDF_16bit"),sampler_type=sg),
            Softness=scalar("Feather",0.011,-1710,1270),Bias=scalar("LightBias",0.,-1710,1450),Influence=scalar("UseSDF",1.,-1710,1620),
            DisableMask=scalar('SdfOff',0,-1710,1790,use_custom_primitive_data=True,primitive_data_index=25))
        ctrl=hlsl("Head space SDF",(root/'Face.ush').read_text().replace("SkinArea*Influence","SkinArea.r*Influence"),inputs,-1510,450,1)
    else: ctrl=scalar("ToonWeight",.88,-1030,530)
    data=hlsl("Aster | classic GBuffer",'''float role = clamp(round(Part),0,6);
float3 tag = float3(173.0/255.0,(19.0+31.0*role)/255.0,saturate(Control));
return (Bypass>0.5 ? float3(0,0,0) : tag*tag);''',dict(Part=style,Control=ctrl,Bypass=enabled),-600,160)
    out(data,'SUBSURFACE_COLOR')
    return finish()
def instance(name,parent,scalar_values,vec_values={},textures={},folder='/Game/Laseta/Materials'):
    inst=asset('MI_'+name,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew,folder)
    M.set_material_instance_parent(inst,parent)
    M.clear_all_material_instance_parameters(inst)
    for k,v in scalar_values.items(): M.set_material_instance_scalar_parameter_value(inst,k,float(v))
    for k,v in vec_values.items(): M.set_material_instance_vector_parameter_value(inst,k,u.LinearColor(*v,1))
    for k,v in textures.items(): M.set_material_instance_texture_parameter_value(inst,k,v)
    M.update_material_instance(inst)
    A.save_loaded_asset(inst,False)
    return inst
# part, roughness, metal, specular, style, low ambient bias
slots={
"LS_Face":(0,.79,0,.12,1,.218), "LS_Nose":(1,.84,0,.08,1,.045),
"LS_Skin":(1,.68,0,.23,.94,.07), "LS_Features":(4,.51,0,.22,1,.21),
"LL_Gauntlet_Boot":(5,.49,.1,.38,.57,.025),"LA_Breastplate":(3,.32,.47,.42,.47,.016),
"LH_Hair":(2,.49,.01,.35,.94,.07),"LS_Lining":(5,.72,0,.26,.82,.04),
"LA_Pauldron":(3,.30,.5,.46,.52,.016),"LA_Pleats":(5,.65,.02,.29,.84,.05),
"LD_Scales":(6,.40,.13,.46,.80,.025),"LD_Gold":(3,.29,.59,.47,.55,.02),
"LD_Ridge":(6,.38,.13,.45,.76,.03),"LA_Trim":(3,.37,.33,.39,.62,.025),"LD_Wings":(6,.52,.02,.36,.77,.05)}
def build():
    face=master(True)
    surface=master(False)
    mesh=A.load_asset('/Game/Laseta/Laseta_A')
    bindings=mesh.get_editor_property('materials')
    for index,elem in enumerate(bindings):
        name=str(elem.get_editor_property('material_slot_name'))
        role,rough,metal,spec,weight,fill=slots[name]
        vals=dict(Region=role,Roughness=rough,Metallic=metal,Specular=spec,ArtFill=fill)
        if role!=0: vals.update(ToonWeight=weight)
        pix={'LS_Skin':'Body_BaseColor','LS_Features':'LS_Face','LS_Nose':None}.get(name,name)
        paint=txt(pix) if pix else A.load_asset('/Engine/EngineResources/WhiteSquareTexture')
        mi=instance(name,face if role==0 else surface,vals,{'Pigment':(.22,.063,.054)} if not pix else {},{'Paint':paint})
        elem.set_editor_property('material_interface',mi)
        bindings[index]=elem
    mesh.set_editor_property('materials',bindings)
    assert all(slot.get_editor_property('material_interface') for slot in mesh.get_editor_property('materials'))
    assert A.save_loaded_asset(mesh,False)
    u.log('ASTER_MATERIALS_OK')
if __name__=='__main__': build()
