"""Optional directional signed-distance representation. Smooth after blending channels."""
import numpy as np
from PIL import Image
from bake import bake,base,preview

def sdf(cover,limit=40):
    # Signed chamfer distance in isotropic UV texels. Face border hidden by receiver test.
    boundary=cover>127
    edge=np.zeros_like(boundary)
    edge[:-1,:]|=boundary[:-1,:]!=boundary[1:,:]
    edge[1:,:]|=boundary[:-1,:]!=boundary[1:,:]
    edge[:,:-1]|=boundary[:,:-1]!=boundary[:,1:]
    edge[:,1:]|=boundary[:,:-1]!=boundary[:,1:]
    dist=np.where(edge,0,limit*3).astype(np.uint8)
    for _ in range(limit):
        cross=dist.copy()
        np.minimum(cross[1:],dist[:-1],out=cross[1:])
        np.minimum(cross[:-1],dist[1:],out=cross[:-1])
        orth=cross.copy()
        np.minimum(orth[:,1:],dist[:,:-1],out=orth[:,1:])
        np.minimum(orth[:,:-1],dist[:,1:],out=orth[:,:-1])
        orth+=3
        diagonal=cross.copy()
        np.minimum(diagonal[:,1:],cross[:,:-1],out=diagonal[:,1:])
        np.minimum(diagonal[:,:-1],cross[:,1:],out=diagonal[:,:-1])
        diagonal+=4
        np.minimum(dist,orth,out=dist)
        np.minimum(dist,diagonal,out=dist)
    signed=(dist.astype('f')/3+.5)*np.where(boundary,1.,-1.).astype('f')
    return np.uint8(np.clip((signed/(2*limit)+.5)*255+.5,0,255))
def test(arr):
    chans=[arr[:,:,i].astype('f')/255 for i in range(3)]
    mid=np.stack((.5*(chans[0]+chans[1]),chans[1],.5*(chans[1]+chans[2])),axis=-1)
    s=np.clip((mid-.435)/.13,0,1)
    return np.uint8((s*s*(3-2*s))*255+.5)
if __name__=='__main__':
    maps=bake()
    tex=np.stack([sdf(maps[:,:,i]) for i in range(3)],axis=-1)
    Image.fromarray(tex).save(base/'LS_Bangs03_SDF.png')
    preview(test(tex),filename='InspectHalfSDF.png')
