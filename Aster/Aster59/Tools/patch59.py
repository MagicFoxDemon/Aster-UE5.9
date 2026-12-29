"""Apply Aster to the local, pinned 5.9.0 working tree without touching the Launcher installation."""
from pathlib import Path
import json, hashlib, subprocess, os
root=Path(__file__).resolve().parents[1]
src=root/'UE'
shaders=src/'Engine/Shaders/Private'
def git(*args):
    return subprocess.check_output(['git','-C',str(src),*args])
release='3eff67728f3af055923319b71972e86b39cc77bd'
if git('rev-parse','5.9.0-release^{}').decode().strip()!=release or git('branch','--show-current').decode().strip()!='aster/5.9.0':
    raise SystemExit('Select the Aster 5.9.0 working tree first')
source=shaders/'DeferredLightingCommon.ush'
pin=git('show',release+':Engine/Shaders/Private/DeferredLightingCommon.ush')
if hashlib.sha256(pin).hexdigest()!='15e7086b80efdc0408adbd26490a83f6421f63c0da858a59ef593f87e6b8aa99':
    raise SystemExit('Incompatible 5.9.0 lighting file')
include=b'#include "LightData.ush"'
anchor=b'\t\t\tLighting.Specular *= LightData.SpecularScale;'
assert pin.count(anchor)==pin.count(include)==1
assert b'Lighting.Transmission *= LightData.DiffuseScale;' in pin
condition=b'#if !SHADING_PATH_MOBILE && !SUBSTRATE_ENABLED'
insertion=b'\n'.join((condition,b'\t\t\tBRANCH if (!LightData.bRadialLight && GBuffer.ShadingModelID == SHADINGMODELID_CLOTH)',b'\t\t\t{',b'\t\t\t\tAsterSun(Lighting, GBuffer, N, V, L);',b'\t\t\t}',b'#endif',b''))
changed=pin.replace(include,include+b'\n'+condition+b'\n#include "AsterLighting.ush"\n#endif').replace(anchor,insertion+anchor)
feature=shaders/'AsterLighting.ush'
if source.read_bytes() not in (pin,changed): raise SystemExit('Local lighting edits detected. Review the diff manually.')
def write(path,buf):
    if path.exists():
        if path.read_bytes()==buf: return
        if path.stat().st_nlink>1 or path.resolve()!=path: raise ValueError(path)
    temp=path.with_suffix('.tmp-aster')
    with temp.open('xb') as output: output.write(buf)
    os.replace(temp,path)
if not feature.exists():
    old=(root/'Reference57/AsterLighting.ush').read_bytes()
    write(feature,old.replace(b'Aster 0.1',b'Aster 0.2').replace(b'UE 5.7.4',b'UE 5.9.0').replace(b'\r\n',b'\n'))
write(source,changed)
print('5.9.0 hook at',source,'shader',feature)
