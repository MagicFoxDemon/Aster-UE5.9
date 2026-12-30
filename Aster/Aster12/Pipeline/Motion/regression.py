"""Paired UE checks. No previous screenshots are read from Review.
Usage: python regression.py Saved/MotionLab DEST Logs [--media] [--reuse]
Compare logs motion-baseline/upgrade and frame folders Before, After.
"""
import argparse,csv,json,math,sys,shutil,subprocess,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image,ImageChops
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
for key in ('root','dest','log'):parser.add_argument(key,type=Path)
parser.add_argument('--media',action='store_true')
parser.add_argument('--reuse',action='store_true',help='Use previously computed daylight measurements')
args=parser.parse_args()
root,dest,logs=args.root,args.dest,args.log
tracks=dest/'Tracks'
tracks.mkdir(parents=True,exist_ok=True)
rigs='Noon Canopy Sunset Warm Neon'.split()
takes='Before After'.split()
pose='frame time cx cy cz yaw pitch fov hx hy hz head_yaw head_pitch hand_l_z hand_r_z ankle_l_z ankle_r_z hip_z root_x root_y'.split()
photo='exposure mix beam key fill neon owner'.split()
def need(test,text):
    if not test:raise ValueError(text)
def fetch(folder,name):
    p=folder/name/'track.csv'
    with p.open(encoding='utf-8-sig') as f:
        z=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    need(len(z)==660 and all(r['frame']==i and abs(r['time']-i/30.)<1e-6 and
        r['owner']==1 and all(map(math.isfinite,r.values())) for i,r in enumerate(z)),str(p))
    need({f.name for f in p.parent.glob('*.png')}=={f'{i:04}.png' for i in range(660)},f'Incomplete set {p}')
    return z
def delta(first,second,keys):
    return max(abs(a[k]-b[k]) for a,b in zip(first,second) for k in keys)
def validate():
    ref=None
    state={}
    timings={}
    for take,label,material in [('Before','baseline','Layers'),('After','upgrade','Balance')]:
        text=(logs/f'motion-{label}.log').read_text(encoding='utf-8-sig',errors='replace')
        need('MOTION_DONE' in text and 'MOTION_READY bones=80' in text and all(f'MOTION_SAVED {s} 660' in text for s in rigs),label)
        need(not any(e in text for e in ['MOTION_FAILED','BLOOM_FAILED','Failed to compile Material','LogShaderCompilers: Error','Fatal error:']),label)
        expected=f'skin=MI_BloomPaint face=MI_BloomPetal control=SkinPaint paint=PaintAndContact post=/Game/Bloom/{material}/MI_BloomInk.MI_BloomInk'
        bind=[l for l in text.splitlines() if 'BLOOM_BOUND hero=1' in l]
        need(bind and all(expected in l for l in bind),f'{take} material did not match')
        for scene in rigs:
            z=fetch(root/take,scene)
            if ref is None:ref=z
            err=delta(ref,z,pose)
            need(err<=.005,f'Mismatched pose {take}/{scene}')
            need(math.hypot(z[-1]['root_x'],z[-1]['root_y'])>383,'Missing forward movement')
            if take=='Before':state[scene]=z
            diff=delta(state[scene],z,photo)
            need(diff<=.0015,f'{scene} lighting and exposure mismatch {diff}')
            # S.Current is the output of the filtered, asynchronous GPU meter.
            # The same shader on two runs can differ, even with fixed input.
            # Report it independently of light controls. One actor-meter step
            # is 1/39; other inputs still use the strict comparison above.
            night=[abs(l['night']-r['night']) for l,r in zip(state[scene],z)]
            need(max(night)<=1/39 and np.mean(night)<.01,f'{scene}: meter drift {max(night)}')
            timings[take+'/'+scene]=dict(pose_max=err,lighting_max=diff,meter_max=max(night),meter_mae=float(np.mean(night)))
            shutil.copyfile(root/take/scene/'track.csv',tracks/f'{take}-{scene}.csv')
    return timings
