"""Measure visible eye detail and transitions from paired, ungraded UE captures.

Reads Aster/Saved/Eye/{On,Off}.csv and {On,Off}/0000.png ... 0287.png.
Use --root to target a project explicitly. No editing, rebuilding or re-encoding.
"""
import argparse
import csv
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

N, FPS = 288, 24
SIZE = (1920, 1080)
CLIPS = ('dawnBlink', 'sunsetTurn', 'noonDistance')
FIELDS = 'frame blink smile yaw pitch radius hfov headX headY headZ eye0x eye0y eye1x eye1y scale0 scale1'.split()
# Geometric centres and pixels/cm come from the animated head reference,
# not the colour mask. Both measurements therefore exist at complete closure.
RX, RY = 2.20, 2.04
PATCH = (48, 44)
Y_COEF = np.array([.2126, .7152, .0722], dtype=np.float32)
gy, gx = np.indices(PATCH[::-1], dtype=np.float32)
DISK = ((gx + .5) * 2 / PATCH[0] - 1)**2 + ((gy + .5) * 2 / PATCH[1] - 1)**2 <= 1


def read_track(file):
    with file.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != N:
        raise ValueError(f'{file}: expected {N} frames, got {len(rows)}')
    result = []
    for i, row in enumerate(rows):
        r = {k: float(row[k]) for k in FIELDS}
        if r['frame'] != i or not all(map(math.isfinite, r.values())):
            raise ValueError(f'{file}: invalid row for frame {i}')
        for e in (0, 1):
            if r[f'scale{e}'] <= 0:
                raise ValueError(f'{file}: invalid projected scale at {i}')
        result.append(r)
    return result


def measure(im, row, eye):
    # Use display bytes as stored in the screenshot. PNG alpha is immaterial.
    cx, cy = row[f'eye{eye}x'], row[f'eye{eye}y']
    scale = row[f'scale{eye}']
    w, h = RX * scale, RY * scale
    left, top = math.floor(cx-w), math.floor(cy-h)
    right, bottom = math.ceil(cx+w), math.ceil(cy+h)
    if left < 0 or top < 0 or right > im.width or bottom > im.height:
        raise ValueError(f"eye {eye} outside frame {row['frame']}: {cx},{cy} at {scale} px/cm")
    piece = im.crop((left, top, right, bottom)).convert('RGB')
    pix = np.asarray(piece, dtype=np.float32)
    yy, xx = np.ogrid[top:bottom, left:right]
    xx = (xx + .5 - cx) / w
    yy = (yy + .5 - cy) / h
    d2 = xx**2 + yy**2
    base = d2 <= 1
    y = pix @ Y_COEF
    r, g, b = pix.transpose(2, 0, 1)
    blue = base & (b >= 62) & (b - r >= 28) & (b - g >= -10)
    # Count small, relatively neutral, bright local details, not broad sclera,
    # cheek shine, hair ornaments or sky. Opposing neighbours reduce false
    # responses on the boundary of a large bright sheet.
    candidate = ((d2 < .73) & (pix.min(axis=2) >= 165)
                 & (np.ptp(pix, axis=2) <= 62))
    iy, ix = np.nonzero(candidate)
    if len(ix):
        gap = max(2, round(.39 * scale))
        a = np.arange(8) * (np.pi / 4)
        ox = np.rint(np.cos(a) * gap).astype(int)
        oy = np.rint(np.sin(a) * gap).astype(int)
        ring = y[(iy[:, None]+oy).clip(0, y.shape[0]-1), (ix[:, None]+ox).clip(0, y.shape[1]-1)]
        dimmer = (y[iy, ix, None] - ring) >= 36
        count = int((dimmer.sum(axis=1) >= 6).sum())
    else:
        count = 0
    luma = y[base]
    area = int(len(luma))
    stats = dict(cx=round(cx, 2), cy=round(cy, 2), pxPerCm=round(scale, 3),
                 areaPx=area, bluePx=int(blue.sum()),
                 bluePct=round(100*int(blue.sum())/area, 3), glintCandidatePx=count,
                 avgY=round(float(luma.mean()), 2), p99Y=round(float(np.percentile(luma, 99)), 2),
                 maxY=int(round(float(luma.max()))))
    box = (max(0, cx-w-left), max(0, cy-h-top),
           min(piece.width, cx+w-left), min(piece.height, cy+h-top))
    aligned = piece.resize(PATCH, Image.Resampling.BILINEAR, box=box)
    return stats, np.asarray(aligned, dtype=np.int16)[DISK]


