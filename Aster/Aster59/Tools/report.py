"""Read three A/B runs, check the saved evidence and build a local, no-network gallery."""
import csv, statistics as st, struct, json, shutil, re, hashlib, math
from pathlib import Path
base=Path(__file__).resolve().parents[1]
review=base/'Review'
shots=base/'Aster/Saved/Aster'
stats=review/'Stats'
dest=review/'Images'
dest.mkdir(parents=True,exist_ok=True)
logfile=base/'Logs/capture.log'
if not logfile.exists(): logfile=base/'Review/BuildLogs/capture.log'
log=logfile.read_text(encoding='utf-8-sig',errors='replace')
assert 'ASTER_SHADER_MOUNT_OK' in log and '5.9.0' in log
assert 'ASTER test complete' in log and 'Failed to compile Material' not in log
assert 'slots=15 bones=126 head=7 morphs=24' in log
assert len(re.findall(r'ASTER slot\[\d+\] MI_',log))==15
assert 'ASTER r.Lumen.Reflections.Allow = 0' in log and 'ASTER r.Lumen.DiffuseIndirect.Allow = 0' in log
assert 'r.Substrate:0' in log
runs=[]
def summary(rows):
    obj={}
    for mode in ('Aster','Bypass'):
        selected=[r for r in rows if r['mode']==mode]
        timings=[float(r['gpu_ms']) for r in selected]
        assert min(timings)>0
        obj[mode]=dict(count=len(selected),median=round(st.median(timings),4),
            p95=round(sorted(timings)[math.ceil(.95*len(timings))-1],4),
            draws=st.median([int(r['rhi_draws']) for r in selected]),
            primitives=st.median([int(r['rhi_prims']) for r in selected]))
    return obj
for n in (1,2,3):
    rows=list(csv.DictReader((stats/f'run{n}.csv').open(encoding='utf-8-sig')))
    assert len(rows)==960 and all((r['phase'],int(r['frame']),r['mode'])==(str(i//240),121+i%240,('Aster','Bypass','Bypass','Aster')[i//240]) for i,r in enumerate(rows))
    evidence=(stats/f'run{n}.log').read_text('utf-8-sig',errors='replace')
    assert all(s in evidence for s in ['ASTER test complete','-ResX=1920','-ResY=1080','-AsterBench','RTX 5080','r.ScreenPercentage:100','r.DynamicGlobalIlluminationMethod:1','r.ReflectionMethod:1'])
    runs.append(rows)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
manifest={}
for name in ['Terrace','Portrait','Baseline','Side','NormalFace','Daylight','Dusk','NoGI','NoReflections']:
    path=shots/(name+'.png')
    assert struct.unpack('>II',path.read_bytes()[16:24])==(1920,1080)
    assert ('ASTER pass '+name) in log
    shutil.copyfile(path,dest/path.name)
    manifest[name]=digest(path)
assert len(set(manifest.values()))==9
for path in [base/'UE/Engine/Shaders/Private/DeferredLightingCommon.ush',base/'UE/Engine/Shaders/Private/AsterLighting.ush',base/'Aster/Binaries/Win64/UnrealEditor-AsterShaderMount.dll',base/'Aster/Binaries/Win64/UnrealEditor-Aster.dll',base/'Aster/Content/Maps/Terrace.umap']:
    manifest[str(path.relative_to(base))]=digest(path)
for p in ('AsterLighting.ush','DeferredLightingCommon.ush'):
    assert digest(base/'UE/Engine/Shaders/Private'/p)==digest(base/'ShaderMirror/Private'/p)
check=json.loads((stats/'editor.json').read_text('utf-8'))
assert check['version'].startswith('5.9.0') and check['skinnedActors']==1 and len(check['materials'])==15
assert check['r.DynamicGlobalIlluminationMethod']==1 and check['r.ReflectionMethod']==1
ref=base/'Reference57/Images'
stockImage=review/'Stock/Portrait.png'
assert struct.unpack('>II',stockImage.read_bytes()[16:24])==(1920,1080)
shutil.copyfile(stockImage,dest/'StockPortrait.png')
assert 'ASTER_SHADER_MOUNT_OK' not in (base/'Logs/vanilla.log').read_text(encoding='utf-8-sig',errors='replace')
for pic in ('Portrait','Dusk','Terrace'):
    shutil.copyfile(ref/(pic+'.png'),dest/('Ref57'+pic+'.png'))
report=dict(all=summary(sum(runs,[])),runs=list(map(summary,runs)),sha256=manifest)
(stats/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf8')
(review/'measurements.js').write_text('window.results='+json.dumps(report)+'\n',encoding='utf8')
print('Verified',json.dumps(report['all']))
print('Runs',json.dumps(report['runs']))
