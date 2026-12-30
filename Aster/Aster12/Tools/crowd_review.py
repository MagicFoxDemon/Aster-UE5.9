"""Build and verify the portable Laseta crowd reel from fixed-step Terrace outputs."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import imageio_ffmpeg as ff
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'Aster/Saved/Crowd'
OUT = ROOT / 'Review/Crowd'
TRACES = OUT / 'Traces'
KEYS = ('Library', 'Neon', 'Moon', 'Cross', 'Day', 'Portrait')
SIZES = (3, 3, 3, 6, 12, 2)
TITLES = ('书屋暖灯', '双色霓虹', '月光遮挡', '交错行进', '正午广场', '双人特写')
MOVIE = OUT / 'Laseta-Crowd.mp4'


def require(ok, detail):
    if not ok:
        raise ValueError(str(detail))


def load_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def telemetry():
    stats = {}
    for k, n in zip(KEYS, SIZES):
        rows = load_csv(TRACES / (k+'.csv'))
        require(len(rows) == 90*n, (k, len(rows)))
        dual = shaded = 0
        for i in range(90):
            group = rows[i*n:(i+1)*n]
            require(all(int(r['frame']) == i for r in group), (k, i))
            require({int(r['slot']) for r in group} == set(range(1, n+1)), (k, i, 'identity'))
            direct = [float(r['beam']) for r in group]
            dual += {'1','2'} <= {r['lead'] for r in group}
            shaded += min(direct) < .08 and max(direct) > .38
        heads = np.array([[float(r[x]) for x in 'xyz'] for r in rows]).reshape((90, n, 3))
        distance = np.linalg.norm(heads[-1]-heads[0], axis=1)
        require(float(distance.min()) > 75 and np.ptp(heads[:,:,2]) < 15., (k, 'implausible root motion'))
        peak = max(int(r['rays']) for r in rows)
        require(peak <= 224, k)
        if k in ('Neon', 'Portrait'):
            require(dual > 45, (k, 'no separation', dual))
        if k == 'Moon':
            require(shaded >= 5, (k, 'no occlusion interval', shaded))
        if k == 'Day':
            require(max(float(r['mix']) for r in rows) < .001, 'daylight veto')
        for suffix in ('', '_id'):
            with Image.open(OUT/(k+suffix+'.png')) as im:
                require(im.size == (1920,1080) and im.format == 'PNG', (k, suffix))
                im.verify()
        stats[k] = dict(actors=n, minTravelCm=round(float(distance.min()),2),
                        dualKeyFrames=dual, separateShadowFrames=shaded, maxRays=peak)
    return stats


def benchmark():
    result = {}
    for n in [2,6,12,24]:
        modes = {}
        for mode in ['Full','Budget']:
            data = load_csv(TRACES/f'Bench_{n:03}_{mode}.csv')
            require(len(data)==150 and all(int(r['count'])==n and r['mode']==mode and
                    int(r['frame'])==i for i,r in enumerate(data)), (n, mode))
            metrics = {}
            for name in ['gpu_ms','game_ms','meter_ms','draws','tris','rays']:
                samples = np.array([float(row[name]) for row in data])
                require(np.isfinite(samples).all() and min(samples)>0, (name, n, mode))
                metrics[name]=[round(float(np.percentile(samples,p)),5) for p in (50,95)]
            metrics['peakRays']=max(int(row['rays']) for row in data)
            if mode=='Budget':
                require(metrics['peakRays']<=224, 'ray budget')
            modes[mode]=metrics
        result[str(n)]=modes
    return result


def single():
    base = SRC/'Single'
    result = {}
    traces = [load_csv(base/t/'Frames/perf.csv') for t in ['Legacy','Indexed']]
    keys = 'shot sample cx cy cz cam_yaw cam_pitch fov ev yaw pitch roll lamp1 lamp2'.split()
    require(len(traces[0])==len(traces[1])==960, 'single capture')
    for a,b in zip(*traces):
        require(all(a[k]==b[k] for k in keys), ('changed camera',a['shot']))
    for name in sorted(set(r['shot'] for r in traces[0])):
        x,y = [np.asarray(Image.open(base/t/'Frames'/(name+'.png')).convert('RGB'),np.int16)
               for t in ('Legacy','Indexed')]
        diff = np.abs(y-x)
        result[name] = dict(meanAbs8=round(float(diff.mean()),4), p99=int(np.percentile(diff,99)))
        if name=='Black':
            require(max(x.max(),y.max())<=3, 'black level')
    return result


def encode():
    cmd=[ff.get_ffmpeg_exe(),'-loglevel','error','-y','-nostdin','-f','image2pipe','-framerate','30',
         '-c:v','png','-i','pipe:0','-an','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-pix_fmt','yuv420p',
         '-crf','16','-preset','fast','-threads','8','-g','90','-keyint_min','90','-sc_threshold','0',
         '-movflags','+faststart',str(MOVIE)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for key in KEYS:
            for i in range(90):
                proc.stdin.write((SRC/'Film'/key/f'{i:03}.png').read_bytes())
        proc.stdin.close()
        require(proc.wait()==0, 'encode')


def check_video():
    stream=ff.read_frames(str(MOVIE))
    meta=next(stream)
    require(meta['fps']==30 and meta['size']==(1920,1080) and abs(meta['duration']-18.)<.02, meta)
    last=None
    changes=[]
    for i,buf in enumerate(stream):
        img=np.frombuffer(buf,np.uint8).reshape(1080,1920,3)[::8,::8].astype(np.int16)
        if last is not None and i%90:
            changes.append(float(np.abs(img-last).mean()))
        last=img
    require(i==539 and min(changes)>.02, ('video frames',i+1,min(changes)))
    return dict(frames=i+1,fps=30,seconds=18,minDelta8=round(min(changes),4),maxDelta8=round(max(changes),4))


def plate(filename, entries, title):
    fonts=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    font=ImageFont.truetype(str(fonts/'msyh.ttc'),21)
    bold=ImageFont.truetype(str(fonts/'msyhbd.ttc'),27)
    w,h=800,450
    sheet=Image.new('RGB',(1648,81+len(entries)*499),'#0c1526')
    draw=ImageDraw.Draw(sheet)
    draw.text((20,32),title,font=bold,fill='#a1efdd',anchor='lm')
    for i,row in enumerate(entries):
        for j,(name,label) in enumerate(row):
            x,y=19+j*(w+10),61+499*i
            draw.text((x+1,y+22),label,font=font,fill='#d9e2f5',anchor='lm')
            with Image.open(OUT/(name+'.png')) as shot:
                sheet.paste(shot.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y+46))
    sheet.save(OUT/filename,quality=95,subsampling=0)


def publish():
    TRACES.mkdir(exist_ok=True,parents=True)
    for k in KEYS:
        for suffix in ('','_id'):
            shutil.copyfile(SRC/(k+suffix+'.png'),OUT/(k+suffix+'.png'))
        shutil.copyfile(SRC/'Film'/(k+'.csv'),TRACES/(k+'.csv'))
    for path in SRC.glob('Bench_*.csv'):
        shutil.copyfile(path,TRACES/path.name)
    shots=[(k,f'{3*i:02d} s     {title}    /    {n} 人') for i,(k,n,title) in enumerate(zip(KEYS,SIZES,TITLES))]
    plate('Scenes.jpg',[shots[i:i+2] for i in (0,2,4)],'ASTER   /   拉塞塔多人独立受光')
    plate('Owners.jpg',[[(k,TITLES[i]),(k+'_id',f'{SIZES[i]} 个独立编号')] for i,k in enumerate(KEYS) if i in (1,3,4)],
          'ASTER   /   可见像素归属')
    encode()
    summary=dict(shots=telemetry(),bench=benchmark(),single=single(),movie=check_video())
    (OUT/'metrics.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8',newline='\n')
    render(summary)


def write_index(data):
    shots=data['shots']
    stats=data['bench']
    text='''# 拉塞塔 · 多角色独立受光实拍

[18 秒完整视频](Laseta-Crowd.mp4) · [离线交互页](index.html) · [接入与默认规范](../../Docs/Crowd.md) · [测量记录](metrics.json)

同一个拉塞塔骨骼网格生成多个演员，各有独立的走位、步态、转头、眨眼和翼尾动作。角色共用材质与后期通道。每段 3 秒，UE 5.9.0 游戏视口按固定 60 Hz 推进，每两步记录一帧，成片 1920 × 1080、30 fps、无声。画面没有二次调色或插帧。

![六个镜头](Scenes.jpg)

## 分镜与原图

| 时间 | 场景 | 画面 | 编号 | 记录 |
|---|---|---|---|---|
'''
    titles=['书屋暖灯','双色霓虹','海岸月影','交错走位','正午广场','双人特写']
    for i,(k,v) in enumerate(shots.items()):
        text+=f"| {i*3:02d}–{i*3+3:02d} 秒 | {titles[i]} · {v['actors']} 人 | [实拍]({k}.png) | [可见归属]({k}_id.png) | [CSV](Traces/{k}.csv) |\n"
    text+=f"""
