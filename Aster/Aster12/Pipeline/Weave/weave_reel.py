"""Aster Weave • Laseta. Pair raw UE captures without interpolation or grading.

python weave_reel.py BEFORE AFTER OUT [--stills | --verify]
The two source directories have 660 consecutive PNGs for Ink and Neon each,
and sample PNGs for Noon, Canopy, Sunset and Warm. Input is 1920x1080 at 30 fps.
Requires Pillow, imageio-ffmpeg and a CJK font. Keep weave.html alongside this file.
"""
import argparse
import bisect
import functools
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageChops

FF = imageio_ffmpeg.get_ffmpeg_exe()
N, FPS = 660, 30
SIZE = (1920, 1080)
# Native-pixel crops. Pairs always use identical windows, including the comparison stills.
STRIP, TOP, FOOT = 560, 80, 80
W, H = STRIP * 4, TOP + SIZE[1] + FOOT
RIGS = {
    'Ink':    ('夕阳逆光', '靛蓝裙测试', 289),
    'Neon':   ('双色霓虹', '原色', 289),
    'Sunset': ('夕阳逆光', '原色', 289),
    'Noon':   ('正午阳光', '原色', 108),
    'Canopy': ('树影', '原色', 609),
    'Warm':   ('室内暖灯', '原色', 367),
}
COLUMNS = [(rig, idx) for rig in ('Ink', 'Neon') for idx in range(2)]
STARTS = (0, 60, 135, 216, 318, 399, 480, 570, N)
ACTIONS = ('转头', '挥手', '上举', '交臂', '侧弯', '下蹲', '行走', '小跑')
BG, TEXT, DIM = '#101420', '#f4f3f5', '#a3aabe'
A, B, ORANGE, LILAC = '#cfd4e0', '#8af0ca', '#ffbe95', '#cebcff'
LABELS = ('A  ·  Balance', 'B  ·  Weave')


def need(ok, text):
    if not ok:
        raise ValueError(text)


