"""Projected coarse surface labels for reading an unmodified UE capture.
blender -b Laseta-Motion.blend -P surface_tags.py -- Noon/track.csv labels.npz
"""
import bpy,csv,math,sys,time
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
trace,dest=map(Path,sys.argv[sys.argv.index('--')+1:])
with trace.open() as f:rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
names=['other','face','skin','hair','armor','skirt','gloves_boots','wings','tail']
slots={'LS Face SDF':1,'LS Body':2,'LH | Rose Braid':3,'LA_Pauldron':4,'LA_Breastplate':4,
       'LA_Pleats':5,'LL_Gauntlet_Boot':6,'LD_Wings':7,'LD_Scales':8,'LD_Gold':8,'LD_Ridge':8}
S=np.array(((0., -150., 0.), (-150., 0., 0.), (0., 0., 150.)))
sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
pool=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
polys=[];ids=[];offset=0;counts=[]
sc.frame_set(1)
for obj in pool:
    m=obj.evaluated_get(dg).data
    n=len(m.vertices);counts.append(n)
    lut=[slots.get(mat.name,0) for mat in m.materials]
    if obj.name.startswith('LH_Horn'):lut=[0]*len(lut)
    for p in m.polygons:
        polys.append(tuple(i+offset for i in p.vertices))
        ids.append(lut[p.material_index])
    offset+=n
points=np.empty((offset,3),np.float32)
grid=6
ys,xs=np.mgrid[3:1080:grid,363:1560:grid]
def sample(row):
    sc.frame_set(int(row['frame'])+1)
    offset=0
    for obj,n in zip(pool,counts):
        o=obj.evaluated_get(dg)
        m=o.data
        assert n==len(m.vertices)
        co=points[offset:offset+n]
        m.vertices.foreach_get('co',co.reshape(-1))
        trans=S@np.array(o.matrix_world)[:3,:]
        co[:]=co@trans[:,:3].T+trans[:,3]
        offset+=n
    tree=BVHTree.FromPolygons(points.tolist(),polys)
    y,p,fov=[math.radians(row[k]) for k in ['yaw','pitch','fov']]
    F=np.array((math.cos(y)*math.cos(p),math.sin(y)*math.cos(p),math.sin(p)))
    R=np.array((-math.sin(y),math.cos(y),0.));U=np.cross(F,R)
    eye=Vector(tuple(row[k] for k in ['cx','cy','cz']))
    rays=(xs-960)[...,None]*R+(540-ys)[...,None]*U+960/math.tan(fov/2)*F
    hit=tree.ray_cast
    return np.array([ids[t] if t!=None else 0 for r in rays.reshape(-1,3).tolist()
                     for t in (hit(eye,r)[2],)],np.uint8).reshape(xs.shape)
start=time.monotonic()
out=[];keys=[]
for i,row in enumerate(rows):
    if len(rows)>40 and i%6 and i not in [659,289,441,367,343,623,481,239]:continue
    out.append(sample(row))
    keys.append(int(row['frame']))
    if len(keys)%12==0:print('tags',len(keys),time.monotonic()-start,flush=True)
np.savez_compressed(dest,x=xs,y=ys,labels=np.stack(out),frame=keys,names=names)
print('projected',dest,len(keys))
