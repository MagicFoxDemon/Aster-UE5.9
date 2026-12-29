"""Read back the native BGRA files. Requires NumPy only, emits no new textures."""
from pathlib import Path
import hashlib
import numpy as np

HERE=Path(__file__).resolve().parent
W,H=8192,1024

def read(name):
    raw = (HERE/name).read_bytes()
    assert raw[:18] == bytes([0,0,2,0,0,0,0,0,0,0,0,0,0,32,0,4,32,40])
    assert len(raw)==18+W*H*4
    img=np.frombuffer(raw,dtype=np.uint8,offset=18).reshape(H,W,4)[:,:,[2,1,0,3]].copy()
    seam=np.abs(img[:,0].astype(np.int16)-img[:,-1]).mean(axis=0)
    avg=np.abs(np.diff(img.astype(np.int16),axis=1)).mean(axis=(0,1))
    print(name,hashlib.sha256(raw).hexdigest())
    print('   seam MAE',seam.round(3),' / adjacent columns',avg.round(3))
    assert (seam<1.+avg*1.5).all()
    return img

tower=read('Tower.tga')
sun=read('SunLobes.tga')
cloud=tower[:,:,0]>127
dense=tower[:,:,0]>200
az=(np.arange(W)+.5)*360./W-180.
elev=40.-(np.arange(H)+.5)*45./H
assert not tower[np.ix_((elev>=4.)&(elev<=9.),abs(az+25.)<=3.75,[0])].any()
assert not cloud[0].any() and not cloud[-1].any()
assert .14<dense.mean()<.38
assert abs(tower[dense,3].mean()-127.5)<4
assert sun[dense].min()>0
assert np.abs(sun[dense,0].astype(np.int16)-sun[dense,1]).mean()>39
assert tower[dense,1].std()>30
print('   coverage above 200 of 255',round(100*dense.mean(),3),'percent')
print('   solar window clear around -25 degrees, elevation 4 to 9')
print('   cloud tops at coverage above 127',round(elev[cloud.any(axis=1)].max(),3),'degrees')
for name,data in [('Tower',tower),('SunLobes',sun)]:
    print(name,'dense-cloud 10/50/90 percentiles')
    print(np.percentile(data[dense],[10,50,90],axis=0))
print('   52-degree windows / percentage covered by row, elevation 5, 10, 17, 22')
for center in (-45,-25,-20,0,20,45,100):
    rows=np.array([np.argmin(abs(elev-v)) for v in (5,10,17,22)])
    print(center, np.around(100*cloud[np.ix_(rows,abs(az-center)<26)].mean(axis=1)).astype(int))
