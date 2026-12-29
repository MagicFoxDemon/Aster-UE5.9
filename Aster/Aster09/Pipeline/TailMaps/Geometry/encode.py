"""Pack linear data into PNG files. The 12 px gutters are split equally."""
import json,hashlib
import numpy as np
from PIL import Image

def filter_ao(a):
    # Normalize a 3x3 binomial kernel by the surface support near UV edges.
    tmp=a[:,:,:2].copy()
    for axis in (0,1):
        tmp=2.*tmp+np.roll(tmp,1,axis)+np.roll(tmp,-1,axis)
    return tmp[:,:,0]/np.maximum(tmp[:,:,1],1.)

def fill(a,valid):
    # Fill the gaps in pole fans from local neighbours inside this chart only.
    y,x=np.nonzero(~valid)
    if not len(y):return a
    kernel=np.pad(np.where(valid[...,None],a,0.),((1,1),(1,1),(0,0)))
    ok=np.pad(valid,1)
    y+=1;x+=1
    while len(y):
        v=np.zeros((len(y),a.shape[-1]),'f')
        n=np.zeros(len(y),int)
        for i,j in ((-1,0),(0,-1),(1,0),(0,1)):
            v+=kernel[y+i,x+j]
            n+=ok[y+i,x+j]
        has=n>0
        assert has.any()
        kernel[y[has],x[has]]=v[has]/n[has,None]
        ok[y[has],x[has]]=True
        y,x=y[~has],x[~has]
    return kernel[1:-1,1:-1]

def finish(here,work,sources):
    info={'samples':int((work/'samples.txt').read_text()),'millimeters':'Laseta.blend rest pose before UE scene 1.5x scale','triangles':sum(len(data) for f,data,radius,ids in sources.values())}
    for name,(f,d,radius,ids) in sources.items():
        w,h=map(int,f['dims'])
        a=np.fromfile(work/(name+'.bin'),dtype='f').reshape(h,w,5)
        assert np.isfinite(a).all() and a[:,:,1].max()==1
        a[:,:,0]=filter_ao(a)
        field=name!='Scales'
        pixels=np.zeros((h,w,4 if field else 1),np.uint8)
        done=np.zeros((h,w),bool)
        charts=[]
        for i,(l,t,r,b) in enumerate(f['bounds']):
            a0=a[t:b,l:r]
            valid=a0[:,:,1]>0
            assert valid.any() and (a0[:,:,4][valid]==ids[i]).all()
            core=a0[:,:,[0,2,3]] if field else a0[:,:,:1]
            sub=fill(core,valid)
            if field:sub[:,:,1]/=32.
            assert sub.min()>=-1e-4 and sub.max()<=1.0001
            sub=np.rint(np.clip(sub,0.,1.)*255.).astype(np.uint8)
            x0=0 if l<=10 else l-6
            y0=0 if t<=10 else t-6
            x1=w if w-r<=10 else r+6
            y1=h if h-b<=10 else b+6
            assert not done[y0:y1,x0:x1].any()
            done[y0:y1,x0:x1]=True
            pixels[y0:y1,x0:x1,:sub.shape[-1]]=np.pad(sub,((t-y0,y1-b),(l-x0,x1-r),(0,0)),mode='edge')
            if field:pixels[y0:y1,x0:x1,3]=ids[i]
            chart={'island':str(f['names'][i]),'pixels':int(valid.sum()),'AO_min_p05_p50_max':np.percentile(a0[:,:,0][valid],[0,5,50,100]).round(5).tolist()}
            if field:
                chart.update(id=ids[i],max_mm=round(float(a0[:,:,2][valid].max()),5))
            charts.append(chart)
        assert done.all()
        if not field:pixels=pixels[:,:,0]
        out=here/(name+('Field.png' if field else 'AO.png'))
        Image.fromarray(pixels).save(out,compress_level=6)
        with Image.open(out) as im:
            assert np.array_equal(np.asarray(im),pixels) and not im.info
        info[out.name]={'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'size':[w,h],'radius_mm':radius,'covered_texels':int((a[:,:,1]>0).sum()),'overlap_texels':int((a[:,:,1]>1).sum()),'charts':charts}
        print(out.name,info[out.name]['sha256'],flush=True)
    (here/'report.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