霓虹段有 {shots['Neon']['dualKeyFrames']} 帧同时出现蓝灯与玫红灯分别主照不同角色。月光段有 {shots['Moon']['separateShadowFrames']} 帧出现一人的直射估计低于 0.08、另一人高于 0.38。两项都按每段 90 帧统计。光照读数为本工程的相对量。

![可见像素归属](Owners.jpg)

编号图用于检查光照数据归属。每名演员的脸、发、衣装、翼角和尾巴使用同一编号，角色相互遮挡时由当前可见表面决定。静态照片与编号图按同一镜头时刻分别拍摄。

## 性能

Ryzen 9 9950X、RTX 5080、Windows、UE 5.9.0 Development、DX12 SM6、经典延迟渲染、Lumen 和虚拟阴影贴图。离屏 1080p，关闭垂直同步，独立运行基准，计时期间不截图。同一人数两种模式使用相同轨迹，各预热 85 帧，再连续记录 150 帧。下表为中位数，单位为毫秒，成对数据均为全量 → 限额。

| 人数 | 每帧射线峰值 | CPU 测光 | GPU 整帧 | 原始数据 |
|---:|---:|---:|---:|---|
"""
    for n,row in stats.items():
        f,b=row['Full'],row['Budget']
        text+=f"| {n} | {f['peakRays']} → {b['peakRays']} | {f['meter_ms'][0]:.3f} → {b['meter_ms'][0]:.3f} | {f['gpu_ms'][0]:.2f} → {b['gpu_ms'][0]:.2f} | [全量](Traces/Bench_{int(n):03d}_Full.csv) · [限额](Traces/Bench_{int(n):03d}_Budget.csv) |\n"
    p=max(v['meanAbs8'] for v in data['single'].values())
    text+=f"""
