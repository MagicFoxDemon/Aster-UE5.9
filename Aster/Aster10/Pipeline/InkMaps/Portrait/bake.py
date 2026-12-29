"""Generate Laseta ink width maps from UV0, source rig partitions and Aster hair fields."""
import argparse
from pathlib import Path
import hashlib
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
N=2048

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)

def save(dst,slot,data):
    pixels=np.clip(np.rint(data),0,255).astype(np.uint8)
    fn=dst/(slot+'.png')
    Image.fromarray(pixels).save(fn,compress_level=7)
    with Image.open(fn) as im:
        assert im.mode=='L' and not im.info and np.array_equal(np.asarray(im),pixels)
    print(slot, pixels.shape,'range',pixels.min(),pixels.max(), 'sha256',hashlib.sha256(fn.read_bytes()).hexdigest())
    return pixels

def hair(src):
    # HairFlow is the artist-approved root-to-tip arc coordinate, padded per island.
    # Reconstruct the same chart ownership in order to use different profiles by role.
    flow=np.asarray(Image.open(src/'Flow/HairFlow.png'))
    horns=np.asarray(Image.open(src/'DrakeMaps/Horn/HornField.png'))
    assert flow.shape==horns.shape==(N,N,4)
    result=np.zeros((N,N),np.float32)
    nearest=np.full((N,N),np.inf,np.float32)
    pixel=np.arange(N,dtype=np.float64)+.5
    count=0
    with np.load(src/'Fringe/mesh_data.npz',allow_pickle=False) as geo:
        names=sorted(k[:-3] for k in geo.files if k.startswith('LH_') and k.endswith('_uv'))
        assert len(names)==88
        for key in names:
            uv=geo[key+'_uv'].reshape(-1,2).astype(np.float64)*N
            lo=uv.min(0)
            hi=uv.max(0)
            x0,y0=np.maximum(0,np.floor(lo-N/48.-1).astype(int))
            x1,y1=np.minimum(N,np.ceil(hi+N/48.+1).astype(int))
            u=pixel[None,x0:x1]
            v=pixel[y0:y1,None]
            dist=np.maximum(abs(u-u.clip(lo[0],hi[0])),abs(v-v.clip(lo[1],hi[1])))
            zone=np.s_[y0:y1,x0:x1]
            valid=dist<nearest[zone]
            nearest[zone][valid]=dist[valid]
            target=result[zone]
            r,g,f,a=flow[zone].astype(np.float32).transpose(2,0,1)/255.
            if key.startswith('LH_Horn'):
                # HornField already extrapolates into the collapsed cap and margin.
                t=horns[zone][:,:,2].astype(np.float32)/255.
                axis=np.clip((v-lo[1])/(hi[1]-lo[1]),0.,1.)
                t=np.where(horns[zone][:,:,3]>0,t,axis)
                value=191.+14.*smooth(.05,.34,t)-47.*smooth(.59,.92,t)-57.*smooth(.925,1.,t)
            elif key.startswith('LH_Knot'):
                value=158.+12.*np.cos((v-lo[1])/(hi[1]-lo[1])*2.*np.pi)
                value=np.broadcast_to(value,dist.shape)
            elif key=='LH_Cap':
                value=125.+40.*smooth(.14,.82,r)
            else:
                # Smaller filaments have a thin outline even at their widest point.
                # Avoid overlining the 9 fringe charts that reveal the brow overlay.
                strand=key.split('.')[0][3:]
                fine='Thread' in strand or strand.startswith('Silk') or strand in ('CrownLine','TempleFly')
                braid=strand.startswith('Weave')
                body=146. if fine else (182. if braid else 207.)
                if strand.startswith('Inner'):
                    body=169.
                rise=.82+.18*smooth(.025,.27,r)
                width=body*rise*(1.-f*.14)
                width*=1.-.08*(1.-abs(g*2.-1.))**2
                end=.66 if braid else .28
                value=width*(1.-(1.-end)*smooth(.70,.997,r))
                value*=1.-.16*f*smooth(.42,.90,r)
                if not braid:
                    assert (value[dist==0].max()>95 and value[(dist==0)&(r>.98)].max()<66),key
                count+=1
            target[valid]=value[valid]
    assert count==83 and np.isfinite(nearest).all() and result.min()>0
    return result

