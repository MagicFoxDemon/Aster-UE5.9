"""Verify paired static captures and preserve the untouched UE output."""
from pathlib import Path
from PIL import Image
import csv, hashlib, json, re, shutil

root=Path(__file__).resolve().parents[1]
src=root/'Aster/Saved/Eye'
dest=root/'Review/Eye'
names='Dawn Sunset Noon Window Neon Far Closed Smile Left Right Black Torch'.split()
log=(root/'Logs/eye-stills.log').read_text('utf-8-sig',errors='replace')
assert 'EYE_COMPLETE count=24' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search(r'Failed to compile Material|: Error:|EYE_POSE_DIFF|Fatal error',log)
assert re.findall(r'EYE_MATERIAL (\w+)',log)==['MI_F03_LS_Features','MI_AsterEye_Laseta']
assert re.findall(r'EYE_PLATE (\w+) (\w+)',log)==[(t,n) for t in ('Before','After') for n in names]
times=re.findall(r'SKY_TIME (.+)',log)
assert len(times)==2*len(names) and times[:len(names)]==times[len(names):]
def trace(t):
    with (src/(t+'.csv')).open(encoding='utf-8-sig') as f:
        return [{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
poses=trace('Before')
assert len(poses)==len(names) and poses==trace('After')
assert poses[6]['blink']==1 and poses[7]['smile']==1
assert poses[8]['yaw']==-49 and poses[9]['yaw']==49
assert poses[5]['radius']==528
records={}
for i,name in enumerate(names):
    record=records[name]={'lighting':times[i],'pose':poses[i]}
    for t in ('Before','After'):
        file=src/t/(name+'.png')
        with Image.open(file) as im:
            assert im.size==(2560,1440)
            maxval=max(b for a,b in im.convert('RGB').getextrema())
            assert maxval==0 if name=='Black' else maxval>140,(name,maxval)
        record[t]=dict(sha256=hashlib.sha256(file.read_bytes()).hexdigest(),maxByte=maxval)
for t in ('Before','After'):
    (dest/t).mkdir(exist_ok=True,parents=True)
    for name in names:
        file=src/t/(name+'.png')
        out=dest/t/file.name
        shutil.copyfile(file,out)
        assert hashlib.sha256(out.read_bytes()).hexdigest()==records[name][t]['sha256']
(dest/'stills.json').write_text(json.dumps(records,indent=2),encoding='utf8')
print('EYE_PAIRED_STILLS',len(records),'max black',records['Black']['After']['maxByte'])
