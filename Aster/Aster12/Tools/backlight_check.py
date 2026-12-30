"""Validate the in-engine audit tracks; no screenshots are modified by this test."""
from pathlib import Path
import csv
import json

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
source = root/'Aster'/'Saved'/'Audit15'
folder = root/'Review'/'Backlight'
names = 'Halo Noon Neon Canopy Lapis Side Wide InkOff Bypass Black ExposedNoon Shade SealedNoon'.split()

def load(track, name):
    with Image.open(source/track/(name+'.png')) as f:
        if f.size != (1920,1080):
            raise ValueError((track,name,f.size))
        return np.asarray(f.convert('RGB'), dtype=np.int16)

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def verify():
    # Same crop used for the first PR review. Counts are in display space.
    roi = np.s_[105:292,735:850]
    y = np.array([.2126,.7152,.0722])
    lit = {}
    for name in names:
        a = load('Default',name)
        b = load('BackOff',name)
        lit[name] = int(np.sum(((a[roi]-b[roi]) @ y) > 20.))
        if name in ('Black','SealedNoon'):
            check(a.max()<=3 and b.max()<=3, f'{name} dark reference failed, {a.max()}, {b.max()}')
        if name=='ExposedNoon':
            check(a.max()>=180 and a.mean()>5,'Exposed control did not light up')
    check(lit['Halo']>1600 and lit['InkOff']>lit['Halo']*.65, 'rim linked to ink or missing')
    check(max(lit[k] for k in ('Shade','Bypass','Neon','Black','Noon'))<200, 'rim leak')
    masked = load('BackOff','Halo')
    horn = load('Parts','Halo')
    # Isolate the left horn and the neighbouring hair. A clear blue/green
    # change should stay off the long front bangs with RimHair at zero.
    value = (horn-masked)[:,:,1:].max(axis=2)
    horns = int(np.sum(value[:282,588:725]>25))
    fringe = int(np.sum(value[145:320,815:970]>25))
    check(horns>100 and fringe<100, f'colour isolation {horns}, {fringe}')
    curve = {}
    for name in ('Sun0','Sun50','Sun100'):
        curve[name] = round(float(np.mean((load('SunCurve',name)[roi]-load('BackOff','Shade')[roi]) @ y)),2)
    check(curve['Sun0']>curve['Sun50']+1 and curve['Sun50']>curve['Sun100']+1,'response not monotonic')
    lamp = load('SunCurve','IndoorLamp')
    check(np.sum(lamp[:,:,0]>80)>2000,'practical light missing')
    perf = {}
    for tag in ['Default','Perf']:
        with (source/tag/'perf.csv').open(encoding='utf8') as f:
            rows=list(csv.DictReader(f))
        for shot in ['Halo','Noon','Neon']:
            gpu=[float(r['gpu']) for r in rows if r['shot']==shot]
            check(len(gpu)==180 and min(gpu)>0 and np.isfinite(gpu).all(),(tag,shot))
            perf.setdefault(shot,[]).append(round(float(np.median(gpu)),4))
    # Do not treat this mixed camera + shading statistic as a flicker score.
    second=[]
    last=[]
    for i in range(90):
        im=load('Default',f'Orbit/{i:03}')[0:520,570:1340]
        lum=np.asarray(Image.fromarray(im.astype('uint8')).convert('L'),np.int16)
        if i>1:
            second.append(float(np.mean(np.abs(lum-2*last[-1]+last[-2]))))
        last=(last+[lum])[-2:]
    return dict(shotSize=[1920,1080],threshold=20,cropXYXY=[735,105,850,292],
        brighterPixels=lit,shadeGain=curve,hornGreenBlue=horns,fringeGreenBlue=fringe,
        gpuMediansMs=perf,framesPerMedian=180,orbitFrames=90,meanAbsSecondDiff=round(float(np.mean(second)),4),
        darkAndLampChecks=True)

if __name__=='__main__':
    result=verify()
    folder.mkdir(exist_ok=True,parents=True)
    print(json.dumps(result,indent=2))
    (folder/'checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8',newline='\n')
