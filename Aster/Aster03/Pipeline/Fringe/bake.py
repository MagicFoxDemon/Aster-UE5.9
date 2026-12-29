"""Directional art masks, LS_Face UV. No RGB colour texture input required."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from caster import d,base,bangs
face=d['Head_xyz']*1000
faceuv=d['Head_uv']
hair=np.concatenate([d[k+'_xyz'] for k in bangs])*1000
def raster(P,attrs,S,W,depth=False):
    # barycentric scan of projected target pixels
    attrs=attrs.astype(np.float32)
    at=np.full((S,W,attrs.shape[2]),-1e4,dtype=np.float32)
    A=(P[:,1]-P[:,0]);B=(P[:,2]-P[:,0])
    den=A[:,0]*B[:,1]-A[:,1]*B[:,0]
    lows=np.maximum(np.floor(P.min(1)).astype(int),0)
    highs=np.minimum(np.ceil(P.max(1)).astype(int),(W,S))
    maxwh=(highs-lows).max(0)
    XX=np.arange(0,maxwh[0],dtype='f')[None,:]+.5
    YY=np.arange(0,maxwh[1],dtype='f')[:,None]+.5
    for idx in np.flatnonzero(((highs-lows)>0).all(1) & (np.abs(den)>1e-6)):
        (x0,y0),(x1,y1)=lows[idx],highs[idx]
        dx=XX[:,:x1-x0]+(x0-P[idx,0,0])
        dy=YY[:y1-y0]+(y0-P[idx,0,1])
        wa=(dx*B[idx,1]-dy*B[idx,0])/den[idx]
        wb=(dy*A[idx,0]-dx*A[idx,1])/den[idx]
        ok=(wa>=-1e-5)&(wb>=-1e-5)&(wa+wb<1.00001)
        if not ok.any():continue
        a,b,c=attrs[idx]
        inter=a+(b-a)*wa[ok,None]+(c-a)*wb[ok,None]
        view=at[y0:y1,x0:x1]
        if depth:
            best=inter[:,0]>view[ok][:,0]
            prev=view[ok];prev[best]=inter[best];view[ok]=prev
        else:
            view[ok]=inter
    return at
def sm(v):
    a=np.clip(v,0,1)
    return a*a*(3-2*a)
def projection(xyz,sx,sz):
    x,y,z=np.moveaxis(xyz,-1,0)
    X=(x+sx*y+110)*9
    Y=(1050-z-sz*y)*9
    return np.stack((X,Y),axis=-1)
def bake(out=2048):
    valid=(face[:,:,1].min(1)<-5)&(face[:,:,2].max(1)>867)
    at=raster(faceuv[valid]*out,face[valid],out,out)
    on=(at[:,:,2]>855)&(at[:,:,1]<-5)
    P=at[on];x,y,z=P.T
    sides=sm((np.abs(x)-26)/20)
    # Protect the nose / upper cheek. Allow a few mm of softer side strands.
    strength=sm((z-909+26*sides)/12)*sm((-y-5)/13)*sm((1004-z)/15)
    print('face mask',len(x),len(face[valid]),'hair triangles',len(hair), flush=True)
    maps=[]
    for sx,sz in ((-.29,.258),(0,.242),(.29,.258)):
        coords=projection(hair,sx,sz)
        shadow=raster(coords,-hair[:,:,1:2],2020,1980,True)[:,:,0]
        q=projection(P,sx,sz).astype(int)
        dep=shadow[np.clip(q[:,1],0,2019),np.clip(q[:,0],0,1979)]+y
        shade=sm((dep+.9)/1.35)*strength
        arr=np.zeros((out,out),np.uint8)
        arr[on]=np.uint8(np.clip(shade*255+.5,0,255))
        sample=Image.fromarray(arr)
        # One compact edge core plus a faint falloff farther away from the strand.
        kernel=out/2048
        core=np.array(sample.filter(ImageFilter.GaussianBlur(2.2*kernel)),dtype='f')
        spread=np.array(sample.filter(ImageFilter.GaussianBlur(6.5*kernel)),dtype='f')
        maps.append(np.uint8(np.clip((.80*core+.20*spread)+.5,0,255)))
        print('cast',sx,dep.max(),(shade>.25).sum(),flush=True)
    target=np.stack(maps,axis=-1)
    Image.fromarray(target).save(base/'LS_Bangs03.png')
    return target
def preview(maps,filename='Inspect.png'):
    # Orthographic coverage check with geometric eye openings and hair silhouette.
    N=620
    def screen(xyz): return np.stack([(xyz[:,:,0]+77)*4,(1000-xyz[:,:,2])*4],axis=-1)
    attrib=np.concatenate([-face[:,:,1:2],faceuv],axis=-1)
    screenface=raster(screen(face),attrib,N,N,True)
    screenhair=raster(screen(hair),-hair[:,:,1:2],N,N,True)[:,:,0]
    inds=np.clip((screenface[:,:,1:]*maps.shape[0]).astype(int),0,maps.shape[0]-1)
    s=maps[inds[:,:,1],inds[:,:,0]]
    pcs=[]
    for layer in range(3):
        col=np.empty((N,N,3),np.uint8)
        col[:]=[51,65,82]
        body=screenface[:,:,0]>0
        col[body]=(np.array([251,233,213])-(s[:,:,layer][body,None]/255)*np.array([36,100,68]))
        front=screenhair>screenface[:,:,0]
        col[front]=[179,78,107]
        eye=(screenface[:,:,0]<=0)&(screenhair<0)
        col[eye]=[69,95,121]
        pcs.append(col)
    Image.fromarray(np.concatenate(pcs,axis=1)).save(base/filename)
if __name__=='__main__':
    out=bake()
    preview(out)
