"""Compile Laseta UV0 regions to a linear, point-sampled, one-hot texture.
This is a data map. Do not sample or modify a character color texture."""
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    size=1024
    u=(np.arange(size)+.5)/size
    v=u[:,None]
    u=np.minimum(u,1.-u)
    ramp=np.stack([
        (u>.18)&(u<.319)&(v<.125),
        (u<.168)&(v<.211),
        (u>.169)&(u<.212)&(v>.159)&(v<.2206),
        (u>.214)&(u<.301)&(v>.145)&(v<.170)],axis=-1)
    assert ramp.sum(axis=-1).max()==1 and (ramp.sum(axis=(0,1))>0).all()
    path=Path(__file__).with_name('LasetaEyeID.png')
    Image.fromarray(ramp.astype(np.uint8)*255).save(path)
    assert np.array_equal(np.asarray(Image.open(path))>127,ramp)

if __name__=='__main__':
    main()
