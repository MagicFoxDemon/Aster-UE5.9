"""Publish the actual viewport captures without editing the PNG files."""
from pathlib import Path
from PIL import Image
import numpy as np, hashlib, json, shutil,re
base=Path(__file__).resolve().parents[1]
log=(base/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log and 'ASTER_SKIN05 old=1 slot=3 overlay=MI_BrowInk' in log
saved=base/'Aster/Saved/Aster'
dest=base/'Review/Images'
dest.mkdir(exist_ok=True,parents=True)
shots=["Day","Shoulder","Side","Upper","Front","Collar","Dusk","Legs","Turn","Sky","Cool","Gold","Outfit","Pose","Cuff","Grazing","Armor","Rim","LightL","LightC","LightR","LightBack","Back","Walk"]
details=["Day","Shoulder","Side","Upper","Legs","Cuff","Armor","LightR"]
order=[p+s for s in shots for p in (('','Prev','Shape','Plain') if s in details else ('','Prev'))]
assert re.findall(r'ASTER pass (\w+)',log)==order
assert re.findall(r'ASTER_SKIN_SLOT (\w+)',log)==['MI_LS_Skin' if n.startswith('Prev') else 'MI_BlossomSkin' for n in order]
assert re.findall(r'ASTER_SHADOW_MODE (\d+)',log)==['2' if n.startswith('Shape') else '0' for n in order]
files={}
diffs={}
def read(n):
    with Image.open(saved/(n+'.png')) as im:
        assert im.size==(2560,1440)
        data=np.asarray(im.convert('RGB'),dtype=np.int16)
    assert data.std()>15
    files[n]=hashlib.sha256((saved/(n+'.png')).read_bytes()).hexdigest()
    return data
for n in shots:
    a=read(n)
    diffs[n]={}
    for p in (['Prev','Shape','Plain'] if n in details else ['Prev']):
        b=read(p+n)
        diff=np.abs(a-b).max(-1)
        diffs[n][p]=[int((diff>10).sum()),int((diff>24).sum()),int(diff.max())]
    print(n,diffs[n])
    if n!='Back':assert diffs[n]['Prev'][0]>550
assert len(files)==64
assert sum(diffs[s]['Shape'][0] for s in details)>10000
assert sum(diffs[s]['Plain'][0] for s in details)>800
for n,h in files.items():
    target=dest/(n+'.png')
    if not target.exists():shutil.copy2(saved/(n+'.png'),target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==h
for name in ['AsterLighting.ush','DeferredLightingCommon.ush']:
    src=(base/'UE/Engine/Shaders/Private'/name).read_bytes()
    assert (base/'ShaderMirror/Private'/name).read_bytes()==src
    if name=='AsterLighting.ush':
        branch=src.split(b'if(tag.r==209.)')[1].split(b'if(tag.r==197.)')[0]
        assert b'min(shape,sun)' in branch and b'UV0' not in branch
    else:assert b'|| bAsterUnion' in src and b'DirectVisibility = 1.' in src
(base/'Review/verify.json').write_text(json.dumps(dict(sha256=files,deltaLabels=['count>10','count>24','max'],diffs=diffs),indent=2))
print(len(files),'UE frames verified.')
