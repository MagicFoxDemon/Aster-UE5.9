"""Calculate LH_Hair per-piece cast mask using its non-overlapping atlas layout."""
from pathlib import Path
import numpy as np, json
from PIL import Image
base=Path(__file__).resolve().parent
d=np.load(base/'mesh_data.npz')
pieces=[k[:-3] for k in d if k.startswith('LH_') and k.endswith('_uv')]
groups={'Temple','TempleFly','TempleSecond','NosePetal','MiddleSweep','LongFramingLock','SilkFringe','SilkSplit','Split','Spiral','SilkTemple','CloseCurl','FrameThread','FrameInner'}
bangs=[k for k in pieces if k[3:].split('.')[0] in groups]
def process():
    N=2048
    mask=np.zeros((N,N),np.uint8)
    for k in bangs:
        uv=d[k+'_uv']*N
        x0,y0=np.floor(uv.min((0,1))).astype(int)-4
        x1,y1=np.ceil(uv.max((0,1))).astype(int)+4
        mask[max(y0,0):y1,max(x0,0):x1]=255
    for k in pieces:
        uv=d[k+'_uv']*N
        x0,y0=np.floor(uv.min((0,1))).astype(int)
        x1,y1=np.ceil(uv.max((0,1))).astype(int)
        box=mask[y0:y1,x0:x1]
        assert np.all(box==(255 if k in bangs else 0)), k
    print(len(bangs),len(pieces),bangs)
    (base/'sections.json').write_text(json.dumps({'mask_white':bangs,'mask_black':[k for k in pieces if k not in bangs]},indent=2))
    Image.fromarray(mask).save(base/'BangCaster.png')
if __name__=='__main__':process()
