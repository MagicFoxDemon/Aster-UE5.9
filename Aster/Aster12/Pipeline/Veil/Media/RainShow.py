"""Aster Veil Rain. Assemble and verify 5 pairs of offscreen game captures."""
import os,csv,sys,json,re,subprocess as sp,shutil
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageStat
import veil_show as ui
FF=ui.FF
src,out=map(lambda x:Path(x).resolve(),sys.argv[1:3])
out.mkdir(exist_ok=True,parents=True)
cases=[('Noon','正午日照','正面',156),('Sunset','夕阳逆光','挥手近景',82),('Side','日照侧光','侧转',156),('Back','日照背面','背转',156),('Neon','双色霓虹','斜侧面',156)]
takes=['Before','After']
W,H,T,B=1280,800,78,66
FPS=30;N=240
color='#7ce5d7'; pale='#bacddd';bg='#0b1826'
def check(c,m):
    if not c:raise RuntimeError(m)
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def verifyTracks(name):
    pair=[read(src/name/k/'track.csv') for k in takes]
    for j,rs in enumerate(pair):
        check(len(rs)==N,name+' length')
        check(all(int(z['frame'])==i and z['scene']==name and int(z['mode'])==(2 if j else 1) and (int(z['captures'])>0 if j else int(z['captures'])==0) for i,z in enumerate(rs)),name+' mode')
        if j:check(int(rs[-1]['captures'])>=N,name+' captures count')
        check(all(float(rs[i]['impact'])>float(rs[i-1]['impact']) for i in [36,52,72,95]),'hit')
        check(float(rs[155]['immersion'])>0 and float(rs[-1]['film'])<float(rs[176]['film']) and float(rs[14]['film'])==0,'water')
        check((float(rs[60]['cheek'])>0)==bool(j),'skin')
        check(float(rs[50]['tip_strength'])>0 and abs(float(rs[68]['tip_v'])-float(rs[44]['tip_v']))>.005,'tip')
    keys='time water_z immersion impact trail film head_x head_y head_z sun angle radius night tip_u tip_v tip_strength'.split()
    delta={k:max(abs(float(a[k])-float(b[k])) for a,b in zip(*pair)) for k in keys}
    check(all(d<.001 for k,d in delta.items() if k!='night'),name+str(delta))
    return {'max_delta':delta,'frames':N,'after_captures':int(pair[1][-1]['captures']),'after_uploads':int(pair[1][-1]['uploads'])}
def label(i,case):
    s=Image.new('RGB',(2*W,T),bg)
    for j,side in enumerate(['初版','精修双层']):
        ax=j*W;accent=color if j else pale
        d=ImageDraw.Draw(s)
        d.rounded_rectangle((ax+24,19,ax+72,60),radius=9,fill=accent)
        ui.text(s,ax+48,39,'AB'[j],28,bg,'mm','mono')
        ui.text(s,ax+92,37,side,29,accent)
        ui.text(s,ax+248,38,'Aster Veil   /   '+('真实双层' if j else '单层'),24,pale,'lm','regular')
        ui.text(s,ax+W-26,37,case[1]+'  ·  '+case[2],28,ui.FG,'rm')
        d.rectangle((ax,T-3,ax+W-1,T),fill=accent)
    return s
