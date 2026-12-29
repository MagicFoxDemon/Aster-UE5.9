"""Encode UE viewport frames without transitions, overlays, audio or color grading."""
from pathlib import Path
import imageio_ffmpeg as ff, subprocess, json
from PIL import Image
import numpy as np
base=Path(__file__).resolve().parents[1]
direc=base/'Aster/Saved/CoastReel'
out=base/'Review'
out.mkdir(exist_ok=True)
paths=[direc/f'F{i:04d}.png' for i in range(960)]
assert all(p.is_file() for p in paths)
last=None
diff=[]
for i,p in enumerate(paths):
    with Image.open(p) as im:
        assert im.size==(1920,1080)
        ref=np.asarray(im.convert('RGB').resize((160,90)),dtype=np.int16)
    assert ref.std()>15,(i,ref.std())
    if last is not None:diff.append(round(float(np.abs(ref-last).mean()),4))
    last=ref
target=out/'Laseta-Coast11.mp4'
subprocess.run([ff.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','30','-start_number','0','-i',str(direc/'F%04d.png'),'-frames:v','960','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-an','-c:v','libx264','-crf','15','-preset','medium','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(target)],check=True)
frames,secs=ff.count_frames_and_secs(str(target))
assert frames==960 and abs(secs-32)<.05
reader=ff.read_frames(str(target),pix_fmt='rgb24')
meta=next(reader)
assert meta['size']==(1920,1080)
checks=[]
for i,frame in enumerate(reader):
    if i in (3,42,75,124,180,232,242,304,359,370,414,479,510,543,599,604,654,719,745,827,890,959):
        rgb=np.frombuffer(frame,dtype=np.uint8).reshape(1080,1920,3)
        png=np.array(Image.open(paths[i]).convert('RGB'))
        checks.append([i,round(float(np.abs(png.astype(np.int16)-rgb).mean()),3)])
assert max(v for i,v in checks)<6
rec=dict(frames=frames,secs=secs,bytes=target.stat().st_size,decoded_checks=checks,interframe_deltas=diff)
(base/'Logs/video-check.json').write_text(json.dumps(rec))
print(rec['frames'],rec['secs'],rec['bytes'],checks)
