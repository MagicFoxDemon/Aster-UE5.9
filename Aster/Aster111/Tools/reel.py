"""Build Aster 0.11.1's paired real-time lighting reel from the UE PNGs.

Run without arguments using the Python environment from 08-Reel.cmd. Each
shot in LightReel contains 60 Old frames, then the matching 60 New frames.
Only the margins are drawn here. No grade, sharpen pass, or audio is added.
"""
from pathlib import Path
import json
import os
import subprocess
import tempfile

import imageio_ffmpeg as ff
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[1]
INPUT = BASE / 'Aster/Saved/LightReel'
OUTPUT = BASE / 'Review/Laseta-Light111.mp4'
REPORT = BASE / 'Logs/video-check.json'
SHOTS = (
    ('Eaves', '屋檐', '半遮光'),
    ('Red', '漫反射', '红墙'),
    ('Window', '室内', '冷窗暖灯'),
    ('Neon', '夜景', '霓虹'),
    ('Cross', '夜景', '多盏街灯'),
    ('Torch', '暗室', '手电筒'),
)
FPS, HOLD = 24, 60
FRAME_COUNT = len(SHOTS) * HOLD
SIZE = (1920, 832)
PANE = (944, 720)
ORIGINS = ((12, 56), (964, 56))
CROPS = {
    (1280, 720): (168, 0, 1112, 720),
    (1920, 1080): (252, 0, 1668, 1080),
}
BG, PAPER = '#0e2533', '#f4fafc'
MUTED, SKY, SUN = '#a6becb', '#9fe6ef', '#ffd08b'


def frame_pair(frame):
    """Return indices into the original interleaved blocks, not adjacent PNGs."""
    scene, tick = divmod(frame, HOLD)
    first = scene * (2 * HOLD) + tick
    return first, first + HOLD


def frame_path(index):
    return INPUT / f'F{index:04d}.png'


def inventory():
    missing = [i for i in range(2 * FRAME_COUNT) if not frame_path(i).is_file()]
    if missing:
        raise FileNotFoundError(f'Missing {len(missing)} UE captures, first: {frame_path(missing[0])}')
    with Image.open(frame_path(0)) as image:
        if image.size not in CROPS:
            raise ValueError(f'Unexpected UE capture size {image.size}')
        return image.size


def read_pane(index, size):
    path = frame_path(index)
    with Image.open(path) as image:
        if image.size != size or image.mode not in ('RGB', 'RGBA'):
            raise ValueError(f'Unexpected frame {path.name}: {image.mode} {image.size}')
        # Drop the viewport alpha without compositing against a fill colour.
        pane = image.crop(CROPS[size]).convert('RGB')
    if pane.size != PANE:
        pane = pane.resize(PANE, Image.Resampling.LANCZOS)
    return pane


def make_margins():
    """Render six static plates. The x/y bounds leave both image areas untouched."""
    fonts = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
    def font(filename, size):
        return ImageFont.truetype(str(fonts / filename), size)
    version = font('msyhbd.ttc', 24)
    glyph = font('msyhbd.ttc', 19)
    name = font('msyhbd.ttc', 23)
    group = font('msyh.ttc', 20)
    mark = font('georgiab.ttf', 19)
    small = font('consola.ttf', 17)
    margins = []
    for i, (_, category, title) in enumerate(SHOTS):
        image = Image.new('RGB', SIZE, BG)
        draw = ImageDraw.Draw(image)

        def label(x, y, text, face, colour, align='center'):
            l, t, r, b = draw.textbbox((0, 0), text, font=face)
            dx = (l + r) * .5 if align == 'center' else l
            draw.text((round(x-dx), round(y-(t+b)*.5)), text, font=face, fill=colour)

        for (x, _), letter, text, accent in zip(ORIGINS, ('A', 'B'),
                ('0.11   原版', '0.11.1   新版'), (SKY, SUN)):
            cx = x + PANE[0] // 2
            left = round(cx - (44 + draw.textlength(text, font=version)) / 2)
            draw.rounded_rectangle((left, 13, left+29, 42), radius=6, fill=accent)
            label(left+15, 28, letter, glyph, BG)
            label(left+44, 28, text, version, PAPER, 'left')
        cy = SIZE[1] - 28
        label(26, cy, 'A S T E R', mark, PAPER, 'left')
        draw.line((153, cy-10, 153, cy+10), '#486271', 2)
        label(171, cy, 'LIGHT STUDY', small, MUTED, 'left')
        start = round((SIZE[0] - draw.textlength(category, font=group)
                       - 36 - draw.textlength(title, font=name)) / 2)
        dot = start + round(draw.textlength(category, font=group)) + 18
        label(start, cy, category, group, MUTED, 'left')
        draw.ellipse((dot-2, cy-2, dot+2, cy+2), fill=SUN)
        label(dot+18, cy, title, name, PAPER, 'left')
        label(1706, cy, f'{i+1:02d} / {len(SHOTS):02d}', small, MUTED)
        for j in range(len(SHOTS)):
            x = 1764 + 22 * j
            draw.rounded_rectangle((x, cy-2, x+16, cy+2), radius=2,
                                   fill=SUN if j == i else '#435f70')
        margins.append(image)
    return margins


