"""Linear RGBA packing with local, non-bleeding seam expansion."""
import hashlib,json
import numpy as np
from PIL import Image

def smooth(src):
    v=np.pad(src,1)
    v=(v[:-2]+2*v[1:-1]+v[2:])*.25
    return (v[:,:-2]+2*v[:,1:-1]+v[:,2:])*.25

def finish(fout,here,f,args,dims):
    size=args.size
    a=np.fromfile(fout,dtype='f').reshape(size,size,5)
    weight=a[:,:,1]
    assert weight.max()==1 and weight.min()==0
    valid=weight>0
    membrane=a[:,:,4]==64
    assert np.all(a[:,:,3][~membrane]==0)
    assert np.all(a[:,:,2][~membrane]==0)
    visible=a[:,:,0]
    assert np.isfinite(a).all() and 0<=visible.min() and visible.max()<=1
    ext=size//4096*10 if size==4096 else 5
    mask=valid.copy()
    img=np.stack([visible,a[:,:,2]/3,1.-(1.-a[:,:,3])**2,a[:,:,4]/255],axis=-1)
    for k in (0,2):
        tmp=img[:,:,k]
        tmp[mask]=smooth(tmp)[mask]/smooth(mask.astype('f'))[mask]
    for _ in range(ext):
        t=smooth(mask.astype('f'))
        add=~mask&(t>0)
        for k in range(4):
            tmp=img[:,:,k]
            tmp[add]=smooth(tmp)[add]/t[add]
        mask|=add
    img[~mask]=[1.,0.,0.,128/255]
    rgba=np.rint(np.clip(img,0,1)*255).astype(np.uint8)
    rgba[:,:,3]=64*np.rint(rgba[:,:,3]/64).astype(np.uint8)
    assert set(np.unique(rgba[:,:,3]))=={64,128,192}
    assert np.all(rgba[valid,3]==a[valid,4])
    assert not np.any(rgba[valid&~membrane,1:3])
    for side in 'LR':
        ids=np.array([128]*4+[64]*4+[128]+[192]*4)[f['block'+side]]
        q=np.floor(f['uv'+side]*size).astype(int)
        assert np.all(rgba[q[:,:,1],q[:,:,0],3]==ids[:,None])
    stats={}
    for idx in [64,128,192]:
        data=rgba[valid&(a[:,:,4]==idx),:3]
        stats[str(idx)]=dict(valid=len(data),p0_1_5_25_50_75_95_100=np.percentile(data,[0,1,5,25,50,75,95,100],axis=0).round(2).tolist())
    path=here/'WingField.png'
    Image.fromarray(rgba).save(path,compress_level=4)
    with Image.open(path) as im:
        assert im.mode=='RGBA' and np.array_equal(rgba,np.array(im)) and not any(k in im.info for k in ('gamma','srgb'))
    data=dict(size=size,samples=args.samples,AO_radius_mm=8,guard=ext,triangles=len(f['ixL']),valid=int(valid.sum()),overlap=0,mirroredUV=True,
              thickness=dims,channels=stats,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (here/'stats.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
    print('WingField.png',stats['64'],flush=True)
