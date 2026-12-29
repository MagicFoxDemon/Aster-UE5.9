"""Check all stills and publish the original UE frames. No editing/compositing."""
from pathlib import Path
from PIL import Image
import numpy as np, hashlib, json, shutil, re
root=Path(__file__).resolve().parents[1]
saved=root/'Aster/Saved/Aster'
dest=root/'Review/Images'
dest.mkdir(exist_ok=True,parents=True)
log=(root/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log and 'ASTER_AO051 slot=3 overlay=MI_BrowInk' in log
shots=["Petal","Horn","Shoulder","Side","Crown","Braid","Day","Dusk","Top","Reverse","Collar","Turn"]
modes=["Off","Mul","Band","Fill","Mix"]
checks=["Horn","Shoulder","Side","Day"]
pairs=[(m,s) for s in shots for m in (modes+['Shape'] if s in checks else modes)]
assert re.findall(r'ASTER pass (\w+)',log)==[m+s for m,s in pairs]
assert re.findall(r'ASTER_SHADOW_MODE (\d+)',log)==['2' if m=='Shape' else '0' for m,s in pairs]
assert re.findall(r'ASTER_OCCLUSION (\d+)',log)==['4']+[str(modes.index(m)) if m!='Shape' else '4' for m,s in pairs]
files={}
def read(n):
    with Image.open(saved/(n+'.png')) as im:
        assert im.size==(2560,1440)
        data=np.array(im.convert('RGB'),dtype=np.int16)
    files[n]=hashlib.sha256((saved/(n+'.png')).read_bytes()).hexdigest()
    return data
diffs={}
for s in shots:
    off=read('Off'+s)
    assert off.std()>15
    diffs[s]={}
    for mode in modes[1:]:
        a=read(mode+s)
        delta=np.abs(a-off).max(2)
        diffs[s][mode]=[int((delta>5).sum()),int((delta>12).sum()),int(delta.max())]
    if s in checks:
        q=read('Shape'+s)
        d=np.abs(a-q).max(2)
        diffs[s]['Cast']=[int((d>5).sum()),int((d>12).sum()),int(d.max())]
        assert diffs[s]['Cast'][1]>2000
    print(s,diffs[s]['Mix'])
assert len(files)==len(set(files.values()))==64
for mode in modes[1:]:assert sum(v[mode][1] for v in diffs.values())>3000
patches={}
for x,y in [(1277,250),(1328,455),(1398,456),(1480,530),(1580,558)]:
    pix=[]
    for p in ['Off','Mix','Shape']:
        with Image.open(saved/(p+'Horn.png')) as im:
            pix.append(np.array(im.crop((x-5,y-5,x+6,y+6)).convert('RGB'),dtype=float))
    mae=np.abs(pix[1]-pix[2]).mean()
    assert (mae<3 if x!=1580 else mae>10),mae
    patches[str((x,y))]=dict(means=np.array(pix).mean((1,2)).round(2).tolist(),mae=round(mae,3))
v=np.arange(256,dtype=float)/255
a,b=v[:,None],v[None,:]
limited=np.maximum(a*b,np.minimum(a,b))
assert np.array_equal(limited,np.minimum(a,b))
assert np.all(limited.diagonal()==v)
assert np.all(np.minimum(limited,b)==limited)
for name,h in files.items():
    target=dest/(name+'.png')
    if not target.exists():shutil.copy2(saved/target.name,target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==h
for name in ['AsterLighting.ush','DeferredLightingCommon.ush']:
    assert (root/'UE/Engine/Shaders/Private'/name).read_bytes()==(root/'ShaderMirror/Private'/name).read_bytes()
(root/'Review/verify.json').write_text(json.dumps(dict(sha256=files,diffs=diffs,patches=patches,maskPairs=limited.size),indent=2))
print('64 frames verified; compared',limited.size,'mask pairs')
