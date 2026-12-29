"""Validate and publish UE screenshots, preserving exact PNG bytes."""
from pathlib import Path
from PIL import Image
import numpy as np, json, shutil, re, hashlib
base=Path(__file__).resolve().parents[1]
saved=base/'Aster/Saved/Aster'
dest=base/'Review/Images'
dest.mkdir(exist_ok=True,parents=True)
log=(base/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'ASTER_HAIR04 old=1 slot=3 overlay=MI_BrowInk' in log
assert 'slots=15 bones=126 head=7 morphs=24' in log and 'slot[6] MI_Silk' in log
names=re.findall(r'ASTER pass (\w+)',log)
assert len(set(names))==len(names)==45,names
page=(base/'Review/index.html').read_text(encoding='utf-8')
files={}
for stem in names:
    assert "'"+stem+"'" in page,stem
    img=saved/(stem+'.png')
    with Image.open(img) as im:
        assert im.size==(2560,1440)
        im.verify()
    files[stem]=hashlib.sha256(img.read_bytes()).hexdigest()
def read(n):
    return np.asarray(Image.open(saved/(n+'.png')).convert('RGB'),dtype=np.int16)
pairs={}
for a,b in [('Petal','OldPetal'),('Day','OldDay'),('Crown','OldCrown'),('Petal','Flat'),('Day','FlatDay'),
            ('Veil','Solid'),('Traces','DryTraces'),('Close','DryClose'),('Day','DryDay'),
            ('Shadow','DryShadow'),('Profile','DryProfile'),('Crown','DryCrown'),('Blink','DryBlink')]:
    diff=np.abs(read(a)-read(b)).max(axis=-1)
    y,x=np.nonzero(diff>24)
    mid=diff[320:1130,650:1950]
    outer=int((diff>24).sum()-(mid>24).sum())
    count=len(y)
    pairs[a+'-'+b]=dict(n24=count,n24outside=outer,peak=int(diff.max()),middle=int((mid>24).sum()))
    if a in ['Petal','Veil','Traces','Day'] and b!='DryDay': assert count>250,(a,b,count)
    print(a,b,count,outer,int(diff.max()))
for stem in names:
    img=saved/(stem+'.png')
    dst=dest/img.name
    if dst.exists() and dst.read_bytes()!=img.read_bytes():
        raise RuntimeError('Review already exists, compare before replacing '+stem)
    if not dst.exists():shutil.copyfile(img,dst)
(base/'Review/verify.json').write_text(json.dumps(dict(files=files,diffs=pairs),indent=2))
