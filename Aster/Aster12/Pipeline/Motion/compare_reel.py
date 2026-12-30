"""Assemble a synchronized before/after study from ungraded Aster recordings.

    python compare_reel.py BEFORE AFTER OUT
    python compare_reel.py BEFORE AFTER OUT --verify
    python compare_reel.py BEFORE AFTER OUT --posters

BEFORE and AFTER each have 660x 1920x1080 30fps PNGs per rig, named
<Rig>/0000.png to 0659.png, or the corresponding <Rig>.mp4. Mixed input
types are accepted. --verify checks every frame and needs only the outputs.
No time interpolation, camera tracking, grading, or painted-in lighting.
Requires Python 3.10+, imageio-ffmpeg, Pillow and CJK fonts.
"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import time

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FF = imageio_ffmpeg.get_ffmpeg_exe()
SCENES = ('Noon','Canopy','Sunset','Warm','Neon')
LABEL = ('正午阳光','树影','夕阳逆光','室内暖灯','双色霓虹')
STUDY = ('日照基线','受光与树影','手套与铠甲','皮肤明暗','面部与身体')
TINT = ('#ffcf85','#85debd','#ff947d','#ffba8b','#a7b3ff')
STEPS = (0,60,135,216,318,399,480,570,660)
MOVES = ('重心转移','单手挥动','双臂伸展','前伸与交臂','转身与侧弯','下蹲起身','行走','小跑与急停')
ALL = SCENES + ('Compare',)
POSTER = (108,609,289,367,289,289)
FPS,TOTAL = 30,660
W,H = 1920,1080
CROP = (160,0,1760,1080)
PW,PH,PT = 3200,1260,84
TW,TH,TT = 2880,1536,72
FOOT=96
BG,INK,MUTE,FINE = '#0e1725','#f0f4fa','#afc0d8','#33425b'
A,B = '#c8d4e7','#8df2d2'
LANCZOS = Image.Resampling.LANCZOS
PAIR = ('优化前','优化后')
# Two focal points per light. The full field remains visible in the reels above.
DETAILS = (
    (2,((289,960,525,'交臂'),(367,958,524,'侧弯'))),
    (3,((108,908,471,'挥手'),(367,952,550,'侧弯'))),
    (4,((289,940,490,'正面'),(343,993,523,'转头'))),
)
SIDE,TALL=528,668
STILLS = ((0,108),(1,609),(2,289),(2,367),(3,108),(3,367),(4,289),(4,343),(4,367))

@lru_cache(None)
def font(size, face='cn'):
    for name in {
        'cn':('msyhbd.ttc','msyh.ttc','NotoSansCJK-Bold.ttc','Dengb.ttf'),
        'mono':('consolab.ttf','consola.ttf','DejaVuSansMono.ttf'),
        'en':('segoeuib.ttf','arialbd.ttf','DejaVuSans-Bold.ttf'),
    }[face]:
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    raise RuntimeError('A Chinese sans, a mono, and a Latin sans font are required.')

def txt(d,pos,s,size,color=INK,anchor='lm',face='cn'):
    d.text(pos,s,font=font(size,face),fill=color,anchor=anchor)

def line(d,a,b,col=FINE,weight=2):
    d.line((a,b),fill=col,width=weight)

def badge(d,x,y,rev,n=30):
    col=B if rev else A
    w=round(5.35*n)
    v=round(.79*n)
    d.rounded_rectangle((x,y-v,x+w,y+v),radius=round(n*.25),fill='#173c3d' if rev else '#223147')
    txt(d,(x+round(.52*n),y),('B' if rev else 'A'),n,col,face='mono')
    txt(d,(x+round(1.70*n),y-2),PAIR[rev],n,col)

def header(scene,rev,w,h):
    im=Image.new('RGB',(w,h),BG)
    d=ImageDraw.Draw(im);cy=h//2-1
    narrow=w<1200
    inset=30 if narrow else 42
    badge(d,inset,cy,rev,30 if narrow else 34)
    x=w//2
    txt(d,(x,cy-2),LABEL[scene],34 if narrow else 38,INK,'mm')
    txt(d,(w-inset,cy-1),STUDY[scene],28 if narrow else 32,TINT[scene],'rm')
    d.rectangle((0,h-4,w-1,h-1),fill=B if rev else A)
    return im

class FrameArt:
    """Render just the labels and time code. All captions sit outside the captures."""
    def __init__(self):
        self.pairs = [Image.new('RGB',(PW,PT),BG) for _ in SCENES]
        self.grids = [Image.new('RGB',(TW,TT),BG) for _ in PAIR]
        self.static=Image.new('RGB',(PW,PT*5+TT*2),BG)
        for j,row in enumerate(self.pairs):
            for k in range(2):
                row.paste(header(j,k,PW//2,PT),(k*PW//2,0))
            self.static.paste(row,(0,j*PT))
        for k,row in enumerate(self.grids):
            for j in range(3):
                row.paste(header(j+2,k,TW//3,TT),(j*TW//3,0))
            self.static.paste(row,(0,PT*5+k*TT))
        self.stat=self.static.tobytes()
        self.feet=[]
        for idx,name in enumerate(MOVES):
            im=Image.new('RGB',(PW,FOOT),BG)
            d=ImageDraw.Draw(im); cy=35
            txt(d,(202,cy),'A S T E R',31,'#ffb99d',face='en')
            txt(d,(397,cy-1),'拉塞塔',30)
            line(d,(532,cy-14),(532,cy+14))
            txt(d,(563,cy),'UE 5.9',28,MUTE,face='mono')
            x=PW//2-round((d.textlength(name,font=font(34))+164)/2)
            txt(d,(x,cy),f'{idx+1:02} / 08',31,B,face='mono')
            txt(d,(x+166,cy-1),name,34)
            for a,b in zip(STEPS,STEPS[1:]):
                d.rounded_rectangle((self.x(a),72,self.x(b)-6,79),radius=4,fill=FINE)
            self.feet.append(im)
    @staticmethod
    def x(t):
        return 202+round((PW-404)*t/TOTAL)
    def foot(self,f):
        im=self.feet[bisect_right(STEPS,f)-1].copy()
        d=ImageDraw.Draw(im);cy=35
        txt(d,(PW-677,cy),f'{f/FPS:05.2f} s',33,face='mono')
        txt(d,(PW-518,cy),'/ 22.00 s',27,MUTE,face='mono')
        line(d,(PW-335,cy-14),(PW-335,cy+14))
        txt(d,(PW-201,cy),f'F {f:03}',32,INK,'rm','mono')
        t=self.x(f*TOTAL/(TOTAL-1))
        for a,b in zip(STEPS,STEPS[1:]):
            if t>self.x(a):
                d.rounded_rectangle((self.x(a),72,min(t,self.x(b)-6),79),radius=4,fill=B)
        d.ellipse((t-8,67,t+8,83),fill='#fff0c5')
        return im
    def dual(self,j,f,images):
        out=Image.new('RGB',(PW,PH),BG)
        out.paste(self.pairs[j],(0,0))
        for k in range(2):out.paste(images[k,j,f].crop(CROP),(k*PW//2,PT))
        out.paste(self.foot(f),(0,PH-FOOT))
        return out
    def triple(self,f,images):
        out=Image.new('RGB',(TW,TH),BG)
        for k in range(2):
            y=k*720
            out.paste(self.grids[k],(0,y))
            for j in range(2,5):
                tile=images[k,j,f].resize((960,648),LANCZOS,box=CROP)
                out.paste(tile,(960*(j-2),y+TT))
        out.paste(self.foot(f),(-160,TH-FOOT))
        return out

def details(images):
    sp,half,head,pad=22,2*SIDE,94,22
    stride=head+TALL+sp
    width=half*2+sp+pad*2
    height=90+3*stride
    sheet=Image.new('RGB',(width,height),BG)
    d=ImageDraw.Draw(sheet)
    txt(d,(pad,46),'A S T E R',34,'#ffb99d',face='en')
    txt(d,(240,45),'拉塞塔   /   动作受光细节',34)
    txt(d,(width-pad,45),'UE 5.9     ·     30 FPS',28,MUTE,'rm','mono')
    line(d,(pad,88),(width-pad,88))
    for row,(j,shots) in enumerate(DETAILS):
        y=90+row*stride
        for col,(f,u,v,word) in enumerate(shots):
            x=pad+col*(half+sp)
            txt(d,(x+5,y+23),LABEL[j],28,TINT[j])
            txt(d,(x+142,y+23),STUDY[j],26)
            txt(d,(x+half-6,y+23),word,26,INK,'rm')
            txt(d,(x+half-132,y+23),f'{f/FPS:05.2f} s   /   F {f:03}',24,MUTE,'rm','mono')
            for k in range(2):
                cx=x+k*SIDE
                d.rectangle((cx,y+46,cx+SIDE-1,y+head-1),fill='#173c3d' if k else '#223147')
                txt(d,(cx+SIDE//2,y+68),PAIR[k],26,B if k else A,'mm')
                a,b=SIDE//2,TALL//2
                sheet.paste(images[k,j,f].crop((u-a,v-b,u+a,v+b)),(cx,y+head))
    return sheet

def stream_info(path, full=False):
    args=[FF,'-nostdin','-hide_banner','-nostats','-xerror','-threads','4','-i',str(path),
          '-progress','pipe:1','-map','0:v:0','-an']
    if not full:args+=['-frames:v','0']
    result=subprocess.run(args+['-f','null','-'],capture_output=True,check=True)
    src=result.stderr.decode(errors='replace').split('Stream mapping:')[0]
    line=next((l for l in src.splitlines() if 'Video:' in l),'')
    frames=re.findall(rb'^frame=(\d+)',result.stdout,re.M)
    t=re.search(r'Duration: (\d+):(\d+):([\d.]+)',src)
    duration=sum(float(v)*n for v,n in zip(t.groups(),(3600,60,1))) if t else -1
    return line,int(frames[-1]) if frames else -1,duration,'Audio:' in src

def input_path(src,j,all_frames=True):
    folder=src/SCENES[j]
    movie=src/(SCENES[j]+'.mp4')
    if folder.is_dir() and (folder/'0000.png').is_file():
        if all_frames:
            names={p.name for p in folder.glob('*.png')}
            want={f'{i:04}.png' for i in range(TOTAL)}
            if names!=want:
                raise ValueError(f'{folder} missing {sorted(want-names)[:3]} unexpected {sorted(names-want)[:3]}')
            for name in names:
                with Image.open(folder/name) as im:
                    if im.format!='PNG' or im.size!=(W,H): raise ValueError(folder/name)
        return folder
    if movie.is_file():
        line,_,secs,_=stream_info(movie)
        if f'{W}x{H}' not in line or f'{FPS} fps' not in line or abs(secs-22.)>.011:
            raise ValueError(f'Expected 22s at 1920x1080, 30fps, saw {movie} {line}')
        return movie
    if not all_frames and folder.is_dir():return folder
    raise FileNotFoundError(f'No {movie} or {folder}/0000.png')

def read_images(source,frames):
    if source.is_dir():
        result={}
        for f in frames:
            with Image.open(source/f'{f:04}.png') as shot:
                if shot.size!=(W,H):raise ValueError(source)
                result[f]=shot.convert('RGB')
        return result
    ticks=sorted(frames)
    expr='+'.join(f'eq(n\\,{n})' for n in ticks)
    args=[FF,'-nostdin','-loglevel','error','-xerror','-threads','4','-i',str(source),
          '-vf','select='+expr,'-frames:v',str(len(ticks)),'-fps_mode','passthrough',
          '-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    raw=subprocess.check_output(args)
    size=W*H*3
    if len(raw)!=len(ticks)*size:raise RuntimeError(f'Incomplete timeline {source}')
    return {n:Image.frombytes('RGB',(W,H),raw[i*size:(i+1)*size]) for i,n in enumerate(ticks)}

def save_jpg(shot,path):
    shot.save(path,quality=96,subsampling=0,optimize=True)

def posters(sources,dst,art):
    still=dst/'Stills';still.mkdir(exist_ok=True)
    request=[{n} for n in POSTER[:-1]]
    for j in range(2,5):request[j].add(POSTER[-1])
    for j,n in STILLS:request[j].add(n)
    images={}
    def read(b):
        k,j=b
        return {(k,j,n):shot for n,shot in read_images(sources[b],request[j]).items()}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for batch in pool.map(read,sources):images.update(batch)
    for j,n in STILLS:
        file=still/f'{SCENES[j]}_{n:04}.jpg'
        save_jpg(art.dual(j,n,images),file)
        if POSTER[j]==n:(dst/f'{SCENES[j]}.jpg').write_bytes(file.read_bytes())
    save_jpg(art.triple(POSTER[-1],images),dst/'Compare.jpg')
    save_jpg(details(images),dst/'Keyframes.jpg')
    print('Saved posters and detail stills',flush=True)

def encoder(sources,dst,art):
    args=[FF,'-nostdin','-loglevel','error','-xerror','-y','-filter_complex_threads','8']
    matrix='out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1'
    graph=[]
    for idx,((k,j),src) in enumerate(sources.items()):
        args+=['-threads','2']
        if src.is_dir():
            args+=['-framerate',str(FPS),'-start_number','0','-i',str(src/'%04d.png')]
        else:
            args+=['-i',str(src)]
        tile=f'[{idx}:v]setpts=PTS-STARTPTS,crop=1600:1080:160:0,scale=iw:ih:{matrix}'
        label=f's{j}{k}'
        if j<2:
            graph.append(f'{tile}[{label}]')
        else:
            graph.append(f'{tile},split=2[{label}][copy{label}]')
            graph.append(f'[copy{label}]scale=960:648:flags=lanczos,setsar=1[g{j}{k}]')
    height=art.static.height
    args+=['-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{PW}x{height+FOOT}',
           '-r',str(FPS),'-i','pipe:0']
    graph+=[f'[10:v]scale=iw:ih:{matrix},split=8[h0][h1][h2][h3][h4][h5][h6][clock]',
            f'[clock]crop={PW}:{FOOT}:0:{height},split=6[c0][c1][c2][c3][c4][c5]']
    for j in range(5):
        graph += [f'[h{j}]crop={PW}:{PT}:0:{PT*j}[head{j}]',
                  f'[s{j}0][s{j}1]hstack=inputs=2:shortest=1[pan{j}]',
                  f'[head{j}][pan{j}][c{j}]vstack=inputs=3:shortest=1[out{j}]']
    for k in range(2):
        graph += [f'[h{5+k}]crop={TW}:{TT}:0:{PT*5+TT*k}[row{k}]',
                  f'[g2{k}][g3{k}][g4{k}]hstack=inputs=3:shortest=1[pics{k}]']
    graph += [f'[c5]crop={TW}:{FOOT}:160:0[last]',
              '[row0][pics0][row1][pics1][last]vstack=inputs=5:shortest=1[out5]']
    args+=['-filter_complex',';'.join(graph)]
    for i,name in enumerate(ALL):
        args+=['-map',f'[out{i}]','-an','-c:v','libx264','-threads:v','4','-preset','veryfast',
               '-crf','13','-pix_fmt','yuv420p','-g','30','-keyint_min','30','-sc_threshold','0',
               '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
               '-fps_mode','passthrough','-movflags','+faststart',str(dst/(name+'.part.mp4'))]
    return args

def encode(sources,dst,art):
    start=time.monotonic()
    with subprocess.Popen(encoder(sources,dst,art),stdin=subprocess.PIPE,stdout=subprocess.DEVNULL) as proc:
        try:
            with proc.stdin as pipe:
                for n in range(TOTAL):
                    pipe.write(art.stat)
                    pipe.write(art.foot(n).tobytes())
                    if (n+1)%120==0:print(f'Frame {n+1} / {TOTAL}   {time.monotonic()-start:.1f}s',flush=True)
        except BrokenPipeError:pass
        if proc.wait():raise RuntimeError('Failed to encode comparisons')
    for name in ALL:
        (dst/(name+'.part.mp4')).replace(dst/(name+'.mp4'))
    print(f'Encoded in {time.monotonic()-start:.1f}s',flush=True)

def verify(dst):
    def check(name):
        bounds=(TW,TH) if name=='Compare' else (PW,PH)
        with Image.open(dst/(name+'.jpg')) as still:
            if still.size!=bounds or still.format!='JPEG':raise ValueError('Invalid poster for '+name)
            still.verify()
        line,count,secs,audio=stream_info(dst/(name+'.mp4'),True)
        if not (count==TOTAL and abs(secs-22)<.011 and f'{bounds[0]}x{bounds[1]}' in line
                and '30 fps' in line and 'h264' in line and 'yuv420p' in line and 'bt709' in line and not audio):
            raise RuntimeError(f'{name}: {line} {count} frames {secs}s')
        return f'{name}  {bounds[0]}x{bounds[1]}  30 fps  {count} frames  {secs}s  H.264 BT.709'
    with ThreadPoolExecutor(max_workers=3) as pool:
        for message in pool.map(check,ALL):print(message,flush=True)
    for path in [dst/'Keyframes.jpg']+[dst/'Stills'/f'{SCENES[j]}_{n:04}.jpg' for j,n in STILLS]:
        with Image.open(path) as im:im.verify()
    print('Verified all posters and detail stills',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('before','after','output'):p.add_argument(key,type=Path)
    p.add_argument('--posters',action='store_true',help='Only refresh the stills')
    p.add_argument('--verify',action='store_true',help='Fully decode all six videos and inspect posters')
    args=p.parse_args()
    if args.verify:return verify(args.output)
    parents=(args.before.resolve(),args.after.resolve())
    if args.output.resolve() in parents:raise ValueError('Use a separate output directory')
    selected={(k,j):input_path(src,j,not args.posters) for k,src in enumerate(parents) for j in range(5)}
    print('A',*[selected[0,j].suffix or 'png' for j in range(5)],'B',*[selected[1,j].suffix or 'png' for j in range(5)],flush=True)
    args.output.mkdir(parents=True,exist_ok=True)
    art=FrameArt()
    posters(selected,args.output,art)
    if not args.posters:encode(selected,args.output,art)

if __name__=='__main__':main()
