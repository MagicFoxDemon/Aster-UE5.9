"""Read-only Blender UV test. Run after build_ids.py with the original Laseta.blend."""
from pathlib import Path
import bpy,numpy as np,json
from collections import Counter

base=Path(__file__).resolve().parent
desc=json.loads((base/'charts.json').read_text(encoding='utf-8'))
grid=desc['resolution']; scale=desc['scale']
catalog=desc['atlases']
expected=set((key,label) for key,rows in catalog.items() for label,*other in rows['charts'])
seen=set()
dg=bpy.context.evaluated_depsgraph_get()
out={}
for o in bpy.context.scene.objects:
    if o.type!='MESH' or not any(mat and mat.name in catalog for mat in o.data.materials):continue
    ao=o.evaluated_get(dg);m=ao.to_mesh()
    m.calc_loop_triangles()
    uv=np.array([loop.uv[:] for loop in m.uv_layers.active.data]);uv[:,1]=1-uv[:,1]
    for i,mat in enumerate(m.materials):
        if not mat or mat.name not in catalog:continue
        atlas=catalog[mat.name]
        tris=np.array([t.loops[:] for t in m.loop_triangles if t.material_index==i])
        if len(tris)==0: continue
        atlas_uv=uv[tris]
        # Test the same level-zero point samples used by the character material.
        pix=np.clip(np.floor(atlas_uv*grid).astype(int),0,grid-1)
        img=bpy.data.images.load(str(base/(mat.name+'ID.png')),check_existing=False)
        img.colorspace_settings.name='Non-Color'
        assert tuple(img.size)==(grid,grid)
        rgba=np.empty(grid*grid*4,dtype='f')
        img.pixels.foreach_get(rgba)
        tex=(rgba.reshape(grid,grid,4)[::-1,:,0]*255).round().astype(np.uint8)
        bpy.data.images.remove(img)
        assert np.all((tex>0)&(tex%scale==0)),mat.name
        lo=atlas_uv.min(1)*atlas['source_size'];hi=atlas_uv.max(1)*atlas['source_size']
        hit=np.zeros(len(tris),dtype=int)
        hist=Counter()
        for label,k,l,t,r,b in atlas['charts']:
            match=(lo[:,0]>=l-.01)&(lo[:,1]>=t-.01)&(hi[:,0]<=r+.01)&(hi[:,1]<=b+.01)
            if not np.any(match):continue
            seen.add((mat.name,label))
            hit[match]+=1
            assert np.all(tex[pix[match,:,1],pix[match,:,0]]==k*scale),(o.name,label,k)
            hist[k]+=int(match.sum())
        assert np.all(hit==1),(o.name,int((hit!=1).sum()))
        out[o.name]={'texture':mat.name,'triangle_count':len(tris),'by_id':hist}
    ao.to_mesh_clear()
assert expected==seen,expected-seen
report={'chart_count':len(seen),'triangle_count':sum(row['triangle_count'] for row in out.values()),'objects':out}
(base/'verified.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('ID_VALID',len(seen),report['triangle_count'])
