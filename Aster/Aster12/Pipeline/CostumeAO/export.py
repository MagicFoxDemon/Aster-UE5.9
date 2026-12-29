"""Read-only in Blender. Extract only Laseta's six costume materials at rest."""
from pathlib import Path
import bpy, sys, numpy as np
out=Path(sys.argv[sys.argv.index('--')+1])
out.mkdir(parents=True,exist_ok=True)
deps=bpy.context.evaluated_depsgraph_get()
materials=['LA_Breastplate','LA_Pauldron','LA_Trim','LA_Pleats','LL_Gauntlet_Boot','LS_Lining']
data={}
for obj in bpy.context.scene.objects:
    if obj.type!='MESH' or not any(m and m.name in materials for m in obj.data.materials):continue
    ev=obj.evaluated_get(deps)
    m=ev.to_mesh()
    try:
        m.calc_loop_triangles()
        faces=np.array([t.material_index for t in m.loop_triangles])
        loops=np.array([t.loops[:] for t in m.loop_triangles])
        indices=np.array([t.vertices[:] for t in m.loop_triangles])
        uv=np.array([a.uv[:] for a in m.uv_layers[0].data]);uv[:,1]=1.-uv[:,1]
        mt=np.array(ev.matrix_world)
        pos=(np.array([v.co[:] for v in m.vertices]) @ mt[:3,:3].T+mt[:3,3])*1000
        n=np.array([n.vector[:] for n in m.corner_normals])@np.linalg.inv(mt[:3,:3])
        n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
        for i,mat in enumerate(m.materials):
            if not mat or mat.name not in materials or not (faces==i).any():continue
            key=mat.name+'__'+obj.name
            mask=faces==i
            xyz=pos[indices[mask]]
            data[key]=np.concatenate((xyz,n[loops[mask]],uv[loops[mask]]),axis=2).astype('f')
            data[key+'_idx']=indices[mask]
            print('MESH',key,len(xyz),xyz.min((0,1)).round(2),xyz.max((0,1)).round(2),uv.min(0),uv.max(0))
    finally:
        ev.to_mesh_clear()
assert len([k for k in data if not k.endswith('_idx')])==11
np.savez_compressed(out/'costume.npz',**data)
