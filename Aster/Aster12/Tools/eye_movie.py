"""Encode and verify the two silent Aster Eye reels from original UE frames.

Run python Tools/eye_movie.py [--root <project>] with Pillow, NumPy and
imageio-ffmpeg. Passing --ffmpeg <binary> removes the imageio-ffmpeg dependency.
The source PNGs are read-only. The only graphic elements are in the margins.
"""
from contextlib import ExitStack
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import tempfile
import shutil
import uuid

import numpy as np
from PIL import Image, ImageDraw, ImageFont


SHOTS = ('拂晓   连续眨眼', '落日   左右转头', '正午   远近切换')
FPS, HOLD = 24, 96
TOTAL = HOLD * len(SHOTS)
SOURCE = (1920, 1080)
SINGLE, PAIR = (1920, 1200), (2560, 1080)
MOVIES = {'Laseta-Eyes.mp4': SINGLE, 'Compare.mp4': PAIR}
CLOSE_BOX = (320, 80, 1600, 1000)
WIDE_PANE = (1280, 720)
INK, WHITE, DIM, APRICOT, BLUE, SLATE = (
    '#151521', '#fffaf2', '#c5c3d6', '#ffca99', '#9adcf3', '#535369')


def inventory(source):
    paths = {v: [source / v / f'{i:04d}.png' for i in range(TOTAL)]
             for v in ('Off', 'On')}
    for variant, seq in paths.items():
        missing = [f for f in seq if not f.is_file() or not f.stat().st_size]
        if missing:
            raise FileNotFoundError(f'{len(missing)} absent or empty frames, first: {missing[0]}')
        excess = set((source / variant).glob('[0-9][0-9][0-9][0-9].png')) - set(seq)
        if excess:
            raise ValueError(f'Check frame numbering. Unexpected file: {min(excess)}')
    return paths


def read_frame(path):
    with Image.open(path) as raw:
        if raw.format != 'PNG' or raw.mode not in ('RGB', 'RGBA') or raw.size != SOURCE:
            raise ValueError(f'Invalid UE capture {path}: {raw.format} {raw.mode} {raw.size}')
        # The UE viewport does not guarantee meaningful alpha in an opaque capture.
        pic = raw.convert('RGB')
    low, high = pic.resize((96, 54), Image.Resampling.BOX).convert('L').getextrema()
    if high < 20 or high - low < 12:
        raise ValueError(f'Blank or near-uniform frame {path}, luma range {low}..{high}')
    return pic


