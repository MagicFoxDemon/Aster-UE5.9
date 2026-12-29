"""Normalize valid UV samples, modest pixel filtering and per-chart guard band."""
from pathlib import Path
import hashlib,json
from PIL import Image
import numpy as np

def stats(v):
    p=np.percentile(v,[0,5,25,50,75,95,100])
    return dict(texels=v.size,avg=round(float(v.mean()),5),
                min_p05_p25_p50_p75_p95_max=p.round(4).tolist())

def filter_chart(arr):
    # Binomial 3x3 with no inclusion of texels outside this UV footprint.
    valid=arr>=0
    v=np.maximum(arr,0)
    def blur(x):
        for a in range(2):
            t=np.roll(x,1,axis=a);s=np.roll(x,-1,axis=a)
            if a==0:t[0]=0;s[-1]=0
            else:t[:,0]=0;s[:,-1]=0
            x=(2*x+t+s)*.25
        return x
    z=blur(v)/np.maximum(.001,blur(valid.astype('f')))
    # Fill all missing UV corners from the nearest covered endpoint. The actual
    # UV strip is connected for each V, except the cap and tapered end fans.
    rows=np.nonzero(valid.any(1))[0]
    x=np.arange(arr.shape[1])
    for row in rows:
        ids=np.nonzero(valid[row])[0]
        if len(ids)<len(x):
            z[row]=np.interp(x,ids,z[row,ids])
    for row in np.nonzero(~valid.any(1))[0]:
        z[row]=z[rows[np.abs(rows-row).argmin()]]
    return z

def export(vis,bounds,rigid,here,meta):
    size=vis.shape[0]
    assert vis.shape==(size,size) and np.isfinite(vis).all() and vis.max()<=1.
    tot=0
    stats_by_name={}
    pixel=np.arange(size)+.5
    result=np.full((size,size),np.nan,dtype='f')
    dist=np.full_like(result,np.inf)
    rects=np.array(list(bounds.values()))
    lo,hi=rects[:,0],rects[:,1]
    sep=np.maximum(lo[:,None]-hi[None,:],lo[None,:]-hi[:,None]).max(axis=2)
    np.fill_diagonal(sep,np.inf)
    guard=min(lo.min(),size-hi.max(),sep.min()/2.)
    assert guard>4.
    for key,(a,b) in bounds.items():
        x0,y0=np.ceil(a-.5).astype(int)
        x1,y1=np.floor(b-.5).astype(int)+1
        raw=vis[y0:y1,x0:x1]
        mask=raw>=0
        if key in rigid:
            assert not mask.any()
            filled=np.ones_like(raw)
        else:
            assert mask.mean()>.60,(key,mask.mean())
            tot+=int(mask.sum())
            filled=filter_chart(raw)
            stats_by_name[key]=stats(filled[mask])
        pad=size//40
        l,h=max(0,x0-pad),min(size,x1+pad)
        u,v=max(0,y0-pad),min(size,y1+pad)
        y,x=pixel[u:v,None],pixel[None,l:h]
        distance=np.maximum(abs(y-y.clip(a[1],b[1])),abs(x-x.clip(a[0],b[0])))
        nearest=dist[u:v,l:h]
        closer=distance<nearest
        nearest[closer]=distance[closer]
        block=np.pad(filled,((y0-u,v-y1),(x0-l,h-x1)),mode='edge')
        result[u:v,l:h][closer]=block[closer]
    assert np.isfinite(result).all() and int((vis>=0).sum())==tot
    for key in rigid:
        a,b=bounds[key]
        l,t=np.ceil(a-guard+.01-.5).astype(int)
        r,b=np.floor(b+guard-.01-.5).astype(int)+1
        assert np.all(result[t:b,l:r]==1.)
    out=here/'HairAO.png'
    pixels=np.rint(result.clip(0,1)*255.).astype('uint8')
    Image.fromarray(pixels).save(out,compress_level=8)
    with Image.open(out) as im:
        assert im.mode=='L' and np.array_equal(np.asarray(im),pixels)
        assert 'srgb' not in im.info and 'gamma' not in im.info
    meta.update(coverage=stats(result[vis>=0]),linear='R8',resolution=size,
        minPadPx=round(float(guard),3),neutral=sorted(rigid),names=stats_by_name,
        sha256=hashlib.sha256(out.read_bytes()).hexdigest())
    print(meta['coverage'],meta['sha256'],meta['minPadPx'])
    (here/'stats.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
