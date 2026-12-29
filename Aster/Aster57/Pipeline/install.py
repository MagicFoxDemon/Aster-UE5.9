"""Reapply the Aster shader patch to the isolated local build only."""
from pathlib import Path
import hashlib, json, os
here = Path(__file__).resolve().parent
root = here.parent
if root.name != "Aster57" or not (root/"Aster/Aster.uproject").is_file():
    raise SystemExit("Expected a local Aster57 fork with Aster/Aster.uproject.")
engine = root/"Engine"
v = json.loads((engine/"Build/Build.version").read_text(encoding="utf-8-sig"))
if v["Changelist"] != 51494982:
    raise SystemExit("Unsupported engine changelist")
private = engine/"Shaders/Private"
file = private/"DeferredLightingCommon.ush"
if private.resolve() != private or file.resolve()!=file or file.stat().st_nlink != 1:
    raise SystemExit("Refusing links")
sha = lambda x: hashlib.sha256(x).hexdigest()
source = file.read_bytes()
hook = b'\t\t\tLighting.Specular *= LightData.SpecularScale;'
inc = b'#include "LightData.ush"'
eol = b'\r\n' if b'\r\n' in source else b'\n'
add = eol + b'#include "AsterLighting.ush"'
code = eol.join([b'\t\t\t// Aster direct light. Leave shadow visibility to UE.',b'\t\t\tBRANCH if (!LightData.bRadialLight && GBuffer.ShadingModelID == SHADINGMODELID_CLOTH)', b'\t\t\t{', b'\t\t\t\tAsterSun(Lighting, GBuffer, N, V, L);',b'\t\t\t}',b''])
original = source.replace(add,b'').replace(code,b'')
if sha(original) != '27a5e66af15140bf05581ae1ae84d987a146418fd96f060fe3c70228e3caee32' or original.count(hook)!=1 or original.count(inc)!=1:
    raise SystemExit("UE shader mismatch. No files were modified.")
patched = original.replace(inc,inc+add).replace(hook,code+hook)
if source not in (original,patched): raise SystemExit("Unexpected existing changes")
def update(path, data):
    if path.exists() and path.read_bytes()==data: return
    tmp = path.with_suffix(".aster-temp")
    with tmp.open("xb") as f: f.write(data)
    os.replace(tmp,path)
update(private/"AsterLighting.ush",(here/"AsterLighting.ush").read_bytes())
update(file,patched)
print("Aster installed", sha(patched), private)
