"""Check actual state/pose tracks and encode ungraded UE frames."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse, csv, json, math, os, shutil, subprocess

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Aster'/'Saved'/'Liquid'
OUT=ROOT/'Review'/'Liquid'
FPS=30

def require(test,msg):
    if not test:
        raise RuntimeError(str(msg))

def audit(name,n):
    capture=SRC/name
    trace=capture/'state.csv'
    with trace.open(encoding='utf-8-sig') as f:
        rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
    require(len(rows)==n,(name,len(rows),n))
    for i,r in enumerate(rows):
        require(r['frame']==i and all(math.isfinite(v) for v in r.values()),(name,i))
        require(abs(sum(r[k]**2 for k in ['nx','ny','nz'])-1.)<1e-6,'normal')
        require(-10.4<=r['offset_cm']<=10.4 and 0<=r['fill']<=1,'plane')
        with Image.open(capture/f'{i:04d}.png') as im:
            require(im.size==(1920,1080),(name,i,im.size))
            im.verify()
    shutil.copyfile(trace,OUT/(name+'.csv'))
    return rows

def stills():
    rows=audit('Stills',8)
    require(max(abs(r['surface_deg']) for r in rows)<.01,'unstable rest angle')
    require([r['roll_deg'] for r in rows[:5]]==[0,42,90,148,180],'missing test angles')
    for i,label in enumerate(('Upright','Tilt','Side','Turn','Inverted','Low','High','Amber')):
        shutil.copyfile(SRC/'Stills'/f'{i:04d}.png',OUT/(label+'.png'))
    print('Verified 8 stills')

def movie():
    import imageio_ffmpeg as ff
    main=audit('Motion',450)
    ref=audit('Control',150)
    require(all(a[k]==b[k] for a,b in zip(main,ref) for k in ('y_cm','roll_deg','seconds','fill')),'mismatched poses')
    require(all(abs(r['surface_deg'])<.001 for r in ref),'baseline moved')
    require(max(r['roll_deg'] for r in main[150:300])==180,'no inversion')
    require(min(r['axis_dot'] for r in main[150:300])<-.99,'inversion invalid')
    # Frames 25-77: no bottle movement. Water should reverse direction then settle.
    def motion(start):
        wait=main[start+25:start+78]
        require(max(r['y_cm'] for r in wait)==min(r['y_cm'] for r in wait),'moving while settling')
        slope=[r['surface_deg'] for r in wait]
        return dict(peak=max(map(abs,slope)),tail=max(map(abs,slope[-8:])),
                    reversals=sum(1 for a,b in zip(slope,slope[1:]) if a*b<0))
    thin,thick=motion(0),motion(300)
    require(thin['reversals']>=3 and thin['peak']>5 and thin['tail']<thin['peak']*.24,'no ringdown')
    require(thick['tail']<thin['tail'] and thick['peak']<thin['peak'],'no viscosity response')
    print('Ringdown', thin,thick)
    binary=ff.get_ffmpeg_exe()
    enc=['-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
         '-c:v','libx264','-threads','8','-crf','14','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart']
    args=[binary,'-nostdin','-loglevel','error','-y']
    full=OUT/'Aster-Liquid.mp4'
    subprocess.run(args+['-framerate',str(FPS),'-i',str(SRC/'Motion'/'%04d.png'),'-frames:v','450']+enc+[str(full)],check=True)
    def font(sz,bold=False):
        return ImageFont.truetype(str(Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/('msyhbd.ttc' if bold else 'msyh.ttc')),sz)
    title=font(28,True)
    number=font(24)
    small=font(22)
    compare=OUT/'Response.mp4'
    with subprocess.Popen(args+['-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(FPS),'-i','pipe:0']+enc+[str(compare)],stdin=subprocess.PIPE) as pipe:
        for i,(a,b) in enumerate(zip(ref,main)):
            out=Image.new('RGB',(1920,1080),'#0d2036')
            d=ImageDraw.Draw(out)
            for index,(row,group,label,hue) in enumerate(((a,'Control','关闭惯性','#d8e6f4'),(b,'Motion','开启惯性','#6ee4ed'))):
                x=index*960
                with Image.open(SRC/group/f'{i:04d}.png') as frame:
                    tile=frame.crop((420,0,1500,1080)).convert('RGB').resize((958,958),Image.Resampling.LANCZOS)
                    out.paste(tile,(x+1,65))
                d.text((x+32,32),label,font=title,anchor='lm',fill=hue)
                d.text((x+924,32),f"液面倾角   {abs(row['surface_deg']):.1f}°",font=number,fill=hue,anchor='rm')
            event='静置' if i<=18 else '横移' if i<25 else '急停后保持静止' if i<=81 else '缓慢回移与倾斜' if i<120 else '倾斜静置'
            d.text((32,1049),'ASTER   /   LIQUID      ·      同轨迹对照',font=small,anchor='lm',fill='#adcadc')
            d.text((960,1049),event,font=small,anchor='mm',fill='#e1edf5')
            d.text((1888,1049),f'{i/30:.2f} s    /    5.00 s',font=small,anchor='rm',fill='#adcadc')
            d.rectangle((0,1075,int(1920*(i+1)/150),1079),fill='#68d7ea')
            pipe.stdin.write(out.tobytes())
        pipe.stdin.close()
        require(pipe.wait()==0,'encode comparison')
    for path,n in ((full,450),(compare,150)):
        frames,secs=ff.count_frames_and_secs(str(path))
        require(frames==n and abs(secs-n/FPS)<.04,(path,frames,secs))
        print('Validated',path,frames,secs)
    (OUT/'motion-check.json').write_text(json.dumps(dict(fps=FPS,frames=450,control_frames=150,
        matched_pose=True,water=thin,amber=thick,stationary_frames_inclusive=[25,77]),indent=2)+'\n',encoding='utf8',newline='\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--stills',action='store_true')
    parser.add_argument('--movie',action='store_true')
    args=parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    if args.stills:stills()
    if args.movie:movie()