def frame_measure(task):
    scene,i=task
    arrays=[]
    for take in takes:
        with Image.open(root/take/scene/f'{i:04d}.png') as img:
            need(img.size==(1920,1080),'Bad frame size')
            arrays.append(img.convert('RGB').crop((440,0,1480,1080)))
    hist=np.array(ImageChops.difference(*arrays).histogram()).reshape(3,256).sum(0)
    return (scene,i,float(hist@np.arange(256)/hist.sum()),float(hist[9:].sum()/hist.sum()))
def daylight():
    filepath=tracks/'Day.csv'
    if not args.reuse:
        with ThreadPoolExecutor(max_workers=6) as pool:
            values=list(pool.map(frame_measure,[(s,i) for s in rigs[:2] for i in range(660)]))
        with filepath.open('w',newline='') as f:
            writer=csv.writer(f);writer.writerow(['scene','frame','mean_absolute_rgb8','share_over_8']);writer.writerows(values)
    with filepath.open() as f:items=list(csv.DictReader(f))
    result={}
    for scene in rigs[:2]:
        v=[float(item['mean_absolute_rgb8']) for item in items if item['scene']==scene]
        need(len(v)==660,scene)
        result[scene]=dict(mean=float(np.mean(v)),p95=float(np.quantile(v,.95)),max=max(v),peak_frame=v.index(max(v)))
    return result
def tones():
    values={}
    for take in takes:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable,str(here/'sample_colors.py'),str(root/take),tmp,str(here/'labels.npz')],check=True,stdout=subprocess.DEVNULL)
            path=tracks/f'{take}-color.csv'
            shutil.copyfile(Path(tmp)/'Tracks/tone.csv',path)
        with path.open() as f:
            values[take]={(r['rig'],int(r['frame']),r['material']):[float(r[k]) for k in ('y15','y50','y85')] for r in csv.DictReader(f)}
    def measure(func):
        d={k:[] for k in takes}
        for frame in range(660):
            try:vals={k:func(lambda s,p:values[k][s,frame,p]) for k in takes}
            except KeyError:continue
            for k in takes:d[k].append(vals[k])
        need(len(d['After'])>0,'No valid paired samples for a required surface')
        return {**{k:round(float(np.median(v)),2) for k,v in d.items()},'frames':len(d['After'])}
    def spread(x):return x[2]-x[0]
    return dict(sunset_steel=measure(lambda p:p('Sunset','armor')[1]),
        sunset_steel_span=measure(lambda p:spread(p('Sunset','armor'))),
        sunset_gloves_boots=measure(lambda p:p('Sunset','gloves_boots')[1]),
        warm_body_span=measure(lambda p:spread(p('Warm','skin'))),
        neon_face_body_gap=measure(lambda p:abs(p('Neon','face')[1]-p('Neon','skin')[1])),
        neon_lit_gap=measure(lambda p:abs(p('Neon','face')[2]-p('Neon','skin')[2])))
sync=validate()
day=daylight()
print('Day references',day,flush=True)
color=tones()
print('Paired tone medians',color,flush=True)
report=dict(poses=sync,day=day,color=color)
(tracks/'Regression.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n','utf8')
for k,v in day.items():
    need(v['mean']<=1. and v['p95']<=2.,k+' needs daylight inspection')
if args.media:
    cmd=[sys.executable,str(here/'compare_reel.py'),str(root/'Before'),str(root/'After'),str(dest)]
    subprocess.run(cmd,check=True)
    subprocess.run(cmd+['--verify'],check=True)
    player=(here/'comparison.html').read_text('utf8')
    if dest.resolve()==(root/'Comparison').resolve():
        player=player.replace('../MotionLab/index.html','../../../../Review/MotionLab/index.html')
    (dest/'index.html').write_text(player,'utf8')
print('MOTION_REGRESSION_OK')
