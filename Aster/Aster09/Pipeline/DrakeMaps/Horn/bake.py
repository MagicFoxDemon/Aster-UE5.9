"""Bake Laseta's two LH_Horn charts from the actual geometric rings and isolated visibility."""
import os, sys
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='5'
import argparse, ctypes as ct, hashlib, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image

here = Path(__file__).resolve().parent
pipeline = here.parents[1]
p = argparse.ArgumentParser()
p.add_argument('--mesh', type=Path, default=pipeline/'Fringe/mesh_data.npz')
p.add_argument('--trace', type=Path, default=pipeline/'AO/Hair/trace.cpp')
p.add_argument('--work', type=Path, default=here/'temp')
p.add_argument('--embree',type=Path,default=Path('C:/Drives/UE/UE_5.9/Engine'))
p.add_argument('--vs',type=Path,default=Path('C:/Drives/UE/Aster59/BuildTools/AutoSDK/HostWin64/Win64/VS2026/14.50.35717'))
p.add_argument('--sdk',type=Path,default=Path('C:/Program Files (x86)/Windows Kits/10'))
p.add_argument('--samples', type=int, default=768)
p.add_argument('--radius', type=float, default=8.)
args=p.parse_args()
size=2048
guard=4
scale_mm=45.
names=('LH_Horn.L','LH_Horn.R')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def bake_visibility(work,tri):
    exe=work/'Trace.dll'
    trace=work/'trace.cpp'
    src=args.trace.read_text(encoding='utf-8')
    assert 'threads=8' in src
    trace.write_text(src.replace('threads=8','threads=5'), encoding='utf-8')
    em=args.embree/'Source/ThirdParty/Intel/Embree/Deploy/embree-4.3.3'
    tools=args.vs/'bin/Hostx64/x64'
    inc=args.sdk/'Include/10.0.26100.0'
    lib=args.sdk/'Lib/10.0.26100.0'
    env=dict(os.environ)
    env['PATH']=str(args.embree/'Binaries/Win64')+os.pathsep+str(tools)+os.pathsep+env['PATH']
    cmd=[tools/'cl.exe','/nologo','/std:c++17','/EHsc','/O2','/fp:fast','/MT','/LD',
         *['/I'+str(f) for f in (args.vs/'include',inc/'ucrt',inc/'um',inc/'shared',em/'include')],
         trace,em/'VS2015/x64/lib/embree4.lib','/Fe:'+str(exe),'/link',
         *['/LIBPATH:'+str(f) for f in (args.vs/'lib/x64',lib/'ucrt/x64',lib/'um/x64')]]
    subprocess.run(cmd,check=True,cwd=work,env=env)
    tri.astype('f').tofile(work/'tri.bin')
    with os.add_dll_directory(str(args.embree/'Binaries/Win64')):
        tbb=ct.CDLL(str(args.embree/'Binaries/Win64/tbb12.dll'))
        embree=ct.CDLL(str(args.embree/'Binaries/Win64/embree4.dll'))
        mod=ct.CDLL(str(exe))
        argv=(ct.c_char_p*7)(b'trace',os.fsencode(work/'tri.bin'),os.fsencode(work/'vis.bin'),
                            str(size).encode(),str(args.samples).encode(),str(args.radius).encode(),b'5')
        rc=mod.runBake(7,argv)
        if rc:raise ValueError('Embree error '+str(rc))
    return np.fromfile(work/'vis.bin',dtype='f').reshape(size,size)

def prepare(tris,uv):
    a,b,c=tris.transpose(1,0,2)
    area=np.cross(b-a,c-a)
    assert np.sum(area*(a-a.mean(0)))>0
    normal=area/np.linalg.norm(area,axis=1,keepdims=True)
    vertices,idx=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
    idx=idx.reshape(-1,3)
    normals=np.zeros_like(vertices)
    for k in range(3):
        e1=tris[:,(k+1)%3,:]-tris[:,k,:]
        e2=tris[:,(k+2)%3,:]-tris[:,k,:]
        angle=np.arctan2(np.linalg.norm(area,axis=1),(e1*e2).sum(1))
        np.add.at(normals,idx[:,k],normal*angle[:,None])
    normals/=np.linalg.norm(normals,axis=1,keepdims=True)
    data=np.concatenate((tris,normals[idx],uv),axis=-1)
    assert np.isfinite(data).all()
    # For a mesh ring, measure the full width through its opposite vertex.
    pts=tris.reshape(-1,3)
    tex=uv.reshape(-1,2)
    v=np.unique(tex[:,1])
    assert len(v)==64
    diameters=np.zeros((len(v),25))
    centers=[]
    for k,step in enumerate(v):
        mask=tex[:,1]==step
        ring=np.unique(np.column_stack((tex[mask,0],pts[mask])),axis=0)
        if k in (0,len(v)-1):
            assert np.ptp(ring[:,1:],axis=0).max()<1.e-4
            centers.append(ring[0,1:])
            continue
        assert len(ring)==25 and np.allclose(ring[0,1:],ring[-1,1:])
        if k==1:u=ring[:,0]
        assert np.allclose(ring[:,0],u)
        section=ring[:-1,1:]
        centers.append(section.mean(0))
        diameters[k,:-1]=np.linalg.norm(section-np.roll(section,12,axis=0),axis=1)
        diameters[k,-1]=diameters[k,0]
    assert diameters.max()<=scale_mm
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(centers,axis=0),axis=1))]
    assert np.all(np.diff(arc)>0)
    return data,(u*size,v*size,diameters,arc)

