"""Validate 40 like-for-like pairs before publishing ungraded, unmodified UE captures."""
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
times="Dawn Morning Noon Afternoon Sunset Night".split()
setups="Eaves Window Neon Black Torch".split()
views="Wide Close Street Water Bay".split()
pairs=[t+'_'+v for t in times for v in views]+[t+'_'+v for t in setups for v in views[:2]]
names=[v+'_'+key for key in pairs for v in ('Old','New')]
rows=re.findall(r'ASTER pass (\w+) (xyz=[^\n\r]+)',log)
sky=re.findall(r'SKY_TIME ([^\n\r]+)',log)
lens=re.findall(r'AFTERLIGHT shot=(\w+) flags=(\d+) aperture=([.\d]+) focus=([.\d]+) bloom=([.\d]+)',log)
assert [k for k,v in rows]==names and [v[0] for v in lens]==names and len(sky)==len(rows)
src=root/'Aster/Saved/Aster'
out=root/'Review/Images'
out.mkdir(parents=True,exist_ok=True)
stats=root/'Review/Stats'
stats.mkdir(parents=True,exist_ok=True)
report={'ue':'5.9.0','versions':['0.11.1','0.12'],'size':[2560,1440],'pairs':{},'files':{}}
for i,key in enumerate(pairs):
    a,b=i*2,i*2+1
    old,new=rows[a][0],rows[b][0]
    assert rows[a][1]==rows[b][1] and sky[a]==sky[b] and lens[a][3]==lens[b][3],key
    fov=float(re.search('fov=([.0-9]+)',rows[a][1]).group(1))
    assert 30<fov<110,(key,fov)
    assert int(lens[a][1])^int(lens[b][1])==64
    assert int(lens[b][1])&((3<<20)|128|64|512)==0
    if i<30:
        assert abs(float(sky[a].split()[0])*60-[340,480,720,930,1108,1290][i//5])<.03
    va=[]
    for j in (a,b):
        n=names[j]
        p=src/(n+'.png')
        with Image.open(p) as im:
            assert im.size==(2560,1440)
            x=np.array(im.convert('RGB'),dtype=np.int16)
        va.append(x)
        y=x[::3,::3]@np.array([.2126,.7152,.0722],dtype=np.float32)
        report['files'][n]=dict(flags=int(lens[j][1]),fStop=float(lens[j][2]),focusCM=float(lens[j][3]),bloom=float(lens[j][4]),
            sha256=hashlib.sha256(p.read_bytes()).hexdigest(),displayLumaPercentiles=np.round(np.percentile(y,[1,50,99]),3).tolist(),peak=int(x.max()),
            whitePixels=int(np.all(x>=253,2).sum()))
        if key.startswith('Black'):assert x.max()<=3,(n,x.max())
        else:assert y.std()>9.5,(n,y.std())
    diff=np.abs(va[0]-va[1])
    num=int((diff.max(axis=2)>4).sum())
    if not key.startswith('Black'):assert num>4500,(key,num)
    report['pairs'][key]=dict(camera=rows[a][1],sky=sky[a],pixelsOverFour=num,meanAbsoluteChange=round(float(diff.mean()),3))
    print(key,num,report['pairs'][key]['meanAbsoluteChange'],flush=True)
for name,entry in report['files'].items():
    file=name+'.png'
    shutil.copyfile(src/file,out/file)
    assert hashlib.sha256((out/file).read_bytes()).hexdigest()==entry['sha256']
(stats/'post.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('AFTERLIGHT_40_PAIRS_80_FRAMES_VERIFIED')
