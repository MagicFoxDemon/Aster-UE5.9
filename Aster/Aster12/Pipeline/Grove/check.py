"""Read-only FBX reimport and optional silhouette check using Blender 5.2 in background."""
from pathlib import Path
import bpy, sys, numpy as np
from mathutils import Vector
DIR=Path(__file__).resolve().parent
preview='--preview' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.
items=[]
for label,h,expected in [('Tree',6,{0,1}),('Bush',.9,{0,1}),('Grass',.45,{2,3,4})]:
    name='SM_Grove'+label
    before=set(scene.objects)
    bpy.ops.wm.fbx_import(filepath=str(DIR/(name+'.fbx')),use_custom_normals=True,use_anim=False)
    scene.view_layers[0].update()
    obj,=set(scene.objects)-before
    mesh=obj.data
    assert len(mesh.materials)==1
    assert len(mesh.uv_layers)==1
    pos=np.array([(obj.matrix_world@v.co)[:] for v in mesh.vertices])
    print('SM',name,'min',pos.min(0),'max',pos.max(0),'vertices',len(pos),'tris',len(mesh.polygons))
    assert abs(pos[:,2].max()-h)<.002
    assert abs(pos[:,2].min())<.055*h
    uv=np.array([t.uv[:] for t in mesh.uv_layers[0].data])
    kind=np.floor(uv[:,0]*8).astype('i')
    assert set(kind)==expected
    assert (np.diff(kind.reshape((-1,3)),axis=1)==0).all()
    assert min(p.area for p in mesh.polygons)>0.
    assert mesh.has_custom_normals
    normals=np.array([q.vector[:] for q in mesh.corner_normals])
    assert np.isfinite(normals).all()
    print('UV0 classes',np.bincount(kind)/3,'normal min length',np.linalg.norm(normals,axis=1).min())
    if not preview:continue
    gen=mesh.color_attributes.new(name='Guide',type='FLOAT_COLOR',domain='CORNER')
    value=np.clip(((uv[:,0]*8-kind)-.09)/.82,0.,1.)
    light=np.maximum(0,normals@np.array([-.40,-.65,.65]))
    tone=np.clip(value*.77+.14*light+.13*(normals[:,2]+1)*.5+.045,0.,1.)
    # Local data check only. Unreal's actual lighting and colour grade differ.
    col=np.stack([np.interp(tone,[.09,.37,.61,.75,.96],colors) for colors in [
        [.004,.009,.044,.142,.379],[.032,.095,.212,.396,.626],[.062,.082,.126,.132,.112]]],axis=1)
    for j,color in [(0,[.153,.083,.057]),(3,[.97,.95,.89]),(4,[1.,.562,.036])]:
        col[kind==j]=np.array(color)[None,:]*(.56+value[kind==j,None]*.63)
    col*=.43+.79*light[:,None]
    gen.data.foreach_set('color',np.column_stack((col,np.ones(len(col)))).astype('f').ravel())
    m=mesh.materials[0]
    m.use_nodes=True
    nodes=m.node_tree.nodes
    attr=nodes.new('ShaderNodeVertexColor');attr.layer_name='Guide'
    emissive=nodes.new('ShaderNodeEmission')
    m.node_tree.links.new(attr.outputs['Color'],emissive.inputs['Color'])
    m.node_tree.links.new(emissive.outputs[0],next(t for t in nodes if t.type=='OUTPUT_MATERIAL').inputs[0])
    items.append(obj)

if preview:
    scene.render.engine='CYCLES';scene.cycles.samples=2
    scene.cycles.device='CPU';scene.cycles.use_denoising=False
    scene.render.resolution_x=896;scene.render.resolution_y=896;scene.render.resolution_percentage=100
    scene.view_settings.view_transform='Standard'
    world=bpy.data.worlds.new('Blue');world.color=(.22,.52,.85);scene.world=world
    bpy.ops.object.camera_add(location=(1.,-10.,3.))
    camera=bpy.context.active_object
    scene.camera=camera;camera.data.type='ORTHO'
    camera.rotation_euler=(Vector((0,0,3))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=6.5
    items[1].location.x=1.25;items[2].location.x=2.25
    scene.render.filepath=str(DIR/'Check.png')
    bpy.ops.render.render(write_still=True)
    items[0].hide_render=True
    items[1].location.x=0.;items[2].location=Vector((.54,-.59,0))
    camera.data.ortho_scale=1.29
    camera.location=Vector((.22,-3.2,1.16))
    camera.rotation_euler=(Vector((.17,0,.46))-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(DIR/'CheckBush.png')
    bpy.ops.render.render(write_still=True)
