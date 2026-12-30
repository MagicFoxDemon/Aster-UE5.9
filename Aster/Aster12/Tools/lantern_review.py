"""Verify matched game captures, export the local comparison plates and encode the light handoff."""
from pathlib import Path
import csv, json, argparse, shutil, subprocess, os
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import imageio_ffmpeg as ff

root=Path(__file__).resolve().parents[1]
src=root/'Aster/Saved/LampLab'
out=root/'Review/Lantern'
scenes='IndoorLamp Dual Neon Screen Wide Torch Night Window Noon Canopy Halo SealedNoon Black'.split()
fontroot=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
def f(size,b=False):
    return ImageFont.truetype(str(fontroot/('msyhbd.ttc' if b else 'msyh.ttc')),size)
def check(cond,detail):
    if not cond:raise RuntimeError(str(detail))
def data(folder,key):
    with (src/folder/key/'perf.csv').open(encoding='utf8') as fd:return list(csv.DictReader(fd))
def picture(folder,name,kind='Frames'):
    with Image.open(src/folder/kind/(name+'.png')) as a:
        check(a.size==(1920,1080),name)
        return a.convert('RGB')
def quality():
    report={}
    logs={k:data(k,'Frames') for k in ['Before','After']}
    for name in scenes:
        old,new=(np.array(picture(k,name),dtype=np.int16) for k in logs)
        err=np.abs(old-new)
        item={'meanAbs8':round(float(err.mean()),4),'p99':float(np.percentile(err,99))}
        for k in logs:
            rows=[r for r in logs[k] if r['shot']==name]
            check(len(rows)==60,(k,name))
            item[k+'GpuMs']=round(float(np.median([float(r['gpu']) for r in rows])),4)
        for key in ('mix','key','fill','beam','sky','weight','lx','ly','lz'):
            item[key]=round(float(rows[-1][key]),5)
        if name in ('Noon','Canopy','Halo','Window'):
            check(item['mix']==0 and item['meanAbs8']<1.5 and item['p99']<=8,(name,item))
        if name in ('Black','SealedNoon'):check(new.max()<=3 and old.max()<=3,name)
        if name in ('IndoorLamp','Dual','Screen','Neon','Torch'):check(item['mix']>.68,(name,item))
        if name=='IndoorLamp':check(item['beam']==0 and item['weight']<.01,'warm test did not reproduce bright local key')
        report[name]=item
    for k in logs:
        (out/k).mkdir(exist_ok=True)
        shutil.copyfile(src/k/'Frames/perf.csv',out/k/'measurement.csv')
        for n in scenes:
            shutil.copyfile(src/k/'Frames'/(n+'.png'),out/k/(n+'.png'))
    return report
def plate(file,cols,names,rect,w):
    x,y,X,Y=rect
    h=round(w*(Y-y)/(X-x))
    bg=Image.new('RGB',(2*18+len(cols)*(w+10)-10,82+(h+49)*len(names)),'#101625')
    d=ImageDraw.Draw(bg)
    for j,(_,label) in enumerate(cols):
        d.text((18+(w+10)*j,33),label,font=f(27,True),anchor='lm',fill='#9ce3ef' if j==len(cols)-1 else '#f4dfd0')
    for i,(name,desc) in enumerate(names):
        v=65+i*(h+49)
        d.text((19,v+21),desc,font=f(19),anchor='lm',fill='#c3cde2')
        for j,(folder,_) in enumerate(cols):
            a=Image.open(out/folder/(name+'.png')).convert('RGB').crop(rect)
            bg.paste(a.resize((w,h),Image.Resampling.LANCZOS),(18+j*(w+10),v+45))
    bg.save(out/file,quality=96,subsampling=0)
