"""Read Aster Veil capture CSVs and insert a local chart after veil_show.py.
python veil_tracks.py RAW OUT
All values are runtime measurements. No assumptions about the film light preset.
The four field values are sums over texels, not UV-area or world-area percentages.
"""
import argparse,csv,json,math,re
from pathlib import Path

FPS,N=30,360
NAMES=('Plain','Single','Double')
SCENES={'Noon':'正午正面','Sunset':'夕阳逆光','Back':'日照背面','Side':'日照侧转','Neon':'双色霓虹'}
FIELDS=['immersion','impact','trail','film']
ORDER=['impact','trail','immersion','film']
CAPTIONS=['命中','流痕','浸水','水膜']
POSE=['head_x','head_y','head_z']
COUNTS=['captures','uploads']


def need(test,reason):
    if not test:
        raise ValueError(reason)


def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        rows=[{k:(v if k=='scene' else float(v)) for k,v in r.items()} for r in csv.DictReader(f)]
    need(rows, str(p))
    for r in rows:
        need(all(k=='scene' or math.isfinite(v) for k,v in r.items()),'Bad number in '+str(p))
        for key in FIELDS+COUNTS:
            need(r[key]>=0,'Negative channel or count in '+str(p))
        for key in COUNTS+['frame','mode']:
            need(r[key].is_integer(),'Bad frame, counter or mode')
        need(abs(r['frame']/FPS-r['time'])<.000011,'Clock mismatch')
        need(0<=r['night']<=1.00001 and 0<=r['sun']<=1.00001,'Light out of range')
    return rows


def check_counts(rows,mode):
    if mode==2:
        need(rows[0]['captures']>0 and all(a['captures']<b['captures'] for a,b in zip(rows,rows[1:])),
             'Double layer must collect a live garment buffer')
    else:
        need(all(r['captures']==0 for r in rows),'Unexpected capture in Plain/Single')
    need(all(a['uploads']<=b['uploads'] for a,b in zip(rows,rows[1:])),'Non-monotone upload count')
    return dict((k,int(rows[-1][k])) for k in COUNTS)


def alignment(left,right,label):
    need(len(left)==len(right) and all((a['frame'],a['time'],a['scene'])==(b['frame'],b['time'],b['scene'])
             for a,b in zip(left,right)), 'Clock, frame or scene mismatch '+label)
    differences={k:round(max(abs(a[k]-b[k]) for a,b in zip(left,right)),6)
                 for k in POSE+['water_z','sun','night']+FIELDS}
    need(max(differences[k] for k in POSE)<=.01,'Head differs > .01 cm '+label)
    need(differences['sun']<.002 and differences['water_z']<.01,'Sun or water level differs '+label)
    # Nocturne is an asynchronous feedback signal. Its actual differences are recorded.
    return differences


def plate(root):
    shots={}
    stats={}
    for i,mode in enumerate(NAMES):
        rows=read(root/'Dry'/mode/'track.csv')
        need(len(rows)==5 and {r['scene'] for r in rows}==set(SCENES),'Missing dry shots '+mode)
        need(all(r['mode']==i and r['frame']==0 and not any(r[k] for k in FIELDS+['uploads','water_z'])
                 for r in rows),'Dry run did not stay dry '+mode)
        stats[mode]=check_counts(rows,i)
        shots[mode]=sorted(rows,key=lambda r:r['scene'])
    diffs=[alignment(shots['Plain'],shots[q],q) for q in NAMES[1:]]
    return dict(counters=stats,compared_to_plain=dict(zip(NAMES[1:],diffs)))


def wet(rows,i):
    label=NAMES[i]
    need(len(rows)==N and all(f==r['frame'] and r['mode']==i for f,r in enumerate(rows)),
         'Unexpected film sequence '+label)
    need(len(set(r['scene'] for r in rows))==1, 'Unknown light change '+label)
    info=check_counts(rows,i)
    fields={k:[r[k] for r in rows] for k in FIELDS+['water_z']}
    need(not any(any(v[:60]) for v in fields.values()), 'Water before first hit '+label)
    need(not any(r['uploads'] for r in rows[:60]) and rows[-1]['uploads']>0, 'Unexpected field uploads '+label)
    need(fields['impact'][60]>0 and fields['impact'][150]>fields['impact'][149], 'Missing hit at 2 s or 5 s '+label)
    need(max(fields['trail'][61:150])>fields['trail'][60],'No growing trail '+label)
    need(not any(fields['immersion'][:210]) and not any(fields['water_z'][:210]),'Immersion too early '+label)
    need(not any(fields['water_z'][300:]) and max(fields['water_z'])>fields['water_z'][210], 'Water plane '+label)
    need(max(fields['immersion'][210:300])>0,'No immersion '+label)
    peaks={}
    for k in FIELDS:
        a=fields[k]
        peak=max(a)
        need(peak>0 and a[-1]<a[299]+1.e-5,'Missing wet or drying stage '+k)
        peaks[k]=dict(first=next(j for j,v in enumerate(a) if v>0),peak_frame=a.index(peak),
                      peak=peak,last=a[-1],last_to_peak=round(a[-1]/peak,5))
    need(peaks['film']['last_to_peak']<peaks['immersion']['last_to_peak'],'Film must decay faster than absorption')
    return dict(scene=rows[0]['scene'],frames=len(rows),counters=info,channels=peaks)


