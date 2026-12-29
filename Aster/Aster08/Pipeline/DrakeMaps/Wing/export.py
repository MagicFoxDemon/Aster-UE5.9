"""Export Laseta's two actual wing shells, without modifying or saving the Blender file."""
from pathlib import Path
import bpy, numpy as np, csv, sys
out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
deps=bpy.context.evaluated_depsgraph_get()
atlas=Path(bpy.data.filepath).parent/'Paint'/'Dragon_Index.csv'
with atlas.open(encoding='utf-8-sig') as f:
    blocks=[(row[1],*map(int,row[2:])) for row in csv.reader(f) if row[0]=='LD_Wings']
result={}
for side in ['L','R']:
    name='LD_Wing.'+side
    obj=bpy.data.objects[name].evaluated_get(deps)
    m=obj.to_mesh()
    try:
        assert len(m.vertices)==7676 and m.materials[0].name=='LD_Wings'
        m.calc_loop_triangles()
        uv=np.array([q.uv[:] for q in m.uv_layers[0].data]);uv[:,1]=1.-uv[:,1]
        ix=np.array([t.vertices[:] for t in m.loop_triangles])
        loop=np.array([t.loops[:] for t in m.loop_triangles])
        tm=np.array(obj.matrix_world)
        xyz=(np.array([v.co[:] for v in m.vertices])@tm[:3,:3].T+tm[:3,3])*1000
        nn=np.array([n.vector[:] for n in m.corner_normals])@np.linalg.inv(tm[:3,:3])
        nn/=np.maximum(1e-9,np.linalg.norm(nn,axis=1)[:,None])
        uvp=uv[loop]*4096.
        block=np.full(len(ix),-1)
        u,v=uvp.mean(axis=1).T
        for i,(label,x0,y0,x1,y1) in enumerate(blocks):
            test=(u>=x0)&(u<=x1)&(v>=y0)&(v<=y1)
            assert (block[test]<0).all() and test.any()
            block[test]=i
            corners=uvp[test].reshape(-1,2)
            assert np.all(corners.min(0)>=[x0-.25,y0-.25]) and np.all(corners.max(0)<=[x1+.25,y1+.25])
            indices=np.unique(ix[test])
            points=xyz[indices]
            target=points[:,[1,0,2]]*[-.15,-.15,.15]
            print(side,i,label,len(ix[test]),(indices.min(),indices.max()),'cm',target.min(axis=0).round(2),target.max(axis=0).round(2))
        assert (block>=0).all() and len(blocks)==13
        result['ix'+side]=ix
        result['xyz'+side]=xyz
        result['normal'+side]=nn[loop]
        result['uv'+side]=uv[loop]
        result['block'+side]=block
    finally:
        obj.to_mesh_clear()
result.update(names=np.array([b[0] for b in blocks]),bounds=np.array([b[1:] for b in blocks]))
np.savez_compressed(out/'wings.npz',**result)
