"""CPU bake of wing fields into Laseta's UV0 atlas."""
from pathlib import Path
import os, sys, subprocess, argparse, json, hashlib
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--mesh',type=Path,default=None)
p.add_argument('--work',type=Path,default=here/'temp')
p.add_argument('--embree',type=Path,default=Path('C:/Drives/UE/UE_5.9/Engine'))
p.add_argument('--vs',type=Path,default=Path('C:/Drives/UE/Aster59/BuildTools/AutoSDK/HostWin64/Win64/VS2026/14.50.35717'))
p.add_argument('--sdk',type=Path,default=Path('C:/Program Files (x86)/Windows Kits/10'))
p.add_argument('--samples',type=int,default=256)
p.add_argument('--compiled',action='store_true')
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
if not args.post and not args.compiled:
    cmd=[tools/'cl.exe','/nologo','/std:c++17','/EHsc','/O2','/fp:fast','/MT','/LD',
         *['/I'+str(f) for f in (args.vs/'include',inc/'ucrt',inc/'um',inc/'shared',em/'include')],
         here/'trace.cpp',em/'VS2015/x64/lib/embree4.lib','/Fe:'+str(exe),'/link',
         *['/LIBPATH:'+str(f) for f in (args.vs/'lib/x64',lib/'ucrt/x64',lib/'um/x64')]]
    subprocess.run(cmd,check=True,cwd=work,env=env)
f=np.load(args.mesh or work/'wings.npz',allow_pickle=False)
assert args.samples>0 and args.size in (2048,4096)
# UV0 is mirrored exactly between the two wings. Use one side for the atlas.
p=f['xyzL']; ix=f['ixL']; uv=f['uvL']; block=f['blockL']
assert np.max(np.abs(f['xyzR']-p*[-1.,1.,1.]))<.001
assert ((p>=[0.,0.,400.])&(p<[480.,480.,880.])).all()
corners=[]
for side in ['L','R']:
    key=np.c_[f['ix'+side].reshape(-1),np.rint(f['uv'+side].reshape(-1,2)*4096*100)]
    corners.append(np.unique(key,axis=0))
assert np.array_equal(*corners)
thickness=np.zeros(len(p))
dims=[]
for i,(start,end,w) in enumerate([(2766,3182,16),(3182,4232,21),(4232,5352,20),(5352,6472,20)]):
    assert np.array_equal(np.unique(ix[block==4+i]),np.arange(start,end))
    m=p[start:end].reshape(-1,w,3)
    n=len(m)//2-1
    a,b=m[:n],m[-2:n:-1]
    delta=np.abs(a-b)
    assert delta[:,:,[0,2]].max()<.001
    t=delta[:,:,1]
    assert t.min()>1.21 and t.max()<2.17
    field=thickness[start:end].reshape(-1,w)
    field[:n]=t;field[-2:n:-1]=t
    field[-1]=t[0];field[n]=t[-1]
    dims.append(dict(panel=str(f['names'][i+4]),pairs=n*w,mm_min_med_max=np.percentile(t,[0,50,100]).round(4).tolist()))
idval=np.where(block>=9,192,np.where((block>=4)&(block<=7),64,128))
d=np.zeros((len(ix),3,12),'f')
d[:,:,:3]=p[ix];d[:,:,3:6]=f['normalL'];d[:,:,6:8]=uv
d[:,:,9]=1;d[:,:,10]=thickness[ix];d[:,:,11]=idval[:,None]
assert np.isfinite(d).all() and uv.min()>0 and uv.max()<1
print('mesh',p.shape,ix.shape,dims,flush=True)
fout=work/'fields.bin'
if not args.post:
    import ctypes as ct
    d.tofile(work/'tri.bin')
    with os.add_dll_directory(str(args.embree/'Binaries/Win64')):
        embree=ct.CDLL(str(args.embree/'Binaries/Win64/embree4.dll'))
        module=ct.CDLL(str(exe))
        argv=(ct.c_char_p*7)(b'trace',os.fsencode(work/'tri.bin'),os.fsencode(fout),
                        str(args.size).encode(),str(args.samples).encode(),b'8',b'8')
        rc=module.runBake(7,argv)
        if rc:raise ValueError('Trace error '+str(rc))
print('Trace done',flush=True)
from encode import finish
finish(fout,here,f,args,dims)
