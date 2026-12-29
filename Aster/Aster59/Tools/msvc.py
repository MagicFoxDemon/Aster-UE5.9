"""Private x64 toolset for the existing VS Community installation, selected per-process by UBT."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit,unquote
from zipfile import ZipFile
import hashlib,json,subprocess,os,re,shutil
base=Path(__file__).resolve().parents[1]
packages=base/'BuildTools/Packages'
packages.mkdir(parents=True,exist_ok=True)
auto=base/'BuildTools/AutoSDK/HostWin64/Win64/VS2026'
auto.mkdir(parents=True,exist_ok=True)
catalog_root=Path(os.environ['PROGRAMDATA'])/'Microsoft/VisualStudio/Packages/_Instances'
catalog=next(p for p in catalog_root.glob('*/catalog.json') if 'Microsoft.VC.14.50.18.0.Tools.HostX64.TargetX64.base' in p.read_text('utf-8-sig'))
raw=json.loads(catalog.read_text('utf-8-sig'))['packages']
ids=['Tools.HostX64.TargetX64','Tools.HostX64.TargetX64.Res','CRT.Headers','CRT.Headers.Resources','CRT.x64.Desktop','CRT.x64.Store','ATL.Headers','ATL.X64','PGO.X64','Premium.Tools.HostX64.TargetX64']
needed=['Microsoft.VC.14.50.18.0.'+i+'.base' for i in ids]
entries=[next(i for i in raw if i['id']==name and i.get('language','en-US')=='en-US') for name in needed]
def sha(file):
    with file.open('rb') as src: return hashlib.file_digest(src,'sha256').hexdigest()
def retrieve(item):
    files=[]
    for f in item['payloads']:
        u=f['url']
        assert urlsplit(u).scheme=='https' and urlsplit(u).hostname=='download.visualstudio.microsoft.com'
        dest=packages/Path(f['fileName']).name
        if not dest.is_file() or sha(dest)!=f['sha256'].lower():
            temp=dest.with_suffix('.download')
            if not temp.is_file() or sha(temp)!=f['sha256'].lower():
                subprocess.run(['curl.exe','--fail','--silent','--show-error','--location','--proto','=https','--retry','3','--max-time','240','-o',str(temp),u],check=True)
            if sha(temp)!=f['sha256'].lower(): raise ValueError(dest)
            with ZipFile(temp) as check:
                if check.testzip() is not None: raise ValueError('CRC mismatch')
            temp.replace(dest)
        files.append(dest)
        print('Validated',dest.name,flush=True)
    return files
with ThreadPoolExecutor(4) as pool:
    records=list(pool.map(retrieve,entries))
registry={}
for blobs in records:
    for f in blobs:
        with ZipFile(f) as z:
            for item in z.infolist():
                path=unquote(item.filename).replace('\\','/')
                match=re.fullmatch(r'Contents/VC/Tools/MSVC/(14\.50\.\d+)/(.*)',path,re.I)
                if not match or item.is_dir(): continue
                target=auto/match[1]/match[2]
                if not target.resolve().is_relative_to(auto.resolve()): raise ValueError(path)
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.is_file():
                    if hashlib.sha256(z.read(item)).hexdigest()!=sha(target): raise RuntimeError('Existing file differs: '+str(target))
                else:
                    with z.open(item) as source, target.open('xb') as out: shutil.copyfileobj(source,out)
                registry[match[1]]=registry.get(match[1],0)+1
print('Toolset families',registry)
(base/'BuildTools/manifest.json').write_text(json.dumps([dict(id=i['id'],version=i['version'],payloads=i['payloads']) for i in entries],indent=2))
if len(registry)!=1: raise RuntimeError('Unexpected layout')
for binary in ['bin/Hostx64/x64/cl.exe','bin/Hostx64/x64/link.exe','include/vector','lib/x64/libcpmt.lib']:
    assert (auto/next(iter(registry))/binary).is_file(),binary
