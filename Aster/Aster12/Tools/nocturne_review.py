"""Publish verified Laseta stills and a matched Nocturne daylight transition."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
from contextlib import closing
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Aster/Saved/Nocturne'
OUT = ROOT / 'Review/Nocturne'
TRACKS = ('Before', 'After')
SCENES = ('Neon', 'NeonWide', 'Night', 'NightWide', 'Dawn', 'Sunset',
          'Window', 'Eaves', 'Noon', 'Black', 'Torch', 'TorchWide')
FPS, COUNT = 24, 288
W, H, TOP, BOTTOM = 1280, 720, 80, 144
SIZE = (W * 2, TOP + H + BOTTOM)
COLUMNS = ('frame', 'time', 'position', 'light', 'weight', 'gpu',
           'beam', 'sky', 'lamp', 'readingLamp')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish_json(name, record):
    (OUT / name).write_text(json.dumps(record, indent=2, allow_nan=False) + '\n',
                            encoding='utf-8', newline='\n')


def rgb(path, size):
    with Image.open(path) as image:
        require(image.format == 'PNG' and image.size == size, f'Unexpected capture {path}')
        return image.convert('RGB')


def stills():
    size = (2560, 1440)
    table = {}
    # Validate the entire batch before replacing any review images.
    for key in SCENES:
        row = table[key] = {}
        pair = []
        for track in TRACKS:
            path = SOURCE / track / (key + '.png')
            shot = np.asarray(rgb(path, size))
            peak = int(shot.max())
            require(peak == 0 if key == 'Black' else peak > 30, f'{key} {track}: peak {peak}')
            row[track] = dict(sha256=digest(path), maxByte=peak)
            pair.append(shot)
        delta = np.abs(pair[0].astype(np.int16) - pair[1])
        row['maeRGB'] = round(float(delta.mean()), 5)
        row['percentDeltaOver8'] = round(float((delta.max(axis=-1) > 8).mean()) * 100, 4)
        print(f'{key:10} RGB MAE {row["maeRGB"]:.4f} of 255')
    require(table['Noon']['maeRGB'] <= 2., 'Inspect unexpected noon drift')
    require(table['Neon']['maeRGB'] > 0., 'The two neon takes are identical')
    for folder in (*TRACKS, 'Thumbs'):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    for key in SCENES:
        for track in TRACKS:
            target = OUT / track / (key + '.png')
            shutil.copyfile(SOURCE / track / target.name, target)
            require(digest(target) == table[key][track]['sha256'], f'Copy failed: {target}')
        image = rgb(OUT / 'After' / (key + '.png'), size)
        image.thumbnail((368, 207), Image.Resampling.LANCZOS)
        image.save(OUT / 'Thumbs' / (key + '.jpg'), quality=94, subsampling=0)
    publish_json('capture.json', dict(size=size, scenes=table,
                 units='Display RGB bytes. Percentages use the largest absolute channel difference.'))


def read_trace(folder):
    names = [f'{i:04d}.png' for i in range(COUNT)]
    takes = {}
    for track in TRACKS:
        require(sorted(p.name for p in (folder / track).glob('*.png')) == names,
                f'{track}: expected {COUNT} continuous frames from 0000')
        with (folder / (track + '.csv')).open(encoding='utf-8-sig', newline='') as f:
            rows = csv.DictReader(f, skipinitialspace=True)
            require(set(COLUMNS).issubset(rows.fieldnames or []), f'{track}: missing meter columns')
            data = np.array([[float(row[k]) for k in COLUMNS] for row in rows])
        require(data.shape == (COUNT, len(COLUMNS)) and np.isfinite(data).all(), track)
        take = takes[track] = dict(zip(COLUMNS, data.T))
        require(np.array_equal(take['frame'], np.arange(COUNT)), f'{track}: frame IDs')
        require(np.allclose(take['time'], np.arange(COUNT) / FPS, atol=.0001), f'{track}: time')
        require(0 <= take['weight'].min() <= take['weight'].max() <= 1, f'{track}: weight')
    a, b = (takes[s] for s in TRACKS)
    for name in ('position', 'readingLamp'):
        require(np.allclose(a[name], b[name], atol=.001), f'Take mismatch: {name}')
    require(a['weight'].max() == 0, 'Nocturne is active in the control')
    require(b['weight'].max() > 0, 'Automatic adaptation did not engage')
    require(b['readingLamp'].max() > b['readingLamp'].min(), 'No reading lamp transition')
    return b


class Caption:
    """All UI is outside both images. The line follows the recorded material weight."""
    def __init__(self, weight):
        self.weight = weight
        fonts = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
        body = ImageFont.truetype(str(fonts / 'msyh.ttc'), 29)
        heading = ImageFont.truetype(str(fonts / 'msyhbd.ttc'), 32)
        self.clock = ImageFont.truetype(str(fonts / 'seguisb.ttf'), 28)
        self.number = ImageFont.truetype(str(fonts / 'seguisb.ttf'), 54)
        small = ImageFont.truetype(str(fonts / 'segoeui.ttf'), 21)
        self.board = Image.new('RGB', SIZE, '#111627')
        self.ink = '#bed1ff'
        d = ImageDraw.Draw(self.board)
        for left, label, color in ((0, '原版 · 珍珠', '#ffcba7'),
                                   (W, 'Nocturne · 自动适配', self.ink)):
            d.rounded_rectangle((left + 33, 19, left + 41, 61), radius=4, fill=color)
            d.text((left + 60, 39), label, font=heading, fill='#f3f5ff', anchor='lm')
        d.text((W - 30, 40), '拉塞塔  /  正午', font=body, fill='#c5cbe0', anchor='rm')
        y = TOP + H
        d.text((34, y + 70), '实时权重', font=body, fill='#d6daeb', anchor='lm')
        d.line((350, y + 24, 350, y + 120), fill='#42465f', width=2)
        for dy in (24, 94):
            d.line((414, y + dy, W * 2 - 48, y + dy), fill='#323b55', width=2)
        self.points = []
        for i, value in enumerate(weight):
            x = 414 + (W * 2 - 462) * i / (COUNT - 1)
            self.points.append((x, y + 94 - 70 * float(value)))
            if i % (FPS * 2) == 0:
                d.text((x, y + 117), f'{i // FPS}s', font=small, fill='#b4bdd9', anchor='mm')
        d.text((W * 2 - 48, y + 117), f'{COUNT / FPS:g}s', font=small, fill='#b4bdd9', anchor='mm')
        d.line(self.points, fill='#5a6993', width=5, joint='curve')

    def frame(self, i):
        canvas = self.board.copy()
        d = ImageDraw.Draw(canvas)
        d.text((W * 2 - 38, 40), f'{i / FPS:05.2f} s   /   {COUNT / FPS:.2f} s',
               font=self.clock, fill='#d6daeb', anchor='rm')
        d.text((319, TOP + H + 69), f'{self.weight[i]:.0%}',
               font=self.number, fill=self.ink, anchor='rm')
        if i:
            d.line(self.points[:i + 1], fill=self.ink, width=5, joint='curve')
        x, y = self.points[i]
        d.line((x, TOP + H + 12, x, TOP + H + 103), fill='#c0c8e4', width=2)
        d.ellipse((x - 10, y - 10, x + 10, y + 10), fill='#f9ddbc', outline='#111627', width=2)
        return canvas


def movie():
    import imageio_ffmpeg as ffmpeg
    folder = SOURCE / 'Crossing'
    trace = read_trace(folder)
    cap = Caption(trace['weight'])
    exe = ffmpeg.get_ffmpeg_exe()
    temp = OUT / 'Crossing.part.mp4'
    command = [exe, '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-video_size', '%dx%d' % SIZE, '-framerate', str(FPS), '-i', '-', '-an',
               '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
               '-c:v', 'libx264', '-threads', '10', '-preset', 'fast', '-crf', '14',
               '-g', str(2 * FPS), '-colorspace', 'bt709', '-color_trc', 'bt709',
               '-color_primaries', 'bt709', '-movflags', '+faststart', str(temp)]
    ref = []
    thumb = (SIZE[0] // 8, SIZE[1] // 8)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        with process.stdin as stream:
            for i in range(COUNT):
                frame = cap.frame(i)
                for j, track in enumerate(TRACKS):
                    image = rgb(folder / track / f'{i:04d}.png', (1600, 900))
                    frame.paste(image.resize((W, H), Image.Resampling.LANCZOS), (W * j, TOP))
                stream.write(frame.tobytes())
                ref.append(np.asarray(frame.resize(thumb, Image.Resampling.BOX)))
        require(process.wait() == 0, 'Encoder failed')
    count, seconds = ffmpeg.count_frames_and_secs(str(temp))
    require(count == COUNT and abs(seconds - COUNT / FPS) < .01, 'Unexpected duration')
    with closing(ffmpeg.read_frames(str(temp))) as reader:
        meta = next(reader)
    require(tuple(meta['size']) == SIZE and meta['fps'] == FPS, 'Unexpected output format')
    raw = subprocess.check_output([exe, '-loglevel', 'error', '-i', str(temp),
                                   '-vf', 'format=rgb24,scale=%d:%d:flags=area' % thumb,
                                   '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])
    ref = np.stack(ref)
    decoded = np.frombuffer(raw, np.uint8).reshape(ref.shape)
    delta = np.abs(decoded.astype(np.int16) - ref)[:, TOP // 8:(TOP + H) // 8]
    mae = delta.reshape(COUNT, H // 8, 2, W // 8, 3).mean(axis=(1, 3, 4))
    require(mae.max() < 3., f'Check encoded image alignment ({mae.max():.3f})')
    temp.replace(OUT / 'Crossing.mp4')
    stats = dict(frames=COUNT, fps=FPS, seconds=seconds, sourceSize=[1600, 900], size=SIZE,
                 tracks=TRACKS, maxThumbnailMAE=dict(zip(TRACKS, mae.max(axis=0).round(4).tolist())),
                 weight=trace['weight'].tolist(), readingLamp=trace['readingLamp'].tolist())
    publish_json('motion.json', stats)
    print(f'Crossing.mp4 verified, {count} frames, {seconds}s, MAE {mae.max():.3f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--stills', action='store_true', help='Publish the paired stills only')
    group.add_argument('--movie', action='store_true', help='Encode the daylight comparison only')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not args.movie:
        stills()
    if not args.stills:
        movie()


if __name__ == '__main__':
    main()
