"""Read the neutral, evaluated Laseta body and its first UV layer. Blender 5.2."""
import bpy
import sys
import numpy as np
from pathlib import Path
dest=Path(sys.argv[sys.argv.index('--')+1])
dest.mkdir(parents=True,exist_ok=True)
h=bpy.data.objects['Head']
ev=h.evaluated_get(bpy.context.evaluated_depsgraph_get())
m=ev.to_mesh()
vs=np.asarray([v.co[:] for v in m.vertices])
xyz=vs@np.array(ev.matrix_world)[:3,:3].T+np.array(ev.matrix_world)[:3,3]
print('UV',[(l.name,l.active_render) for l in m.uv_layers])
uv=np.array([x.uv[:] for x in m.uv_layers[0].data])
uv[:,1]=1-uv[:,1]
li=np.array([l.vertex_index for l in m.loops])
m.calc_loop_triangles()
tri=np.array([t.loops[:] for t in m.loop_triangles])
labels=np.array([t.material_index for t in m.loop_triangles],dtype=np.int32)
names=np.array([b.name for b in m.materials])
vg=np.array([max(v.groups,key=lambda g:g.weight).group if len(v.groups) else -1 for v in m.vertices])
groups=np.array([g.name for g in h.vertex_groups])
print('GROUPS',list(enumerate(groups.tolist())))
for i,b in enumerate(names):
 mask=labels==i
 if not mask.any(): continue
 a=xyz[li[tri[mask]]].reshape((-1,3))
 print('PART',i,b,mask.sum(),np.round(a.min(axis=0),3),np.round(a.max(axis=0),3))
np.savez(dest/'skin_data.npz',uv=uv[tri],idx=li[tri],pos=xyz,group=vg,mat=labels,groups=groups,names=names)
ev.to_mesh_clear()
