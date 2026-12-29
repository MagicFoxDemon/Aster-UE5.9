"""Check nine lighting states and six constant cameras before publishing untouched captures."""
from pathlib import Path
import numpy as np
import hashlib, json,re,shutil
from PIL import Image
root=Path(__file__).resolve().parents[1]
log=(root/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log
assert 'SKY_SETUP sky=1 dome=1 haze=1 architecture=43 grid=524288' in log
assert set(re.findall(r'ASTER_INK_MODE (\d+)',log))=={'0'}
times={"Blue":285,"Dawn":340,"Morning":480,"Noon":720,"Afternoon":930,"Gold":1060,"Sunset":1108,"Twilight":1145,"Night":1290}
views={"Bay":[-1110,20100,845,53,6.5,82],"Tower":[-755,-157,564,-21,19,88],"West":[-640,-360,450,-13,9.5,74],"East":[-24000,-1600,680,143,9,79],"Hero":[-7,-8,88,-29,-4,58,335],"Portrait":[0,0,141.5,-13,2,41,126]}
names=[t+'_'+k for t in times for k in views]
assert re.findall(r'ASTER pass (\w+)',log)==names
row=re.findall(r'SKY_TIME ([.\d]+) elevation=([.\d-]+) azimuth=([.\d]+) key=([.\d]+) moon=(\d) cloud=([.\d]+) drift=([.\d-]+)',log)
assert len(row)==54
report={'cameras':views,'light':{},'files':{}}
out=root/'Review/Images'
out.mkdir(parents=True,exist_ok=True)
for i,(t,minute) in enumerate(times.items()):
    assert len(set(row[i*6:i*6+6]))==1
    hour,alt,az,intensity,moon,occlusion,wind=map(float,row[i*6])
    assert abs(minute/60-hour)<.0001
    report['light'][t]=dict(clockMinutes=minute,sunDegrees=alt,yaw=az%360,light=intensity,moonKey=bool(moon),sunOcclusion=occlusion,drift=wind)
    means=[]
    for k in views:
        name=t+'_'+k
        path=root/'Aster/Saved/Aster'/(name+'.png')
        with Image.open(path) as im:
            assert im.size==(2560,1440)
            rgb=np.asarray(im.convert('RGB').resize((320,180)),dtype=np.float32)
            lum=rgb@np.array([.2126,.7152,.0722],dtype=np.float32)
        assert lum.std()>6 and lum.max()>55,(name,lum.std(),lum.max())
        means.append(round(float(lum.mean()),2))
        report['files'][name]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),mean=means[-1],quantiles=np.percentile(lum,[1,5,50,95,99]).round(2).tolist())
    print(t,alt,'moon' if moon else 'sun',intensity,means)
assert len(set(o['sha256'] for o in report['files'].values()))==54
assert report['light']['Sunset']['sunOcclusion']<.2
for n,item in report['files'].items():
    p=out/(n+'.png')
    if not p.exists():shutil.copy2(root/'Aster/Saved/Aster'/p.name,p)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
for file in ['BasePassPixelShader.usf','GBufferHelpers.ush','DeferredLightingCommon.ush','AsterLighting.ush','VirtualShadowMaps/VirtualShadowMapProjection.usf','VirtualShadowMaps/VirtualShadowMapPageMarking.usf']:
    assert (root/'UE/Engine/Shaders/Private'/file).read_bytes()==(root/'ShaderMirror/Private'/file).read_bytes()
(root/'Review/Stats/light.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('54 original frames checked')
