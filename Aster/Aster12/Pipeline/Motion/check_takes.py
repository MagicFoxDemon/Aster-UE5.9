"""Compare the UE relative camera and sampled joints across all five takes."""
import csv, json, math, shutil, sys
from pathlib import Path
root, review=map(Path,sys.argv[1:3])
logs=review/'Tracks'
logs.mkdir(exist_ok=True,parents=True)
rigs='Noon Canopy Sunset Warm Neon'.split()
keys='cx cy cz yaw pitch fov hx hy hz head_yaw head_pitch hand_l_z hand_r_z ankle_l_z ankle_r_z hip_z root_x root_y'.split()
data={}
for rig in rigs:
    src=root/rig/'track.csv'
    with src.open(encoding='utf-8-sig') as f:
        rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(f)]
    if len(rows)!=660:raise ValueError(f'Incomplete {rig}')
    for n,r in enumerate(rows):
        if r['frame']!=n or abs(r['time']-n/30)>.000001 or not all(map(math.isfinite,r.values())):
            raise ValueError(f'{rig} clock {n}')
    data[rig]=rows
    shutil.copyfile(src,logs/(rig+'.csv'))
diffs={k:max(abs(row[k]-data['Noon'][n][k]) for rows in data.values() for n,row in enumerate(rows)) for k in keys}
if max(diffs.values())>.005:raise ValueError(f'Mismatched takes {diffs}')
report=dict(samples=660,fps=30,max_delta_vs_noon=diffs,shots={})
for rig,rows in data.items():
    stats={}
    for k in 'exposure beam mix key fill night neon owner'.split():
        values=[row[k] for row in rows]
        stats[k]=[min(values),max(values)]
    report['shots'][rig]=stats
    print(rig,stats)
print('Max delta',diffs)
print('Root travel',math.hypot(rows[-1]['root_x'],rows[-1]['root_y']))
(logs/'sync.json').write_text(json.dumps(report,indent=2),encoding='utf8')
shutil.copyfile(Path(__file__).with_name('index.html'),review/'index.html')
