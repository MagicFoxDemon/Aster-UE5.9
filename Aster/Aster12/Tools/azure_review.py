"""Build matched UE captures. No retouching or exposure / colour adjustments."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess

import imageio_ffmpeg as ff
import numpy as np
from PIL import Image, ImageDraw, ImageFont


root = Path(__file__).resolve().parents[1]
src, out = root / 'Aster/Saved/Azure', root / 'Review/Azure'
scenes = ('Neon Night NeonLeft NeonRight NeonProfile NeonWide NeonReverse '
          'MoonLeft MoonRight MoonHigh MoonWide MoonShade Noon Canopy Halo Black').split()
tracks = ['Before', 'After']
heading = ['Lantern   /   原版', 'Azure   /   精修']
accent = ['#ebc7bc', '#96efe1']
fontdir = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
font = ImageFont.truetype(str(fontdir / 'msyhbd.ttc'), 27)
small = ImageFont.truetype(str(fontdir / 'msyh.ttc'), 21)


def require(ok, info):
    if not ok:
        raise ValueError(info)


def read_pair(kind):
    logs = []
    for track in tracks:
        with (src / track / kind / 'perf.csv').open(encoding='utf-8-sig') as fp:
            logs.append(list(csv.DictReader(fp)))
    expected = 90 if kind == 'Motion' else len(scenes) * 60
    require(all(len(x) == expected for x in logs), kind)
    match = ('shot sample cx cy cz cam_yaw cam_pitch fov ev lamp1 lamp2 '
             'axis_x axis_y axis_z yaw pitch roll beam sky lamp').split()
    for i, (a, b) in enumerate(zip(*logs)):
        for field in match:
            require(a[field] == b[field], (kind, i, field, a[field], b[field]))
        require(int(b['sample']) == (i if kind == 'Motion' else i % 60), i)
        require(b['shot'] == scenes[i // (45 if kind == 'Motion' else 60)], (kind, i))
    return logs


def shot(track, key, kind='Frames'):
    path = src / track / kind / (key + '.png')
    with Image.open(path) as a:
        require(a.size == (1920, 1080), path)
        return a.convert('RGB')


def scan(a, name):
    # Laseta / 1080p only. The two fixed windows stay below the lips and clear of hair.
    lo, hi = (892, 991) if name == 'Neon' else (964, 1027)
    y = np.arange(617, 634)
    x = lo + np.argmax(a[y, lo:hi, 1] - a[y, lo + 2:hi + 2, 1], axis=1) + 1
    def rgb(dx):
        return np.median(a[y, x + dx], axis=0).astype(int).tolist()
    return dict(xMedian=int(np.median(x)), lit16=rgb(-16), lit2=rgb(-2), shade16=rgb(16))


def verify_stills():
    logs = read_pair('Frames')[1]
    results = {}
    for i, name in enumerate(scenes):
        ctrl, now = (np.array(shot(t, name), np.int16) for t in tracks)
        diff = np.abs(now - ctrl)
        samples = logs[i * 60:i * 60 + 60]
        info = {key: float(samples[-1][key]) for key in ['mix', 'beam', 'key', 'neon', 'moon']}
        info.update(meanAbs8=round(float(diff.mean()), 4), p99=float(np.percentile(diff, 99)))
        if name in scenes[-4:]:
            require(all(float(s[k]) == 0 for s in samples for k in ['neon', 'moon', 'mix']), name)
            require(info['meanAbs8'] < 1.5 and info['p99'] <= 8, (name, info))
            if name == 'Black':
                require(max(ctrl.max(), now.max()) <= 3, name)
        else:
            a, b = ('neon', 'moon') if name.startswith('Neon') else ('moon', 'neon')
            require(info[a] > .8 and info[b] < .01 and info['meanAbs8'] > .1, (name, info))
        if name in scenes[:2]:
            info['chinScan'] = [scan(img, name) for img in [ctrl, now]]
        results[name] = info
    return results


def turn_metrics():
    logs = read_pair('Motion')
    results = {}
    for i, name in enumerate(scenes[:2]):
        for track, data in zip(tracks, logs):
            rows = data[i * 45:i * 45 + 45]
            yaw = [float(r['yaw']) for r in rows]
            require(min(yaw) < -31.9 and max(yaw) > 31.9, name)
            axis = np.array([[float(r[f]) for f in ['lx', 'ly', 'lz']] for r in rows])
            norms = np.linalg.norm(axis, axis=1)
            require(np.allclose(norms, 1, atol=1e-4), track)
            axis /= norms[:, None]
            angles = np.degrees(np.arccos(np.clip((axis[1:] * axis[:-1]).sum(axis=1), -1, 1)))
            results[name + track] = dict(maxStepDeg=round(float(angles.max()), 4),
                                         sideRange=[float(axis[:, 1].min()), float(axis[:, 1].max())])
            if name == 'Night' and track == 'After':
                require(angles.max() < .1, 'Unstable moon')
    return results, logs[1]


def plate(file, names, rect, w):
    x, y, right, bottom = rect
    h = round(w * (bottom - y) / (right - x))
    img = Image.new('RGB', (2*w+46, 78+(h+50)*len(names)), '#0d1626')
    draw = ImageDraw.Draw(img)
    for j, title in enumerate(heading):
        draw.text((20+(w+10)*j, 36), title, font=font, fill=accent[j], anchor='lm')
    for i, (key, caption) in enumerate(names):
        v = 61+i*(h+50)
        draw.text((20, v+21), caption, font=small, fill='#c5d2e8', anchor='lm')
        for j, track in enumerate(tracks):
            im = shot(track, key).crop(rect)
            img.paste(im.resize((w, h), Image.Resampling.LANCZOS), (18+(w+10)*j, v+46))
    img.save(out / file, quality=96, subsampling=0)


def movie(logs):
    dest = out / 'Turn.mp4'
    cmd = [ff.get_ffmpeg_exe(), '-loglevel', 'error', '-y', '-nostdin', '-f', 'rawvideo',
           '-pix_fmt', 'rgb24', '-s', '1920x960', '-r', '30', '-i', 'pipe:0', '-an',
           '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
           '-c:v', 'libx264', '-crf', '14', '-threads', '6', '-colorspace', 'bt709',
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', str(dest)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i, row in enumerate(logs):
            img = Image.new('RGB', (1920, 960), '#0d1626')
            draw = ImageDraw.Draw(img)
            for j, track in enumerate(tracks):
                im = shot(track, f'{i:03d}', 'Motion').crop((480, 0, 1440, 826))
                img.paste(im, (960*j, 64))
                draw.text((24+960*j, 31), heading[j], font=font, fill=accent[j], anchor='lm')
            draw.text((1890, 31), f'{i+1:02} / 90', font=small, fill='#bbcade', anchor='rm')
            draw.text((24, 923), ['双色霓虹', '海岸月光'][i // 45], font=small, fill='#d1def4', anchor='lm')
            yaw = float(row['yaw'])
            draw.text((1890, 923), f'转头  {yaw:+05.1f}°', font=small, fill=accent[1], anchor='rm')
            draw.line((190, 924, 1710, 924), fill='#40546a', width=3)
            x = round(950 + yaw * 23.75)
            draw.ellipse((x-8, 916, x+8, 932), fill='#9eecde')
            proc.stdin.write(img.tobytes())
        proc.stdin.close()
        require(proc.wait() == 0, 'Video encode')
    count, seconds = ff.count_frames_and_secs(str(dest))
    require(count == 90 and abs(seconds-3) < .01, 'Video duration')


def publish():
    stills = verify_stills()
    motion, log = turn_metrics()
    out.mkdir(exist_ok=True, parents=True)
    movie(log)
    for t in tracks:
        (out / t).mkdir(exist_ok=True)
        for name in scenes:
            shutil.copyfile(src / t / 'Frames' / (name+'.png'), out / t / (name+'.png'))
    report = dict(matchedSamples=1050, stills=stills, motion=motion)
    (out / 'metrics.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8', newline='\n')
    pair = [('Neon', '01    蓝光主导的双色霓虹    /    鼻翼、唇角与脸颊的分界'),
            ('Night', '02    弱月光下的海岸    /    颊侧与下颌的冷暖')]
    plate('Portrait.jpg', pair, (450, 0, 1470, 857), 733)
    plate('Edge.jpg', pair, (690, 372, 1110, 694), 840)
    plate('Neon.jpg', [('NeonReverse', '玫红主灯    /    同机位切换双灯强度'),
                       ('NeonLeft', '左侧 39°    /    蓝光主导'),
                       ('NeonRight', '右侧 36°    /    蓝光主导'),
                       ('NeonProfile', '侧面 62°    /    鼻尖与轮廓')], (405, 25, 1515, 835), 651)
    plate('Moon.jpg', [('MoonLeft', '左侧 41°'), ('MoonRight', '右侧 40°'),
                       ('MoonHigh', '俯视 17°'), ('MoonShade', '局部遮挡')], (405, 25, 1515, 835), 651)
    plate('Wide.jpg', [('NeonWide', '霓虹街角'), ('MoonWide', '海岸月光')], (0, 0, 1920, 1080), 896)
    plate('Daylight.jpg', [('Noon', '正午'), ('Canopy', '树荫'), ('Halo', '落日')], (410, 0, 1510, 790), 651)
    print('AZURE_REVIEW_OK', motion)


if __name__ == '__main__':
    publish()
