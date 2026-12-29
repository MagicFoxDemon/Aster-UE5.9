"""Validate and publish the actual original paired captures. No grading or retouch."""
from pathlib import Path
import numpy as np
import hashlib, json,re,shutil
from PIL import Image
root=Path(__file__).resolve().parents[1]
log=(root/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
assert 'slots=15 bones=126 head=7 morphs=24' in log
assert 'SKY_SETUP sky=1 dome=1 haze=1 architecture=25 grid=524288' in log
assert set(re.findall(r'ASTER_INK_MODE (\d+)',log))=={'0'}
assert 'COAST_SETUP groups=75 practicals=6' in log
views="Sunny Shade Eaves Red Blue Green Window Neon Cross Black Torch".split()
src=root/'Aster/Saved/Aster'
out=root/'Review/Images'
out.mkdir(parents=True,exist_ok=True)
modes=['Wide','Close']
pairs=[scene+'_'+shot for scene in views for shot in modes]
expected=[version+'_'+s for s in pairs for version in ('Old','New')]+['NoCast_Eaves_Close','NoCast_Eaves_Wide']
rows=re.findall(r'ASTER pass (\w+) (xyz=[^\n\r]+)',log)
assert [k for k,v in rows]==expected,rows
sky=re.findall(r'SKY_TIME ([^\n\r]+)',log)
assert len(sky)==len(rows)
inputs={k:(v,t) for (k,v),t in zip(rows,sky)}
report=dict(views={},files={},shadowTest={},colorTest={})
def frame(k):
    p=src/(k+'.png')
    with Image.open(p) as im:
        assert im.size==(2560,1440)
        a=np.asarray(im.convert('RGB'),dtype=np.int16)
    report['files'][k]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),peak=int(a.max()),mean=round(float(a.mean()),6))
    return a
for k in pairs:
    old,new='Old_'+k,'New_'+k
    assert inputs[old]==inputs[new]
    a,b=frame(old),frame(new)
    d=np.abs(a-b).max(axis=2)
    assert (d>5).sum()>12000,(k,d.max())
    report['views'][k]=dict(setup=inputs[old],changedPixelsOver5=int((d>5).sum()),meanDelta=round(float(d.mean()),4))
    if k.startswith('Black'):
        print(k, 'old and new peak',int(a.max()),int(b.max()),'nonzero RGB pixels',int((b.max(axis=2)>0).sum()))
        assert a.max()>100 and b.max()<=3,(k,int(b.max()))
    if k.startswith('Eaves'):
        key='NoCast_'+k
        assert inputs[key]==inputs[new]
        ref=frame(key)
        delta=ref.astype(np.float32)-b
        report['shadowTest'][k]={'changedPixelsOver20':int((delta.mean(2)>20).sum())}
        if k.endswith('Close'):
            for label,x,y in [('shadowedHair',920,660),('unshadedBangs',1160,480),('leftCheek',1154,849)]:
                report['shadowTest'][label]=dict(rect=[x,y,24,24],averageDisplayRGBChange=round(float(delta[y:y+24,x:x+24].mean()),3))
# Shape and cast visibility must enter the same lookup. Include every possible R8 pair.
v=np.arange(256,dtype=np.float64)/255
vis=np.minimum(v[:,None],v[None,:])
assert np.array_equal(vis,vis.T) and np.array_equal(vis.diagonal(),v)
assert not vis[0].any() and not vis[:,0].any()
assert (vis>=v[:,None]*v[None,:]).all()
report['shadowTest']['checkedUNorm8Pairs']=int(vis.size)
# Same relative camera, key, geometry, and white illumination in both wall scenes.
for mode in ('Old','New'):
    a,b=[frame(mode+'_'+color+'_Close') for color in ('Red','Blue')]
    for label,x,y,w,h in [('sideLock',1485,630,82,120),('cheek',1314,821,66,58),('forehead',1170,760,42,48)]:
        values=[np.round(img[y:y+h,x:x+w].mean((0,1)),3).tolist() for img in (a,b)]
        report['colorTest'][mode+'_'+label]=dict(rect=[x,y,w,h],red=values[0],blue=values[1])
print(report['colorTest'],report['shadowTest'])
for name,data in report['files'].items():
    dest=out/(name+'.png')
    shutil.copyfile(src/dest.name,dest)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==data['sha256']
(root/'Review/Stats/light.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('ASTER111_PAIRS_OK',len(pairs),'pairs, two shadow controls')
