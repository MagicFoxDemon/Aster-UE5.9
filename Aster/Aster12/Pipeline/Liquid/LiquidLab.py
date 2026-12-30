"""Build the flask's optical and opaque slots. Does not edit the map or the character."""
from pathlib import Path
import unreal as u
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import materials as m
A,M,p=m.A,m.M,m.prop
D='/Game/Liquid'
name='SM_AsterFlask'
key=D+'/'+name
cmd=u.SystemLibrary.get_command_line()
def mesh():
    if not A.does_asset_exist(key) or '-ReimportFlask' in cmd:
        source=here/(name+'.fbx')
        assert source.is_file()
        opts=p(u.FbxImportUI(),automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
              import_mesh=True,import_as_skeletal=False,import_animations=False,import_materials=False,import_textures=False)
        st=opts.get_editor_property('static_mesh_import_data')
        p(st,combine_meshes=True,import_mesh_lods=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,
          import_uniform_scale=1.,auto_generate_collision=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        for k in ('generate_lightmap_u_vs','generate_lightmap_uvs'):
            if hasattr(st,k):
                st.set_editor_property(k,False)
                break
        task=p(u.AssetImportTask(),filename=str(source),destination_name=name,destination_path=D,options=opts,
               factory=u.FbxFactory(),automated=True,replace_existing=True,save=True)
        m.tools.import_asset_tasks([task])
    obj=A.load_asset(key)
    assert obj and isinstance(obj,u.StaticMesh),key
    box=obj.get_bounds()
    slots=[str(s.get_editor_property('material_slot_name')) for s in obj.get_editor_property('static_materials')]
    u.log('LIQUID_MESH '+str(slots)+' extents '+str(box.box_extent)+' origin '+str(box.origin))
    assert set(slots)=={'Glass','Gold','Enamel','Cork','Gem'},slots
    assert abs(box.box_extent.x-7.38)<.05 and abs(box.origin.z-box.box_extent.z+6.4)<.1
    return obj,slots
def begin(label):
    m.mat=m.asset('M_'+label,u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
def glass():
    begin('AsterLiquid')
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=False,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,
      output_translucent_velocity=True,translucency_pass=u.MaterialTranslucencyPass.MTP_AFTER_DOF)
    # Each RGB parameter consumes a vector slot. The W lane is bound separately.
    def triple(label,base,v):
        return m.vec(label,v,-3700,-1320+base*122,use_custom_primitive_data=True,primitive_data_index=base)
    def num(label,i,v):
        return m.scalar(label,v,-2920,-1320+i*122,use_custom_primitive_data=True,primitive_data_index=i)
    ins=dict(Position=m.node('WorldPosition',-4200,-2250),EyeDir=m.node('CameraVectorWS',-4200,-2090),
             Wall=m.node('PixelNormalWS',-4200,-1910),Solar=m.node('SkyAtmosphereLightDirection',-4200,-1720),
             Surface=triple('SurfaceNormal',0,(0.,0.,1.)),Level=num('Height',3,.5),
             Anchor=triple('BulbCentre',4,(0.,0.,0.)),SizeFactor=num('VesselScale',7,1.),
             Pole=triple('VesselAxis',8,(0.,0.,1.)),Age=num('Elapsed',11,0.),
             Bulb=num('Radius',12,7.),Bore=num('NeckRadius',13,2.05),
             Foot=num('BaseZ',14,-5.9),Stopper=num('StopperZ',15,10.4),
             Pigment=triple('Dye',16,(.004,.48,.74)),Amount=num('Fill',19,.55),
             Edge=m.scalar('EdgeStrength',1.,-3300,1470),Density=m.scalar('Density',1.,-3300,1630),
             Bubbles=m.scalar('Bubbles',1.,-3300,1820),Glint=m.scalar('Glint',1.,-3300,1990))
    rgba=m.hlsl('Aster Liquid | curved glass, sealed free surface, moving meniscus',
       (here/'Liquid.ush').read_text('utf8'),ins,-1670,-690,4)
    for i,prop in enumerate(('EMISSIVE_COLOR','OPACITY')):
        k=m.node('ComponentMask',-550,-602+260*i,r=not i,g=not i,b=not i,a=bool(i))
        m.wire(rgba,k)
        m.out(k,prop)
    return m.instance('AsterLiquid',m.finish(),{},folder=D)
def fitting():
    begin('AsterMetalwork')
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_DEFAULT_LIT,two_sided=False,blend_mode=u.BlendMode.BLEND_OPAQUE)
    color=m.vec('Lacquer',(.91,.39,.061),-1700,-600)
    m.out(color,'BASE_COLOR')
    m.out(m.scalar('Metal',.74,-625,-360),'METALLIC')
    m.out(m.scalar('Roughness',.28,-636,-130),'ROUGHNESS')
    glow=m.hlsl('Cut enamel | complementary reflected bands',"""
float3 n=normalize(N), v=normalize(V), r=reflect(-v,n);
float rim=pow(1.-saturate(dot(v,n)),3.);
float shine=smoothstep(.55,.82,r.z)+.4*(1.-smoothstep(.06,.12,abs(r.z+.24)));
float streak=smoothstep(.92,.98,dot(r,normalize(float3(.73,.52,.31))));
float3 tint=lerp(Base,sqrt(saturate(Base)),.42);
return tint*(LightFloor+.25*rim+Lustre*(.57*shine+1.1*streak)) + Lustre*streak*.29;
""",dict(N=m.node('PixelNormalWS',-2000,-195),V=m.node('CameraVectorWS',-2000,-42),Base=color,
        LightFloor=m.scalar('LightFloor',.12,-2000,168),Lustre=m.scalar('Lustre',.7,-2000,372)),-1200,120)
    m.out(glow,'EMISSIVE_COLOR')
    master=m.finish()
    def instance(label,tint,metal,roughness,floor,gloss):
        return m.instance(label,master,dict(Metal=metal,Roughness=roughness,LightFloor=floor,Lustre=gloss),dict(Lacquer=tint),folder=D)
    return dict(Gold=instance('Gold',(.97,.492,.094),.76,.23,.13,.78),
       Enamel=instance('Enamel',(.011,.039,.148),.36,.22,.08,.31),
       Gem=instance('Gem',(.016,.58,.91),.27,.13,.49,1.2),
       Cork=instance('Cork',(.35,.118,.049),.02,.71,.05,.06))
obj,slots=mesh()
mats=fitting()
mats['Glass']=glass()
for i,s in enumerate(slots):
    obj.set_material(i,mats[s])
assert A.save_loaded_asset(obj,False)
assert all(obj.get_material(i)==mats[s] for i,s in enumerate(slots))
u.log('LIQUID_ASSETS_OK '+key)
