"""Install original procedural shoreline tree, hedge and flower clump. Call build()."""
from pathlib import Path
import sys
import unreal as u
here=Path(__file__).resolve().parent
if str(here.parent) not in sys.path:sys.path.insert(0,str(here.parent))
import materials as m
A,M,p=m.A,m.M,m.prop
D='/Game/Coast11'
names=('Tree','Bush','Grass')

def mesh(label):
    name='SM_Grove'+label
    key=D+'/'+name
    refresh='RefreshGrove' in u.SystemLibrary.get_command_line()
    if not A.does_asset_exist(key) or refresh:
        source=here/(name+'.fbx')
        assert source.is_file(),source
        opts=p(u.FbxImportUI(),automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,
               import_mesh=True,import_as_skeletal=False,import_animations=False,import_materials=False,import_textures=False)
        p(opts.get_editor_property('static_mesh_import_data'),combine_meshes=True,import_mesh_lods=False,
            convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,import_uniform_scale=1.,
            auto_generate_collision=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        static=opts.get_editor_property('static_mesh_import_data')
        for key_uv in ('generate_lightmap_u_vs','generate_lightmap_uvs'):
            if hasattr(static,key_uv):
                static.set_editor_property(key_uv,False)
                break
        task=p(u.AssetImportTask(),filename=str(source),destination_name=name,destination_path=D,
               options=opts,factory=u.FbxFactory(),automated=True,replace_existing=refresh,save=True)
        m.tools.import_asset_tasks([task])
        u.log('ASTER_GROVE_IMPORT '+str(task.get_editor_property('imported_object_paths')))
    obj=A.load_asset(key)
    assert obj and isinstance(obj,u.StaticMesh),key
    radius=obj.get_bounds().box_extent
    height=2*radius.z
    target={'Tree':600.,'Bush':90.,'Grass':45.}[label]
    assert .96*target<height<1.1*target,(key,radius)
    assert len(obj.get_editor_property('static_materials'))==1,key
    u.log('ASTER_GROVE_MESH '+key+' size cm '+str([round(2.*x,2) for x in (radius.x,radius.y,radius.z)]))
    return obj

def build():
    meshes={k:mesh(k) for k in names}
    m.mat=m.asset('M_Grove',u.Material,u.MaterialFactoryNew,D)
    M.delete_all_material_expressions(m.mat)
    p(m.mat,shading_model=u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE,
       used_with_instanced_static_meshes=True,two_sided=True,blend_mode=u.BlendMode.BLEND_OPAQUE)
    uv=m.node('TextureCoordinate',-2960,-967)
    wp=m.node('WorldPosition',-2960,-648)
    light=m.node('SkyAtmosphereLightDirection',-2960,-392)
    normals=m.node('PixelNormalWS',-2960,-140)
    sign=m.node('TwoSidedSign',-2930,48)
    # Tangent-sign cancellation preserves the bent normal on both sides of
    # the leaf geometry. The branches use their original outward normals.
    m.out(m.hlsl('Leaf normal','return float3(0.,0.,ST.x<.125?1.:Side);',dict(ST=uv,Side=sign),-675,474),'NORMAL')
    args=dict(ST=uv,Point=wp,Solar=light,N=normals,
       Depth=m.vec('Shade',(.006,.058,.061),-2450,-1160),
       Coast=m.vec('Midtone',(.035,.245,.125),-2450,-920),
       Fresh=m.vec('Spring',(.367,.648,.091),-2450,-680),
       Bark=m.vec('Bark',(.148,.079,.053),-2450,-440))
    rgb=m.hlsl('Salt breeze | painted canopy',(here/'Canopy.ush').read_text(encoding='utf-8'),args,-1630,-1005)
    m.out(rgb,'BASE_COLOR')
    m.out(m.hlsl('Pigment in transmitted light',"""
float k=floor(ST.x*8.);
float3 t=lerp(float3(.15,.49,.32),float3(.75,.83,.20),saturate(frac(ST.x*8.)));
return k<.5 ? 0.xxx : (k>2.5 ? Color*.39 : saturate(Through*(Color*.68+.18*t)));""",
         dict(ST=uv,Color=rgb,Through=m.scalar('Through',.74,-1450,-407)),-750,-163),'SUBSURFACE_COLOR')
    m.out(m.hlsl('Warm tips | sky fill',"""
float k=floor(ST.x*8.);
float f=saturate(frac(ST.x*8.));
float daylight=smoothstep(-.1,.31,Solar.z);
float3 bounce=lerp(float3(.12,.45,.83),float3(.98,1.,.64),f);
return (k<.5?.12:1.)*Fill*daylight*Color*bounce*(.37+.63*f);
""",dict(ST=uv,Solar=light,Color=rgb,Fill=m.scalar('SkyFill',.089,-1425,-237)),-761,-446),'EMISSIVE_COLOR')
    m.out(m.scalar('Roughness',.798,-163,-766),'ROUGHNESS')
    m.out(m.scalar('Specular',.149,-165,-630),'SPECULAR')
    m.out(m.hlsl('Sea breeze | root lock',"""
float2 p=Point.xy;
float bend=saturate((ST.y-.07)/.86);
float phase=dot(p,float2(.0071,.0039))+.0027*Point.z;
float sway=sin(phase-Clock*1.12)+.39*sin(phase*1.66-Clock*1.87);
float ripple=sin(dot(p,float2(-.024,.018))+Point.z*.028-Clock*2.9);
float shake=(ST.x>.125?1.:0.)*Ripple*ripple;
float d=Amplitude*bend*(sway+.17*shake);
return float3(d,.45*d+.13*Amplitude*bend*shake,.11*d);
""",dict(ST=uv,Point=wp,Clock=m.scalar('Pulse',0.,-2340,444),Amplitude=m.scalar('WindCM',3.2,-2280,649),
          Ripple=m.scalar('Ripple',.77,-2280,866)),-1270,404),'WORLD_POSITION_OFFSET')
    parent=m.finish()
    out={}
    for key,params,colors in [
        ('Tree',dict(WindCM=3.2),{}),
        ('Bush',dict(WindCM=1.54),dict(Shade=(.004,.053,.058),Midtone=(.022,.199,.119),Spring=(.279,.563,.083))),
        ('Grass',dict(WindCM=1.83,Ripple=1.08),dict(Shade=(.018,.079,.067),Midtone=(.079,.296,.112),Spring=(.479,.717,.146)))]:
        inst=m.instance('Grove'+key,parent,params,vec_values=colors,folder=D)
        obj=meshes[key]
        obj.set_material(0,inst)
        assert A.save_loaded_asset(obj,False),obj
        out[key]=(obj,inst)
    u.log('ASTER_GROVE_READY '+str(list(out)))
    return out
