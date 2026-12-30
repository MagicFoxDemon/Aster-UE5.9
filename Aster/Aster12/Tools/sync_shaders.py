"""Mirror the installed private shader tree for ONE project and update its deferred and VSM overrides."""
from pathlib import Path
import json,hashlib,shutil,os,sys,subprocess
root=Path(__file__).resolve().parents[1]
engine=Path(os.environ.get('ASTER_UE59') or root.parents[2]/'UE_5.9').resolve()/'Engine'
version=json.loads((engine/'Build/Build.version').read_text(encoding='utf-8-sig'))
if tuple(version[k] for k in ('MajorVersion','MinorVersion','PatchVersion'))!=(5,9,0):
    raise SystemExit("Aster is locked to UE 5.9.0. Port before changing versions.")
repo=root.parents[1]
folder=engine/'Shaders/Private'
working=repo/'Engine/Shaders/Private'
mirror=root/'ShaderMirror/Private'
patched=('DeferredLightingCommon.ush','AsterLighting.ush','VirtualShadowMaps/VirtualShadowMapProjection.usf','VirtualShadowMaps/VirtualShadowMapPageMarking.usf','BasePassPixelShader.usf','GBufferHelpers.ush','DiffuseIndirectComposite.usf','AsterNocturne.ush','VirtualShadowMaps/VirtualShadowMapBuildPerPageDrawCommands.usf')
pin='3eff67728f3af055923319b71972e86b39cc77bd'
stock=subprocess.check_output(['git','-C',str(repo),'show',pin+':Engine/Shaders/Private/'+patched[0]])
norm=lambda b:b.replace(b'\r\n',b'\n').lstrip(b'\xef\xbb\xbf')
hashof=lambda b:hashlib.sha256(b).hexdigest()
for vsm in patched[2:]:
    if vsm=='AsterNocturne.ush':continue
    ref=subprocess.check_output(['git','-C',str(repo),'show',pin+':Engine/Shaders/Private/'+vsm])
    if norm((folder/vsm).read_bytes())!=norm(ref):raise SystemExit('Engine source drift '+vsm)
if norm((folder/patched[0]).read_bytes())!=norm(stock):
    raise SystemExit("Different stock deferred shader. Compare the Launcher file to Epic's tagged shader before applying.")
if not (working/patched[1]).is_file() or b'AsterSun(' not in (working/patched[0]).read_bytes():
    raise SystemExit("Select the local UE 5.9 Aster branch.")
if folder.resolve()==mirror.resolve() or not mirror.resolve().is_relative_to(root):
    raise RuntimeError('Unexpected destination')
mirror.mkdir(parents=True,exist_ok=True)
if (mirror/'Generated').exists(): raise RuntimeError('Reserved shader directory in mirror')
config=root/'ShaderMirror/manifest.json'
old=json.loads(config.read_text(encoding='utf-8')) if config.exists() else {}
cl=version['Changelist']
if old and old['cl']!=cl: raise SystemExit('Stock build changed since last comparison')
rebuild=len(sys.argv)>1 and sys.argv[1]=='--rebuild'
if rebuild or not old or not (mirror/'ShadingModels.ush').exists():
    for source in folder.rglob('*'):
        if not source.is_file():continue
        rel=source.relative_to(folder)
        if rel.as_posix() in patched:continue
        target=mirror/rel
        if not target.resolve().is_relative_to(mirror):raise ValueError(rel)
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists() or target.read_bytes()!=source.read_bytes():
            if target.exists() and target.stat().st_nlink!=1: raise RuntimeError('Unexpected link')
            shutil.copy2(source,target)
report={'cl':cl,'base':pin,'stockHash':hashof((folder/patched[0]).read_bytes()),'files':{}}
for name in patched:
    dst=mirror/name
    dst.parent.mkdir(exist_ok=True,parents=True)
    data=(working/name).read_bytes()
    report['files'][name]=hashof(data)
    if dst.exists() and dst.read_bytes()==data:continue
    if dst.exists() and old.get('files',{}).get(name)!=hashof(dst.read_bytes()) and (not (folder/name).exists() or norm(dst.read_bytes())!=norm((folder/name).read_bytes())):
        raise SystemExit('Copy the manual mirror edits to the source branch before resyncing '+name)
    temp=dst.with_suffix('.tmp-aster')
    with temp.open('xb') as out: out.write(data)
    os.replace(temp,dst)
config.write_text(json.dumps(report,indent=2),encoding='utf8')
print('UE 5.9.0 CL',cl, 'Aster shader mapping ready', mirror)
