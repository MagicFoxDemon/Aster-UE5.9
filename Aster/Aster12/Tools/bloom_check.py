"""Check captures from the same UE build. No regrading or image synthesis."""
from pathlib import Path
import csv, json, sys
import numpy as np
from PIL import Image

def inspect(folder):
    rows=[]
    for take in ('Before','After'):
        r={}
        with open(folder/take/'perf.csv',encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                r.setdefault(row.pop('shot'),[]).append({k:float(v) for k,v in row.items()})
        rows.append(r)
    assert rows[0].keys()==rows[1].keys() and len(rows[0])==11
    result={'size':[1920,1080],'samples_per_view':50,'coverage':{},'timing':{},'light':{}}
    for n in rows[0]:
        a,b=rows[0][n],rows[1][n]
        assert len(a)==len(b)==50
        assert all(r['crowd']==1 for r in a+b)
        for x,y in zip(a,b):
            for k in ['cx','cy','cz','pitch','yaw','fov','exposure','head_yaw','sample']:
                assert x[k]==y[k],(n,k,x[k],y[k])
        result['light'][n]={k:[a[-1][k],b[-1][k]] for k in ('beam','key','fill','local','night','neon','moon')}
        result['timing'][n]={k:[round(float(np.median([r[k] for r in v])),5) for v in (a,b)] for k in ('draws','tris','gpu_ms')}
        frames=[Image.open(folder/p/(n+'.png')).convert('RGB') for p in ('Before','After')]
        assert all(im.size==(1920,1080) for im in frames)
        if n=='Black':
            peak=[int(np.max(np.asarray(im))) for im in frames]
            assert max(peak)<=2,peak
            result['dark_peak_8bit']=peak
        if n=='Wide':
            for label,i,j in [('upper_arm',1154,581),('waist_light',1040,854),('waist_shadow',902,806)]:
                group=[]
                for im in frames:
                    v=np.asarray(im)[j-5:j+6,i-5:i+6].reshape(-1,3)
                    z=v/255.
                    lum=np.where(z<=.04045,z/12.92,((z+.055)/1.055)**2.4)@np.array([.2126,.7152,.0722])
                    lightness=116*np.cbrt(lum)-16
                    group.append(dict(rgb=np.median(v,0).astype(int).tolist(),L=round(float(np.median(lightness)),2),
                                      red255=round(float((v[:,0]==255).mean()),3)))
                result['coverage'][label]={'center':[i,j],'size':11,'Before':group[0],'After':group[1]}
    return result

if __name__=='__main__':
    folder=Path(sys.argv[1])
    info=inspect(folder)
    (folder/'metrics.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    print(info['coverage'],info['timing'],info['dark_peak_8bit'])