def movie():
    m=out/'Handoff.mp4'
    track=data('After','Motion')
    ctrl=data('Before','Motion')
    check(len(track)==len(ctrl)==90,'Frame count')
    mul=[]
    steps=[]
    previous=None
    lastdir=None
    cmd=[ff.get_ffmpeg_exe(),'-loglevel','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s','1920x960','-r','30','-i','pipe:0','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','14','-threads','8','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(m)]
    title=f(26,True); small=f(20)
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i,r in enumerate(track):
            frame=Image.new('RGB',(1920,960),'#101625')
            draw=ImageDraw.Draw(frame)
            for j,folder in enumerate(('Before','After')):
                a=picture(folder,f'{i:03d}','Motion').crop((480,0,1440,822))
                frame.paste(a,(960*j,65))
                draw.text((960*j+24,32),('原版','Lantern')[j],font=title,anchor='lm',fill=('#f4dfd0','#9ce3ef')[j])
            for name in ['warm_lm','cool_lm','sample']:
                check(r[name]==ctrl[i][name],(i,name))
            draw.text((1880,32),f'{i+1:02} / 90',font=small,anchor='rm',fill='#a7bbd8')
            left,right=float(r['warm_lm']),float(r['cool_lm'])
            draw.text((24,923),f'暖灯  {left:.1f} lm',fill='#ffbe98',font=small,anchor='lm')
            draw.text((1894,923),f'冷灯  {right:.1f} lm',fill='#86ccff',font=small,anchor='rm')
            pivot=210+int(1500*left/(left+right))
            draw.rectangle((210,919,pivot,926),fill='#ffbe98')
            draw.rectangle((pivot,919,1710,926),fill='#86ccff')
            proc.stdin.write(frame.tobytes())
            q=np.asarray(a.crop((110,60,880,740)),np.int16)
            direction=np.array([float(r[k]) for k in ('lx','ly','lz')])
            check(abs(np.linalg.norm(direction)-1)<.001,'direction')
            if previous is not None:
                steps.append(float(np.mean(np.abs(q-previous))))
                mul.append(float(np.degrees(np.arccos(np.clip(np.dot(direction,lastdir),-1,1)))))
            previous=q;lastdir=direction
        proc.stdin.close()
        check(proc.wait()==0,'encoding')
    nf,seconds=ff.count_frames_and_secs(str(m))
    check(nf==90 and abs(seconds-3)<.01,'movie length')
    for k in ('Before','After'):
        shutil.copyfile(src/k/'Motion/perf.csv',out/k/'handoff.csv')
    return dict(frames=nf,seconds=seconds,peakAngleDeg=round(max(mul),3),peakFrameDelta8=round(max(steps),3))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--study',type=Path)
    args=parser.parse_args()
    out.mkdir(exist_ok=True,parents=True)
    report=quality()
    report['motion']=movie()
    print(json.dumps(report['motion']))
    (out/'metrics.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
    two=[('Before','原版  ·  56c6b1a'),('After','Lantern  ·  局部灯分色')]
    plate('Warm.jpg',two,[('IndoorLamp','密闭室内   /   单盏 45 lm 暖色点光源')],(384,0,1536,930),803)
    plate('Lighting.jpg',two,[('Dual','书屋   /   左冷右暖'),('Neon','霓虹   /   青色与品红'),('Screen','屏幕冷光   /   下方补光与暖色侧灯'),('Torch','手电筒   /   正面聚光')],(405,30,1515,858),676)
    plate('Daylight.jpg',two,[('Noon','正午'),('Canopy','树影'),('Halo','落日'),('Window','白天窗口与室内灯')],(410,0,1510,756),630)
    if args.study:
        (out/'Study').mkdir(exist_ok=True)
        for n in scenes:shutil.copyfile(args.study/(n+'.png'),out/'Study'/(n+'.png'))
        three=[two[0],('Study','night-form 工作副本'),two[1]]
        plate('Three.jpg',three,[('IndoorLamp','密闭暖灯   /   night-form 工作副本没有后来加入的密闭遮光修正'),('Neon','霓虹夜景'),('Dual','书屋双灯'),('Screen','屏幕冷光')],(410,0,1510,854),550)
