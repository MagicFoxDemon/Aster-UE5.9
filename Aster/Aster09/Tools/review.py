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
assert 'ASTER_INK_VOLUME PostProcessVolume_' in log and 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log
modes={"New":["Portrait","Profile","Bangs","Rim","Plate","Hand","Skirt","Boots","Wing","Curl","Blade","Back","Hero","Dusk","Far","Smile"],"Off":["Portrait","Profile","Bangs","Rim","Plate","Hand","Skirt","Boots","Wing","Curl","Blade","Back","Hero","Dusk","Far","Smile"],"Black":["Portrait","Profile","Bangs","Rim","Plate","Hand","Skirt","Boots","Wing","Curl","Blade","Back","Hero","Dusk","Far","Smile"],"Uniform":["Portrait","Profile","Bangs","Rim","Plate","Hand","Skirt","Boots","Wing","Curl","Blade","Back","Hero","Dusk","Far","Smile"],"Mask":["Portrait","Profile","Bangs","Rim","Plate","Hand","Skirt","Boots","Wing","Curl","Blade","Back","Hero","Dusk","Far","Smile"]}
shots=modes['New']
items=[(mode,n) for mode,names in modes.items() for n in names]
assert re.findall(r'ASTER pass (\w+)',log)==[k+n for k,n in items]
assert re.findall(r'ASTER_SHADOW_MODE (\d+)',log)==['0']*len(items)
assert re.findall(r'ASTER_INK_MODE (\d+)',log)==['0']+[str(list(modes).index(k)) for k,n in items]
assert re.findall(r'ASTER_OCCLUSION (\d+)',log)==['4']
endpoints={0.:(-141.00,0.,85.35),.5:(-107.32,-41.39,78.76),1.:(-52.31,-31.50,55.80)}
poses=re.findall(r'ASTER_TAIL_POSE (\w+) ([.\d]+) root=X=([.\d-]+) Y=([.\d-]+) Z=([.\d-]+) tip=.*? end=X=([.\d-]+) Y=([.\d-]+) Z=([.\d-]+)',log)
assert len(poses)==len(items)
for n,k,*points in poses:
    assert np.max(np.abs(np.asarray(points,dtype=float)-(-9.,0.,85.35,*endpoints[float(k)])))<.015,n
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
    for m in [label for label in list(modes)[1:] if name in modes[label]]:
        b=read(m+name)
        delta=np.abs(a-b).max(2)
        diffs[name][m]=[int((delta>5).sum()),int((delta>16).sum()),int(delta.max())]
    print(name,diffs[name])
    assert diffs[name]['Off'][0]>1000
    assert diffs[name]['Mask'][1]>4000
assert len(files)==len(items)==80
checks={}
for name in ('Bangs','Portrait','Hero','Blade','Curl','Dusk'):
    a=read('Off'+name)
    b=read('New'+name)
    c=read('Mask'+name)
    dark=c.max(axis=2)<6
    diff=np.abs(a-b).max(axis=2)
    checks[name]={'screenDarkPixels':int(dark.sum()),'darkAndAbsDeltaGt16':int((dark&(diff>16)).sum())}
    ref=d.parent/'Aster08/Review/Images'/('New'+name+'.png')
    if name in ('Blade','Curl','Dusk') and ref.exists():
        original=np.asarray(Image.open(ref).convert('RGB'),dtype=np.int16)
        checks[name]['offVs08MeanAbsoluteRGB']=round(float(np.abs(a-original).mean()),4)
print(checks)
for name in ['BasePassPixelShader.usf','GBufferHelpers.ush','AsterLighting.ush','DeferredLightingCommon.ush','VirtualShadowMaps/VirtualShadowMapProjection.usf','VirtualShadowMaps/VirtualShadowMapPageMarking.usf']:
    assert (d/'UE/Engine/Shaders/Private'/name).read_bytes()==(d/'ShaderMirror/Private'/name).read_bytes()
for n,h in files.items():
    target=out/(n+'.png')
    if not target.exists():shutil.copy2(saved/target.name,target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==h
(d/'Review/verify.json').write_text(json.dumps(dict(sha256=files,deltaFromNew=diffs,checks=checks,actualPoses=poses,legend=['count>5','count>16','peak']),indent=2))
print('80 original UE images checked.')
