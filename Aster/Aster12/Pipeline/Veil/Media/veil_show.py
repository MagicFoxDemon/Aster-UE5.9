"""Package UE 5.9 Aster Veil captures into a fully local review.
python veil_show.py RAW OUT
python veil_show.py RAW OUT --verify
python veil_show.py RAW OUT --dry       # only the five dry stills
python veil_show.py RAW OUT --stills    # stills and posters
Inputs are original 1600 x 1000 PNG frames. Film/{Single,Double}/0000.png to
0359.png and Dry/{Plain,Single,Double}/{Noon,Sunset,Side,Back,Neon}.png.
Dependencies: Pillow, imageio-ffmpeg, Microsoft YaHei or Noto Sans CJK.
No grade, retiming, optical flow, overlays over the subject, or audio.
"""
from pathlib import Path
import argparse, bisect, functools, json, re, subprocess

import imageio_ffmpeg
from PIL import Image, ImageChops, ImageDraw, ImageFont

FF = imageio_ffmpeg.get_ffmpeg_exe()
FRAME_W, FRAME_H = 1600, 1000
FPS, N = 30, 360
TAKE, MOVIE = 'Film', 'Compare'
DRY, FILM = 1056, 1152
TOP, FOOT = 84, 92
WIDTH, HEIGHT = FILM * 2, TOP + FRAME_H + FOOT
OLD, ONE, TWO = 'Plain', 'Single', 'Double'
SHOTS = {
    'Noon': '正午正面', 'Sunset': '夕阳逆光', 'Side': '日照侧转',
    'Back': '日照背面', 'Neon': '双色霓虹',
}
LABELS = {OLD: '普通布料', ONE: '单层模拟', TWO: '真实双层'}
SUB = {OLD: '布料基准', ONE: '旧版模型', TWO: '新版模型'}
AB = {OLD: 'A', ONE: 'B', TWO: 'C'}
MARK = {OLD: '#c5d2e6', ONE: '#f7c499', TWO: '#76e4d9'}
BG, FG, MID, LINE = '#101f30', '#f4f7fc', '#b2c4d5', '#31465e'
TIMES = [0, 60, 150, 210, 300, N]
PHASES = ['干态', '首次命中与下流', '另一侧命中', '水位升降', '差速干燥']
POSTER = 123
KEYS = [39, 120, 188, 264, 340]
TITLE = 'Aster Veil · 白衬衫材质试验'


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


@functools.lru_cache(None)
def font(size, style):
    options = {
        'zh': ['msyhbd.ttc', 'msyh.ttc', 'NotoSansCJK-Bold.ttc', 'Dengb.ttf'],
        'regular': ['msyh.ttc', 'NotoSansCJK-Regular.ttc', 'Deng.ttf'],
        'mono': ['consolab.ttf', 'consola.ttf', 'DejaVuSansMono.ttf'],
    }[style]
    for name in options:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise RuntimeError('Missing ' + style + ' font for labels')


def text(im, x, y, s, size=32, color=FG, anchor='lm', style='zh'):
    draw = ImageDraw.Draw(im)
    face = font(size, style)
    box = draw.textbbox((x, y), s, anchor=anchor, font=face)
    check(box[0]>=0 and box[1]>=0 and box[2]<=im.width and box[3]<=im.height,
          'Label outside image '+s)
    draw.text((x, y), s, anchor=anchor, font=face, fill=color)


def phase(frame):
    return bisect.bisect_right(TIMES,frame)-1


def read(path):
    with Image.open(path) as im:
        check(im.size==(FRAME_W,FRAME_H) and im.format=='PNG', 'Unexpected UE capture '+str(path))
        return im.convert('RGB')


def center(img, w):
    x=(img.width-w)//2
    return img.crop((x,0,x+w,img.height))


def save(im,path):
    im.save(path,quality=96,subsampling=0,optimize=True)


def head(key, mode, w):
    im=Image.new('RGB',(w,TOP),BG)
    ink = MARK[mode]
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((27,18,80,64),radius=10,fill=ink)
    text(im,53,41,AB[mode],32,BG,'mm','mono')
    text(im,104,39,LABELS[mode],33,ink)
    text(im,279,40,SUB[mode],27,MID,'lm','regular')
    text(im,w-30,40,key,30,FG,'rm')
    d.rectangle((0,TOP-4,w-1,TOP-1),fill=ink)
    return im


def title(width):
    im=Image.new('RGB',(width,FOOT),BG)
    text(im,28,43,TITLE,30)
    return im


def bottom(n):
    im=title(WIDTH)
    active=phase(n)
    text(im,536,43,PHASES[active],30,MARK[TWO])
    d=ImageDraw.Draw(im)
    for i,(first,last) in enumerate(zip(TIMES,TIMES[1:])):
        x=856+round(878*first/N)
        x1=856+round(878*last/N)-6
        d.rectangle((x,41,x1,49),fill=LINE)
        if first<=n:
            end=min(x1,856+round(878*(n+1)/N))
            d.rectangle((x,41,end,49),fill=MARK[TWO])
    text(im,WIDTH-32,45,f'{n/FPS:05.2f} s    F {n:03d}  /  359',30,MID,'rm','mono')
    return im


