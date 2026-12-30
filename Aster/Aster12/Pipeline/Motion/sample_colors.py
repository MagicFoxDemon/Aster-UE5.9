"""Read sRGB display tones on an eroded screen-space label grid. The grid is
an approximation (Blender geometry, UE camera), not a material ID readback.
Usage: python sample_colors.py Frames out labels.npz [Noon Canopy ...]
"""
import csv, json, sys, concurrent.futures
from pathlib import Path
from PIL import Image
import numpy as np
root,out,projected=map(Path,sys.argv[1:4])
rigs=sys.argv[4:] or 'Noon Canopy Sunset Warm Neon'.split()
a=np.load(projected)
labels=a['labels']
names=a['names'].tolist()
frames=a['frame'].tolist()
x,y=a['x'],a['y']
valid=np.logical_and.reduce([labels==np.roll(labels,k,axis=dim) for k in (1,-1) for dim in (1,2)])
valid[:,[0,-1],:]=False;valid[:,:,[0,-1]]=False
labels=np.where(valid,labels,0)
def read(item):
    scene,i=item
    path=root/scene/f'{frames[i]:04}.png'
    with Image.open(path) as image:
        rgb=np.asarray(image)[y,x,:3]
    parts=[]
    for part in range(1,len(names)):
        c=rgb[labels[i]==part]
        if len(c)<24:
            parts.append(None)
            continue
        luma=c@np.array([.2126,.7152,.0722])
        order=luma.argsort()
        tones=[]
        for p in (.15,.5,.85):
            idx=order[round((p-.05)*len(c)):round((p+.05)*len(c))]
            tones.append('#%02x%02x%02x'%tuple(np.rint(c[idx].mean(0)).astype(int)))
        parts.append([*tones,*np.round(np.quantile(luma,[.15,.5,.85]),1).tolist(),len(c)])
    return scene,i,parts
summary={s:[None for k in frames] for s in rigs}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    for s,i,record in pool.map(read,[(s,i) for s in rigs for i in range(len(frames))]):
        summary[s][i]=record
(out/'Tracks').mkdir(parents=True,exist_ok=True)
with (out/'Tracks'/'tone.csv').open('w',newline='',encoding='utf8') as f:
    wr=csv.writer(f)
    wr.writerow('rig frame seconds material rgb15 rgb50 rgb85 y15 y50 y85 samples'.split())
    for s,rows in summary.items():
        print(s)
        for i,byPart in enumerate(rows):
            for part,rec in enumerate(byPart):
                if rec:wr.writerow([s,frames[i],round(frames[i]/30,4),names[part+1],*rec])
        for j,n in enumerate(names[1:]):
            val=[(row[j][4],frames[i]) for i,row in enumerate(rows) if row[j]]
            if val: print(n,len(val),min(val),max(val),round(float(np.median([v[0] for v in val])),1))
payload=json.dumps({'frames':frames,'shots':summary},ensure_ascii=False,separators=(',',':'))
template=Path(__file__).with_name('tones.html')
if template.is_file():
    (out/'tones.html').write_text(template.read_text('utf8').replace('/*DATA*/',payload),encoding='utf8')