def width_skin(P,group):
    # Function of rest position, not screen-space orientation. Shared vertices and
    # duplicate UV seams should return the same value on either side.
    x,y,z=(1000.*P).T
    side=np.abs(x)
    neck=137.+12.*smooth(12.,23.,side)
    head=156.+12.*smooth(3.,20.,side)-34.*smooth(921.,1003.,z)
    # The lower face needs an unbroken external silhouette. Protect lips, nostril
    # liner and lid geometry, including the adjacent skin on the front of the face.
    front=1.-smooth(-54.,-30.,y)
    cheek=(1.-smooth(38.,50.,side))*smooth(875.,884.,z)*(1.-smooth(948.,968.,z))
    head*=1.-.56*front*cheek
    lip=np.sqrt((side/16.)**2+((z-890.)/6.)**2)
    eye=np.sqrt(((side-31.)/18.5)**2+((z-925.)/14.5)**2)
    nose=np.sqrt((side/4.)**2+((z-906.)/4.5)**2)
    head*=1.-(1.-smooth(1.,1.55,lip))*(1.-smooth(-51.,-41.,y))
    head*=1.-(1.-smooth(1.09,1.33,eye))*(1.-smooth(-35.,-27.,y))
    head*=1.-(1.-smooth(.69,1.70,nose))*(1.-smooth(-65.,-59.,y))
    # Shoulders and large leg contours receive more weight than forearms and waist.
    arm=smooth(73.,114.,side)*smooth(539.,657.,z)
    leg=1.-smooth(482.,548.,z)
    shoulder=np.exp(-((z-768.)/31.)**2)*smooth(35.,100.,side)
    elbow=np.exp(-((z-680.)/29.)**2)
    knee=np.exp(-((z-331.)/27.)**2)
    body=140.+26.*shoulder+arm*(13.+16.*elbow)+leg*(16.+11.*knee)
    body+=10.*smooth(32.,65.,side)*(1.-arm)*(1.-leg)
    # Keep the back uninterrupted, even at the UV seam between the spine halves.
    base=body+smooth(797.,821.,z)*(neck-body)
    result=base+smooth(854.,867.,z)*(head-base)
    protected=np.isin(group,['LipRim','LipReturn','Socket.L','Socket.R','LidRim.L','LidRim.R','Nose_Lining','Nose_Inset','Nose_Inward'])
    result[protected]=0.
    return result

def raster(uv,value):
    # Rasterize triangles only on the occupied UV islands. Two independent charts
    # might touch at an edge, so enforce the same value on shared vertices first.
    grid=uv*N-.5
    out=np.full((N,N),-1.,dtype=np.float32)
    for j in range(0,len(grid),256):
        tri=grid[j:j+256]
        weights=value[j:j+256]
        x0,y0=np.ceil(tri.min(axis=1)).astype(int).T
        x1,y1=np.floor(tri.max(axis=1)).astype(int).T
        n=x1+1-x0
        count=n*(y1+1-y0)
        i=np.repeat(np.arange(len(tri)),count)
        local=np.arange(len(i))-(count.cumsum()-count)[i]
        x=x0[i]+local%n[i]
        y=y0[i]+local//n[i]
        a,b,c=tri.transpose(1,0,2)
        bx,by=(b-a).T
        cx,cy=(c-a).T
        det=bx*cy-by*cx
        dx=x-a[i,0]
        dy=y-a[i,1]
        good=np.abs(det[i])>1e-10
        denom=np.where(good,det[i],1.)
        s=(dx*cy[i]-dy*cx[i])/denom
        t=(dy*bx[i]-dx*by[i])/denom
        good&=(s>=-1e-8)&(t>=-1e-8)&(s+t<=1.+1e-8)
        interp=weights[i,0]*(1.-s-t)+weights[i,1]*s+weights[i,2]*t
        out[y[good],x[good]]=interp[good]
    assert (out>=0).sum()>1400000
    # Eight-pixel normalized expansion. Solid black is valid paint. Fill only the
    # unoccupied UV margins, not the protected pieces represented by black.
    valid=out>=0.
    out[~valid]=0.
    for _ in range(8):
        num=out.copy()
        den=valid.astype(np.float32)
        for axis in (1,0):
            num=np.roll(num,1,axis)+np.roll(num,-1,axis)+2.*num
            den=np.roll(den,1,axis)+np.roll(den,-1,axis)+2.*den
        mask=(~valid)&(den>0)
        out[mask]=num[mask]/den[mask]
        valid|=mask
    return out

