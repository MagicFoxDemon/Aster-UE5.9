"""Audit matched UE captures. Copy verified PNGs byte-for-byte for local review."""
from pathlib import Path
import re,json,hashlib,shutil
from PIL import Image
import numpy as np

root=Path(__file__).resolve().parents[1]
shots=root/'Aster/Saved/Silk'
desk=root/'Review/Silk'
keys='Canopy Veranda Mint Lapis Halo Noon Window Neon Wide High Profile Back Black Torch'.split()
tracks=['Before','Preset','After']
recipes=['Amber','Violet']
extra=['Canopy','Lapis','Noon']
log=(root/'Logs/silk-study.log').read_text('utf-8-sig',errors='replace')
assert 'SILK COMPLETE 48' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search(r'Failed to compile Material|: Error:|Fatal error',log)
pairs=re.findall(r'SILK plate (\w+) (\w+)',log)
assert pairs==[(tr,k) for tr in tracks for k in keys]+[(tr,k) for tr in recipes for k in extra]
data={}
hashof=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
def parse(pattern,block):
 return re.findall(pattern,block)[-1]
def image(name,k):
 return np.asarray(Image.open(shots/name/(k+'.png')).convert('RGB'),np.float32)

for (track,key),v in zip(pairs,log.split('SILK plate ')[:-1]):
 lens=parse('SILK lens (.+)',v)
 rig=parse('CHROMA rig=(.+)',v)
 assert lens.split()[0]==key
 applied=parse('SILK applied (.+)',v)
 expect={'Before':'MI_EmberHorn','Preset':'MI_Tune_Pearl','After':'MI_Ribbon_Pearl'}.get(track,'MI_Ribbon_'+track)
 assert applied==expect,(track,applied)
 row=data.setdefault(key,dict(lens=lens,rig=rig,versions={}))
 assert (row['lens'],row['rig'])==(lens,rig),(key,row,rig,lens)
 file=shots/track/(key+'.png')
 with Image.open(file) as im:
  assert im.size==(2560,1440)
  maximum=max(h for l,h in im.convert('RGB').getextrema())
  assert maximum==0 if key=='Black' else maximum>135,(key,maximum)
 row['versions'][track]=dict(material=applied,sha256=hashof(file),maxByte=maximum)
for k in keys:
 if k!='Black':
  assert len({data[k]['versions'][t]['sha256'] for t in tracks})==3
for track,k in pairs:
 file=shots/track/(k+'.png')
 target=desk/track/file.name
 target.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(file,target)
 assert hashof(target)==data[k]['versions'][track]['sha256']
 if track=='After':
  (desk/'Thumbs').mkdir(parents=True,exist_ok=True)
  im=Image.open(file).convert('RGB')
  im.thumbnail((368,207),Image.Resampling.LANCZOS)
  im.save(desk/'Thumbs'/file.with_suffix('.jpg').name,quality=94,subsampling=0)
# The same HDR lighting is rendered into three SDR images. Sample an actual
# leaf-opening transition, not an artist score or a physical scattering radius.
def profile(im):
 widths=[]
 for row in im[281:330,1000:1150,1]:
  core=np.where(row>243)[0]
  if len(core)>10 and core[0]>11:
   lower=np.where(row[:core[0]]<205)[0]
   if len(lower):widths.append(int(core[0]-lower[-1]))
 return dict(rows=len(widths),pxMedian=float(np.median(widths)) if widths else None)
def delta(k,rect):
 x0,y0,x1,y1=rect
 refs=[image(n,k)[y0:y1,x0:x1] for n in tracks]
 return [round(float(np.abs(a-b).mean()),2) for a,b in zip(refs,refs[1:])]
analysis={'leafEdge':{t:profile(image(t,'Canopy')) for t in tracks},
          'leafMethod':'49 horizontal rows, x 1000:1150, y 281:330. Distance between last G <205 and first G >243. Reject rows with under 11 bright pixels or less than 12 pixels of left margin. Display bytes, not physical measurements.',
          'differenceOrder':['Before to Preset','Preset to After'],
          'meanAbsByteDifference':{k:dict(bounds=r,values=delta('Canopy',r)) for k,r in {'crown':[1127,300,1390,475],'side':[1380,409,1492,592],'face':[1177,748,1331,835],'horn':[1742,158,1815,252]}.items()}}
report={'size':[2560,1440],'poses':data,'analysis':analysis}
(desk/'capture.json').write_text(json.dumps(report,indent=2),encoding='utf8',newline='\n')
print('SILK STUDIES OK',len(pairs),analysis)
