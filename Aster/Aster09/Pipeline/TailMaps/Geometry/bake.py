"""CPU bake of tail fields into Laseta's UV0 atlas."""
from pathlib import Path
import os, sys, subprocess, argparse, json, hashlib
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
here=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('--work',type=Path,default=here/'temp')
p.add_argument('--embree',type=Path,default=Path('C:/Drives/UE/UE_5.9/Engine'))
p.add_argument('--vs',type=Path,default=Path('C:/Drives/UE/Aster59/BuildTools/AutoSDK/HostWin64/Win64/VS2026/14.50.35717'))
p.add_argument('--sdk',type=Path,default=Path('C:/Program Files (x86)/Windows Kits/10'))
p.add_argument('--samples',type=int,default=192)
p.add_argument('--compiled',action='store_true')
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
assert 0<args.samples<=4096
sources={}
for name,radius in [('Scales',6),('Ridge',6),('Gold',5)]:
    f=np.load(work/('LD_'+name+'.npz'),allow_pickle=False)
    xyz,ix,uv,section=f['xyz'],f['ix'],f['uv'],f['section']
    thickness=np.zeros(len(xyz));along=np.zeros(len(xyz))
    ids=[64,128,192,128,192,255] if name=='Gold' else [64]*len(f['names'])
    for i,tag in enumerate(ids):
        if name=='Scales':continue
        vi=np.unique(ix[section==i])
        assert np.diff(vi).min()==np.diff(vi).max()==1
        v=xyz[vi]
        if tag==255:
            # Collar. Measure opposing points on the ten-sided tube.
            rings=v.reshape(10,20,3)
            thickness[vi]=np.linalg.norm(rings-np.roll(rings,5,axis=0),axis=2).flatten()
            along[vi]=(v[:,1]-v[:,1].min())/np.ptp(v[:,1])
            continue
        # Cross-section of each spine, blade, seat or crystal. Contour points
        # with the same YZ on the two flanks give a physical chord in mm.
        n=12 if name=='Ridge' else 24 if tag==64 else 18
        rings=v[1:-1].reshape(-1,n,3)
        opposite=rings[:,((0 if tag==64 else n//2)-np.arange(n))%n]
        assert np.abs(rings[:,:,1:]-opposite[:,:,1:]).max()<.001
        thickness[vi[1:-1]]=np.abs(rings[:,:,0]-opposite[:,:,0]).flatten()
        center=np.vstack([v[0],rings.mean(1),v[-1]])
        s=np.linalg.norm(np.diff(center,axis=0),axis=1).cumsum()
        along[vi[1:-1]]=np.repeat(s[:-1]/s[-1],n)
        along[vi[-1]]=1.
    assert thickness.min()>=0 and thickness.max()<32.
    d=np.zeros((len(ix),3,13),'f')
    d[:,:,:3]=xyz[ix];d[:,:,3:6]=f['nn'];d[:,:,6:8]=uv
    d[:,:,10]=thickness[ix];d[:,:,11]=np.array(ids)[section,None];d[:,:,12]=along[ix]
    assert np.isfinite(d).all() and uv.min()>0 and uv.max()<1
    print(name,len(ix),thickness.max(),flush=True)
    sources[name]=(f,d,radius,ids)
if not args.post:
    import ctypes as ct
    with os.add_dll_directory(str(args.embree/'Binaries/Win64')):
        embree=ct.CDLL(str(args.embree/'Binaries/Win64/embree4.dll'))
        module=ct.CDLL(str(exe))
        for name,(f,d,radius,ids) in sources.items():
            w,h=f['dims']
            d[:,:,9]=1
            np.concatenate([data for _,data,_,_ in sources.values()]).tofile(work/'tri.bin')
            d[:,:,9]=0
            argv=(ct.c_char_p*8)(b'trace',os.fsencode(work/'tri.bin'),os.fsencode(work/(name+'.bin')),
                            str(w).encode(),str(args.samples).encode(),str(radius).encode(),b'8',str(h).encode())
            rc=module.runBake(8,argv)
            if rc:raise ValueError('Trace error '+str(rc))
            print(name,'Trace done',flush=True)
    (work/'samples.txt').write_text(str(args.samples))
from encode import finish
finish(here,work,sources)