def top():
    strip=Image.new('RGB',(WIDTH,TOP),BG)
    for k,mode in enumerate((ONE,TWO)):
        strip.paste(head('夕阳逆光' if TAKE=='FilmSunset' else '正午日照',mode,FILM),(k*FILM,0))
    return strip


def png(root, mode, i):
    return root/TAKE/mode/f'{i:04}.png'


def two_up(root,n):
    im=Image.new('RGB',(WIDTH,HEIGHT),BG)
    im.paste(top())
    im.paste(bottom(n),(0,HEIGHT-FOOT))
    for k,mode in enumerate((ONE,TWO)):
        im.paste(center(read(png(root,mode,n)),FILM),(k*FILM,TOP))
    return im


def stills(root, dest):
    (dest/'Dry').mkdir(exist_ok=True,parents=True)
    for key,name in SHOTS.items():
        # A narrow, repeated caption for each column so single-view crops keep their labels.
        im=Image.new('RGB',(3*DRY,TOP+FRAME_H),BG)
        for i,mode in enumerate((OLD,ONE,TWO)):
            shot=read(root/'Dry'/mode/(key+'.png'))
            im.paste(head(name, mode, DRY),(i*DRY,0))
            im.paste(center(shot,DRY),(i*DRY,TOP))
        save(im,dest/'Dry'/(key+'.jpg'))