@functools.lru_cache(None)
def font(size):
    for name in ('msyhbd.ttc', 'msyh.ttc', 'NotoSansCJK-Bold.ttc', 'Dengb.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise RuntimeError('Install a Chinese font for the shot labels.')


def label(image, x, y, text, size, color=TEXT, anchor='lm'):
    ImageDraw.Draw(image).text((x, y), text, fill=color, anchor=anchor, font=font(size))


def panel_header(rig, side, width=STRIP):
    title, variant, _ = RIGS[rig]
    accent = ORANGE if rig == 'Ink' else LILAC if rig == 'Neon' else TEXT
    image = Image.new('RGB', (width, TOP), BG)
    col = B if side else A
    label(image, 20, 38, title, 28, accent)
    label(image, 155, 38, variant, 25, TEXT)
    label(image, width - 24, 38, LABELS[side], 27, col, 'rm')
    ImageDraw.Draw(image).rectangle((0, TOP - 4, width - 1, TOP - 1), fill=col)
    return image


def header():
    image = Image.new('RGB', (W, TOP), BG)
    for i, (rig, side) in enumerate(COLUMNS):
        image.paste(panel_header(rig, side), (i * STRIP, 0))
    return image


def footer(frame):
    image = Image.new('RGB', (W, FOOT), BG)
    i = bisect.bisect_right(STARTS, frame) - 1
    label(image, 26, 37, 'ASTER  /  WEAVE', 29, ORANGE)
    label(image, 338, 37, '拉塞塔    ·    UE 5.9', 27, DIM)
    label(image, 854, 37, f'{i+1:02}   {ACTIONS[i]}', 29, TEXT, 'rm')
    draw = ImageDraw.Draw(image)
    for j, (a, b) in enumerate(zip(STARTS, STARTS[1:])):
        x = 908 + round(766 * a / N)
        right = 908 + round(766 * b / N) - 7
        draw.rectangle((x, 35, right, 42), fill='#364253')
        if i >= j:
            draw.rectangle((x, 35, min(right, 908 + round((frame + 1)*766/N)), 42), fill=B)
    label(image, W - 299, 37, f'{frame/FPS:05.2f} / 22.00 s', 28, DIM, 'rm')
    label(image, W - 28, 37, f'F {frame:03}   ·   30 fps', 27, TEXT, 'rm')
    return image


def frame_in(parent, rig, frame):
    path = parent / rig / f'{frame:04}.png'
    with Image.open(path) as shot:
        need(shot.size == SIZE and shot.format == 'PNG', f'Bad capture {path}')
        return shot.convert('RGB')


def jpg(image, path):
    image.save(path, quality=95, subsampling=0, optimize=True)


def posters(sources, out):
    (out / 'Stills').mkdir(parents=True, exist_ok=True)
    cover = Image.new('RGB', (W, H), BG)
    cover.paste(header())
    cover.paste(footer(289), (0, H - FOOT))
    for rig, (_, _, frame) in RIGS.items():
        pair = Image.new('RGB', (W, H), BG)
        for side, src in enumerate(sources):
            shot = frame_in(src, rig, frame)
            x = side * W // 2
            pair.paste(panel_header(rig, side, W // 2), (x, 0))
            pair.paste(shot.crop((400, 0, 1520, 1080)), (x, TOP))
            if rig in ('Ink', 'Neon'):
                i = COLUMNS.index((rig, side))
                cover.paste(shot.crop((680, 0, 1240, 1080)), (i*STRIP, TOP))
        pair.paste(footer(frame), (0, H - FOOT))
        jpg(pair, out / 'Stills' / (rig + '.jpg'))
    jpg(cover, out / 'Compare.jpg')
    # Two pairs per row. Preserve native pixels in the cloth and portrait details.
    sheet = Image.new('RGB', (W, 1344), BG)
    label(sheet, 23, 43, 'ASTER  /  WEAVE', 32, ORANGE)
    label(sheet, W // 2, 43, '拉塞塔    ·    同色材质对照', 36, TEXT, 'mm')
    label(sheet, W - 24, 43, 'UE 5.9     /     30 fps', 27, DIM, 'rm')
    for rig, y, height, sample in [
        ('Ink', 92, 336, ((289, 960, 912), (367, 938, 912))),
        ('Neon', 540, 682, ((289, 960, 497), (367, 980, 520))),
    ]:
        accent = ORANGE if rig == 'Ink' else LILAC
        for col, (frame, u, v) in enumerate(sample):
            x = col * 1120
            name = '夕阳逆光   /   靛蓝裙测试' if rig == 'Ink' else '双色霓虹   /   原色'
            label(sheet, x + 12, y + 30, name, 29, accent)
            label(sheet, x + 1108, y + 30, f'{ACTIONS[bisect.bisect_right(STARTS, frame)-1]}     {frame/FPS:.2f} s     F {frame:03}', 26, TEXT, 'rm')
            for side, src in enumerate(sources):
                left = x + side * 552 + 8
                cue = B if side else A
                tint = '#16342f' if side else '#263143'
                ImageDraw.Draw(sheet).rectangle((left, y+56, left+549, y+101), fill=tint)
                label(sheet, left+275, y+78, LABELS[side], 25, cue, 'mm')
                pic = frame_in(src, rig, frame)
                sheet.paste(pic.crop((u-275, v-height//2, u+275, v+height//2)), (left, y+102))
    jpg(sheet, out / 'Keyframes.jpg')
    (out/'index.html').write_text(Path(__file__).with_name('weave.html').read_text('utf8'), encoding='utf8')


def encode(sources, dst):
    cmd = [FF, '-nostdin', '-v', 'error', '-xerror', '-y', '-filter_complex_threads', '6']
    matrix = 'scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1'
    graph = []
    for i, (rig, side) in enumerate(COLUMNS):
        folder = sources[side] / rig
        need({p.name for p in folder.glob('*.png')} == {f'{f:04}.png' for f in range(N)}, f'Incomplete track {folder}')
        for f in range(N):
            with Image.open(folder/f'{f:04}.png') as im:
                need(im.size == SIZE and im.format == 'PNG', f'Bad frame {folder} {f}')
        cmd += ['-threads', '3', '-framerate', str(FPS), '-start_number', '0', '-i', str(folder/'%04d.png')]
        graph += [f'[{i}:v]crop={STRIP}:1080:680:0,{matrix}[s{i}]']
    cmd += ['-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', f'{W}x{TOP+FOOT}', '-r', str(FPS), '-i', 'pipe:0']
    graph += [f'[4:v]{matrix},split[t][b]', f'[t]crop={W}:{TOP}:0:0[head]', f'[b]crop={W}:{FOOT}:0:{TOP}[foot]',
              '[s0][s1][s2][s3]hstack=inputs=4:shortest=1[image]',
              '[head][image][foot]vstack=inputs=3:shortest=1[out]']
    temp = dst / 'Compare.part.mp4'
    cmd += ['-filter_complex', ';'.join(graph), '-map', '[out]', '-an', '-c:v', 'libx264', '-threads', '7',
            '-preset', 'fast', '-crf', '15', '-maxrate', '10300k', '-bufsize', '15300k', '-pix_fmt', 'yuv420p',
            '-g', '30', '-keyint_min', '30', '-sc_threshold', '0', '-color_primaries', 'bt709', '-colorspace', 'bt709',
            '-color_trc', 'bt709', '-color_range', 'tv', '-fps_mode', 'passthrough', '-movflags', '+faststart', str(temp)]
    top = header().tobytes()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        with process.stdin as pipe:
            for n in range(N):
                pipe.write(top)
                pipe.write(footer(n).tobytes())
        need(process.wait() == 0, 'Encoding failed')
    verify_movie(temp)
    temp.replace(dst / 'Compare.mp4')


def verify_movie(path):
    args = [FF, '-nostdin', '-hide_banner', '-nostats', '-xerror', '-threads', '4', '-i', str(path),
            '-progress', 'pipe:1', '-map', '0:v:0', '-an', '-f', 'null', '-']
    result = subprocess.run(args, check=True, capture_output=True)
    first = result.stderr.decode(errors='replace').split('Stream mapping:')[0]
    frames = re.findall(rb'^frame=(\d+)', result.stdout, re.M)
    need(frames and int(frames[-1]) == N, 'Incorrect frame count')
    for token in ('h264', 'yuv420p', 'bt709', f'{W}x{H}', '30 fps', '00:00:22.00'):
        need(token in first, f'Missing {token} in {first}')
    need('Audio:' not in first, 'Expected silent video')
    print(f'Verified {N} frames, {W}x{H}, 22s at {FPS} fps, BT.709', flush=True)


def check_crops(paths, dst):
    """Check the four encoded columns against independent reads of the original timeline."""
    poses = [0, 53, 108, 179, 239, 289, 343, 367, 438, 558, 623, 659]
    if not all((src/rig/'0000.png').is_file() for src in paths for rig in ('Ink', 'Neon')):
        print('Source PNGs offline. Skipped decoded crop comparison.')
        return
    expr = '+'.join(f'eq(n\\,{n})' for n in poses)
    args = [FF, '-nostdin', '-v', 'error', '-xerror', '-threads', '4', '-i', str(dst/'Compare.mp4'),
            '-vf', 'select='+expr, '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    size = W*H*3
    peak = 0.
    with subprocess.Popen(args, stdout=subprocess.PIPE) as proc, proc.stdout as pipe:
        for frame in poses:
            full = Image.frombytes('RGB', (W,H), pipe.read(size))
            for idx, (rig, side) in enumerate(COLUMNS):
                raw = frame_in(paths[side], rig, frame).crop((680, 0, 1240, 1080))
                actual = full.crop((idx*STRIP, TOP, (idx+1)*STRIP, TOP+1080))
                hist = ImageChops.difference(raw, actual).histogram()
                mae = sum((k%256)*v for k,v in enumerate(hist))/sum(hist)
                peak = max(peak, mae)
                need(mae < 6., f'Check column {idx} at {frame}. RGB mean absolute difference {mae:.3f}')
        need(proc.wait() == 0, 'Frame audit decoder failed')
    print(f'Decoded {len(poses)*4} paired crops. Peak mean RGB difference {peak:.3f} / 255', flush=True)


def verify(paths, dst):
    verify_movie(dst / 'Compare.mp4')
    for file in ['Compare.jpg', 'Keyframes.jpg', *['Stills/'+name+'.jpg' for name in RIGS]]:
        with Image.open(dst / file) as im:
            need(im.size == ((W,1344) if file == 'Keyframes.jpg' else (W,H)) and im.format == 'JPEG', file)
            im.verify()
    html = (dst/'index.html').read_text('utf8')
    need(all(f'Stills/{scene}.jpg' in html for scene in RIGS), 'Incomplete still navigation')
    print('Verified six stills and two contact sheets', flush=True)
    check_crops(paths, dst)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('before', 'after', 'output'):
        cli.add_argument(key, type=Path)
    flags = cli.add_mutually_exclusive_group()
    flags.add_argument('--stills', action='store_true', help='Only write the poster, detail sheet, six stills and HTML')
    flags.add_argument('--verify', action='store_true', help='Only check existing output. Source frames may be offline')
    a = cli.parse_args()
    paths = (a.before.resolve(), a.after.resolve())
    if a.verify:
        verify(paths, a.output)
    else:
        need(paths[0] != paths[1] and a.output.resolve() not in paths, 'Use separate input and output folders')
        posters(paths, a.output)
        if not a.stills:
            encode(paths, a.output)
