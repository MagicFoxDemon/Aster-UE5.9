"""Compare original Laseta Motion PNGs and tracks using the same projected UV regions.
python weave_check.py BEFORE AFTER DEST [--partial] [--scenes Sunset Ink Neon]
"""
import argparse
import csv
import json
import math
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops

SCENES = 'Noon Canopy Sunset Warm Neon Ink'.split()
DAY = {'Noon', 'Canopy'}
TAKES = ('Before', 'After')
LIGHT = 'exposure mix beam key fill neon owner'.split()
REGIONS = ('face', 'upper', 'legs', 'skin', 'skirt', 'belt_armor', 'armor')
FIELDS = 'y15 y50 y85 span rg bg chroma nearblack_pct white_pct high_pct'.split()
Y = np.array([.2126, .7152, .0722])
FLAGS = ('white_pct', 'nearblack_pct', 'high_pct')

def require(condition, message):
    if not condition:
        raise ValueError(message)

def load_labels(path):
    with np.load(path, allow_pickle=False) as data:
        require({'standard', 'pose', 'trajectory'} <= set(data.files), 'Use weave_labels.npz for split pleat and body regions')
        labels, names = data['labels'], data['names'].tolist()
        yy, xx = data['y'], data['x']
        standard = set(data['standard'].tolist())
        pose, trajectory = data['pose'].tolist(), data['trajectory']
        samples = {}
        for frame, mask in zip(data['frame'].tolist(), labels):
            groups = {}
            for part in REGIONS:
                if part == 'skin':
                    match = (mask == names.index('upper')) | (mask == names.index('legs'))
                else:
                    match = mask == names.index(part)
                valid = match.copy()
                for axis in (0, 1):
                    valid &= np.roll(match, 1, axis) & np.roll(match, -1, axis)
                valid[[0, -1], :] = False
                valid[:, [0, -1]] = False
                if valid.sum() >= 24:
                    groups[part] = (yy[valid], xx[valid])
            samples[frame] = groups
    return samples, standard, pose, trajectory

def track(folder, partial, pose, trajectory):
    with (folder / 'track.csv').open(encoding='utf-8-sig') as f:
        rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    require(rows and all(all(map(math.isfinite, r.values())) and r['owner'] == 1
                         and r['frame'].is_integer() and 0 <= r['frame'] < 660
                         and abs(r['time'] - r['frame']/30) < 1e-6 for r in rows), f'Invalid track in {folder}')
    ids = [int(row['frame']) for row in rows]
    require(ids == sorted(set(ids)), f'Bad frame order in {folder}')
    require(partial or ids == list(range(660)), f'Expected 660 frames in {folder}')
    require({f.name for f in folder.glob('*.png')} == {f'{n:04}.png' for n in ids},
            f'PNG files do not match track in {folder}')
    actual = np.array([[r[k] for k in pose] for r in rows])
    require(np.max(np.abs(trajectory[ids]-actual)) <= .005, f'Camera or pose no longer matches labels in {folder}')
    return dict(zip(ids, rows))

def paired(a, b, partial):
    if a.keys() == b.keys():
        return a, b
    require(partial and (a.keys() < b.keys() or b.keys() < a.keys()), 'Unmatched takes')
    common = sorted(a.keys() & b.keys())
    return tuple({frame: t[frame] for frame in common} for t in (a, b))

def sync(first, second, pose):
    require(first.keys() == second.keys(), 'Unmatched takes')
    def delta(keys):
        return max(abs(first[i][k]-second[i][k]) for i in first for k in keys)
    meter = [abs(first[i]['night']-second[i]['night']) for i in first]
    result = dict(frames=len(meter), pose_max=delta(pose), light_max=delta(LIGHT),
                  meter_max=max(meter), meter_mean=float(np.mean(meter)))
    require(result['pose_max'] <= .005 and result['light_max'] <= .0015,
            f'Pose, lamp or exposure mismatch {result}')
    return result

def extract(rgb):
    y = rgb @ Y
    a, b, c = np.quantile(y, [.15, .5, .85])
    r, g, blue = np.median(rgb, axis=0)
    span = np.ptp(rgb, axis=1)
    return np.array([a, b, c, c-a, r-g, blue-g, np.median(span), np.mean(y <= 18)*100,
                     np.mean((y >= 210) & (span < 24))*100, np.mean(rgb.max(1) >= 250)*100])

def read_pair(task):
    scene, i, folders, groups = task
    pixels = []
    for folder in folders:
        with Image.open(folder / f'{i:04}.png') as im:
            require(im.format == 'PNG' and im.size == (1920, 1080), f'Invalid frame {folder} {i}')
            pixels.append(im.convert('RGB'))
    day = None
    if scene in DAY:
        crop = (440, 0, 1480, 1080)
        h = np.asarray(ImageChops.difference(*(img.crop(crop) for img in pixels)).histogram())
        h = h.reshape(3, 256).sum(axis=0)
        day = (float(h @ np.arange(256) / h.sum()), float(h[9:].sum() / h.sum()))
    rows = {}
    if groups:
        pics = [np.asarray(img) for img in pixels]
        for part, xy in groups.items():
            colors = [img[xy].astype(float) for img in pics]
            rows[part] = (len(colors[0]), np.mean(np.abs(colors[0] - colors[1])),
                          np.stack([extract(c) for c in colors]))
    return i, day, rows