def posters(root,dest):
    save(two_up(root,POSTER),dest/'Compare.jpg')
    # Each tile keeps the full vertical framing. Native PNG input with matching x window.
    w,h=FILM//2, FRAME_H//2
    pad=8
    full=5*w+6*pad
    sheet=Image.new('RGB',(full,2*h+312),BG)
    text(sheet,22,44,TITLE,36)
    text(sheet,full-24,44,'局部受湿    /    UE 5.9    /    30 FPS',29,MID,'rm')
    for k,mode in enumerate((ONE,TWO)):
        y=101+k*(h+78)
        for i,frame in enumerate(KEYS):
            x=pad+i*(w+pad)
            text(sheet,x+11,y+23,LABELS[mode],27,MARK[mode])
            text(sheet,x+w-15,y+24,f'{frame/FPS:04.2f} s',27,MID,'rm','mono')
            shot=center(read(png(root,mode,frame)),FILM).resize((w,h),Image.Resampling.LANCZOS)
            sheet.paste(shot,(x,y+51))
            if k==1:
                text(sheet,x+w//2,y+h+93,PHASES[phase(frame)],29,FG,'mm')
    save(sheet,dest/'Keyframes.jpg')
    tpl=Path(__file__).with_name('veil.html').read_text('utf8')
    dims={'frames':N,'fps':FPS,'height':FRAME_H,'dry':DRY,'film':FILM,'top':TOP,'foot':FOOT,'times':TIMES,'phases':PHASES}
    check(tpl.count('/*VEIL_CONFIG*/')==1,'Template marker')
    (dest/'index.html').write_text(tpl.replace('/*VEIL_CONFIG*/',json.dumps(dims,ensure_ascii=False)),encoding='utf8')


def encode(root,dest):
    temp=dest/(MOVIE+'.building.mp4')
    cmd=[FF,'-nostdin','-v','error','-xerror','-y','-filter_complex_threads','5']
    matrix='scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1'
    filters=[]
    for i,mode in enumerate((ONE,TWO)):
        folder=root/TAKE/mode
        expected={f'{f:04}.png' for f in range(N)}
        names={f.name for f in folder.glob('*.png') if f.stem.isdigit()}
        check(names==expected,'Incomplete or mismatched film '+mode)
        for f in sorted(names):
            with Image.open(folder/f) as im:
                check(im.size==(FRAME_W,FRAME_H) and im.format=='PNG','Bad frame '+f)
        cmd+=['-threads','3','-framerate',str(FPS),'-start_number','0','-i',str(folder/'%04d.png')]
        filters+=[f'[{i}:v]crop={FILM}:{FRAME_H}:{(FRAME_W-FILM)//2}:0,{matrix}[p{i}]']
    cmd+=['-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{WIDTH}x{TOP+FOOT}','-r',str(FPS),'-i','pipe:0']
    filters+=[f'[2:v]{matrix},split[t][b]',f'[t]crop={WIDTH}:{TOP}:0:0[head]',f'[b]crop={WIDTH}:{FOOT}:0:{TOP}[tail]',
              '[p0][p1]hstack=inputs=2:shortest=1[pair]', '[head][pair][tail]vstack=inputs=3:shortest=1[out]']
    cmd+=['-filter_complex',';'.join(filters),'-map','[out]','-an','-c:v','libx264','-threads','6',
          '-preset','fast','-crf','14','-pix_fmt','yuv420p','-g','30','-keyint_min','30','-sc_threshold','0',
          '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
          '-fps_mode','passthrough','-movflags','+faststart',str(temp)]
    header=top().tobytes()
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        with proc.stdin as pipe:
            for n in range(N):
                pipe.write(header)
                pipe.write(bottom(n).tobytes())
        check(proc.wait()==0,'H.264 encoding failed')
    inspect_movie(temp)
    temp.replace(dest/(MOVIE+'.mp4'))


def inspect_movie(file):
    # Decode the entire movie once with -xerror, including the final GOP.
    cmd=[FF,'-nostdin','-hide_banner','-nostats','-xerror','-threads','4','-i',str(file),
         '-progress','pipe:1','-map','0:v:0','-an','-f','null','-']
    info=subprocess.run(cmd,check=True,capture_output=True)
    stream=info.stderr.decode(errors='replace').split('Stream mapping:')[0]
    counts=re.findall(rb'^frame=(\d+)',info.stdout,re.M)
    check(counts and int(counts[-1])==N, 'Decoded frame count mismatch')
    for key in ('h264','bt709','yuv420p','30 fps','00:00:12.00',f'{WIDTH}x{HEIGHT}'):
        check(key in stream, 'Missing format '+key+' in '+stream)
    check('Audio:' not in stream,'Audio not expected')


def error(raw,pair):
    hist=ImageChops.difference(raw,pair).histogram()
    return sum((n%256)*v for n,v in enumerate(hist))/sum(hist)


def verify(root,dest):
    inspect_movie(dest/(MOVIE+'.mp4'))
    dry_peak=0.
    for key in SHOTS:
        with Image.open(dest/'Dry'/(key+'.jpg')) as shot:
            check(shot.size==(3*DRY,TOP+FRAME_H),'Bad still '+key)
            for i,mode in enumerate((OLD,ONE,TWO)):
                raw=center(read(root/'Dry'/mode/(key+'.png')),DRY)
                target=shot.crop((i*DRY,TOP,(i+1)*DRY,TOP+FRAME_H))
                dry_peak=max(dry_peak,error(raw,target))
    check(dry_peak<4,'Check still alignment')
    for name,dims in [('Compare.jpg',(WIDTH,HEIGHT)),('Keyframes.jpg',(5*(FILM//2)+48,FRAME_H+312))]:
        with Image.open(dest/name) as im:
            check(im.size==dims,name)
            im.verify()
    page=(dest/'index.html').read_text('utf8')
    check('/*VEIL_CONFIG*/' not in page and all(f'Dry/{k}.jpg' in page for k in SHOTS),'Viewer references missing')
    ids=sorted(set(KEYS+[0,1,N-1,POSTER]+[i+j for i in TIMES[1:-1] for j in (-1,0,1)]))
    expr='+'.join(f'eq(n\\,{k})' for k in ids)
    cmd=[FF,'-nostdin','-v','error','-xerror','-threads','4','-i',str(dest/(MOVIE+'.mp4')),
         '-vf','select='+expr,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    peak=0.
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc,proc.stdout as pipe:
        for n in ids:
            sheet=Image.frombytes('RGB',(WIDTH,HEIGHT),pipe.read(WIDTH*HEIGHT*3))
            for k,mode in enumerate((ONE,TWO)):
                raw=center(read(png(root,mode,n)),FILM)
                actual=sheet.crop((k*FILM,TOP,(k+1)*FILM,TOP+FRAME_H))
                mae=error(raw,actual)
                check(mae<6,'Check timing '+mode+' '+str(n)+' '+str(mae))
                peak=max(peak,mae)
        check(proc.wait()==0,'Frame check failed')
    summary=dict(ue_input=[FRAME_W,FRAME_H],frames=N,fps=FPS,movie=[WIDTH,HEIGHT],
                 dry_columns=15,dry_rgb8_peak=round(dry_peak,4),film_columns=2*len(ids),
                 film_checked_frames=ids,film_rgb8_peak=round(peak,4))
    (dest/('Checks.json' if TAKE=='Film' else 'SunsetChecks.json')).write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    print('VEIL_MEDIA_OK',summary,flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('out',type=Path)
    choice=cli.add_mutually_exclusive_group()
    choice.add_argument('--dry',action='store_true')
    choice.add_argument('--stills',action='store_true')
    choice.add_argument('--verify',action='store_true')
    a=cli.parse_args()
    root=a.root.resolve()
    dest=a.out.resolve()
    check(dest!=root and not dest.is_relative_to(root/'Film') and
          not dest.is_relative_to(root/'Dry'), 'Keep review output separate from source frames')
    if a.verify:
        verify(root,dest)
    else:
        stills(root,dest)
        if not a.dry:
            posters(root,dest)
            if not a.stills:
                encode(root,dest)
                verify(root,dest)
