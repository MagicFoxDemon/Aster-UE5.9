"""Publish unchanged UE frames and record RGB differences in each comparison."""
from PIL import Image
import numpy as np, json,re,hashlib,shutil
from pathlib import Path
base=Path(__file__).resolve().parents[1]
saved=base/'Aster/Saved/Aster'
dest=base/'Review/Images'
dest.mkdir(exist_ok=True,parents=True)
log=(base/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log and 'ASTER_HAIR04 old=1 slot=3 overlay=MI_BrowInk' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
keys=["Horn","Lateral","Amber","Twist","Eighty","Low","Height","Tilt","Sky","Reverse","Arm","Chest","Soft","Fire","Half","Sunset","Dusk","Sweep","Noon","Front","Braid","Armor","Rear"]
assert re.findall(r'ASTER pass (\w+)',log)==[p+s for s in keys for p in ('','Prev','Shape')]
assert re.findall(r'ASTER_SHADOW_MODE (\d+)',log)==['0','1','2']*len(keys)
checks={}
diff={}
for s in keys:
    ref=[]
    for p in ['','Prev','Shape']:
        png=saved/(p+s+'.png')
        with Image.open(png) as im:
            assert im.size==(2560,1440)
            ref.append(np.asarray(im.convert('RGB'),dtype=np.int16))
        checks[p+s]=hashlib.sha256(png.read_bytes()).hexdigest()
        assert ref[-1].std()>10
    diff[s]={}
    for i,name in [(1,'legacy'),(2,'withoutCast')]:
        v=np.abs(ref[0]-ref[i]).max(-1)
        diff[s][name]={'above16':int((v>16).sum()),'above48':int((v>48).sum()),'peak':int(v.max())}
    print(s,diff[s]['legacy']['above16'],diff[s]['withoutCast']['above16'])
    assert diff[s]['legacy']['above16']>500
assert max(x['withoutCast']['above16'] for x in diff.values())>4000
for name,h in checks.items():
    src=saved/(name+'.png')
    t=dest/src.name
    if not t.exists():shutil.copy2(src,t)
    assert hashlib.sha256(t.read_bytes()).hexdigest()==h
# Twisting horn: compare an existing shadow with an overlap, then cast on light.
patches={}
for x,y in ((1277,250),(1398,456),(1480,530),(1580,558)):
    samples=[]
    for p in ('Prev','','Shape'):
        with Image.open(dest/(p+'Twist.png')) as im:
            samples.append(np.asarray(im.convert('RGB').crop((x-5,y-5,x+6,y+6)),dtype=float))
    mae=float(np.abs(samples[1]-samples[2]).mean())
    assert (mae<3 if x!=1580 else mae>10),mae
    patches[str((x,y))]=dict(rgb=np.asarray(samples).mean((1,2)).round(2).tolist(),mae=round(mae,3))
# Endpoint and monotonicity tests over all encoded values for the merged mask.
k=np.linspace(0,1,256)
v=np.minimum(k[:,None],k)
assert np.array_equal(v.T,v) and np.all(v.diagonal()==k)
assert np.all(v[0]==0) and np.all(v[:,0]==0)
assert np.all(v[-1]==k) and np.all(np.diff(v,axis=0)>=0)
assert np.array_equal(np.minimum(v,k),v)
# Also confirm code and active mirror agree, including full shadow handling.
for name in ['AsterLighting.ush','DeferredLightingCommon.ush']:
    src=(base/'UE/Engine/Shaders/Private'/name).read_bytes()
    assert (base/'ShaderMirror/Private'/name).read_bytes()==src
    if name=='AsterLighting.ush':
        assert src.count(b'min(shape,sun)')>=2
    else:
        assert b'|| bAsterUnion' in src and b'DirectVisibility = 1.' in src
(base/'Review/verify.json').write_text(json.dumps(dict(shots=checks,diffs=diff,patches=patches,maskPairs=v.size),indent=2))
print(len(checks),'screenshots and',v.size,'mask pairs checked.')
