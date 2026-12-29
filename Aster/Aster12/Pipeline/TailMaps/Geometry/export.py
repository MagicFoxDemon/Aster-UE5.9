"""Read-only Blender export of Laseta tail UVs and geometry in neutral rest pose."""
from pathlib import Path
import numpy as np,csv,bpy,sys
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root.mkdir(parents=True,exist_ok=True)
table=Path(bpy.data.filepath).parent/'Paint'/'Dragon_Index.csv'
scales={'LD_Scales':(4096,1024),'LD_Ridge':(2048,1024),'LD_Gold':(1024,1024)}
groups={mat:[] for mat in scales}
deps=bpy.context.evaluated_depsgraph_get()
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or not any(m and m.name in scales for m in ob.data.materials):continue
    obj=ob.evaluated_get(deps)
    m=obj.to_mesh()
    try:
        m.calc_loop_triangles()
        tri=np.array([t.vertices[:] for t in m.loop_triangles])
        idx=np.array([t.loops[:] for t in m.loop_triangles])
        uv=np.array([l.uv[:] for l in m.uv_layers[0].data]);uv[:,1]=1.-uv[:,1]
        tm=np.array(obj.matrix_world)
        xyz=(np.array([v.co[:] for v in m.vertices])@tm[:3,:3].T+tm[:3,3])*1000.
        nn=np.array([n.vector[:] for n in m.corner_normals])@np.linalg.inv(tm[:3,:3])
        nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-12)
        for k,mat in enumerate(m.materials):
            if mat.name not in scales:continue
            sel=np.array([t.material_index==k for t in m.loop_triangles])
            print('OBJ',ob.name,mat.name,len(xyz),sel.sum())
            groups[mat.name].append((xyz,tri[sel],uv[idx[sel]],nn[idx[sel]]))
    finally:obj.to_mesh_clear()
with table.open(encoding='utf-8-sig') as fp: rows=list(csv.reader(fp))
for mat,(w,h) in scales.items():
    blocks=[(row[1],*map(int,row[2:])) for row in rows if row[0]==mat]
    points=[];faces=[];uvs=[];normals=[];total=0
    for xyz,ix,uv,nn in groups[mat]:
        points.append(xyz)
        faces.append(ix+total)
        total+=len(xyz)
        uvs.append(uv);normals.append(nn)
    xyz=np.concatenate(points);ix=np.concatenate(faces)
    uv=np.concatenate(uvs);nn=np.concatenate(normals)
    sections=np.full(len(ix),-1)
    px=uv*[w,h]
    u,v=px.mean(1).T
    for i,(name,l,t,r,b) in enumerate(blocks):
        sel=(u>=l)&(u<=r)&(v>=t)&(v<=b)
        assert sel.any() and (sections[sel]<0).all(),(name,sel.sum())
        sections[sel]=i
        vertices=np.unique(ix[sel]);sub=xyz[vertices]
        ue=sub[:,[1,0,2]]*[-.15,-.15,.15]
        print('SECTION',i,name,sel.sum(),vertices.min(),vertices.max(),'mm',sub.min(0).round(2),sub.max(0).round(2),'cm',ue.min(0).round(2),ue.max(0).round(2))
    assert (sections>=0).all() and np.isfinite(xyz).all() and uv.min()>0 and uv.max()<1
    np.savez_compressed(root/(mat+'.npz'),xyz=xyz,ix=ix,uv=uv,nn=nn,section=sections,names=np.array([b[0] for b in blocks]),bounds=np.array([b[1:] for b in blocks]),dims=[w,h])
