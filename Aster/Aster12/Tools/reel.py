"""Aster 0.12. Assemble the full-frame comparison from paired UE captures.

Run without arguments from 08-Reel.cmd. Each take records 60 frames of
0.11.1 followed by the same 60 camera poses in 0.12. Paste each pair at
native resolution. Only the two 60-pixel margins carry graphics.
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
INPUT = BASE / 'Aster/Saved/AfterlightReel'
OUTPUT = BASE / 'Review/Laseta-Afterlight12.mp4'
REPORT = BASE / 'Logs/video-check.json'
SHOTS = (
    ('Dawn',      'Bay',    '黎明', '海湾灯塔'),
    ('Morning',   'Street', '清晨', '滨海街道'),
    ('Noon',      'Close',  '正午', '人物近景'),
    ('Afternoon', 'Water',  '午后', '海面波光'),
    ('Sunset',    'Wide',   '日落', '人物全景'),
    ('Sunset',    'Close',  '日落', '人物近景'),
    ('Night',     'Street', '夜晚', '滨海街道'),
    ('Neon',      'Close',  '霓虹', '人物近景'),
)
FPS, HOLD = 24, 60
FRAME_COUNT = len(SHOTS) * HOLD
PANE = (1920, 1080)
MARGIN = 60
SIZE = (PANE[0] * 2, PANE[1] + 2 * MARGIN)
ORIGINS = ((0, MARGIN), (PANE[0], MARGIN))
BG, PAPER, MUTED = '#0e2435', '#fafbf8', '#b4cddc'
SKY, SUN, SLATE = '#9adcef', '#ffd093', '#426072'


def frame_pair(frame):
    """Map a timeline position to the two corresponding source frames."""
    shot, tick = divmod(frame, HOLD)
    first = shot * (2 * HOLD) + tick
    return first, first + HOLD


def frame_path(index):
    return INPUT / f'F{index:04d}.png'


def inventory():
    missing = [i for i in range(2 * FRAME_COUNT) if not frame_path(i).is_file()]
    if missing:
        raise FileNotFoundError(f'Missing {len(missing)} UE captures, first: {frame_path(missing[0])}')
    with Image.open(frame_path(0)) as image:
        if image.size != PANE:
            raise ValueError(f'Unexpected UE capture size {image.size}, expected {PANE}')
        return image.size


def read_pane(index, size):
    path = frame_path(index)
    with Image.open(path) as image:
        if image.size != size or image.mode not in ('RGB', 'RGBA'):
            raise ValueError(f'Unexpected frame {path.name}: {image.mode} {image.size}')
        # UE viewport alpha can be zero. Keep the stored RGB directly.
        return image.convert('RGB')


def make_margins():
    """Draw only into the header and footer. No labels obscure the scene."""
    fonts = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'

    def font(filename, size):
        return ImageFont.truetype(str(fonts / filename), size)

    version = font('msyhbd.ttc', 36)
    name = font('msyhbd.ttc', 34)
    time = font('msyh.ttc', 32)
    mark = font('georgiab.ttf', 32)
    small = font('consola.ttf', 30)
    letter = font('consolab.ttf', 34)

    def label(draw, x, text, face, colour, align='center'):
        left, top, right, bottom = draw.textbbox((0, 0), text, font=face)
        dx = (left + right) * .5 if align == 'center' else left
        draw.text((round(x-dx), round((MARGIN-top-bottom)*.5)),
                  text, font=face, fill=colour)

    header = Image.new('RGB', (SIZE[0], MARGIN), BG)
    draw = ImageDraw.Draw(header)
    for (x, _), item, text, accent in zip(
            ORIGINS, ('A', 'B'), ('0.11.1   原版', '0.12   新版'), (SKY, SUN)):
        cx = x + PANE[0] // 2
        start = round(cx - (64 + draw.textlength(text, font=version)) / 2)
        draw.rounded_rectangle((start, 10, start+41, 50), radius=7, fill=accent)
        label(draw, start+21, item, letter, BG)
        label(draw, start+64, text, version, PAPER, 'left')
    draw.line((PANE[0], 16, PANE[0], MARGIN-16), SLATE, 2)

    footers = []
    for i, (_, _, period, title) in enumerate(SHOTS):
        footer = Image.new('RGB', (SIZE[0], MARGIN), BG)
        draw = ImageDraw.Draw(footer)
        cy = MARGIN // 2
        label(draw, 46, 'A S T E R', mark, PAPER, 'left')
        draw.line((244, cy-16, 244, cy+16), SLATE, 2)
        label(draw, 276, 'AFTERLIGHT', small, MUTED, 'left')
        start = round((SIZE[0] - draw.textlength(period, font=time)
                       - 66 - draw.textlength(title, font=name)) / 2)
        dot = start + round(draw.textlength(period, font=time)) + 33
        label(draw, start, period, time, MUTED, 'left')
        draw.ellipse((dot-4, cy-4, dot+4, cy+4), fill=SUN)
        label(draw, dot+33, title, name, PAPER, 'left')
        right = SIZE[0] - 46
        track = right - 38 * len(SHOTS)
        label(draw, track-82, f'{i+1:02d} / {len(SHOTS):02d}', small, MUTED)
        for j in range(len(SHOTS)):
            x = track + 38 * j + 8
            draw.rounded_rectangle((x, cy-3, x+30, cy+3), radius=3,
                                   fill=SUN if j == i else SLATE)
        footers.append(footer)
    return header, footers


def command(target):
    return [
        ff.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', f'{SIZE[0]}x{SIZE[1]}',
        '-framerate', str(FPS), '-i', 'pipe:0', '-map', '0:v:0', '-an',
        '-frames:v', str(FRAME_COUNT), '-vf',
        'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '15',
        '-g', str(HOLD), '-keyint_min', str(HOLD), '-sc_threshold', '0',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-movflags', '+faststart', str(target),
    ]


def encode(target, size):
    header, footers = make_margins()
    # Retain three exact references per shot, sampled at the same positions
    # on both sides. Save pixel data only from the image area for this check.
    refs = {}
    differences = []
    last = None
    image = Image.new('RGB', SIZE, BG)
    image.paste(header, (0, 0))
    with subprocess.Popen(command(target), stdin=subprocess.PIPE) as proc:
        try:
            for i in range(FRAME_COUNT):
                shot, tick = divmod(i, HOLD)
                if tick == 0:
                    image.paste(footers[shot], (0, SIZE[1] - MARGIN))
                for index, origin in zip(frame_pair(i), ORIGINS):
                    image.paste(read_pane(index, size), origin)
                pixels = image.tobytes()
                rgb = np.frombuffer(pixels, np.uint8).reshape(SIZE[1], SIZE[0], 3)
                if tick in (0, HOLD//2, HOLD-1):
                    refs[i] = rgb[MARGIN:-MARGIN:3, ::3].copy()
                tiny = rgb[MARGIN:-MARGIN:9, ::12].astype(np.int16)
                if last is not None:
                    differences.append(round(float(np.abs(tiny-last).mean()), 4))
                last = tiny
                proc.stdin.write(pixels)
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
    # Decode first, then keep only the samples matching the references.
    reader = ff.read_frames(str(target), pix_fmt='rgb24',
                            output_params=['-vf', f'select=eq(mod(n\\,{HOLD})\\,0)+'
                                           f'eq(mod(n\\,{HOLD})\\,{HOLD//2})+'
                                           f'eq(mod(n\\,{HOLD})\\,{HOLD-1})',
                                           '-fps_mode', 'passthrough'])
    checks = []
    expected = sorted(references)
    try:
        meta = next(reader)
        if tuple(meta['size']) != SIZE or abs(meta['fps']-FPS) > .001 or meta.get('audio_codec'):
            raise RuntimeError(f'Unexpected output stream: {meta}')
        for j, frame in enumerate(reader):
            if j >= len(expected):
                raise RuntimeError('Unexpected extra comparison frame')
            i = expected[j]
            decoded = np.frombuffer(frame, np.uint8).reshape(SIZE[1], SIZE[0], 3)
            diff = np.abs(decoded[MARGIN:-MARGIN:3, ::3].astype(np.int16) - references[i])
            errors = [round(float(part.mean()), 3) for part in np.hsplit(diff, 2)]
            checks.append([i, *errors])
    finally:
        reader.close()
    if len(checks) != len(SHOTS)*3 or max(max(pair[1:]) for pair in checks) > 6:
        raise RuntimeError(f'Paired frame check failed: {checks}')
    return dict(
        frames=frames, fps=FPS, secs=seconds, bytes=target.stat().st_size,
        size=SIZE, audio=False, input_size=size, crop=(0, 0, *size), panes=ORIGINS,
        columns=['Old', 'New'], versions=['0.11.1', '0.12'], segment_frames=HOLD,
        source_pairs=[dict(scene=f'{s[0]}_{s[1]}', first=frame_pair(n*HOLD),
                           last=frame_pair((n+1)*HOLD-1)) for n, s in enumerate(SHOTS)],
        check_columns=['frame', 'mae_old', 'mae_new'], decoded_checks=checks,
        check_rgb_stride=3, interframe_deltas=differences,
    )


def main():
    size = inventory()
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    REPORT.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent, prefix='.encode-afterlight-') as temp:
        target = Path(temp) / OUTPUT.name
        references, differences = encode(target, size)
        record = verify(target, size, references, differences)
        target.replace(OUTPUT)
    REPORT.write_text(json.dumps(record, indent=2), encoding='utf-8')
    print(record['frames'], record['secs'], record['bytes'], record['decoded_checks'])


if __name__ == '__main__':
    main()
