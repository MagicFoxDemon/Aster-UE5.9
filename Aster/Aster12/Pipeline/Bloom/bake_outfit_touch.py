"""Optional outfit-specific proximity mask on Laseta's unmoved UV0.
Usage: python bake_outfit_touch.py skin_data.npz Laseta.blend --blender PATH --out DIR
Requires NumPy, Pillow, Blender 5.2 and bake_skin_control.py in this directory.
The only Blender output is a temporary vector of rest-pose distances.
"""
from pathlib import Path
import sys
import numpy as np

PARTS = ['LA_Breastplate','LA_Pauldron','LA_Trim','LA_Pleats',
         'LL_Gaunt.L','LL_Gaunt.R','LL_Boot.L','LL_Boot.R']
TIGHT_MM = 2.8
FADE_MM = 13.0

def nearest(work):
    import bpy
    from mathutils.bvhtree import BVHTree
    graph=bpy.context.evaluated_depsgraph_get()
    vertices,triangles=[],[]
    for name in PARTS:
        ob=bpy.data.objects[name].evaluated_get(graph)
        mesh=ob.to_mesh()
        world=ob.matrix_world
        mesh.calc_loop_triangles()
        uv=mesh.uv_layers[0].data
        points=[tuple(world @ v.co) for v in mesh.vertices]
        offset=len(vertices)
        first=len(triangles)
        for t in mesh.loop_triangles:
            if name=='LA_Pleats':
                # Lower_Index.csv: belt and its fitted accessories, no hanging skirt.
                v=1.-sum(uv[i].uv[1] for i in t.loops)/3.
                if not 1521./4096. <= v <= 2039./4096.:
                    continue
            if name.startswith('LL_Boot') and max(points[i][2] for i in t.vertices)<.195:
                continue
            triangles.append(tuple(offset+i for i in t.vertices))
        vertices.extend(points)
        print('triangles', name, len(triangles)-first, flush=True)
        assert len(triangles)>first
        ob.to_mesh_clear()
    tree=BVHTree.FromPolygons(vertices,triangles,all_triangles=True)
    points = np.load(work/'positions.npy',allow_pickle=False)
    distances=np.empty(len(points),dtype=np.float32)
    for start in range(0,len(points),65536):
        src=points[start:start+65536].tolist()
        for index,point in enumerate(src,start):
            d=tree.find_nearest(point,FADE_MM*.001)[3]
            distances[index] = FADE_MM if d is None else d*1000.
    np.save(work/'outfit_distances.npy',distances)

def bake():
    import argparse, subprocess, tempfile, json
    from PIL import Image
    import bake_skin_control as bc
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data',type=Path)
    parser.add_argument('blend',type=Path)
    parser.add_argument('--blender',default='blender')
    parser.add_argument('--out',type=Path,default=Path(__file__).parent)
    p=parser.parse_args()
    p.out.mkdir(parents=True,exist_ok=True)
    f=np.load(p.data,allow_pickle=False)
    labels=f['names'][f['mat']]
    body=labels=='LS Body'
    idx=f['idx'][body]
    uv=f['uv'][body]
    assert len(idx)==14094
    coords=bc.raster(uv,f['pos'][idx])
    valid=np.isfinite(coords[:,:,0])
    samples=coords[valid]
    with tempfile.TemporaryDirectory(dir=p.out) as tmp:
        folder=Path(tmp)
        np.save(folder/'positions.npy',samples)
        subprocess.run([p.blender,'--background','--factory-startup','--disable-autoexec',
                        '--threads','4',str(p.blend),'--python-exit-code','1',
                        '-P',str(Path(__file__).resolve()),'--','nearest',str(folder)],check=True)
        dist=np.load(folder/'outfit_distances.npy',allow_pickle=False)
    weight=bc.smooth(FADE_MM,TIGHT_MM,dist)*bc.smooth(.829,.815,samples[:,2])
    field=np.zeros((*valid.shape,4),np.float32)
    field[valid]=weight[:,None]
    bc.expand(field,valid,18)
    data=np.rint(field[:,:,0]*255.).astype(np.uint8)
    neck=np.intersect1d(idx,f['idx'][labels=='LS Face SDF'])
    at_neck=bc.sample(data[...,None],uv[np.isin(idx,neck)])
    assert len(neck)==62 and at_neck.max()<.01
    dst=p.out/'OutfitTouch.png'
    Image.fromarray(data).save(dst,compress_level=5)
    assert np.array_equal(np.asarray(Image.open(dst)),data)
    stats={'size':bc.SIZE,'objects':PARTS,'valid':len(weight),'padding':18,
           'tight_mm':TIGHT_MM,'fade_mm':FADE_MM,'neck_max':float(at_neck.max()),
           'percent_positive':float(np.round(np.mean(weight>0.)*100.,2)),
           'percent_tight':float(np.round(np.mean(weight>=.99)*100.,2))}
    print(json.dumps(stats,indent=2))
    (p.out/'outfit_touch_stats.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--')+1]=='nearest':
        nearest(Path(sys.argv[-1]))
    else:
        bake()
