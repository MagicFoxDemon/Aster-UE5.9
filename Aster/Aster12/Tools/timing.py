"""Report on the 1080p in-process ABBA comparison without discarding outliers."""
from pathlib import Path
import csv,json,shutil,statistics as stats,math
root=Path(__file__).resolve().parents[1]
directory=root/'Review/Stats'
file=root/'Aster/Saved/Aster/timing.csv'
with file.open() as raw: rows=list(csv.DictReader(raw))
assert len(rows)==2880,len(rows)
output={}
for i,name in enumerate(('Sunset_Close','Morning_Street','Neon_Close')):
    pair={}
    for mode,offsets in [('Old',(0,3)),('New',(1,2))]:
        take=[r for r in rows if int(r['phase']) in [i*4+j for j in offsets]]
        assert len(take)==480 and all(r['mode']==mode for r in take)
        ms=sorted(float(r['gpu_ms']) for r in take)
        assert ms[0]>0
        pair[mode]={'frames':len(take),'medianMs':round(stats.median(ms),4),
            'p95Ms':round(ms[math.ceil(len(ms)*.95)-1],4),
            'medianDraws':stats.median(int(r['rhi_draws']) for r in take)}
    pair['medianDeltaMs']=round(pair['New']['medianMs']-pair['Old']['medianMs'],4)
    output[name]=pair
    print(name,pair)
directory.mkdir(exist_ok=True)
shutil.copyfile(file,directory/file.name)
(directory/'timing.json').write_text(json.dumps(output,indent=2))
