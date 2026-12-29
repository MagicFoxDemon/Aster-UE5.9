"""Small CPU lookup of the same attenuation passed to the sky compositor."""
from pathlib import Path
from PIL import Image
import numpy as np
import hashlib
out=Path(__file__).resolve().parents[1]/'Pipeline'
im=np.array(Image.open(out/'Cumulus/Tower.tga').convert('RGBA'),dtype=np.float32)/255.
assert im.shape==(1024,8192,4)
a=im[:,:,0]*(1.-im[:,:,2]*.81)
raw=np.rint(a.reshape(256,4,2048,4).mean((1,3))*255).astype('uint8').tobytes()
(out/'Light.bin').write_bytes(raw)
print('SKY lut',len(raw),hashlib.sha256(raw).hexdigest())
