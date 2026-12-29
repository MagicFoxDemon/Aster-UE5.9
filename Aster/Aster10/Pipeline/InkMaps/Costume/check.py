"""Read-only Blender UV test for Laseta's ten clothing and dragon maps."""
from pathlib import Path
import csv, json, bpy, numpy as np
from collections import Counter

here=Path(__file__).resolve().parent
pipe=here.parents[1]
if not (pipe/'CostumeID/charts.json').exists(): pipe=Path('C:/Drives/UE/Aster08/Pipeline')
data=json.loads((pipe/'CostumeID/charts.json').read_text(encoding='utf-8'))['atlases']
charts={k:[(str(i)+'/'+s,('琥珀主石' in s or '鞋眼' in s or '扣眼' in s or '百合细叶' in s or '护臂葉纹' in s or '靴头压线' in s),np.array([l,t,r,b],dtype=float)/info['source_size'])
            for i,(s,n,l,t,r,b) in enumerate(info['charts'])] for k,info in data.items()}
dim={'LD_Wings':(4096,4096),'LD_Scales':(4096,1024),'LD_Gold':(1024,1024),'LD_Ridge':(2048,1024)}
with (Path(bpy.data.filepath).parent/'Paint/Dragon_Index.csv').open(encoding='utf-8-sig') as fp:
    for slot,s,*bounds in csv.reader(fp):
        if slot in dim:
            charts.setdefault(slot,[]).append((s,'宝石' in s,np.asarray(bounds,dtype=float)/(dim[slot]*2)))

def load_map(slot):
    img=bpy.data.images.load(str(here/(slot+'.png')),check_existing=False)
    img.colorspace_settings.name='Non-Color'
    w,h=img.size
    values=np.empty(w*h*4,dtype='f')
    img.pixels.foreach_get(values)
    bpy.data.images.remove(img)
    return np.rint(values.reshape(h,w,4)[::-1,:,0]*255).copy()

def bilinear(uv,image):
    xy=uv*image.shape[::-1]-.5
    idx=np.floor(xy).astype(int)
    dr=(xy-idx)
    ix,iy=idx[...,0],idx[...,1]
    dx,dy=dr[...,0],dr[...,1]
    val=np.zeros_like(dx)
    for x in [0,1]:
        for y in [0,1]:
            val+=image[np.clip(iy+y,0,image.shape[0]-1),np.clip(ix+x,0,image.shape[1]-1)]*(dx if x else 1-dx)*(dy if y else 1-dy)
    return val

totals=Counter();blocked=Counter();leaks=Counter();seen=set()
deps=bpy.context.evaluated_depsgraph_get()
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or not any(m and m.name in charts for m in ob.data.materials):continue
    obj=ob.evaluated_get(deps)
    me=obj.to_mesh()
    try:
        me.calc_loop_triangles()
        uv=np.array([l.uv[:] for l in me.uv_layers[0].data]);uv[:,1]=1.-uv[:,1]
        for idx,mat in enumerate(me.materials):
            if not mat or mat.name not in charts:continue
            key=mat.name
            tri=np.array([t.loops[:] for t in me.loop_triangles if t.material_index==idx])
            if not len(tri):continue
            xy=uv[tri]
            top=xy.min(axis=1)
            bottom=xy.max(axis=1)
            hit=np.zeros(len(tri),int)
            off=np.zeros(len(tri),bool)
            for name,noink,rect in charts[key]:
                l,t,r,b=rect
                sel=(top[:,0]>=l-.00007)&(top[:,1]>=t-.00007)&(bottom[:,0]<=r+.00007)&(bottom[:,1]<=b+.00007)
                if not sel.any():continue
                hit[sel]+=1
                seen.add((key,name))
                if noink:off[sel]=True
            assert np.all(hit==1),(ob.name,key,int((hit!=1).sum()))
            totals[key]+=len(tri);blocked[key]+=int(off.sum())
            mip=load_map(key)
            for level in range(5):
                values=bilinear(xy,mip)
                if level==0:
                    assert np.all(values[off]==0),(key,'leak')
                    assert np.all(values[~off]>0),(key,'lost contour')
                leaks[level]+=int(np.any(values[off]>.5,axis=1).sum())
                mip=mip.reshape(mip.shape[0]//2,2,mip.shape[1]//2,2).mean((1,3))
    finally:obj.to_mesh_clear()

assert len(seen)==sum(len(v) for v in charts.values())
assert sum(totals.values())==124856+30600+17512
print('Slot / triangles / disabled triangles')
for slot in sorted(totals):print(slot,totals[slot],blocked[slot])
print('Verified charts',len(seen),'triangles',sum(totals.values()),'disabled',sum(blocked.values()))
print('Bilinear leaks by box mip (triangle count)',dict(leaks))
