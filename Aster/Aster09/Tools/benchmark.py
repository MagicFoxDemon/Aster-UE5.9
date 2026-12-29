"""Read the new / old / old / new UE benchmark. No comparisons across scenes."""
from pathlib import Path
import sys,csv,statistics,json,shutil
keyshot='Portrait' if 'close' in sys.argv else 'Hero'
root=Path(__file__).resolve().parents[1]
path=root/'Aster/Saved/Aster/timing.csv'
log=(root/'Logs/bench.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_INK_VOLUME PostProcessVolume_' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert 'Failed to compile Material' not in log and 'Error:' not in log
rows=list(csv.DictReader(path.open(encoding='utf-8-sig')))
assert len(rows)==960
def summary(rows):
    def val(col):
        v=sorted(float(r[col]) for r in rows)
        return [round(statistics.median(v),4),round(v[int(.95*len(v))],4)]
    return dict(n=len(rows), **{k:val(k) for k in ['gpu_ms','delta_ms','rhi_draws','rhi_prims']})
runs=[]
for index,key in enumerate(['New','Old','Old','New']):
    part=[r for r in rows if int(r['phase'])==index]
    assert len(part)==240 and all(r['mode']==key for r in part)
    runs.append((key,summary(part)))
totals={key:summary([r for r in rows if r['mode']==key]) for key in ['Old','New']}
data=dict(runs=runs,totals=totals,legend=['median','p95'],camera=keyshot,render='1920x1080 DX12 SM6',scope='Whole frame, editor -game, same UE shader branch')
out=root/'Review/Stats'
shutil.copy2(path,out/(keyshot+'.csv'))
(out/(keyshot+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
print(keyshot,json.dumps(totals))