def slate(size, shot):
    """The single master keeps all 1920 x 1080 image pixels, without scaling."""
    fonts = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
    pair = size == PAIR
    h = 80 if pair else 60
    w, bottom = size
    panel = Image.new('RGB', size, INK)
    draw = ImageDraw.Draw(panel)

    def label(x, y, text, filename, pts, colour=WHITE, align='center'):
        font = ImageFont.truetype(str(fonts / filename), pts)
        l, t, r, b = draw.textbbox((0, 0), text, font=font)
        offset = dict(left=l, center=(l+r)/2, right=r)[align]
        draw.text((round(x-offset), round(y-(t+b)/2)), text, font=font, fill=colour)

    top = h//2
    if pair:
        for cx, title, accent in [(640, '原版', BLUE), (1920, 'Aster Eye', APRICOT)]:
            label(cx, top, title, 'msyhbd.ttc', 38, accent)
        draw.line((w//2, top-16, w//2, top+16), SLATE, width=2)
    else:
        label(40, top, 'A S T E R   E Y E', 'georgiab.ttf', 27, APRICOT, 'left')
        label(w-40, top, '拉塞塔    /    UE 5.9 实机', 'msyh.ttc', 25, DIM, 'right')
    y = bottom - top
    label(40, y, f'{shot+1:02d} / {len(SHOTS):02d}', 'consolab.ttf', top, DIM, 'left')
    label(w//2, y, SHOTS[shot], 'msyhbd.ttc', top, WHITE)
    for j in range(len(SHOTS)):
        x = w - 40 - (len(SHOTS)-j)*58
        draw.rounded_rectangle((x, y-4, x+44, y+4), 4, fill=APRICOT if j == shot else SLATE)
    return panel


def place(single, pair, old, new, shot):
    single.paste(new, (0, 60))
    for x, frame in ((0, old), (1280, new)):
        if shot == 2:
            pair.paste(frame.resize(WIDE_PANE, Image.Resampling.LANCZOS), (x, 180))
        else:
            pair.paste(frame.crop(CLOSE_BOX), (x, 80))


def command(exe, size, dest):
    return [
        exe, '-hide_banner', '-loglevel', 'error', '-nostdin',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', f'{size[0]}x{size[1]}',
        '-framerate', str(FPS), '-i', 'pipe:0', '-an', '-frames:v', str(TOTAL),
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-threads', '6',
        '-g', str(HOLD), '-keyint_min', str(HOLD), '-sc_threshold', '0',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-movflags', '+faststart', str(dest),
    ]


def encode(exe, paths, temp):
    refs = {name: [] for name in MOVIES}
    with ExitStack() as stack:
        writers = {name: stack.enter_context(subprocess.Popen(
            command(exe, size, temp / name), stdin=subprocess.PIPE))
            for name, size in MOVIES.items()}
        for i in range(TOTAL):
            shot, tick = divmod(i, HOLD)
            if not tick:
                print(f'Encoding {shot+1}/{len(SHOTS)}', flush=True)
                single, pair = slate(SINGLE, shot), slate(PAIR, shot)
            old, new = (read_frame(paths[v][i]) for v in ('Off', 'On'))
            place(single, pair, old, new, shot)
            for name, image in zip(MOVIES, (single, pair)):
                small = image.reduce(20)
                refs[name].append(np.asarray(small))
                writers[name].stdin.write(image.tobytes())
        for encoder in writers.values():
            encoder.stdin.close()
            rc = encoder.wait()
            if rc:
                raise subprocess.CalledProcessError(rc, encoder.args)
    return refs


def verify(exe, path, size, refs):
    """Decode every frame. Match each pane against the same source time index."""
    w, h = size
    args = [exe, '-hide_banner', '-nostats', '-xerror', '-i', str(path), '-map', '0:v:0',
            '-vf', f'scale={w//20}:{h//20}:flags=area', '-fps_mode', 'passthrough',
            '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    run = subprocess.run(args, capture_output=True)
    log = run.stderr.decode('utf8', 'replace')
    if run.returncode:
        raise RuntimeError(log)
    description = log.split('Stream mapping:')[0]
    if ('Audio:' in description or not re.search(
            rf'Video: h264[^\n]*\b{w}x{h}\b[^\n]*\b{FPS}(\.0+)? fps', description)):
        raise ValueError('Unexpected codec, dimensions or frame rate: ' + description)
    raw = np.frombuffer(run.stdout, np.uint8)
    if raw.size != TOTAL * (h//20) * (w//20) * 3:
        raise ValueError(f'Unexpected decoded length of {path.name}: {raw.size} bytes')
    frames = raw.reshape(TOTAL, h//20, w//20, 3)
    delta = np.abs(frames.astype(np.int16) - np.stack(refs))
    if size == PAIR:
        errors = np.stack([part.mean((1, 2, 3)) for part in np.split(delta, 2, axis=2)])
    else:
        errors = delta.mean((1, 2, 3))[None]
    if errors.max() > 6:
        side, frame = np.unravel_index(errors.argmax(), errors.shape)
        raise ValueError(f'Frame mismatch {path.name} side {side}, frame {frame}, MAE {errors.max()}')
    return dict(size=size, frames=len(frames), fps=FPS, seconds=len(frames)/FPS, audio=False,
                bytes=path.stat().st_size, max_frame_mae_20px=errors.max(axis=1).round(3).tolist())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    cli.add_argument('--ffmpeg', type=str, default=os.environ.get('IMAGEIO_FFMPEG_EXE'))
    args = cli.parse_args()
    root = args.root.resolve()
    paths = inventory(root / 'Aster/Saved/Eye')
    exe = args.ffmpeg
    if not exe:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    out = root / 'Review/Eye'
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out, prefix='.encode-eye-') as tmp:
        temp = Path(tmp)
        refs = encode(exe, paths, temp)
        videos = {name: verify(exe, temp/name, size, refs[name]) for name, size in MOVIES.items()}
        result = dict(videos=videos, columns=['Off', 'On'], source_size=SOURCE, shots=SHOTS,
                      frames_per_shot=HOLD, center_crop_first_two=CLOSE_BOX, wide_pane=WIDE_PANE)
        record = temp / 'video-check.json'
        record.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
        # The private temp directory has owner-only ACLs on Windows. Create the
        # validated copy in Review/Eye before the atomic swap to inherit normally.
        for name in [*MOVIES,record.name]:
            place=out/('.'+uuid.uuid4().hex+'.tmp')
            try:
                shutil.copyfile(temp/name,place)
                place.replace(out/name)
            finally:
                place.unlink(missing_ok=True)
        print(json.dumps(videos, indent=2))


if __name__ == '__main__':
    main()