限额模式主要节省密集场景的 CPU 查询成本。整帧 GPU 时间仍受角色几何、材质、阴影和场景影响。[metrics.json](metrics.json) 中各耗时数组依次为中位数与 P95，game_ms 包含走位、相机和测光，meter_ms 只包含测光与提交开销。两种模式均使用新编号管线。

## 单人兼容性

使用相同版本的 16 个 Azure 机位，以 -CrowdOff 与默认路径进行对照。每个机位采集 60 组相机、曝光、骨骼姿态和灯强读数。各机位全画面 8 位 RGB 平均绝对差的最大值为 {p:.3f}，包含时间采样和材质量化差异。单人全黑对照均通过。历史 Azure 样张保留原版本。

运行 [52-CrowdPlay.cmd](../../52-CrowdPlay.cmd) 查看实时演示，按 I 检查角色编号，左右键切换镜头。使用 [53-CrowdCapture.cmd](../../53-CrowdCapture.cmd) 可重新采集。网页与材料请在完整的仓库目录中打开。已测试单主视图，未验证分屏、移动端与打包性能。
"""
    (OUT/'README.md').write_text(text,encoding='utf8',newline='\n')


def render(summary):
    write_index(summary)
    template=(ROOT/'Tools/crowd_gallery.html').read_text('utf8')
    html=template.replace('__RESULT__',json.dumps(summary,ensure_ascii=False))
    (OUT/'index.html').write_text(html,encoding='utf8',newline='\n')


if __name__=='__main__':
    if '--verify' in sys.argv or '--page' in sys.argv:
        data=json.loads((OUT/'metrics.json').read_text('utf8'))
        require(data['bench']==benchmark() and data['shots']==telemetry() and data['movie']==check_video(),'review data')
        if '--page' in sys.argv:
            render(data)
    else:
        publish()
    print('CROWD_REVIEW_OK')
