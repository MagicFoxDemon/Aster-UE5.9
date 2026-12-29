"""CPU bake of static hair geometry visibility into Laseta's UV0 atlas."""
from pathlib import Path
import os, sys, subprocess, argparse, json, hashlib
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--mesh',type=Path,default=here.parents[1]/'Fringe/mesh_data.npz')
p.add_argument('--work',type=Path,default=here/'temp')
p.add_argument('--embree',type=Path,default=Path('C:/Drives/UE/UE_5.9/Engine'))
p.add_argument('--vs',type=Path,default=Path('C:/Drives/UE/Aster59/BuildTools/AutoSDK/HostWin64/Win64/VS2026/14.50.35717'))
p.add_argument('--sdk',type=Path,default=Path('C:/Program Files (x86)/Windows Kits/10'))
p.add_argument('--samples',type=int,default=256)
p.add_argument('--radius',type=float,default=9.)
p.add_argument('--size',type=int,default=2048)
p.add_argument('--post',action='store_true')
args=p.parse_args()
work=args.work.resolve()
work.mkdir(parents=True,exist_ok=True)
exe=work/'Trace.dll'
em=args.embree/'Source/ThirdParty/Intel/Embree/Deploy/embree-4.3.3'
tools=args.vs/'bin/Hostx64/x64'
inc=args.sdk/'Include/10.0.26100.0'
lib=args.sdk/'Lib/10.0.26100.0'
env=dict(os.environ)
env['PATH']=str(args.embree/'Binaries/Win64')+os.pathsep+str(tools)+os.pathsep+env['PATH']
if not args.post:
    cmd=[tools/'cl.exe','/nologo','/std:c++17','/EHsc','/O2','/fp:fast','/MT','/LD',
         *['/I'+str(f) for f in (args.vs/'include',inc/'ucrt',inc/'um',inc/'shared',em/'include')],
         here/'trace.cpp',em/'VS2015/x64/lib/embree4.lib','/Fe:'+str(exe),'/link',
         *['/LIBPATH:'+str(f) for f in (args.vs/'lib/x64',lib/'ucrt/x64',lib/'um/x64')]]
    subprocess.run(cmd,check=True,cwd=work,env=env)
d=np.load(args.mesh,allow_pickle=False)
rigid={'LH_Knot.L','LH_Knot.R','LH_Horn.L','LH_Horn.R'}
names=sorted(n[:-4] for n in d.files if n.startswith('LH_') and n.endswith('_xyz'))
assert len(names)==88 and rigid.issubset(names)
geo=[]
bounds={}
for name in names:
    xyz=d[name+'_xyz'].astype(float)*1000
    uv=d[name+'_uv'].astype(float)
    bounds[name]=np.array([uv.min((0,1)),uv.max((0,1))])*args.size
    if name in rigid:continue
    a,b,c=xyz.transpose(1,0,2)
    area=np.cross(b-a,c-a)
    assert np.sum(area*(a-a.mean(0)))>0,name
    face=area/np.linalg.norm(area,axis=1,keepdims=True)
    verts,idx=np.unique(xyz.reshape(-1,3),axis=0,return_inverse=True)
    idx=idx.reshape(-1,3)
    normals=np.zeros_like(verts)
    for i in range(3):
        e1=xyz[:,(i+1)%3,:]-xyz[:,i,:]
        e2=xyz[:,(i+2)%3,:]-xyz[:,i,:]
        angle=np.arctan2(np.linalg.norm(area,axis=1),(e1*e2).sum(1))
        np.add.at(normals,idx[:,i],face*angle[:,None])
    normals/=np.linalg.norm(normals,axis=1,keepdims=True)
    geo.append(np.concatenate((xyz,normals[idx],uv),axis=-1))
tri=np.concatenate(geo).astype('f')
assert np.isfinite(tri).all() and tri[:,:,6:].min()>0 and tri[:,:,6:].max()<1
if not args.post:
    tri.tofile(work/'tri.bin')
    import ctypes as ct
    with os.add_dll_directory(str(args.embree/'Binaries/Win64')):
        module=ct.CDLL(str(exe))
        argv=(ct.c_char_p*7)(b'trace',os.fsencode(work/'tri.bin'),os.fsencode(work/'vis.bin'),
                           str(args.size).encode(),str(args.samples).encode(),str(args.radius).encode(),b'8')
        rc=module.runBake(7,argv)
        if rc:raise ValueError('Trace error '+str(rc))
vis=np.fromfile(work/'vis.bin',dtype='f').reshape(args.size,args.size)
print('Ray bake complete. Covered:',int((vis>=0).sum()),flush=True)
from finish import export
export(vis,bounds,rigid,here,dict(meshHash=hashlib.sha256(args.mesh.read_bytes()).hexdigest(),samples=args.samples,radiusMM=args.radius,triangles=len(tri)))