def command(target):
    return [
        ff.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', f'{SIZE[0]}x{SIZE[1]}',
        '-framerate', str(FPS), '-i', 'pipe:0', '-map', '0:v:0', '-an',
        '-frames:v', str(FRAME_COUNT), '-vf',
        'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '15',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-movflags', '+faststart', str(target),
    ]


def encode(target, size):
    margins = make_margins()
    # Preserve a small set of references for post-encode validation of BOTH sides.
    refs = {}
    differences = []
    last = None
    with subprocess.Popen(command(target), stdin=subprocess.PIPE) as proc:
        try:
            for i in range(FRAME_COUNT):
                shot, tick = divmod(i, HOLD)
                image = margins[shot].copy()
                for index, origin in zip(frame_pair(i), ORIGINS):
                    image.paste(read_pane(index, size), origin)
                if tick in (0, HOLD//2, HOLD-1):
                    refs[i] = np.asarray(image)
                tiny = np.asarray(image.resize((240, 104)), dtype=np.int16)
                if last is not None:
                    differences.append(round(float(np.abs(tiny-last).mean()), 4))
                last = tiny
                proc.stdin.write(image.tobytes())
        finally:
            proc.stdin.close()
        status = proc.wait()
        if status:
            raise subprocess.CalledProcessError(status, proc.args)
    return refs, differences


def verify(target, size, references, differences):
    frames, seconds = ff.count_frames_and_secs(str(target))
    if frames != FRAME_COUNT or abs(seconds - FRAME_COUNT/FPS) > .05:
        raise RuntimeError(f'Unexpected video length: {frames} frames, {seconds} seconds')
    reader = ff.read_frames(str(target), pix_fmt='rgb24')
    checks = []
    try:
        meta = next(reader)
        if tuple(meta['size']) != SIZE or abs(meta['fps']-FPS) > .001 or meta.get('audio_codec'):
            raise RuntimeError(f'Unexpected output stream: {meta}')
        for i, frame in enumerate(reader):
            if i not in references:
                continue
            decoded = np.frombuffer(frame, np.uint8).reshape(SIZE[1], SIZE[0], 3)
            errors = []
            for x, y in ORIGINS:
                roi = np.s_[y:y+PANE[1], x:x+PANE[0]]
                diff = decoded[roi].astype(np.int16) - references[i][roi]
                errors.append(round(float(np.abs(diff).mean()), 3))
            checks.append([i, *errors])
    finally:
        reader.close()
    if len(checks) != len(references) or max(max(pair[1:]) for pair in checks) > 6:
        raise RuntimeError(f'Paired frame check failed: {checks}')
    return dict(
        frames=frames, fps=FPS, secs=seconds, bytes=target.stat().st_size,
        size=SIZE, audio=False, input_size=size, crop=CROPS[size], panes=ORIGINS,
        columns=['Old', 'New'], segment_frames=HOLD,
        source_pairs=[dict(scene=s[0], first=frame_pair(n*HOLD),
                           last=frame_pair((n+1)*HOLD-1)) for n, s in enumerate(SHOTS)],
        check_columns=['frame', 'mae_old', 'mae_new'], decoded_checks=checks,
        interframe_deltas=differences,
    )


def main():
    size = inventory()
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    REPORT.parent.mkdir(exist_ok=True, parents=True)
    # Replace a prior reel only after the complete new video passes the checks.
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent, prefix='.encode-light-') as temp:
        target = Path(temp) / OUTPUT.name
        references, differences = encode(target, size)
        record = verify(target, size, references, differences)
        target.replace(OUTPUT)
    REPORT.write_text(json.dumps(record, indent=2), encoding='utf-8')
    print(record['frames'], record['secs'], record['bytes'], record['decoded_checks'])


if __name__ == '__main__':
    main()