def frame_info(folder, index, track):
    path = folder / f'{index:04d}.png'
    with Image.open(path) as im:
        if im.size != SIZE:
            raise ValueError(f'{path}: expected {SIZE}, got {im.size}')
        eyes, patches = zip(*(measure(im, track, i) for i in [0, 1]))
    fields = dict(bluePx=sum(e['bluePx'] for e in eyes),
                  bluePct=round(100 * sum(e['bluePx'] for e in eyes)/sum(e['areaPx'] for e in eyes), 3),
                  glintCandidatePx=sum(e['glintCandidatePx'] for e in eyes),
                  avgY=round(sum(e['avgY'] for e in eyes)/2, 2), eyes=eyes)
    return fields, np.stack(patches)


def compare(src, index, on_track, off_track):
    record = dict(frame=index, clip=CLIPS[index//96], local=index%96,
                  blink=min(1., on_track['blink']+on_track['smile']), smile=on_track['smile'], yaw=on_track['yaw'],
                  pitch=on_track['pitch'], radius=on_track['radius'], hfov=on_track['hfov'])
    on, positive = frame_info(src/'On', index, on_track)
    off, negative = frame_info(src/'Off', index, off_track)
    residual = positive-negative
    record.update(On=on, Off=off, patchMAE=round(float(np.abs(residual).mean()), 3),
                  patchAbsP99=round(float(np.percentile(np.abs(residual),99)), 2))
    return record, (positive, negative, residual)


def stat(values):
    if not values:
        return None
    return dict(min=round(float(min(values)), 3), median=round(float(np.median(values)), 3),
                p95=round(float(np.percentile(values, 95)), 3), max=round(float(max(values)), 3))


def timeline(rows):
    chunks = []
    for rec in rows:
        if rec['blink'] < .999:
            continue
        if not chunks or rec['frame'] != chunks[-1][-1]['frame']+1:
            chunks.append([])
        chunks[-1].append(rec)
    closed = []
    for group in chunks:
        start, end = group[0]['frame'], group[-1]['frame']
        entry = dict(first=start, last=end, smile=max(r['smile'] for r in group),
                     peakPatchMAE=max(r['patchMAE'] for r in group))
        for state in ('On','Off'):
            entry[state] = dict(bluePeak=max(r[state]['bluePx'] for r in group),
                                glintPeak=max(r[state]['glintCandidatePx'] for r in group))
        closed.append(entry)
    return closed


def segment(rows):
    # Exclude closure and neighbouring shutter instants for temporal comparison.
    # This metric includes silhouette changes at oblique angles and mip changes.
    open_eyes = [r for r in rows if r['blink'] < .001]
    comparable = [r for i,r in enumerate(rows) if i>0 and
                  all(a['blink'] < .001 for a in rows[max(0,i-2):i+2])]
    info = dict(frames=[rows[0]['frame'],rows[-1]['frame']],
                radiusCm=stat([r['radius'] for r in rows]), yawDeg=stat([r['yaw'] for r in rows]),
                openCount=len(open_eyes), comparableSteps=len(comparable))
    for key in ('On','Off'):
        info[key]=dict(openBluePx=stat([r[key]['bluePx'] for r in open_eyes]),
                       openBluePct=stat([r[key]['bluePct'] for r in open_eyes]),
                       openGlintCandidatePx=stat([r[key]['glintCandidatePx'] for r in open_eyes]),
                       openAvgY=stat([r[key]['avgY'] for r in open_eyes]),
                       stepMAE=stat([r['stepMAE'][key] for r in comparable]))
    info['stepResidualMAE']=stat([r['stepMAE']['residual'] for r in comparable])
    ranks=sorted(comparable,key=lambda r:r['stepMAE']['residual'],reverse=True)[:4]
    info['strongestResidualSteps']=[dict(frame=r['frame'], yaw=r['yaw'],radius=r['radius'],
                                        step=r['stepMAE']) for r in ranks]
    return info

def band(rows):
    """Report the opening and closing views at the same zoom separately."""
    return dict(first=rows[0]['frame'], last=rows[-1]['frame'],
                radiusCm=stat([r['radius'] for r in rows]),
                pxPerCm=stat([e['pxPerCm'] for r in rows for e in r['On']['eyes']]),
                medianBluePx={state:stat([r[state]['bluePx'] for r in rows])['median'] for state in ('Off','On')},
                medianGlintCandidatePx={state:stat([r[state]['glintCandidatePx'] for r in rows])['median'] for state in ('Off','On')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--workers',type=int,default=min(os.cpu_count() or 1,6))
    args = parser.parse_args()
    src = args.root / 'Aster/Saved/Eye'
    out = args.root / 'Review/Eye' / 'stats.json'
    on, off = [read_track(src/f'{state}.csv') for state in ('On','Off')]
    delta = {k:round(max(abs(x[k]-y[k]) for x,y in zip(on,off)),6) for k in FIELDS}
    data = dict(fps=FPS,framesPerState=N,frameSize=SIZE,
                units='Distances in cm, angles in degrees, pixels at capture resolution, colour and Y in display bytes.',
                method=[
                  'Head transform and camera project the two iris centres. Each ROI is an ellipse of radii 2.20 cm by 2.04 cm at the measured depth.',
                  'Blue pixel candidates require B >= 62, B-R >= 28 and B-G >= -10. Counts include both eyes unless specified.',
                  'Glint candidates are inner ROI pixels with min(RGB) >= 165, max-min <= 62 and a Y advantage of at least 36 over 6 of 8 neighbours at max(2 px, 0.39 cm).',
                  'Y uses 0.2126 R + 0.7152 G + 0.0722 B on display bytes. blink is the clamped sum of Blink and SmileEye. Open < 0.001, closed >= 0.999.',
                  'Tracked 48x44 eye patches are resampled bilinearly and ellipse masked. patchMAE compares On and Off RGB patches at the same frame.',
                  'stepMAE is mean absolute RGB change vs the preceding frame. Residual is the change in the signed On-Off difference. Steps near blinks and cuts are excluded from clip summaries.',
                ],
                limits=[
                  'Screen-space estimates, not GBuffer IDs. Hair occlusion, perspective, depth of field, AA and skin tones affect these counts.',
                  'Glints smaller than a pixel or strongly tinted can disappear from the counts. Blue or neutral highlights in the crop can be false positives.',
                  'The step metric mixes lighting and real motion. Review the listed frames in context. There is no automatic art-quality or flicker pass.',
                ],
                onOffTrackMaxAbsDifference=delta)
    rows=[]
    previous=None
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        measurements=pool.map(lambda i: compare(src,i,on[i],off[i]),range(N))
        for rec,values in measurements:
            if rec['local'] and previous is not None:
                rec['stepMAE']={k:round(float(np.abs(cur-prior).mean()),4)
                                for k,cur,prior in zip(('On','Off','residual'),values,previous)}
            rows.append(rec)
            previous=values
    data['closedWindows']=timeline(rows)
    data['clips']={name:segment(rows[96*i:96*i+96]) for i,name in enumerate(CLIPS)}
    data['zoomSamples']={'nearStart':band(rows[192:197]),'far':band(rows[238:243]),'nearEnd':band(rows[-5:])}
    data['frames']=rows
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(f'{2*N} frames · {out}')
    print('Track max abs differences', {k:v for k,v in delta.items() if v})
    for row in data['closedWindows']:
        print('Closed',row['first'],row['last'],row['On'],'vs',row['Off'])
    for name,item in data['clips'].items():
        print(name,'open blue px',item['On']['openBluePx'],
              'residual step',item['stepResidualMAE'],'review frames',
              [v['frame'] for v in item['strongestResidualSteps']])
    print('Zoom',data['zoomSamples'])


if __name__ == '__main__':
    main()
