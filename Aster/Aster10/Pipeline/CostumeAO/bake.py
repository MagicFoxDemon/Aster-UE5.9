"""CPU bake of costume self visibility into Laseta's UV0 atlas."""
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
p.add_argument('--samples',type=int,default=160)
p.add_argument('--compiled',action='store_true')
p.add_argument('--only',nargs='*')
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
d=np.load(args.mesh or work/'costume.npz',allow_pickle=False)
geo={}
radii={'LA_Trim':5.,'LA_Breastplate':7.,'LA_Pauldron':7.,'LA_Pleats':8.,'LL_Gauntlet_Boot':6.,'LS_Lining':5.}
for name in sorted(d.files):
    if name.endswith('_idx'):continue
    mat,obj=name.split('__')
    assert mat in radii
    a=d[name]
    assert np.isfinite(a).all() and a[:,:,6:].min()>0 and a[:,:,6:].max()<1
    g=np.zeros((len(a),3,2),'f')
    if mat=='LA_Trim':g[:,:,0]=(a[:,:,0].mean(1)>82)[:,None]
    elif mat=='LA_Pauldron':g[:,:,0]=2
    elif mat=='LA_Pleats':g[:,:,0]=3+(a[:,:,7].mean(1)<.369)[:,None]
    elif mat=='LS_Lining':g[:,:,0]=5
    elif mat=='LL_Gauntlet_Boot':
        g[:,:,0]=dict(zip(['LL_Boot.L','LL_Boot.R','LL_Palm.L','LL_Palm.R','LL_Gaunt.L','LL_Gaunt.R'],range(6,12)))[obj]
    geo[name]=np.concatenate((a,g),axis=2)
def smooth(src):
    v=np.pad(src,1)
    v=(v[:-2]+2*v[1:-1]+v[2:])*.25
    return (v[:,:-2]+2*v[:,1:-1]+v[:,2:])*.25
def guard_band(a,valid,distance):
    # Only expand into uncovered texels. Keep the first neighbours at each iteration.
    cur=a.copy()
    mask=valid.copy()
    for _ in range(distance):
        q=smooth(mask.astype('f'))
        add=(q>0)&~mask
        cur[add]=smooth(cur)[add]/q[add]
        mask|=add
    cur[~mask]=1.
    return cur
def render(target,dist):
    tri=[]
    for name,a in geo.items():
        mat=name.split('__')[0]
        receiver=mat==target
        if not receiver and not ({mat,target}<={'LA_Trim','LA_Breastplate'}):continue
        a[:,:,9]=float(receiver)
        tri.append(a)
    tri=np.concatenate(tri,axis=0).astype('f')
    assert np.isfinite(tri).all()
    fout=work/(target+'.bin')
    if not args.post:
        tri.tofile(work/'tri.bin')
        import ctypes as ct
        with os.add_dll_directory(str(args.embree/'Binaries/Win64')):
            embree=ct.CDLL(str(args.embree/'Binaries/Win64/embree4.dll'))
            module=ct.CDLL(str(exe))
            argv=(ct.c_char_p*7)(b'trace',os.fsencode(work/'tri.bin'),os.fsencode(fout),
                            str(args.size).encode(),str(args.samples).encode(),str(dist).encode(),b'8')
            rc=module.runBake(7,argv)
            if rc:raise ValueError('Trace error '+str(rc))
    values=np.fromfile(fout,dtype='f').reshape(args.size,args.size,2)
    total,weight=values[:,:,0],values[:,:,1]
    valid=weight>0
    assert valid.mean()>.15
    vis=total/np.maximum(weight,1.)
    blurred=smooth(vis)/np.maximum(.001,smooth(valid.astype('f')))
    blurred[~valid]=0
    out=guard_band(blurred,valid,12)
    assert np.isfinite(out).all() and out.min()>=-1e-6 and out.max()<=1.00001
    pixels=np.rint(255*np.clip(out,0,1)).astype('uint8')
    path=here/(target+'AO.png')
    Image.fromarray(pixels).save(path,compress_level=4)
    with Image.open(path) as im:
        assert im.mode=='L' and np.array_equal(pixels,np.array(im)) and not any(k in im.info for k in ('gamma','srgb'))
    p=out[valid]
    result=dict(radius_mm=dist,triangles=int(tri[:,0,9].sum()),receivers=[k for k in geo if k.startswith(target+'__')],
        texels=int(valid.sum()),overlap=int((weight>1).sum()),max_layers=int(weight.max()),
        mean=round(float(p.mean()),5),p0_1_5_25_50_75_95_100=np.percentile(p,[0,1,5,25,50,75,95,100]).round(4).tolist(),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(target,result,flush=True)
    return result
meta=dict(size=args.size,samples=args.samples,guard=12,linear='R8',material={})
for target,dist in radii.items():
    if not args.only or target in args.only:
        print('Begin',target,flush=True)
        meta['material'][target]=render(target,dist)
if not args.only:(here/'stats.json').write_text(json.dumps(meta,indent=2))
