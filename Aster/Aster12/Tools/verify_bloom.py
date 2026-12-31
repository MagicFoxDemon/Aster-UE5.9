"""Check the default UE runs against the approved repainted Laseta captures.
Run after 61-BloomVerify.cmd. Only aggregate measurements are exported."""
from pathlib import Path
import csv,json
import numpy as np
from PIL import Image
from bloom_layers_check import read

root=Path(__file__).resolve().parents[1]
dest=root/'Aster/Saved/BloomDefault'
ref=root/'Review/BloomPaint/After'
expected='skin=MI_BloomPaint face=MI_BloomPetal control=SkinPaint paint=PaintAndContact post=/Game/Bloom/Weave/MI_BloomInk.MI_BloomInk'
def verify_log(label,done):
    s=(root/'Logs'/('bloom-default-'+label+'.log')).read_text(encoding='utf-8-sig',errors='replace')
    assert done in s and not any(err in s for err in ('BLOOM_FAILED','Failed to compile Material','LogShaderCompilers: Error','Fatal error:')),label
    if label!='off':
        rows=[line for line in s.splitlines() if 'BLOOM_BOUND' in line]
        assert rows and all(expected in r for r in rows),label
        weave=[line for line in s.splitlines() if 'WEAVE_BIND' in line]
        assert len(rows)==len(weave) and all('enabled=1 indigo=0 skirt=MI_Weave_Pleats' in line for line in weave),label
        assert any('hero=1' in r for r in rows),label
        if label=='crowd':assert sum('hero=0' in r for r in rows)>=11
    else:
        assert 'BLOOM_OFF' in s and 'BLOOM_BOUND' not in s
    return s

def pixels(path):
    with Image.open(path) as im:
        assert im.size==(1920,1080)
        return np.asarray(im.convert('RGB'),dtype=np.int16)

def check():
    verify_log('play','ASTER_PLAY hair=MI_Ribbon_Pearl post=MI_BloomInk chroma=1 edge=1')
    verify_log('off','ASTER_PLAY hair=MI_Ribbon_Pearl post=MI_SilkInk')
    frames=verify_log('frames','BLOOM_DONE After 17')
    crowd=verify_log('crowd','CROWD_DONE')
    a,b=read(ref),read(dest/'After')
    assert len(a)==17 and a.keys()==b.keys()
    out=dict(binding=expected,dimensions=[1920,1080],reference='Review/BloomPaint/After',poses={},crowd={})
    for name in a:
        assert 'BLOOM_SET After '+name+' MI_BloomPaint MI_BloomInk' in frames
        assert len(a[name])==len(b[name])==50
        for l,r in zip(a[name],b[name]):
            assert l['crowd']==r['crowd']==1
            for k in ('cx','cy','cz','yaw','pitch','head_yaw','exposure','fov','sample'):
                assert l[k]==r[k],(name,k)
        original=pixels(ref/(name+'.png'))
        current=pixels(dest/'After'/(name+'.png'))
        delta=round(float(np.abs(current-original).mean()),5)
        if name=='Black':
            out['black_peak']=int(current.max())
            assert out['black_peak']==0
        else:assert current.max()>80,name
        out['poses'][name]=dict(mean_abs_rgb8=delta,night_weight=[a[name][-1]['night'],b[name][-1]['night']])
    for name,count in dict(Library=3,Neon=3,Moon=3,Cross=6,Day=12,Portrait=2).items():
        assert f'CROWD_SHOT {name} 0 N={count} ' in crowd,name
        assert pixels(dest/'Crowd'/(name+'.png')).max()>80
        with (dest/'Crowd'/(name+'.csv')).open(encoding='utf-8-sig') as f:
            items=list(csv.DictReader(f))
        slots={int(r['slot']) for r in items}
        assert len(items)==len(slots)==count and min(slots)>0
        leads=sorted({int(r['lead']) for r in items})
        if name=='Portrait':assert len(leads)==2
        out['crowd'][name]={'actors':count,'keys':leads}
    (dest/'verification.json').write_text(json.dumps(out,indent=2)+'\n','utf8')
    print('Bloom verified: Play, rollback, 17 matched shots, six crowd shots. Maximum frame mean absolute RGB8 difference:',max(v['mean_abs_rgb8'] for v in out['poses'].values()))
if __name__=='__main__':check()
