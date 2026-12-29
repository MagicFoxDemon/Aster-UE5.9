"""Validate UE captures and publish original PNGs to the local comparison page."""
from pathlib import Path
from PIL import Image
import hashlib,re,shutil,json
import numpy as np
root=Path(__file__).resolve().parents[1]
log=(root/'Logs/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER test complete' in log and 'ASTER_SHADER_MOUNT_OK' in log and 'LOOK_WORLD batches=29 fog=1 sky=1' in log
assert 'slots=15 bones=126 head=7 morphs=24' in log
assert not re.search('Failed to compile Material|: Error:|LogShaderCompilers: Warning:',log)
shots=["Portrait","Day","Rim","Roof","Cloud","Gold","Sunset","Wide"]
modes=['Base','Grade','Scene','Together']
names=[m+n for m in modes for n in shots]
assert re.findall('ASTER pass (\\w+)',log)==names
assert set(re.findall('ASTER_INK_MODE (\\d+)',log))=={'0'}
states=re.findall(r'LOOK state=(\d) scene=(\d) grade=(\d) camera=(\d) elev=([-0-9.]+) az=([-0-9.]+)',log)
physical=re.findall(r'LOOK physical density=([.\d]+) start=(\d+) cutoff=(\d+) sky=([.\d]+)',log)
assert len(states)==len(physical)==32
for ix,(state,scene,grade,view,elev,az) in enumerate(states):
    assert (int(state),int(scene),int(grade),int(view))==(ix//8,ix//16,ix//8%2,ix%8)
    assert states[ix%8][4:]==(elev,az)
    assert physical[ix]==physical[ix%8+(ix//16)*16]
assert physical[0]!=physical[16]
print('Measured scene settings',physical[0],physical[16])
imgs=root/'Review/Images'
report={}
for n in shots:
    prev=None
    for j,m in enumerate(modes):
        key=m+n
        source=root/'Aster/Saved/Aster'/(key+'.png')
        idx=names.index(key)
        with Image.open(source) as im:
            assert im.size==(2560,1440)
            data=np.array(im.convert('RGB'),dtype=np.uint8)
        assert data.std()>13
        if j==0:prev=data
        delta=np.abs(data.astype('int16')-prev)
        lum=data @ np.array([.2126,.7152,.0722],dtype='float32')
        row=dict(mode=m,shot=n,light=states[idx][4:],fogDensity_start_cutoff_sky=physical[idx],
                 sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                 meanAbsoluteDeltaVsBase=round(float(delta.mean()),3),
                 floorY240=int((lum[1008:,:]>240).sum()),floorY220=int((lum[1008:,:]>220).sum()))
        if j>0:assert row['meanAbsoluteDeltaVsBase']>.17
        report[key]=row
assert len(set(x['sha256'] for x in report.values()))==32
for key,row in report.items():
    source=root/'Aster/Saved/Aster'/(key+'.png')
    dst=imgs/source.name
    if not dst.exists():shutil.copy2(source,dst)
    assert hashlib.sha256(dst.read_bytes()).hexdigest()==row['sha256']
(root/'Review/Stats/comparison.json').write_text(json.dumps(report,indent=2),encoding='utf8')
for n in shots:print(n,[(report[m+n]['meanAbsoluteDeltaVsBase'],report[m+n]['floorY240']) for m in modes])