def export(vis,charts,geo):
    result=np.zeros((size,size,4),dtype=np.uint8)
    result[...,0]=255
    stats=dict(size=size,linear=True,diameterScaleMM=scale_mm,aoRadiusMM=args.radius,
               samples=args.samples,triangles=len(geo),uvPadding=guard,
               meshSHA256=sha(args.mesh),traceSHA256=sha(args.trace),charts={})
    for key,(u,v,d,arc) in charts.items():
        l,t,r,b=np.floor(u[0]).astype(int),np.floor(v[0]).astype(int),np.ceil(u[-1]).astype(int),np.ceil(v[-1]).astype(int)
        local=vis[t:b,l:r].astype(float)
        mask=local>=0
        assert mask.mean()>.955
        # Two collapsed pole fans leave triangular gaps. Fill from the nearest
        # sampled texel in the same island. The side seam repeats around U.
        for _ in range(12):
            ok=local>=0
            if ok.all():break
            total=np.zeros_like(local)
            cnt=np.zeros_like(local)
            bordered=np.pad(local,1,constant_values=-1.)
            for dy,dx in [(1,0),(0,1),(1,2),(2,1)]:
                q=bordered[dy:dy+len(local),dx:dx+local.shape[1]]
                total+=np.maximum(0.,q)
                cnt+=q>=0
            local=np.where(ok|(cnt==0),local,total/np.maximum(1,cnt))
        assert np.all(local>=0)
        def binomial(x,axis,mode):
            return (x*2+np.take(x,range(-1,x.shape[axis]-1),axis=axis,mode=mode)
                   +np.take(x,range(1,x.shape[axis]+1),axis=axis,mode=mode))*.25
        ao=binomial(binomial(local,1,'wrap'),0,'clip')
        x=np.arange(l,r)+.5
        y=np.arange(t,b)+.5
        q=np.array([np.interp(x,u,width) for width in d])
        widths=np.stack([np.interp(y,v,w) for w in q.T],axis=1)
        progress=np.interp(y,v,arc/arc[-1])
        patch=np.ones((*local.shape,4))
        patch[...,0]=ao
        patch[...,1]=widths/scale_mm
        patch[...,2]=progress[:,None]
        g=guard
        area=result[t-g:b+g,l-g:r+g]
        assert not area[:,:,3].any()
        area[:]=np.rint(np.pad(patch,((g,g),(g,g),(0,0)),mode='edge')*255).clip(0,255).astype('u1')
        assert np.all(np.diff(area[:,:,2].astype(int),axis=0)>=0)
        stats['charts'][key]=dict(uvBounds4096=[float(u[0]*2),float(v[0]*2),float(u[-1]*2),float(v[-1]*2)],
            ringCount=len(v)-2,verticesPerRing=len(u)-1,arcMM=float(arc[-1]),maxDiameterMM=float(d.max()),
            aoQuantiles=np.quantile(ao[mask],[0,.01,.1,.5,1]).round(5).tolist(),
            visibleTexels=int(mask.sum()),arcByRing=np.round(arc/arc[-1],6).tolist(),
            diameterMeanMM=np.round(d[:,:24].mean(1),4).tolist())
        print(key,'AO',stats['charts'][key]['aoQuantiles'],'length mm',arc[-1],'max diameter mm',d.max())
    with np.load(args.mesh,allow_pickle=False) as source:
        for key in source.files:
            if not key.startswith('LH_') or not key.endswith('_uv'):continue
            uv=source[key].reshape(-1,2)*size
            x0,y0=np.floor(uv.min(0)).astype(int)-1
            x1,y1=np.ceil(uv.max(0)).astype(int)+1
            expected=255 if key[:-3] in charts else 0
            assert np.all(result[y0:y1,x0:x1,3]==expected),key
    out=here/'HornField.png'
    Image.fromarray(result).save(out,compress_level=7)
    assert np.array_equal(np.asarray(Image.open(out)),result)
    stats['sha256']=sha(out)
    (here/'stats.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    print(out,stats['sha256'])

with np.load(args.mesh,allow_pickle=False) as source:
    geos,charts=[],{}
    for key in names:
        g,chart=prepare(source[key+'_xyz'].astype(float)*1000.,source[key+'_uv'].astype(float))
        geos.append(g)
        charts[key]=chart
geo=np.concatenate(geos)
args.work.mkdir(exist_ok=True,parents=True)
vis=bake_visibility(args.work.resolve(),geo)
export(vis,charts,geo)
