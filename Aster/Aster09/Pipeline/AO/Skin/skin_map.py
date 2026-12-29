"""Build and rasterize two linear self-visibility fields; run after export_skin.py."""
from pathlib import Path
import sys,json,subprocess,time
import numpy as np
from PIL import Image
tmp=Path(sys.argv[1]).resolve()
out=Path(__file__).resolve().parent
dim=2048
rays=int(sys.argv[2]) if len(sys.argv)>2 else 768
f=np.load(tmp/'skin_data.npz',allow_pickle=False)
labels=f['names'][f['mat']]
exclude=np.isin(f['groups'][f['group'][f['idx']]],['Socket.L','Socket.R','LipReturn','Nose_Lining','Nose_Inset','Nose_Inward']).any(1)
keep=np.isin(labels,['LS Face SDF','LS Body']) & ~exclude
uv=f['uv'][keep]
idx=f['idx'][keep]
vertices=f['pos']
tri=vertices[idx]
a,b,c=tri.transpose(1,0,2)
normal=np.cross(b-a,c-a)
length=np.linalg.norm(normal,axis=1)
normal/=np.maximum(length[:,None],1.e-16)
N=np.zeros_like(vertices)
for i in range(3):
    e=tri[:,(i+1)%3]-tri[:,i]
    g=tri[:,(i+2)%3]-tri[:,i]
    angle=np.arctan2(length,(e*g).sum(1))
    np.add.at(N,idx[:,i],normal*angle[:,None])
N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1.e-16)
chart=(labels[keep]=='LS Body').astype(np.int32)
u,v=uv.mean(1).T
limbs=(chart==1)&(abs(u-.5)>.26)
chart[limbs]=(2+2*(v>.40)+(u>.5))[limbs]
assert uv.min()>0 and uv.max()<1 and set(chart)==set(range(6))
src=np.empty(len(idx),dtype=[('v','<f4',(3,8)),('chart','<i4')])
src['v']=np.concatenate([tri,N[idx],uv],axis=-1)
src['chart']=chart
fn=tmp/'bake.bin'
with fn.open('wb') as f:
    np.array([dim,len(idx),rays],dtype='<i4').tofile(f)
    src.tofile(f)
paths=[tmp/'face.f32',tmp/'body.f32']
start=time.time()
print('Ray bake',len(idx),np.bincount(chart),rays,flush=True)
subprocess.run([str(tmp/'skin_rays.exe'),str(fn),*map(str,paths)],check=True)
print('Seconds',time.time()-start,flush=True)
def smooth(a):
    for axis in [0,1]:
        a=(np.roll(a,-1,axis)+a*2+np.roll(a,1,axis))*.25
    return a
record={'traces_per_lattice_point':rays,'size':dim,'charts':np.bincount(chart).tolist()}
for file,path in zip(['FaceAO','BodyAO'],paths):
    occ=np.fromfile(path,dtype='<f4').reshape(dim,dim)
    valid=(occ>=0)
    assert valid.mean()>.35
    occ[~valid]=0
    w=valid.astype(np.float32)
    for _ in range(3):
        occ=smooth(occ)
        w=smooth(w)
    occ/=np.maximum(w,1.e-8)
    known=valid.copy()
    for _ in range(8):
        occ[~known]=0
        w=smooth(known.astype(np.float32))
        active=(~known)&(w>0)
        occ[active]=smooth(occ)[active]/w[active]
        known|=active
    data=np.rint(np.clip(1-occ,0,1)*255).astype(np.uint8)
    target=out/(file+'.png')
    Image.fromarray(data).save(target,compress_level=4)
    assert np.array_equal(np.asarray(Image.open(target)),data)
    stat=dict(valid=int(valid.sum()),percentiles=np.percentile(data[valid],[0,.1,1,10,50,100]).tolist(),lt245=int((data[valid]<245).sum()))
    print(file,stat)
    record[file]=stat
(out/'stats.json').write_text(json.dumps(record,indent=2))
