from pathlib import Path
import json,struct,sys
root=Path(sys.argv[1])
dest=Path(__file__).resolve().parent/'Color'
dest.mkdir(exist_ok=True)
names='Mouth Iris Highlight Face White Brow Eyeline Body Shoes Tops Tie Bottoms Hair1 Hair2 Hair3 Hair4'.split()
for version,file in [('New','AvatarSample_A.vrm'),('Old','测试人形.vrm')]:
    data=(root/file).read_bytes()
    l=int.from_bytes(data[12:16],'little')
    j=json.loads(data[20:20+l])
    for name,mat in zip(names,j['materials'],strict=True):
        idx=mat['pbrMetallicRoughness']['baseColorTexture']['index']
        info=j['images'][j['textures'][idx]['source']]
        b=j['bufferViews'][info['bufferView']]
        start=28+l+b.get('byteOffset',0)
        raw=data[start:start+b['byteLength']]
        assert raw.startswith(b'\x89PNG')
        path=dest/('T_V_'+name+(version if name=='Body' else '')+'.png')
        if path.exists() and path.read_bytes()!=raw:print('DIFFERENT',name);continue
        path.write_bytes(raw)
print('VEIL_MAPS',len(list(dest.glob('*.png'))))
