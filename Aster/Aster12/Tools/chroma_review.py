"""Check the live UE capture tracks, preserve PNGs, and create local gallery thumbs."""
from pathlib import Path
import re,json,hashlib,shutil
from PIL import Image
import numpy as np

base=Path(__file__).resolve().parents[1]
shots=base/'Aster/Saved/Croma'
desk=base/'Review/Chroma'
keys='Canopy Veranda Mint Lapis Halo Noon Window Neon Wide Black Torch'.split()
tests=['Canopy','Veranda','Noon']
log=(base/'Logs/chroma.log').read_text('utf-8-sig',errors='replace')
assert not re.search(r'Failed to compile Material|: Error:|Fatal error',log)
assert 'ASTER_SHADER_MOUNT_OK' in log and 'CHROMA COMPLETE 25' in log
tracks=re.findall(r'CHROMA PLATE (\w+) (\w+)',log)
assert tracks==[(folder,k) for folder,group in [('Before',keys),('After',keys),('NoEdge',tests)] for k in group]
# Streaming may restart the warm-up. Validate the last state applied at every exposure.
records=log.split('CHROMA PLATE ')[0:-1]
states=[re.findall(r'CHROMA enabled=(\d) edge=(\d)',v)[-1] for v in records]
assert states==[('0','1')]*11+[('1','1')]*11+[('1','0')]*3
rigs=[re.findall(r'CHROMA rig=(.+)',v)[-1] for v in records]
assert all(v.split()[0]==k for v,(_,k) in zip(rigs,tracks))
assert rigs[:11]==rigs[11:22] and rigs[22:]==[rigs[keys.index(n)] for n in tests]
report={'size':[2560,1440],'rigs':rigs[:11],'groups':{}}
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
for folder,k in tracks:
    path=shots/folder/(k+'.png')
    with Image.open(path) as image:
        assert image.size==(2560,1440)
        rgb=image.convert('RGB')
        hi=max(x[1] for x in rgb.getextrema())
        assert (hi==0 if k=='Black' else hi>140),(path,hi)
        item=report['groups'].setdefault(k,{})
        item[folder]={'sha256':digest(path),'maxByte':hi}
        if folder=='After' and k!='Black':
            assert item[folder]['sha256']!=item['Before']['sha256'],k
        if folder=='NoEdge':
            src=np.asarray(Image.open(shots/'After'/path.name).convert('RGB'),np.int16)
            dst=np.asarray(rgb,np.int16)
            delta=np.abs(src-dst).max(axis=2)
            item['edgeCheck']={'medianByteDifference':float(np.median(delta)),'pixelsOver10':int((delta>10).sum())}
            print(k,item['edgeCheck'])
for folder,k in tracks:
    src=shots/folder/(k+'.png')
    file=desk/folder/src.name
    file.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,file)
    assert report['groups'][k][folder]['sha256']==digest(file)
    if folder=='After':
        thumbs=desk/'Thumbs'
        thumbs.mkdir(exist_ok=True)
        pic=Image.open(file).convert('RGB')
        pic.thumbnail((368,207),Image.Resampling.LANCZOS)
        pic.save(thumbs/(k+'.jpg'),quality=93,subsampling=0)
(desk/'capture.json').write_text(json.dumps(report,indent=2),encoding='utf8',newline='\n')
print('Verified',len(tracks),'PNGs,',len(keys),'matched lighting studies and',len(tests),'pigment controls')
