"""H.264 review from unmodified, full-resolution UE PNGs. No audio or offline grade."""
from pathlib import Path
from PIL import Image
import csv,io,subprocess,json
import numpy as np
import imageio_ffmpeg as ffmpeg

root=Path(__file__).resolve().parents[1]
src=root/'Aster/Saved/SilkMotion'
out=root/'Review/Silk'
out.mkdir(exist_ok=True,parents=True)
log=(root/'Logs/silk-motion.log').read_text('utf-8-sig',errors='replace')
assert 'CHROMA FILM COMPLETE 216' in log and ': Error:' not in log and 'Failed to compile Material' not in log
assert log.count('SILK applied MI_Ribbon_Pearl')>=3
assert 'Failed to compile Material' not in log
rows=list(csv.DictReader((src/'frames.csv').read_text('utf-8-sig').splitlines()))
assert len(rows)==216
ref=[]
summary={}
for s in ['Canopy','Veranda','Lapis']:
 seq=[v for v in rows if v['scene']==s]
 assert len(seq)==72
 summary[s]={k:[min(float(v[k]) for v in seq),max(float(v[k]) for v in seq)] for k in seq[0] if k!='scene'}
 assert summary[s]['offset_z_cm'][1]-summary[s]['offset_z_cm'][0]>2.
for i,row in enumerate(rows):
 assert int(row['frame'])==i
 with Image.open(src/('%04d.png'%i)) as im:
    assert im.size==(1920,1080)
    ref.append(np.array(im.convert('RGB').resize((96,54),Image.Resampling.BOX)))
exe=ffmpeg.get_ffmpeg_exe()
target=out/'Silk.mp4'
temp=out/'Silk.part.mp4'
subprocess.run([exe,'-loglevel','error','-y','-framerate','24','-i',str(src/'%04d.png'),'-frames:v','216','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','10','-preset','medium','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-g','72','-crf','14','-movflags','+faststart',str(temp)],check=True)
assert ffmpeg.count_frames_and_secs(str(temp))==(216,9.)
small=subprocess.check_output([exe,'-loglevel','error','-i',str(temp),'-vf','scale=96:54:flags=area','-f','rawvideo','-pix_fmt','rgb24','-'])
frames=np.frombuffer(small,np.uint8).reshape(216,54,96,3)
error=np.abs(frames.astype(np.float32)-np.stack(ref)).mean(axis=(1,2,3))
assert error.max()<6,error.max()
temp.replace(target)
data=dict(frames=216,fps=24,width=1920,height=1080,seconds=9,shots=summary,maxThumbnailMAE=float(error.max()))
(out/'motion.json').write_text(json.dumps(data,indent=2),encoding='utf8')
print('VERIFIED SILK MOVIE',target.stat().st_size,round(float(error.max()),3))
