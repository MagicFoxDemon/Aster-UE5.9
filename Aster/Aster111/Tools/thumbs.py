"""Downsample the 11 comparison frames for the gallery navigation only."""
from pathlib import Path
import subprocess,imageio_ffmpeg as ff
root=Path(__file__).resolve().parents[1]/'Review'
target=root/'Thumbs'
target.mkdir(exist_ok=True)
source=sorted(p for p in (root/'Images').glob('New_*_Wide.png'))
assert len(source)==11
for p in source:
    subprocess.run([ff.get_ffmpeg_exe(),'-loglevel','error','-nostdin','-y','-threads','2','-i',str(p),'-vf','scale=352:198:flags=lanczos','-frames:v','1','-threads','2','-update','1',str(target/(p.stem.split('_')[1]+'.png'))],check=True)
print(len(source),'preview tiles generated')
