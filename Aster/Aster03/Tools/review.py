from pathlib import Path
from PIL import Image
import numpy as np, json, shutil, re, hashlib
base=Path(__file__).resolve().parents[1]
saved=base/'Aster/Saved/Aster'
dest=base/'Review/Images'
dest.mkdir(exist_ok=True,parents=True)
log=(base/'Logs/beauty.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log and 'Failed to compile Material' not in log
assert 'ASTER_FACE03 original slots 4' in log and 'slots=15 bones=126 head=7 morphs=24' in log
names=re.findall(r'ASTER pass (\w+)',log)
assert len(set(names))==32,(len(names),names)
files={}
for stem in names:
    img=saved/(stem+'.png')
    with Image.open(img) as im: assert im.size==(2560,1440)
    dst=dest/img.name
    assert not dst.exists() or img.read_bytes()==dst.read_bytes(),stem
    if not dst.exists():shutil.copyfile(img,dst)
    files[stem]=hashlib.sha256(dst.read_bytes()).hexdigest()
def read(n):
    return np.asarray(Image.open(dest/(n+'.png')).convert('RGB'),dtype=np.int16)
pairs={}
for a,b in [('Morning','Before'),('Turn','BeforeTurn'),('Side','BeforeSide'),('Dusk','BeforeDusk'),('ThreeQuarter','BeforeThree'),('Morning','NoFringe'),('Side','NoFringeSide'),('North','NoFringeCenter'),('Reverse','NoFringeR'),('Eyes','NoEye'),('Eyes','HalfBlink'),('Eyes','Shut'),('Morning','OpenA')]:
    diff=np.abs(read(a)-read(b)).max(axis=-1)
    count=int((diff>12).sum())
    pairs[a+'-'+b]=dict(changed_pixels=count,maximum=int(diff.max()))
    assert count>100
report=dict(sha256=files,comparisons=pairs)
(base/'Review/verify.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('Shots',len(files),[(k,v['changed_pixels']) for k,v in pairs.items()])
