"""Make a portable triptych set. Source PNGs are byte-for-byte original UE captures."""
import sys,shutil,json
from pathlib import Path
from bloom_layers_check import analyze,read

def verify(output,baseline,current):
    m={}
    for name,src in [('Original',baseline/'Before'),('Before',baseline/'After'),('After',current)]:
        target=output/name
        target.mkdir(parents=True,exist_ok=True)
        m[name]=read(src)
        for file in ['perf.csv']+[key+'.png' for key in m[name]]:
            if src.resolve()!=target.resolve():
                shutil.copy2(src/file,target/file)
                assert (target/file).read_bytes()==(src/file).read_bytes()
    assert m['Original'].keys()==m['Before'].keys()==m['After'].keys()
    info=analyze(output)
    info['tracks']=['Bloom Layers','Bloom Paint']
    for k,v in m['Original'].items():
        expected=m['After'][k]
        assert len(v)==len(expected)==50
        for r,t in zip(v,expected):
            for key in ('sample','cx','cy','cz','fov','head_yaw','yaw','pitch','exposure','crowd'):
                assert r[key]==t[key],(k,key,r[key],t[key])
    info['sources']={'Original':'Bloom Skin','Before':'Bloom Layers','After':'Bloom Paint'}
    (output/'metrics.json').write_text(json.dumps(info,indent=2)+'\n','utf8')
    print('Camera, pose and exposure matched for three runs.',len(m['After']),'shots. Black test:',info['black_max'])
    print('Light deltas:',{k:{t:w for t,w in v.items() if t not in ('draws','tris','gpu_ms') and w[0]!=w[1]} for k,v in info['pairs'].items() if any(w[0]!=w[1] for t,w in v.items() if t not in ('draws','tris','gpu_ms'))})
if __name__=='__main__':
    verify(*(Path(v) for v in sys.argv[1:]))
