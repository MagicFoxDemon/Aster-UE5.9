"""Portable read-back of the shipped images, measured weights and saved UE defaults."""
import json
import re
from pathlib import Path
import numpy as np
import imageio_ffmpeg as ffmpeg
from PIL import Image
from nocturne_review import SCENES, TRACKS, OUT, ROOT, SOURCE, SIZE, digest, require, read_trace

def read(path):
    return json.loads(path.read_text('utf-8-sig'))

def check():
    report=read(ROOT/'Review/Stats/editor.json')
    flags=report['defaults']['flags']
    require(flags & (1<<19) and flags & (1<<29) and not flags & (1<<30),'Nocturne or Chroma disabled')
    require(report['defaults']['hair']=='MI_Ribbon_Pearl' and
            report['eyes']['instance']=='MI_AsterEye_Laseta','Look bindings')
    for name in ('NightComplexion','NightDensity','NightFabric','NightSilk'):
        require(report['grade'][name]==1.,name)
    capture=read(OUT/'capture.json')['scenes']
    require(set(capture)==set(SCENES),'Shot list')
    for key in SCENES:
        for track in TRACKS:
            path=OUT/track/(key+'.png')
            require(digest(path)==capture[key][track]['sha256'],str(path))
            with Image.open(path) as im:
                require(im.size==(2560,1440) and im.format=='PNG',key)
                if key=='Black':
                    require(max(b for a,b in im.convert('RGB').getextrema())==0,'Black level')
        with Image.open(OUT/'Thumbs'/(key+'.jpg')) as thumb:
            thumb.verify()
    for name in ('Noon','Eaves','Window'):
        require(capture[name]['maeRGB']<2.,name+' control drift')
    for name in ('Night','Neon'):
        require(capture[name]['maeRGB']>1.,name+' not exercised')
    stats=read(OUT/'motion.json')
    movie=OUT/'Crossing.mp4'
    require(ffmpeg.count_frames_and_secs(str(movie))==(288,12.),'Movie duration')
    require(stats['size']==list(SIZE) and stats['fps']==24,'Movie settings')
    require(max(stats['maxThumbnailMAE'].values())<3.,'Movie comparison')
    w=np.array(stats['weight'])
    require(len(w)==288 and w[:48].max()==0. and w[-36:].max()==0.,'Daylight return')
    require(w[117:122].mean()-w[143:152].mean()>.20 and
            w[175:185].mean()-w[143:152].mean()>.20,'Reading lamp response')
    require(np.abs(np.diff(w)).max()<.14,'Weight discontinuity')
    # On a capture machine, also check the uncropped source plates and engine logs.
    raw=SOURCE/'Crossing'
    if (raw/'After.csv').exists():
        measured=read_trace(raw)
        require(np.array_equal(measured['weight'],w),'Stale exposure data')
        require((measured['gpu']>=0).all(),'GPU read-back')
        require(np.ptp(measured['position'][117:172])<.01,'Subject moving during lamp test')
        require(measured['beam'][30]>0 and measured['beam'][120]==0,'Sun visibility')
    log=ROOT/'Logs/nocturne-study.log'
    if log.exists():
        text=log.read_text('utf-8-sig',errors='replace')
        require('NOCTURNE STILLS COMPLETE' in text,'Incomplete exposure series')
        rigs=re.findall(r'NOCTURNE RIG (\w+) (\w+) (.+)',text)
        plates=re.findall(r'NOCTURNE PLATE (\w+) (\w+) flags=(\d+) weight=(\S+) light=(\S+) gpu=(\S+)',text)
        require(len(rigs)==len(plates)==24,'Capture count')
        for i,key in enumerate(SCENES):
            first,second=rigs[i],rigs[i+12]
            require(first[0]=='Before' and second[0]=='After' and first[1]==key and first[1:]==second[1:],key+' changed setup')
            require('hair=MI_Ribbon_Pearl eye=MI_AsterEye_Laseta post=MI_SilkInk' in first[2],key+' materials')
            p,q=plates[i],plates[i+12]
            require(p[:2]==first[:2] and q[:2]==second[:2] and int(p[2])^(int(q[2]))==1<<19,key+' flags')
            require(float(p[3])==0 and float(q[5])>=0,key+' measurement')
            for tr in TRACKS:
                require(digest(SOURCE/tr/(key+'.png'))==capture[key][tr]['sha256'],key+' stale plate')
    print('NOCTURNE VERIFIED: 12 matched pairs, 288 frames, daylight recovery, stationary lamp response, zero black.')

if __name__=='__main__':
    check()
