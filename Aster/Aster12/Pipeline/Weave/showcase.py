"""Assemble a full-viewport Laseta motion cut from the six render takes. No retiming or grading."""
from pathlib import Path
import sys
import subprocess
import imageio_ffmpeg
from PIL import Image, ImageChops

# End-exclusive. Only scene and costume change, each animation frame is used once.
SHOTS = [('Noon', 0, 135), ('Warm', 135, 216), ('Ink', 216, 318), ('Neon', 318, 399),
         ('Sunset', 399, 480), ('Canopy', 480, 570), ('Neon', 570, 660)]
FF = imageio_ffmpeg.get_ffmpeg_exe()

def build(raw, dest):
    files = [raw / scene / f'{i:04}.png' for scene, a, b in SHOTS for i in range(a, b)]
    if [int(p.stem) for p in files] != list(range(660)) or not all(p.is_file() for p in files):
        raise ValueError('Expected 660 matching frames')
    temp = dest / 'Laseta.part.mp4'
    cmd = [FF, '-nostdin', '-v', 'error', '-xerror', '-y', '-threads', '4', '-f', 'image2pipe',
           '-framerate', '30', '-c:v', 'png', '-i', 'pipe:0', '-an', '-vf',
           'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1',
           '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-g', '30', '-threads', '6',
           '-maxrate', '8000k', '-bufsize', '12000k', '-color_primaries', 'bt709', '-color_trc',
           'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', str(temp)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        with proc.stdin as pipe:
            for path in files:
                pipe.write(path.read_bytes())
        if proc.wait():
            raise RuntimeError('Showcase encoding failed')
    stream = imageio_ffmpeg.read_frames(str(temp), pix_fmt='rgb24', input_params=['-xerror'])
    info = next(stream)
    if info['size'] != (1920, 1080) or abs(info['fps']-30) > .001:
        raise ValueError(info)
    points = {j for _, a, b in SHOTS for j in (a, b-1)}
    peak = 0.
    count = 0
    for i, frame in enumerate(stream):
        count += 1
        if i in points:
            with Image.open(files[i]) as src:
                actual = Image.frombytes('RGB', info['size'], frame)
                hist = ImageChops.difference(actual, src.convert('RGB')).histogram()
                peak = max(peak, sum((k % 256)*v for k,v in enumerate(hist))/sum(hist))
    if count != 660 or peak >= 6:
        raise RuntimeError(f'Check frame count or cuts: {count}, {peak}')
    temp.replace(dest / 'Laseta.mp4')
    print(f'WEAVE_VIEWPORT_OK {count} frames; {len(points)} cuts checked, peak RGB error {peak:.3f}')

if __name__ == '__main__':
    build(*map(Path, sys.argv[1:3]))
