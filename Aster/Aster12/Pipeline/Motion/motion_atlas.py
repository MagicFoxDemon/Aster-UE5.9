"""Synchronized Atlas contact reel. Same two paths as motion_encode.py.

The panels intentionally keep the full 1080px vertical camera field. The
same central 1600px width (x=160..1759) is used in all shots at all times.
Run with --verify for a full video decode or --posters to refresh Atlas.jpg.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import time

from PIL import Image, ImageDraw

from motion_encode import (FFMPEG, FPS, TOTAL, LIGHTS, NAMES, COLORS, POSTER,
                           STEPS, MOVES, font, icon, sources, BG, PEACH, TEAL, INK)

W, H = 2880, 1440
CELL, ROW, TOP = 960, 720, 72
BODY = ROW - TOP
CROP, LEFT = 1600, 160
PANEL = '#141f30'
LINE = '#344259'
SOFT = '#acbdd2'
HINTS = (
    ('看脚底接触影有没有滑动', '比较身体两侧的反射色'),
    ('看手指与发梢的轮廓', '留意肩头到上臂的明暗转折'),
    ('观察抬臂时的肩甲和腋下', '比较头发与脸颊的交界'),
    ('看前臂交叠处的投影', '留意护腕和胸甲的轮廓线'),
    ('看头发高光和颈部投影', '对比侧弯时腰部的明暗变化'),
    ('看膝甲、裙边与腿部的交界', '留意下蹲时脚底的接触影'),
    ('跟随脚步检查接触影', '看发梢与翼尖的描边是否稳定'),
    ('看急停时尾尖的运动轨迹', '留意快速运动中的轮廓拖影'),
)


class Guide:
    """Render only the labels and the sixth panel, outside the UE renders."""
    def __init__(self):
        headers = Image.new('RGB', (CELL, TOP * len(LIGHTS)), BG)
        d = ImageDraw.Draw(headers)
        f_name, f_index = font(34), font(26, 'mono')
        for i, (title, tint) in enumerate(zip(NAMES, COLORS)):
            y = TOP*i
            headers.paste(icon(i), (25, y + 10))
            d.text((96,y+33), title, INK, font=f_name, anchor='lm')
            d.text((CELL-32,y+34), f'0{i+1}', tint, font=f_index, anchor='rm')
            d.rectangle((0,y+TOP-4,CELL-1,y+TOP-1), fill=tint)
        self.headers = headers
        self.header_bytes = headers.tobytes()

        plate = Image.new('RGB', (CELL, ROW), PANEL)
        d = ImageDraw.Draw(plate)
        d.rectangle((0,0,CELL-1,TOP-1),fill=BG)
        d.text((51,34),'A S T E R',PEACH,font=font(31,'latin'),anchor='lm')
        d.text((242,34),'拉塞塔',INK,font=font(28),anchor='lm')
        d.text((CELL-51,34),'UE 5.9   /   30 FPS',SOFT,font=font(26,'mono'),anchor='rm')
        for i,tint in enumerate(COLORS):
            d.rectangle((i*CELL//5,TOP-4,(i+1)*CELL//5-1,TOP-1),fill=tint)
        d.line((52,305,CELL-52,305), LINE, width=2)
        d.text((52,352),'观察重点',TEAL,font=font(30),anchor='lm')
        self.cards = []
        for i,(title, hints) in enumerate(zip(MOVES,HINTS)):
            card=plate.copy()
            d=ImageDraw.Draw(card)
            d.text((52,141),'动作',SOFT,font=font(31),anchor='lm')
            d.text((147,143),f'{i+1:02}  /  08',PEACH,font=font(31,'mono'),anchor='lm')
            d.text((48,220),title,INK,font=font(66),anchor='lm')
            for j,hint in enumerate(hints):
                y = 418+60*j
                d.ellipse((55,y-4,64,y+5),fill=TEAL)
                d.text((89,y-2),hint,INK,font=font(39),anchor='lm')
            self.cards.append(card)
        self.timefont = font(43,'mono')
        self.duration = font(32,'mono')
        self.framefont = font(31,'mono')

    def card(self,n):
        idx=next(i for i,end in enumerate(STEPS[1:]) if n<end)
        result=self.cards[idx].copy()
        d=ImageDraw.Draw(result)
        d.text((52,590),f'{n/FPS:05.2f} s', INK,font=self.timefont,anchor='lm')
        d.text((258,590),f'/  {TOTAL/FPS:.2f} s', SOFT,font=self.duration,anchor='lm')
        d.text((CELL-52,590),f'F {n:03d} / {TOTAL-1:03d}',SOFT,font=self.framefont,anchor='rm')
        x=lambda frame: 54+round((CELL-106)*frame/TOTAL)
        end=x(n*TOTAL/max(1,TOTAL-1))
        for i,(a,b) in enumerate(zip(STEPS,STEPS[1:])):
            d.rounded_rectangle((x(a),646,x(b)-7,655),radius=4,fill=LINE)
            if end>x(a):
                d.rounded_rectangle((x(a),646,min(end,x(b)-7),655),radius=4,fill=TEAL)
        d.ellipse((end-11,640,end+11,662),fill=PEACH)
        return result


def poster(src, frame, guide):
    sheet=Image.new('RGB',(W,H),PANEL)
    for i,name in enumerate(LIGHTS):
        x,y=i%3*CELL,i//3*ROW
        sheet.paste(guide.headers.crop((0,i*TOP,CELL,(i+1)*TOP)),(x,y))
        with Image.open(src/name/f'{frame:04d}.png') as shot:
            if shot.size != (1920,1080):
                raise ValueError('Expected 1920 x 1080 UE PNGs.')
            tile=shot.convert('RGB').resize((CELL,BODY),Image.Resampling.LANCZOS,
                                           box=(LEFT,0,LEFT+CROP,1080))
            sheet.paste(tile,(x,y+TOP))
    sheet.paste(guide.card(frame),(2*CELL,ROW))
    return sheet


def command(src,dst):
    args=[FFMPEG,'-loglevel','error','-nostdin','-xerror','-y','-filter_complex_threads','6']
    graph=[]
    for i,name in enumerate(LIGHTS):
        args+=['-threads','2','-framerate',str(FPS),'-start_number','0','-i',str(src/name/'%04d.png')]
        graph.append(f'[{i}:v]crop={CROP}:1080:{LEFT}:0,scale={CELL}:{BODY}:flags=lanczos:'
                     f'out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[tile{i}]')
    args+=['-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{CELL}x{ROW+TOP*5}',
           '-r',str(FPS),'-i','pipe:0']
    graph+=['[5:v]scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,'
            'split=6[h0][h1][h2][h3][h4][card]',
            f'[card]crop={CELL}:{ROW}:0:{TOP*5}[last]']
    for i in range(5):
        graph+=[f'[h{i}]crop={CELL}:{TOP}:0:{i*TOP}[label{i}]',
                f'[label{i}][tile{i}]vstack=inputs=2:shortest=1[shot{i}]']
    graph+=['[shot0][shot1][shot2]hstack=inputs=3:shortest=1[above]',
            '[shot3][shot4][last]hstack=inputs=3:shortest=1[below]',
            '[above][below]vstack=inputs=2:shortest=1[grid]']
    args+=['-filter_complex',';'.join(graph),'-map','[grid]','-an','-c:v','libx264',
           '-threads:v','10','-preset','veryfast','-crf','14','-pix_fmt','yuv420p',
           '-g',str(FPS),'-keyint_min',str(FPS),'-sc_threshold','0','-color_primaries','bt709',
           '-color_trc','bt709','-colorspace','bt709','-color_range','tv',
           '-fps_mode','passthrough','-movflags','+faststart',str(dst/'Atlas.part.mp4')]
    return args


def encode(src,dst,guide):
    start=time.monotonic()
    with subprocess.Popen(command(src,dst),stdin=subprocess.PIPE,stdout=subprocess.DEVNULL) as p:
        try:
            with p.stdin as pipe:
                for n in range(TOTAL):
                    pipe.write(guide.header_bytes)
                    pipe.write(guide.card(n).tobytes())
                    if (n+1)%120==0:
                        print(f'{n+1}/{TOTAL} frames, {time.monotonic()-start:.1f}s',flush=True)
        except BrokenPipeError:
            pass
        if p.wait():
            raise RuntimeError(f'ffmpeg failed with exit code {p.returncode}')
    (dst/'Atlas.part.mp4').replace(dst/'Atlas.mp4')
    print(f'Atlas encoded in {time.monotonic()-start:.1f}s',flush=True)


def verify(dst):
    with Image.open(dst/'Atlas.jpg') as img:
        if img.format!='JPEG' or img.size!=(W,H):
            raise ValueError('Invalid Atlas poster')
        img.verify()
    proc=subprocess.run([FFMPEG,'-nostdin','-hide_banner','-nostats','-xerror','-threads','6',
                         '-i',str(dst/'Atlas.mp4'),'-progress','pipe:1','-map','0:v:0','-an',
                         '-f','null','-'],capture_output=True,check=True)
    header=proc.stderr.decode(errors='replace').split('Stream mapping:')[0]
    line=next((s for s in header.splitlines() if 'Video:' in s),'')
    frames=re.findall(rb'^frame=(\d+)',proc.stdout,re.M)
    times=re.search(r'Duration: (\d+):(\d+):([\d.]+)',header)
    duration=sum(float(v)*k for v,k in zip(times.groups(),[3600,60,1])) if times else -1
    if not (frames and int(frames[-1])==TOTAL and abs(duration-TOTAL/FPS)<.011 and
            f'{W}x{H}' in line and f'{FPS} fps' in line and 'h264' in line
            and 'yuv420p' in line and 'bt709' in line and 'Audio:' not in header):
        raise RuntimeError(f'Atlas: {frames[-1:]}, duration {duration}, {line}')
    print(f'Atlas: {TOTAL} frames at {FPS} fps, {duration:.2f}s, {W}x{H}, H.264 silent')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--verify',action='store_true',help='Check Atlas.mp4 and Atlas.jpg. Does not need original PNGs.')
    p.add_argument('--posters',action='store_true',help='Update only the Atlas poster.')
    p.add_argument('--frame',type=int,default=POSTER,help='Zero-based poster frame.')
    a=p.parse_args()
    if a.verify:
        verify(a.output)
        return
    if not 0<=a.frame<TOTAL:
        p.error('Poster frame outside clip')
    a.output.mkdir(parents=True,exist_ok=True)
    guide=Guide()
    if not a.posters:
        sources(a.input)
        encode(a.input,a.output,guide)
    poster(a.input,a.frame,guide).save(a.output/'Atlas.jpg',quality=96,subsampling=0,optimize=True)
    print('Atlas poster frame',a.frame)


if __name__=='__main__':
    main()
