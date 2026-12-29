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
assert 'ASTER_WARDROBE_SLOTS 6' in log and 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log
shots=["Day","Plate","Gem","Belt","Boots","Full","Cuff","Back","Cool","Gold","Side","Top","Left","Right","Profile","Dusk"]
modes=["New","Old","Pbr","Plain","Clear","Shape"]
checks=["Plate","Gem","Belt","Boots"]
items=[(k,n) for n in shots for k in (modes if n in checks else modes[:3])]
assert re.findall(r'ASTER pass (\w+)',log)==[k+n for k,n in items]
assert re.findall(r'ASTER_SHADOW_MODE (\d+)',log)==['2' if k=='Shape' else '0' for k,n in items]
assert re.findall(r'ASTER_WEAR (\d+)',log)==['0']+[str(0 if k=='Shape' else modes.index(k)) for k,n in items]
assert re.findall(r'ASTER_OCCLUSION (\d+)',log)==['4']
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
    for m in (modes[1:] if name in checks else modes[1:3]):
        b=read(m+name)
        delta=np.abs(a-b).max(2)
        diffs[name][m]=[int((delta>5).sum()),int((delta>16).sum()),int(delta.max())]
    print(name,diffs[name])
    assert all(diffs[name][p][1]>1200 for p in ('Old','Pbr'))
assert len(files)==len(set(files.values()))==60
for m in ['Plain','Clear','Shape']:
    assert sum(diffs[n][m][0] for n in checks)>2800,m
for name in ['AsterLighting.ush','DeferredLightingCommon.ush']:
    assert (d/'UE/Engine/Shaders/Private'/name).read_bytes()==(d/'ShaderMirror/Private'/name).read_bytes()
for n,h in files.items():
    target=out/(n+'.png')
    if not target.exists():shutil.copy2(saved/target.name,target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==h
(d/'Review/verify.json').write_text(json.dumps(dict(sha256=files,deltaFromNew=diffs,legend=['count>5','count>16','peak']),indent=2))
print('60 original UE images checked.')
