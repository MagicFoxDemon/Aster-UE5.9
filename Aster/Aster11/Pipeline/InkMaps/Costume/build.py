"""Laseta | artist-driven linear stroke-width weights on UV0. NumPy + Pillow."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PIPE = HERE.parents[1]
if not (PIPE / 'CostumeID' / 'charts.json').is_file():
    PIPE = Path('C:/Drives/UE/Aster08/Pipeline')

# Broad forms carry the silhouette. Decorative metal and separate inserts can
# deliberately read as zero, so that their existing highlights stay clean.
BASE = {1: 159, 2: 128, 3: 198, 4: 168, 5: 0, 6: 108, 7: 207}
NO_INK = ('琥珀主石', '鞋眼', '扣眼', '百合细叶', '护臂葉纹', '靴头压线')
THIN = ('翼纹', '中线菱纹', '百合', '边钉', '银钉', '铆钉', '镶钉', '扣钉', '扣舌', '扣针')
WINGS = [  # ID, 4096 atlas rect. Actual right and left wings share UV0.
    (128,2282,10,2850,2310), (128,2282,2330,2706,4086),
    (128,2870,10,3376,2308), (128,3396,10,4086,2498),
    (64,1274,2910,2262,4086), (64,10,10,620,4086),
    (64,640,10,1254,4086), (64,1274,10,2262,2890),
    (128,2726,2330,3376,2882), (192,3430,2518,4086,3546),
    (192,2726,2902,3058,3506), (192,3078,2902,3410,3506),
    (192,2726,3566,3084,4086),
]

def smooth(a,b,x):
    y = np.clip((x-a)/(b-a),0.,1.)
    return y*y*(3.-2.*y)

def read(src,mode,width,height):
    with Image.open(src) as im:
        assert im.size==(width,height) and im.mode==mode, src
        return np.array(im)

def rects(entries,src_size,n,fill):
    # Match CostumeID's nearest-chart padding even when adjacent parts
    # happen to share the same material class.
    axis=(np.arange(n,dtype=np.float32)+.5)*(src_size/n)
    nearest=np.full((n,n),np.inf,dtype=np.float32)
    labels=np.zeros((n,n),np.uint8)
    out=np.zeros_like(labels)
    for index,(name,k,l,t,r,b) in enumerate(entries):
        dist=(axis-np.clip(axis,l,r))**2
        d2=(axis-np.clip(axis,t,b))[:,None]**2+dist
        yy,xx=np.nonzero(d2<nearest)
        assert len(xx)>0
        u=np.clip((axis[xx]-l)/(r-l),0.,1.)
        v=np.clip((axis[yy]-t)/(b-t),0.,1.)
        val=fill(index,name,k,u,v,yy,xx)
        out[yy,xx]=np.clip(np.rint(val),0,255).astype(np.uint8)
        labels[yy,xx]=k
        np.minimum(nearest,d2,out=nearest)
    return out,labels

def fabrics(p):
    data=json.loads((p/'CostumeID/charts.json').read_text(encoding='utf-8'))
    assert data['resolution']==1024 and data['scale']==32
    assert sum(len(a['charts']) for a in data['atlases'].values())==133
    for slot,d in data['atlases'].items():
        ids=read(p/'CostumeID'/(slot+'ID.png'),'L',1024,1024)
        def weight(i,name,k,u,v,yy,xx):
            if any(s in name for s in NO_INK):return 0
            if any(s in name for s in THIN):return 68+21*v
            if '鞋绳' in name:return 88
            if '圆带头' in name or '圆角带头' in name:return 164
            if '胸针托座' in name:return 106
            if '吊带' in name or '交叉带' in name or '肩带' in name:return 163+22*v
            if '铰轴' in name or '膝甲关节' in name:return 127
            if '立领护颈' in name:return 138+16*v
            if '整裁长靴' in name:return 184+23*smooth(.22,.86,v)
            if '手套' in name:return 183
            if name=='十六褶象牙裙':
                # Hem is shared with the inner return. Sustain its contour on both sides.
                t=np.clip(v*1492/1134,0,1)
                return 150+32*smooth(.55,.97,t)+6*np.cos(32*np.pi*u)
            if name=='共用里布':return 153
            if k==1:return 143+25*smooth(.11,.89,v)
            return BASE[k]
        out,labels=rects(d['charts'],d['source_size'],1024,weight)
        assert np.array_equal(labels*32,ids), slot
        for name,k,l,t,r,b in d['charts']:
            s=1024/d['source_size']
            region=out[int(t*s):int(b*s)+1,int(l*s):int(r*s)+1]
            if any(z in name for z in NO_INK):assert region.max()==0,name
            else:assert region.min()>0,name
        yield slot,out

def dragons(p):
    wing=read(p/'DrakeMaps/Wing/WingField.png','RGBA',2048,2048)
    def wing_width(i,name,k,u,v,y,x):
        if k==64:
            # The front and back of each sail mirror about local V=0.5.
            gate=wing[y,x,2].astype('f')/255.
            return 76+28*gate+16*smooth(.55,.98,1.-abs(v*2.-1.))
        if k==192:
            # V starts at the hook base. Keep a hairline at the very tip.
            return 177-119*smooth(.47,1.,v)
        if i==0:return 186+14*smooth(.10,.88,v)
        if i==8:return 178
        return 171-43*smooth(.28,.98,v)
    w,regions=rects([('',*row) for row in WINGS],4096,2048,wing_width)
    # WingField fills unused space with 128. Only classify real chart samples.
    mask=wing[:,:,3]!=128
    assert np.array_equal(regions[mask],wing[:,:,3][mask])
    assert np.max(w[regions==64])<np.min(w[regions==128])
    yield 'LD_Wings',w

    field=read(p/'TailMaps/Scales/ScaleField.png','RGBA',4096,1024)
    # Ignore the RGB per-cell data. Only a low frequency distinction between
    # the dorsal and ventral rows should affect the external sweep.
    belly=(field[:,:,3]>127).astype('f')
    belly=np.array(Image.fromarray(belly).resize((256,64),Image.Resampling.BOX)
        .resize((2048,512),Image.Resampling.BILINEAR))
    u=(np.arange(2048,dtype='f')+.5)/2048.
    v=(np.arange(512,dtype='f')[:,None]+.5)/512.
    roll=1.-np.abs(2*v-1)
    scales=189-23*belly-14*smooth(.25,.9,roll)-43*smooth(.55,.99,u)
    scales=np.rint(scales).astype(np.uint8)
    assert np.array_equal(scales[4,:],scales[-5,:])
    assert np.abs(np.diff(scales.astype('i'),axis=1)).max()<=2
    yield 'LD_Scales',scales

    ridge=read(p/'TailMaps/Geometry/RidgeField.png','RGBA',2048,1024)
    assert set(np.unique(ridge[:,:,3]))=={64}
    t=ridge[:,:,2].astype('f')/255
    spine=103+23*smooth(0.,.25,t)-69*smooth(.46,1.,t)
    yield 'LD_Ridge',np.array(Image.fromarray(np.rint(spine).astype(np.uint8))
        .resize((1024,512),Image.Resampling.BOX))

    tip=read(p/'TailMaps/Geometry/GoldField.png','RGBA',1024,1024)
    region=tip[:,:,3]
    assert set(np.unique(region))=={64,128,192,255}
    t=tip[:,:,2].astype('f')/255
    width=tip[:,:,1].astype('f')*32/255
    blade=131+34*smooth(1,17,width)-68*smooth(.61,1.,t)
    gold=np.select([region==64,region==128,region==192,region==255],
                   [blade,94,0,139],default=-1)
    assert gold.min()>=0 and np.array_equal(gold==0,region==192)
    yield 'LD_Gold',np.rint(gold).astype(np.uint8)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pipeline',type=Path,default=PIPE)
    ap.add_argument('--out',type=Path,default=HERE)
    ap.add_argument('--check',action='store_true',help='Recompute and compare without changing existing maps')
    args=ap.parse_args()
    if not args.check:args.out.mkdir(parents=True,exist_ok=True)
    seen=set()
    for gen in (fabrics,dragons):
        for slot,w in gen(args.pipeline):
            assert w.dtype==np.uint8 and w.ndim==2 and slot not in seen
            seen.add(slot)
            file=args.out/(slot+'.png')
            stream=io.BytesIO()
            Image.fromarray(w).save(stream,format='PNG',compress_level=7)
            buf=stream.getvalue()
            if not args.check:file.write_bytes(buf)
            with Image.open(file) as chk:
                assert chk.mode=='L' and not chk.info
                assert np.array_equal(np.asarray(chk),w),slot
            print(slot,w.shape[::-1],int(w.min()),int(w.max()),int((w==0).sum()),hashlib.sha256(buf).hexdigest()[:16])
    assert len(seen)==10

if __name__=='__main__':main()