def switches(root):
    opt=root/'Check'/'Double'/'track.csv'
    if not opt.is_file():
        return None
    rows=read(opt)
    plain=[r for r in rows if r['mode']==0]
    need(len(plain)>=2 and all(all(r[k]==plain[0][k] for k in COUNTS) and not any(r[k] for k in FIELDS)
                          for r in plain),'Fallback did not release wet work')
    return dict(plain_frames=[int(r['frame']) for r in plain],captures_while_plain=0,
                uploads_while_plain=0,wet_totals_while_plain=0)


def chart(values,scene):
    colors=['#f7c499','#91cbef','#76e4d9','#dbb8fc']
    svgs=[]
    for k,title,color in zip(ORDER,CAPTIONS,colors):
        a,b=[v[k] for v in values]
        scale=max(max(a),max(b))
        parts=[]
        for q,series in enumerate((a,b)):
            xy=' '.join(f'{j},{(23.-21.*x/scale):.3f}' for j,x in enumerate(series))
            cls='vl-old' if q==0 else 'vl-new'
            parts.append(f'<polyline class="{cls}" points="{xy}"/>')
        cue=f'第 {a.index(max(a))} 帧单层峰值，第 {b.index(max(b))} 帧双层峰值'
        rules=''.join(f'<path d="M{i} 0V24"/>' for i in (60,150,210,300))
        svgs.append(f'<div class="vl-track" style="--shade:{color}"><b>{title}</b>'
                    f'<svg viewBox="0 0 359 25" preserveAspectRatio="none" role="img" aria-label="{title} · {cue}">'
                    f'<g>{rules}</g>'+''.join(parts)+'</svg><i></i></div>')
    prefix='''<!--VL_CHART-->
<section id="vl-chart" aria-label="布面水量四通道实测">
<div class="vl-caption"><b>湿度轨迹</b><span>'''+SCENES.get(scene,'局部光照')+'''</span>
<span>虚线 B　实线 C　·　各行按两版共同峰值归一化</span></div>'''
    return prefix+''.join(svgs)+'</section>\n<!--VL_CHART_END-->'


CSS='''/*VL_STYLE*/
#vl-chart{padding:10px 13px 9px;background:var(--card);border-radius:9px;--cursor:0%}
.vl-caption,.vl-track{display:flex;align-items:center;gap:9px}
.vl-caption{flex-wrap:wrap;color:var(--muted);font-size:13px;padding-bottom:6px}
.vl-caption b{color:var(--text);font-size:14px}
.vl-caption span:last-child{margin-left:auto}
.vl-track{position:relative;color:var(--shade);font-size:13px}
.vl-track b{flex:none;width:44px}
.vl-track svg{height:22px;flex:1;min-width:0;overflow:visible}
.vl-track g{stroke:var(--line);stroke-width:1}
.vl-track path,.vl-track polyline{vector-effect:non-scaling-stroke}
.vl-track polyline{fill:none;stroke:var(--shade);stroke-linejoin:round}
.vl-track .vl-new{stroke-width:1.65}
.vl-track .vl-old{stroke-width:2.8;opacity:.56;stroke-dasharray:4 4}
.vl-track i{position:absolute;left:53px;right:0;top:0;bottom:0;pointer-events:none}
.vl-track i::after{content:"";position:absolute;left:var(--cursor);width:1.5px;height:100%;background:var(--text)}
@media(min-width:1051px){main.wet #stage{--reserve:435px!important}main.wet:fullscreen #stage{--reserve:374px!important}}
@media(max-width:680px){.vl-caption span:last-child{margin-left:0}.vl-caption{gap:4px;font-size:12px}}
/*VL_STYLE_END*/'''


def insert(page,markup):
    s=page.read_text('utf8')
    s=re.sub(r'\n?<!--VL_CHART-->.*?<!--VL_CHART_END-->','',s,flags=re.S)
    s=re.sub(r'\n?/\*VL_STYLE\*/.*?/\*VL_STYLE_END\*/','',s,flags=re.S)
    anchor='<div id="steps" role="group" aria-label="按阶段定位"></div>'
    need(s.count(anchor)==1 and '</style>' in s,'Run veil_show.py first')
    s=s.replace(anchor,anchor+'\n'+markup)
    s=s.replace('</style>','\n'+CSS+'</style>',1)
    update="el('vl-chart').style.setProperty('--cursor',(100*f/(N-1))+'%');"
    if update not in s:
        need(s.count('function show(f){')==1,'Unknown review template')
        s=s.replace('function show(f){','function show(f){\n '+update)
    page.write_text(s,encoding='utf8')


def main(root,dest):
    dry=plate(root)
    data=[read(root/'Film'/m/'track.csv') for m in NAMES[1:]]
    film=[wet(r,i) for i,r in enumerate(data,1)]
    drift=alignment(*data,'film')
    curves=[{k:[row[k] for row in r] for k in ORDER} for r in data]
    summary=dict(dry=dry,film=dict(zip(NAMES[1:],film)),film_max_abs_delta=drift,
                 switching=switches(root),wet_metric='Sum of 8-bit field values divided by 255, per channel. '
                 'The viewer scales each channel to the larger peak across both takes.')
    dest.mkdir(parents=True,exist_ok=True)
    if (dest/'index.html').exists():
        insert(dest/'index.html',chart(curves,film[0]['scene']))
    (dest/'Tracks.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('VEIL_TRACKS_OK',film[0]['scene'],drift,film[1]['channels'],summary['switching'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    main(args.root,args.dest)
