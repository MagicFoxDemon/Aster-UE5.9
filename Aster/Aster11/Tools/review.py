"""Check six lighting states and ten cameras, plus ten switch comparisons before publishing untouched captures."""
from pathlib import Path
import numpy as np
import hashlib, json,re,shutil
from PIL import Image
root=Path(__file__).resolve().parents[1]
log=(root/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log
assert 'SKY_SETUP sky=1 dome=1 haze=1 architecture=25 grid=524288' in log
assert set(re.findall(r'ASTER_INK_MODE (\d+)',log))=={'0'}
assert 'COAST_SETUP groups=75 practicals=6' in log
times={"Dawn":340,"Morning":480,"Noon":720,"Afternoon":930,"Sunset":1108,"Night":1290}
views={"Street":[747,-1228,122,-92,5,82,0],"Glass":[738,-497,122,-146,20,73,0],"Wall":[1170,-1115,148,-146,4,61,0],"Road":[598,-782,43,-82,-6,73,0],"Leaves":[211,1075,85,-117,1,61,0],"Water":[-30,-1620,79,-60,-25,74,0],"Beacon":[-1630,-2370,285,32,1,51,0],"Hero":[214,-3,88,-21,-2,57,337],"Portrait":[221,0,139,-37,3,43,127],"Bay":[-3202,3021,1382,128,-10,84,0]}
extras=["Dry_Afternoon_Road","Dry_Sunset_Road","Dry_Night_Road","NoFill_Afternoon_Hero","NoFill_Sunset_Hero","NoFill_Night_Hero","NoFill_Afternoon_Portrait","NoFill_Sunset_Portrait","NoFill_Night_Portrait","Dry_Afternoon_Street"]
names=[t+'_'+k for t in times for k in views]+extras
assert re.findall(r'ASTER pass (\w+)',log)==names
row=re.findall(r'SKY_TIME ([.\d]+) elevation=([.\d-]+) azimuth=([.\d]+) key=([.\d]+) moon=(\d) cloud=([.\d]+) drift=([.\d-]+)',log)
assert len(row)==70
report={'cameraOrigin':[-23000,0,-1500],'cameras':views,'light':{},'files':{}}
out=root/'Review/Images'
out.mkdir(parents=True,exist_ok=True)
for i,(t,minute) in enumerate(times.items()):
    assert len(set(row[i*10:i*10+10]))==1
    hour,alt,az,intensity,moon,occlusion,wind=map(float,row[i*10])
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
        assert lum.std()>3 and lum.max()>38,(name,lum.std(),lum.max())
        means.append(round(float(lum.mean()),2))
        report['files'][name]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),mean=means[-1],quantiles=np.percentile(lum,[1,5,50,95,99]).round(2).tolist())
    print(t,alt,'moon' if moon else 'sun',intensity,means)
report['switches']={}
for i,k in enumerate(extras):
    setting,t,shot=k.split('_')
    ref=t+'_'+shot
    assert row[60+i]==row[list(times).index(t)*10]
    src=root/'Aster/Saved/Aster'
    path=src/(k+'.png')
    with Image.open(path) as im:
        assert im.size==(2560,1440)
        a=np.array(im.convert('RGB'),dtype='int16')
    b=np.array(Image.open(src/(ref+'.png')).convert('RGB'),dtype='int16')
    diff=np.abs(a-b).max(2)
    report['switches'][k]=dict(on=ref,overFive=int((diff>5).sum()),overTwenty=int((diff>20).sum()),peak=int(diff.max()))
    report['files'][k]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    print(k,report['switches'][k]['overFive'])
assert len(set(o['sha256'] for o in report['files'].values()))==70
assert report['light']['Sunset']['sunOcclusion']<.2
for n,item in report['files'].items():
    p=out/(n+'.png')
    if not p.exists():shutil.copy2(root/'Aster/Saved/Aster'/p.name,p)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
for file in ['BasePassPixelShader.usf','GBufferHelpers.ush','DeferredLightingCommon.ush','AsterLighting.ush','VirtualShadowMaps/VirtualShadowMapProjection.usf','VirtualShadowMaps/VirtualShadowMapPageMarking.usf']:
    assert (root/'UE/Engine/Shaders/Private'/file).read_bytes()==(root/'ShaderMirror/Private'/file).read_bytes()
(root/'Review/Stats/light.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('70 original frames checked')