def foot(i,n):
    s=Image.new('RGB',(2*W,B),bg)
    ui.text(s,26,B//2,'UE 5.9     /     0%d     %s'%(i+1,'干态薄布轮廓' if n<35 else '胸袖受湿 · 皮肤与蓝内衣透出' if n<115 else '全身湿透 · 裙摆浸水吸附' if n<190 else '加速干燥   × 5.3'),24,ui.FG)
    d=ImageDraw.Draw(s)
    for a,b in [(0,35),(35,115),(115,190),(190,240)]:
        x,y=574+a*6,574+b*6-6
        d.rectangle((x,31,y,37),fill='#30465a')
        if n>=a:d.rectangle((x,31,min(y,x+(n-a+1)*6),37),fill=color)
    ui.text(s,W*2-25,B//2,f'{n/FPS:04.2f} s     F {n:03} / 239',26,pale,'rm','mono')
    return s
def source(name,k,n):
    x=ui.read(src/name/k/f'{n:04}.png')
    return x.resize((W,H),Image.Resampling.LANCZOS)
def encode(i,case):
    name=case[0];fn=out/(name+'.mp4');target=out/(name+'.part.mp4')
    cmd=[FF,'-loglevel','error','-xerror','-y','-filter_complex_threads','4']
    for k in takes:
        check(len(list((src/name/k).glob('????.png')))==N,'frames '+k)
        cmd+=['-framerate',str(FPS),'-threads','3','-i',str(src/name/k/'%04d.png')]
    cmd+=['-f','rawvideo','-pix_fmt','rgb24','-s:v',f'{W*2}x{T+B}','-r',str(FPS),'-i','pipe:0']
    scale='scale=w={}:h={}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1'
    flt=';'.join(['[0:v]'+scale.format(W,H)+'[a]','[1:v]'+scale.format(W,H)+'[b]',
        '[2:v]'+scale.format('iw','ih')+',split[t][f]',f'[t]crop={W*2}:{T}:0:0[head]',f'[f]crop={W*2}:{B}:0:{T}[foot]',
        '[a][b]hstack=inputs=2:shortest=1[pair]','[head][pair][foot]vstack=inputs=3:shortest=1[v]'])
    cmd+=['-filter_complex',flt,'-map','[v]','-an','-c:v','libx264','-threads','7','-crf','13','-preset','fast','-pix_fmt','yuv420p',
          '-g','15','-keyint_min','15','-sc_threshold','0','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
          '-movflags','+faststart',str(target)]
    header=label(i,case)
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        with proc.stdin as f:
            data=header.tobytes()
            for n in range(N):
                f.write(data);f.write(foot(i,n).tobytes())
        check(proc.wait()==0,'encode')
    peak=0.
    ids=[0,14,15,26,56,76,88,108,126,156,183,192,239]
    sel='+'.join(f'eq(n\\,{n})' for n in ids)
    cmd=[FF,'-nostdin','-v','error','-xerror','-threads','4','-i',str(target),'-vf','select='+sel,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc,proc.stdout as f:
        for n in ids:
            decoded=Image.frombytes('RGB',(W*2,T+B+H),f.read(W*2*(T+B+H)*3))
            for j,k in enumerate(takes):
                patch=decoded.crop((j*W,T,(j+1)*W,T+H))
                peak=max(peak,ui.error(source(name,k,n),patch))
        check(proc.wait()==0 and peak<4.,'movie timing '+str(peak))
    target.replace(fn)
    im=Image.new('RGB',(2*W,T+B+H),bg)
    im.paste(header)
    for j,k in enumerate(takes):im.paste(source(name,k,case[3]),(W*j,T))
    im.paste(foot(i,case[3]),(0,T+H))
    ui.save(im,out/(name+'.jpg'))
    return peak
def concat():
    (out/'takes.txt').write_text(''.join("file '"+row[0]+".mp4'\n" for row in cases),'ascii')
    target=out/'VeilRain.part.mp4'
    sp.run([FF,'-v','error','-xerror','-nostdin','-y','-f','concat','-i',str(out/'takes.txt'),'-c','copy','-movflags','+faststart',str(target)],check=True)
    p=sp.run([FF,'-v','error','-nostdin','-nostats','-xerror','-i',str(target),'-progress','pipe:1','-f','null','-'],capture_output=True,check=True)
    count=int(re.findall(rb'frame=(\d+)',p.stdout)[-1]);check(count==N*len(cases),'duration')
    target.replace(out/'VeilRain.mp4')
    return count
summary={}
for i,case in enumerate(cases):
    name=case[0]
    info=verifyTracks(name)
    info['codec_peak_mae']=round(encode(i,case),4)
    summary[name]=info
    print('RAIN_VIDEO_OK',name,info,flush=True)
summary['total_frames']=concat()
import RainDetail
shutil.copyfile(Path(__file__).with_name('RainReview.html'),out/'index.html')
(out/'QC.json').write_text(json.dumps(summary,indent=2),'utf8')
print('RAIN_MEDIA_OK',summary['total_frames'])
