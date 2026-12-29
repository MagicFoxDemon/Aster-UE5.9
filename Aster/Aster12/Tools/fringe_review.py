"""Publish matched UE fringe captures or audit the existing offline review."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Review/Fringe'
SOURCE = ROOT / 'Aster/Saved/Fringe'
SHOTS = 'Shade Profile East West Sun Dawn Night Off Black'.split()
TRACKS = ('Before', 'After')
DEPTHS = (1., 1.15)


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_capture():
    log = (ROOT/'Logs/fringe-study.log').read_text('utf-8-sig', errors='replace')
    check('FRINGE STILLS COMPLETE' in log and not re.search(
        r': Error:|Fatal error|Failed to compile Material', log), 'Incomplete render')
    tests = re.findall(r'FRINGE VIEW (\w+) (\d) depth=([\d.]+) disable=(\d)', log)
    expected = [(k, str(i), f'{v:.4f}', str(int(k == 'Off')))
                for i, v in enumerate(DEPTHS) for k in SHOTS]
    check(sorted(tests) == sorted(expected), 'Wrong depth, mask or take count')
    rigs = re.findall(r'NOCTURNE RIG (\w+) (\w+) (.+)', log)
    plates = re.findall(r'NOCTURNE PLATE (\w+) (\w+) flags=(\d+) weight=([\d.]+)', log)
    check(len(rigs) == len(plates) == len(tests), 'Incomplete camera or lighting log')
    settings = {}
    for (key, number, _, _), (track, shot, rig), (mode, label, flags, weight) in zip(tests, rigs, plates):
        check(key == shot == label and TRACKS[int(number)] == track == mode, key)
        check('hair=MI_Ribbon_Pearl eye=MI_AsterEye_Laseta post=MI_SilkInk' in rig, key)
        row = settings.setdefault(key, dict(rig=rig, flags=int(flags), weights={}))
        check(row['rig'] == rig and row['flags'] == int(flags), f'{key}: rig mismatch')
        row['weights'][track] = float(weight)
    return settings


def compare(folder, key):
    images = []
    hashes = {}
    for track in TRACKS:
        path = folder / track / (key + '.png')
        hashes[track] = digest(path)
        with Image.open(path) as image:
            check(image.format == 'PNG' and image.size == (2560, 1440), path)
            rgb = np.asarray(image.convert('RGB'))
        check(int(rgb.max()) == 0 if key == 'Black' else int(rgb.max()) > 30, key)
        images.append(rgb)
    # Display luma, before minus after. Use 16 px blocks to reduce temporal noise.
    y = (images[0].astype(np.float32) - images[1]) @ np.array([.2126, .7152, .0722], np.float32)
    tiles = y.reshape(90, 16, 160, 16).mean(axis=(1, 3))[24:58, 55:103]
    peak = round(float(tiles.max()), 3)
    absolute = round(float(np.abs(tiles).max()), 3)
    if key in ('Sun', 'Off'):
        check(absolute < 2., f'{key}: inspect control drift ({absolute})')
    if key in ('Shade', 'Profile'):
        check(peak > 3., f'{key}: no detectable fringe change ({peak})')
    return dict(sha256=hashes, maxBlock=peak, maxAbsoluteBlock=absolute, tiles=int((tiles > 3.).sum()))


def main(publish):
    path = OUT / 'check.json'
    if publish:
        settings = read_capture()
        for key in SHOTS:
            settings[key].update(compare(SOURCE, key))
        for folder in (*TRACKS, 'Thumbs'):
            (OUT / folder).mkdir(exist_ok=True, parents=True)
        for key in SHOTS:
            for track in TRACKS:
                dest = OUT / track / (key + '.png')
                shutil.copyfile(SOURCE / track / dest.name, dest)
                check(digest(dest) == settings[key]['sha256'][track], dest)
            with Image.open(OUT/'After'/(key+'.png')) as image:
                thumb = image.convert('RGB')
                thumb.thumbnail((384, 216), Image.Resampling.LANCZOS)
                thumb.save(OUT/'Thumbs'/(key+'.jpg'), quality=94, subsampling=0)
        data = dict(depth=dict(zip(TRACKS, DEPTHS)), region=[880, 384, 1648, 928],
                    block=16, shots=settings)
        path.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf8', newline='\n')
    data = json.loads(path.read_text(encoding='utf8'))
    check(data['depth'] == dict(zip(TRACKS, DEPTHS)) and set(data['shots']) == set(SHOTS), 'Manifest')
    html = (OUT/'index.html').read_text('utf8')
    for key in SHOTS:
        check("['"+key+"'," in html, f'{key} missing from index')
        with Image.open(OUT/'Thumbs'/(key+'.jpg')) as thumb:
            thumb.verify()
        stats = compare(OUT, key)
        record = data['shots'][key]
        check(record['sha256'] == stats['sha256'] and
              abs(record['maxBlock'] - stats['maxBlock']) < .01, key)
        print(f"{key:8} max block {stats['maxBlock']:6.2f}   blocks over 3: {stats['tiles']}")
    print('Verified 9 paired fringe studies, 18 original PNGs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--publish', action='store_true', help='Replace the gallery from the local UE take')
    main(parser.parse_args().publish)
