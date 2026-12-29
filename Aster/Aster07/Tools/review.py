"""Read runtime trace, check all modes and original frames before publishing."""
from pathlib import Path
import hashlib, json, shutil, re
import numpy as np
from PIL import Image
d=Path(__file__).resolve().parents[1]
saved=d/'Aster/Saved/Aster'
out=d/'Review/Images'
out.mkdir(exist_ok=True,parents=True)
log=(d/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER_DRAKE_SLOTS 2' in log and 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log
shots=["Halo","Sail","Crest","Prong","Satin","Cross","Rear","Head","Glide","Ruby","Veins","Full","Cold","Dusk"]
modes=["New","Old","Off","Even","Free","Plain"]
checks=["Halo","Prong","Sail","Crest"]
items=[(k,n) for n in shots for k in (modes if n in checks else modes[:4])]
assert re.findall(r'ASTER pass (\w+)',log)==[k+n for k,n in items]+['BlockSail','BlockFreeSail']
assert re.findall(r'ASTER_SHADOW_MODE (\d+)',log)==['0']*66
assert re.findall(r'ASTER_DRAKE_MODE (\d+)',log)==['0']+[str(modes.index(k)) for k,n in items]+['0','4']
assert re.findall(r'ASTER_OCCLUSION (\d+)',log)==['4']
assert 'ASTER_SHADOW_TEST_BLOCKER' in log
files={}
diffs={}
def read(n):
    png=saved/(n+'.png')
    with Image.open(png) as im:
        assert im.size==(2560,1440)
        a=np.asarray(im.convert('RGB'),dtype=np.int16)
    files[n]=hashlib.sha256(png.read_bytes()).hexdigest()
    assert a.std()>15
    return a
for name in shots:
    a=read('New'+name)
    diffs[name]={}
    for m in (modes[1:] if name in checks else modes[1:4]):
        b=read(m+name)
        delta=np.abs(a-b).max(2)
        diffs[name][m]=[int((delta>5).sum()),int((delta>16).sum()),int(delta.max())]
    print(name,diffs[name])
    assert diffs[name]['Old'][1]>1000
assert diffs['Sail']['Off'][1]>20000 and diffs['Prong']['Off'][1]>500
assert diffs['Sail']['Even'][0]>5000
ob=read('BlockSail')
un=read('BlockFreeSail')
full=read('NewSail')
off=read('OffSail')
delta=(un.astype(float)-ob).mean(2)
yy,xx=np.nonzero(delta>12.)
assert len(xx)>10000
patches={}
for x,y in [(1440,762),(1520,762),(1600,762),(1700,762),(1224,762)]:
    area=np.stack([q[y-6:y+7,x-6:x+7] for q in [off,full,ob,un]])
    patches[str((x,y))]=area.mean((1,2)).round(2).tolist()
print('Blocker changed pixels',len(xx),'centre',round(xx.mean()),round(yy.mean()),patches)
assert len(files)==len(set(files.values()))==66
for name in ['AsterLighting.ush','DeferredLightingCommon.ush','VirtualShadowMaps/VirtualShadowMapProjection.usf','VirtualShadowMaps/VirtualShadowMapPageMarking.usf']:
    assert (d/'UE/Engine/Shaders/Private'/name).read_bytes()==(d/'ShaderMirror/Private'/name).read_bytes()
for n,h in files.items():
    target=out/(n+'.png')
    if not target.exists():shutil.copy2(saved/target.name,target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==h
(d/'Review/verify.json').write_text(json.dumps(dict(sha256=files,deltaFromNew=diffs,blockCount=int(len(xx)),samplesOffNewBlockIgnore=patches,legend=['count>5','count>16','peak']),indent=2))
print('66 original UE images checked.')
