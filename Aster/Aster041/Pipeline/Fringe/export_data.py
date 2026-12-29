"""Run Blender --background Laseta.blend --disable-autoexec -P export_data.py; read only."""
import bpy
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parent
deps=bpy.context.evaluated_depsgraph_get()
parts=[]
for o in bpy.context.scene.objects:
    if o.type!='MESH' or not (o.name.startswith('LH_') or o.name=='Head'):continue
    eo=o.evaluated_get(deps)
    m=eo.to_mesh()
    mats=[x.name if x else 'none' for x in m.materials]
    vs=np.asarray([v.co[:] for v in m.vertices],dtype='f')
    vs=vs@np.array(eo.matrix_world,dtype='f')[:3,:3].T+np.array(eo.matrix_world,dtype='f')[:3,3]
    uvdata=np.asarray([x.uv[:] for x in m.uv_layers.active.data],dtype='f')
    m.calc_loop_triangles()
    inds=np.array([t.vertices[:] for t in m.loop_triangles],dtype='i')
    loops=np.array([t.loops[:] for t in m.loop_triangles],dtype='i')
    labels=np.array([t.material_index for t in m.loop_triangles],dtype='i')
    for idx,mat in enumerate(mats):
        if (o.name!='Head' or mat=='LS Face SDF') and (labels==idx).any():
            xyz=vs[inds[labels==idx]]
            uv=uvdata[loops[labels==idx]]
            uv[:,:,1]=1-uv[:,:,1]
            print('PART',o.name,np.round(xyz.min((0,1))*1000).astype(int),np.round(xyz.max((0,1))*1000).astype(int),np.round(uv.min((0,1)),2),np.round(uv.max((0,1)),2))
            parts.append((o.name,xyz,uv))
    eo.to_mesh_clear()
output={}
for idx,(name,xyz,uv) in enumerate(parts):
    output[name+'_xyz']=np.concatenate([d[1] for d in parts if d[0]==name])
    output[name+'_uv']=np.concatenate([d[2] for d in parts if d[0]==name])
np.savez_compressed(base/'mesh_data.npz',**output)
print('Saved',list(output))

