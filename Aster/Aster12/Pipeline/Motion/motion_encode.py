"""Encode synchronized UE PNGs at 30 Hz without sound, interpolation or grading.

    python motion_encode.py INPUT OUTPUT
    python motion_encode.py INPUT OUTPUT --verify

Requires Python 3.10+, Pillow, imageio-ffmpeg and a Chinese sans face.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import math
from pathlib import Path
import re
import subprocess
import time

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS, TOTAL, POSTER = 30, 660, 108
LIGHTS = ('Noon', 'Canopy', 'Sunset', 'Warm', 'Neon')
NAMES = ('正午阳光', '树影', '夕阳逆光', '室内暖灯', '双色霓虹')
COLORS = ('#ffcf85', '#85debd', '#ff947d', '#ffba8b', '#a7b3ff')
ALL = LIGHTS + ('Five',)
STEPS = (0, 60, 135, 216, 318, 399, 480, 570, TOTAL)
MOVES = ('站立与重心转移', '单手举起挥手', '双臂举高伸展', '前伸与交叉',
         '转身侧弯', '下蹲起身', '行走', '跑动急停')
SW, SH = 1920, 1080
W, H = 2160, 1080
TOP, BOTTOM = 84, 124
BODY = H - TOP - BOTTOM
GAP = 4
COLUMN, TILE = W // 5, W // 5 - GAP
CROP = round(TILE * SH / BODY / 2) * 2
LEFT = (SW - CROP) // 2
BG, INK, MUTED, TEAL, PEACH = '#101722', '#f7f8fb', '#a9bacb', '#86dfc9', '#ffb29e'


def font(px, style='zh'):
    family = {
        'zh': ['msyhbd.ttc', 'msyh.ttc', 'NotoSansCJK-Bold.ttc', 'Dengb.ttf'],
        'mono': ['consolab.ttf', 'consola.ttf', 'DejaVuSansMono.ttf'],
        'latin': ['segoeuib.ttf', 'arialbd.ttf', 'DejaVuSans-Bold.ttf'],
    }
    for face in family[style]:
        try:
            return ImageFont.truetype(face, px)
        except OSError:
            pass
    raise RuntimeError(f'No matching typeface: {style}')


def icon(index):
    """Small graphic for each lighting rig. Render at 4x then antialias."""
    s = 4
    img = Image.new('RGB', (52*s, 52*s), BG)
    d = ImageDraw.Draw(img)
    color = COLORS[index]

    def line(points, pen=color, width=2.6):
        d.line([(int(x*s), int(y*s)) for x,y in points], fill=pen,
               width=round(width*s), joint='curve')

    def oval(box, pen=color, fill=False):
        d.ellipse(tuple(round(v*s) for v in box), fill=pen if fill else None,
                  outline=pen, width=round(2.4*s))

    if index == 0:
        oval((16,16,36,36), fill=True)
        for th in [math.pi*i/4 for i in range(8)]:
            line([(26+r*math.cos(th), 26+r*math.sin(th)) for r in [14,20]])
    elif index == 1:
        # Two curved arcs form the outside of the leaf.
        for h in (14,-14):
            line([(12+29*t+h*t*(1-t)*2,38-29*t+h*t*(1-t)*2)
                  for t in (i/50 for i in range(51))])
        line([(8,43),(31,20)])
        line([(22,29),(21,21)])
    elif index == 2:
        d.arc((13*s,17*s,39*s,43*s),180,360,fill=color,width=3*s)
        line([(5,31),(47,31)])
        line([(12,37),(40,37)])
        line([(20,43),(32,43)])
        for th in [math.pi*i/4 for i in (5,6,7)]:
            line([(26+r*math.cos(th),30+r*math.sin(th)) for r in [17,22]])
    elif index == 3:
        line([(26,5),(26,14)])
        line([(9,30),(19,14),(33,14),(43,30),(9,30)])
        d.arc((20*s,24*s,32*s,36*s),0,180,fill=color,width=2*s)
        for dx in [-1,0,1]:
            line([(26+dx*11,35),(26+dx*15,41+(dx==0)*3)],width=2.)
    else:
        oval((6,11,33,38),'#74e6ff')
        oval((19,15,46,42),'#ff81c8')
    return img.resize((52,52),Image.Resampling.LANCZOS)


class Slate:
    """Static labels above the image, frame clock and chapter marks below."""
    def __init__(self):
        self.static = Image.new('RGB',(W,TOP+BOTTOM),BG)
        d = ImageDraw.Draw(self.static)
        for n,title in enumerate(NAMES):
            x = COLUMN*n+COLUMN//2
            label = font(30)
            span = 66+d.textlength(title,font=label)
            self.static.paste(icon(n),(round(x-span/2),15))
            d.text((x-span/2+66,40),title,INK,font=label,anchor='lm')
            d.rectangle((x-COLUMN//2+2,TOP-4,x+COLUMN//2-3,TOP-1), COLORS[n])
            if n:
                d.line((n*COLUMN,18,n*COLUMN,60),'#314055',width=2)
        mid = TOP+48
        d.rounded_rectangle((38,mid-18,45,mid+18),radius=3,fill=PEACH)
        d.text((62,mid),'A S T E R',PEACH,font=font(30,'latin'),anchor='lm')
        d.text((243,mid),'拉塞塔',INK,font=font(27),anchor='lm')
        d.line((358,mid-16,358,mid+16),'#47536b',width=2)
        d.text((386,mid),'UE 5.9',MUTED,font=font(25,'mono'),anchor='lm')
        self.stills = []
        for i,title in enumerate(MOVES):
            sheet=self.static.copy()
            paint=ImageDraw.Draw(sheet)
            st=font(32)
            label=font(28,'mono')
            pos=round(W/2-(133+paint.textlength(title,font=st))/2)
            paint.text((pos,mid), f'{i+1:02} / 08', TEAL,font=label,anchor='lm')
            paint.text((pos+138,mid), title,INK,font=st,anchor='lm')
            self.stills.append(sheet)
        self.clock=font(28,'mono')
        self.total_font=font(24,'mono')
        self.clock_x=W-207

    def render(self, frame):
        i=next(j for j,end in enumerate(STEPS[1:]) if frame < end)
        sheet=self.stills[i].copy()
        d=ImageDraw.Draw(sheet)
        mid=TOP+49
        d.text((self.clock_x,mid), f'{frame/FPS:05.2f} s',INK,font=self.clock,anchor='rm')
        d.text((self.clock_x+9,mid),f'/ {TOTAL/FPS:.2f} s',MUTED,font=self.total_font,anchor='lm')
        y=TOP+BOTTOM-31
        def x(t):
            return 38+round((W-76)*t/TOTAL)
        end=x(frame+1)
        for a,b in zip(STEPS,STEPS[1:]):
            d.rounded_rectangle((x(a),y-3,x(b)-5,y+3),radius=3,fill='#394861')
            if end>x(a):
                d.rounded_rectangle((x(a),y-3,min(x(b)-5,end),y+3),radius=3,fill=TEAL)
        d.ellipse((end-7,y-7,end+7,y+7),fill=PEACH)
        return sheet


def sources(folder):
    for name in LIGHTS:
        found={p.name for p in (folder/name).glob("*.png")}
        expected={f'{i:04}.png' for i in range(TOTAL)}
        if found!=expected:
            raise ValueError(f'{name}: missing {sorted(expected-found)[:3]}, unexpected {sorted(found-expected)[:3]}')
        for p in sorted(expected):
            with Image.open(folder/name/p) as frame:
                if frame.format!='PNG' or frame.size!=(SW,SH):
                    raise ValueError(f'{name}/{p}: {frame.format} {frame.size}')


def posters(src, dst, slate, frame):
    decoration = slate.render(frame)
    sheet = Image.new('RGB',(W,H),BG)
    sheet.paste(decoration.crop((0,0,W,TOP)),(0,0))
    sheet.paste(decoration.crop((0,TOP,W,TOP+BOTTOM)),(0,H-BOTTOM))
    for i,name in enumerate(LIGHTS):
        with Image.open(src/name/f'{frame:04}.png') as original:
            im = original.convert('RGB')
            im.save(dst/(name+'.jpg'),quality=95,subsampling=0)
            tile=im.resize((TILE,BODY),Image.Resampling.LANCZOS,box=(LEFT,0,LEFT+CROP,SH))
            sheet.paste(tile,(i*COLUMN+GAP//2,TOP))
    sheet.save(dst/'Five.jpg',quality=96,subsampling=0)


def command(src,dst):
    # Decode each source exactly once. Split off an unmodified full frame
    # before cropping the five narrow portrait panels.
    args=[FFMPEG,'-loglevel','error','-nostdin','-xerror','-y','-filter_complex_threads','6']
    graph=[]
    for i,name in enumerate(LIGHTS):
        args+=['-threads','2','-framerate',str(FPS),'-start_number','0','-i',str(src/name/'%04d.png')]
        graph += [
            f'[{i}:v]split=2[full{i}][wide{i}]',
            f'[full{i}]scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p[src{i}]',
            f'[wide{i}]crop={CROP}:{SH}:{LEFT}:0,scale={TILE}:{BODY}:flags=lanczos:out_color_matrix=bt709:out_range=tv,'
            f'format=yuv420p,setsar=1,pad={COLUMN}:{BODY}:{GAP//2}:0:color={BG}[tile{i}]'
        ]
    args+=['-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{W}x{TOP+BOTTOM}','-r',str(FPS),'-i','pipe:0']
    graph+=[''.join(f'[tile{i}]' for i in range(5))+'hstack=inputs=5:shortest=1[strip]',
            '[5:v]scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,split[head][tail]',
            f'[head]crop={W}:{TOP}:0:0[labels]',f'[tail]crop={W}:{BOTTOM}:0:{TOP}[clock]',
            '[labels][strip][clock]vstack=inputs=3:shortest=1[grid]']
    args+=['-filter_complex',';'.join(graph)]
    for i,name in enumerate(ALL):
        label=f'src{i}' if i<5 else 'grid'
        args+=['-map',f'[{label}]','-an','-c:v','libx264','-threads:v','4','-preset','veryfast','-crf','14',
               '-pix_fmt','yuv420p','-g',str(FPS),'-keyint_min',str(FPS),'-sc_threshold','0',
               '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
               '-fps_mode','passthrough','-movflags','+faststart',str(dst/(name+'.part.mp4'))]
    return args


def encode(src,dst,slate):
    started=time.monotonic()
    with subprocess.Popen(command(src,dst),stdin=subprocess.PIPE, stdout=subprocess.DEVNULL) as p:
        try:
            with p.stdin as pipe:
                for frame in range(TOTAL):
                    pipe.write(slate.render(frame).tobytes())
                    if (frame+1)%120==0:
                        print(f'{frame+1}/{TOTAL} frames, {time.monotonic()-started:.1f}s',flush=True)
        except BrokenPipeError:
            pass
        if p.wait():
            raise RuntimeError(f'ffmpeg failed with exit code {p.returncode}')
    for name in ALL:
        (dst/(name+'.part.mp4')).replace(dst/(name+'.mp4'))
    print(f'Encoded {len(ALL)} files in {time.monotonic()-started:.1f}s',flush=True)


def verify(dst,name):
    video=dst/(name+'.mp4')
    dimensions=(W,H) if name=='Five' else (SW,SH)
    with Image.open(dst/(name+'.jpg')) as img:
        if img.format!='JPEG' or img.size!=dimensions:
            raise ValueError('Invalid poster for '+name)
        img.verify()
    proc=subprocess.run([FFMPEG,'-nostdin','-hide_banner','-nostats','-xerror','-threads','4','-i',str(video),
                         '-progress','pipe:1','-map','0:v:0','-an','-f','null','-'],capture_output=True,check=True)
    header=proc.stderr.decode(errors='replace').split('Stream mapping:')[0]
    line=next((s for s in header.splitlines() if 'Video:' in s),'')
    frames=re.findall(rb'^frame=(\d+)',proc.stdout,re.M)
    times=re.search(r'Duration: (\d+):(\d+):([\d.]+)',header)
    duration=sum(float(v)*k for v,k in zip(times.groups(),[3600,60,1])) if times else -1
    if not (frames and int(frames[-1])==TOTAL and abs(duration-TOTAL/FPS)<.011 and
            f'{dimensions[0]}x{dimensions[1]}' in line and f'{FPS} fps' in line and 'h264' in line
            and 'yuv420p' in line and 'bt709' in line and 'Audio:' not in header):
        raise RuntimeError(f'{name}: {frames[-1:]}, duration {duration}, {line}')
    return f'{name}: {TOTAL} frames at {FPS} fps, {duration:.2f}s, {dimensions[0]}x{dimensions[1]}, H.264 silent'


def verify_all(dst):
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        for status in pool.map(lambda n: verify(dst,n), ALL):
            print(status,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--verify',action='store_true',help='Fully decode the six videos and verify metadata; no PNG sources needed.')
    parser.add_argument('--posters',action='store_true',help='Refresh posters only.')
    parser.add_argument('--frame',type=int,default=POSTER,help='Poster frame, zero-based.')
    a=parser.parse_args()
    if a.verify:
        verify_all(a.output)
        return
    if not 0<=a.frame<TOTAL:
        parser.error('Poster frame outside clip.')
    if not a.posters:
        sources(a.input)
    a.output.mkdir(exist_ok=True,parents=True)
    slate=Slate()
    if not a.posters:
        encode(a.input,a.output,slate)
    posters(a.input,a.output,slate,a.frame)


if __name__=='__main__':
    main()