def summarize(rows):
    def pair(a):
        return {k: round(float(v), 4) for k, v in zip(TAKES, a)}
    parts, gaps = {}, {}
    for part in REGIONS:
        valid = [v[part] for v in rows.values() if part in v]
        if not valid:
            continue
        metrics = np.stack([one[2] for one in valid])
        values = dict(frames=len(valid), rgb_mae=round(float(np.mean([one[1] for one in valid])), 4))
        for j, field in enumerate(FIELDS):
            x = metrics[:, :, j]
            values[field] = pair(np.mean(x, axis=0) if field in FLAGS else np.median(x, axis=0))
        parts[part] = values
    for part in ('upper', 'skin', 'legs'):
        both = [np.abs(v['face'][2]-v[part][2]) for v in rows.values() if part in v and 'face' in v]
        if not both:
            continue
        diff = np.stack(both)
        gaps['face_' + part] = dict(frames=len(both), mid=pair(np.median(diff[:, :, 1], axis=0)),
            lit=pair(np.median(diff[:, :, 2], axis=0)),
            tint=pair(np.median(diff[:, :, 4:6].mean(axis=2), axis=0)))
    return parts, gaps

def run(args):
    samples, standard, pose, trajectory = load_labels(args.labels)
    dest = args.dest / 'Tracks'
    dest.mkdir(parents=True, exist_ok=True)
    results = dict(partial=args.partial, scenes={})
    days, values, conflicts = [], [], []
    reference = {}
    for scene in args.scenes:
        folders = (args.before/scene, args.after/scene)
        records = paired(*(track(folder, args.partial, pose, trajectory) for folder in folders), args.partial)
        stats = sync(*records, pose)
        if not args.partial and (stats['meter_max'] > 1/39 or stats['meter_mean'] >= .01):
            conflicts.append(f'{scene} meter drift')
        for take, folder in zip(TAKES, folders):
            shutil.copyfile(folder/'track.csv', dest/f'Weave-{take}-{scene}.csv')
        # A change in skirt pigment can change the incident-light estimator slightly.
        # The lamp controls and camera must match across the two sunset palettes.
        if scene in ('Sunset', 'Ink'):
            for k, r in zip(TAKES, records):
                if k in reference:
                    stats['palette_' + k] = sync(*paired(reference[k], r, args.partial), pose)
                reference[k] = r
        frames = sorted(set(records[0]) & (set(samples) if args.partial else standard))
        require(frames, f'{scene}: no projected poses')
        ids = list(records[0]) if scene in DAY else frames
        requests = [(scene, i, folders, samples[i] if i in frames else {}) for i in ids]
        collected, frame_errors = {}, {}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for i, diff, rows in pool.map(read_pair, requests):
                if diff:
                    days.append([scene, i, *diff])
                    frame_errors[i] = diff[0]
                if rows:
                    collected[i] = rows
                    for part, (n, mae, paired_values) in rows.items():
                        for take, v in zip(TAKES, paired_values):
                            values.append([scene, i, take, part, n, round(mae, 4), *v.round(4)])
        parts, gaps = summarize(collected)
        require('skirt' in parts and 'skin' in parts and (args.partial or 'face' in parts),
                f'No reliable measurement of required surfaces in {scene}')
        report = dict(sync=stats, poses=len(frames), parts=parts, gaps=gaps)
        if frame_errors:
            v = list(frame_errors.values())
            day = dict(mean=float(np.mean(v)), p95=float(np.quantile(v, .95)), maximum=max(v),
                       peak_frame=max(frame_errors, key=frame_errors.get))
            report['day'] = day
            if not args.partial and (day['mean'] > 1 or day['p95'] > 2):
                conflicts.append(f'{scene} daylight threshold')
            print(scene, 'day', day, flush=True)
        results['scenes'][scene] = report
        print(scene, 'poses', len(frames), 'skirt span', parts['skirt']['span'],
              'face white', parts.get('face', {}).get('white_pct'),
              'upper white', parts.get('upper', {}).get('white_pct'),
              'face-upper tint', gaps.get('face_upper', {}).get('tint'), flush=True)
    for name, head, table in [
        ('WeaveDay.csv', ['scene','frame','mean_abs_rgb8','share_over_8'], days),
        ('WeaveParts.csv', ['scene','frame','take','part','points','paired_mae',*FIELDS], values)]:
        with (dest/name).open('w', newline='', encoding='utf8') as f:
            writer = csv.writer(f)
            writer.writerow(head)
            writer.writerows(table)
    results['issues'] = conflicts
    (dest/'Weave.json').write_text(json.dumps(results, indent=2, allow_nan=False)+'\n', 'utf8')
    require(not conflicts, ', '.join(conflicts))
    print('WEAVE_SAMPLE_OK' if args.partial else 'WEAVE_CHECK_OK')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ('before', 'after', 'dest'):
        parser.add_argument(label, type=Path)
    parser.add_argument('--labels', type=Path, default=Path(__file__).with_name('weave_labels.npz'))
    parser.add_argument('--partial', action='store_true', help='Probe frames only, no daylight or adaptation pass/fail')
    parser.add_argument('--scenes', nargs='+', choices=SCENES, default=SCENES)
    parser.add_argument('--workers', type=int, choices=range(1, 13), default=5)
    run(parser.parse_args())
