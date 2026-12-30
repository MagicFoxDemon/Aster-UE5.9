"""Validate paired unmodified PNGs from Aster's -BloomCompare fixture."""
import sys,csv,json
from pathlib import Path
import numpy as np
from PIL import Image

def read(folder):
    pairs={}
    with (folder/'perf.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            pairs.setdefault(r.pop('shot'),[]).append({k:float(v) for k,v in r.items()})
    return pairs

def analyze(folder):
    labels=('Before','After')
    a,b=[read(folder/t) for t in labels]
    assert len(a)==17 and a.keys()==b.keys()
    report={'size':[1920,1080],'samples_per_view':50,'tracks':['Bloom Skin','Bloom Layers'],'pairs':{}}
    for shot in a:
        prev,nxt=a[shot],b[shot]
        assert len(prev)==len(nxt)==50
        for x,y in zip(prev,nxt):
            for name in ('sample','exposure','fov','cx','cy','cz','yaw','pitch','head_yaw','crowd'):
                assert x[name]==y[name],(shot,name,x[name],y[name])
            assert x['crowd']==1
        d=report['pairs'][shot]={}
        for metric in ('gpu_ms','draws','tris','key','fill','beam','local','neon','moon','night'):
            d[metric]=[round(float(np.median([r[metric] for r in rows])),5) for rows in (prev,nxt)]
        for label in labels:
            with Image.open(folder/label/(shot+'.png')) as im:
                assert list(im.size)==report['size']
                if shot=='Black':
                    peak=int(np.asarray(im.convert('RGB')).max())
                    report.setdefault('black_max',[]).append(peak)
                    assert peak<3
                else:
                    im.verify()
    return report

if __name__=='__main__':
    folder=Path(sys.argv[1])
    report=analyze(folder)
    (folder/'metrics.json').write_text(json.dumps(report,indent=2)+'\n','utf-8')
    print('Paired',len(report['pairs']),'including black',report['black_max'])
