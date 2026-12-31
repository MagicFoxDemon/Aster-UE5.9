"""Compare native camera regions at 0.5x. No interpolated frames, grading or simulation."""
from pathlib import Path
import subprocess as sp, sys,re
from PIL import Image,ImageDraw
import veil_show as ui
root,out=map(Path,sys.argv[1:3])
width=568
height=474
upWidth,upHeight=1704,828
shots=[('Sunset','夕阳近景   /   胸口与面颊',48,130,516,130),('Noon','正午日照   /   胸袖透肤与内衣',60,150,516,280),
       ('Back','日照背面   /   肩带与腰线褶皱',70,160,516,260)]
temp=out/'Details.part.mp4'
cmd=[ui.FF,'-hide_banner','-nostdin','-loglevel','error','-xerror','-y','-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{upWidth}x{upHeight}','-r','15','-i','pipe:0',
     '-an','-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1','-c:v','libx264','-threads','6','-crf','13','-g','15','-preset','fast','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(temp)]
count=0
with sp.Popen(cmd,stdin=sp.PIPE) as proc:
    with proc.stdin as stream:
        for name,title,start,stop,x,y in shots:
            layout=Image.new('RGB',(upWidth,upHeight),'#0b1826')
            ui.text(layout,20,29,'A   初版单层',25,'#bacddd')
            ui.text(layout,upWidth//2+20,29,'B   精修双层',25,'#7ce5d7')
            ui.text(layout,upWidth//2-20,29,title,22,'#bacddd','rm')
            ui.text(layout,upWidth-20,29,title,22,'#7ce5d7','rm')
            ui.text(layout,20,799,'Aster Veil      /      局部回放      /      0.5×',23)
            for f in range(start,stop):
                im=layout.copy()
                for j,k in enumerate(('Before','After')):
                    with Image.open(root/name/k/f'{f:04d}.png') as a:
                        patch=a.crop((x,y,x+width,y+height)).convert('RGB')
                    im.paste(patch.resize((852,711),Image.Resampling.LANCZOS),(852*j,58))
                ui.text(im,upWidth-20,799,f'{f/30:04.2f} s     F {f:03d}',24,'#bacddd','rm','mono')
                if name=='Sunset' and f==82:ui.save(im,out/'Details.jpg')
                stream.write(im.tobytes())
                count+=1
    if proc.wait():raise RuntimeError('detail encode')
info=sp.run([ui.FF,'-nostdin','-v','error','-xerror','-i',str(temp),'-progress','pipe:1','-f','null','-'],capture_output=True,check=True)
assert int(re.findall(rb'frame=(\d+)',info.stdout)[-1])==count
temp.replace(out/'Details.mp4')
print('RAIN_DETAIL_OK',count)