def skin(source,out):
    with np.load(source,allow_pickle=False) as z:
        idx=z['idx']
        mat=z['names'][z['mat']]
        uv=z['uv']
        group=z['groups'][z['group']]
        pos=z['pos']
    assert uv.min()>=0 and uv.max()<=1.
    per_vertex=width_skin(pos,group)
    rim=np.isin(group[idx],['LipReturn','Socket.L','Socket.R','Nose_Lining','Nose_Inset','Nose_Inward']).any(1)
    face=mat=='LS Face SDF'
    body=mat=='LS Body'
    assert (face&~rim).sum()==18604 and body.sum()==14094
    samples=[]
    seam=np.intersect1d(idx[face],idx[body])
    assert len(seam)==62
    for select,slot in [(face,'LS_Face'),(body,'LS_Skin')]:
        weights=per_vertex[idx].copy()
        weights[rim]=0.
        data=raster(uv[select],weights[select])
        if slot=='LS_Face':
            # Protect all UVs of the socket returns, lip returns and nasal lining,
            # including sub-texel triangles on their thin strips and collapsed ends.
            for poly in uv[face&rim]:
                a,b=np.floor(poly.min(0)*N).astype(int)
                c,d=np.ceil(poly.max(0)*N).astype(int)
                data[max(0,b-2):d+2,max(0,a-2):c+2]=0.
            k=np.rint(uv[face&rim].reshape(-1,2)*N-.5).astype(int)
            assert data[k[:,1],k[:,0]].max()==0
        else:
            # Center of the navel is painted by BlossomSkin.ush in UV space.
            uvcoord=(np.arange(N,dtype=np.float32)+.5)/N
            hollow=np.hypot((uvcoord[None,:]-.4999)/.008,(uvcoord[:,None]-.3906)/.015)
            data*=smooth(.9,2.,hollow)
            assert data[round(.3906*N),round(.4999*N)]==0
        pixels=save(out,slot,data)
        si=idx[select].ravel()
        xy=uv[select].reshape(-1,2)
        pts=np.array([xy[np.where(si==q)[0][0]] for q in seam])
        xx,yy=np.floor(pts*N).astype(int).T
        samples.append(pixels[yy,xx].astype(int))
    d=np.abs(samples[0]-samples[1])
    assert d.max()<=3 and samples[0].min()>125
    print(len(seam),'shared neck points, mean / max U8 difference',round(d.mean(),3),int(d.max()))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--pipeline',type=Path,default=HERE.parents[1])
    ap.add_argument('--geometry',type=Path,default=HERE/'skin_data.npz')
    ap.add_argument('--out',type=Path,default=HERE)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    save(args.out,'LH_Hair',hair(args.pipeline))
    skin(args.geometry,args.out)
    for name in ('LS_Nose','LS_Features'):
        save(args.out,name,np.zeros((256,256),dtype=np.uint8))
