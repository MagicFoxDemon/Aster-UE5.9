"""Compare untouched 1920 x 1080 viewport files in RGB space. This is not an art-quality score."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
def load(name):
    if name.startswith('57/'): path=root/'Reference57/Images'/(name[3:]+'.png')
    elif name.startswith('stock/'): path=root/'Review/Stock'/(name[6:]+'.png')
    else: path=root/'Aster/Saved/Aster'/(name+'.png')
    with Image.open(path) as im:
        if im.size!=(1920,1080):raise ValueError(path)
        return np.asarray(im.convert('RGB'),dtype=np.int16)
def compare(left,right,x0=0,y0=0,x1=1920,y1=1080):
    diff=np.abs(load(left)[y0:y1,x0:x1]-load(right)[y0:y1,x0:x1])
    return dict(rgb_mean_abs_8bit=round(float(diff.mean()),3),area_px=int(diff.shape[0]*diff.shape[1]),
                above_10_8bit=int(np.sum(diff.max(axis=2)>10)))
checks={
 'portrait_direct':compare('Portrait','Baseline',540,90,1380,1030),
 'face_sdf':compare('Side','NormalFace',780,390,1150,635),
 'world_indirect':compare('Daylight','NoGI'),
 'world_reflection':compare('Daylight','NoReflections'),
}
if (root/'Review/Stock/Portrait.png').exists():
    checks['stock_vs_aster']=compare('Portrait','stock/Portrait',540,90,1380,1030)
    checks['stock_vs_bypass']=compare('Baseline','stock/Portrait',540,90,1380,1030)
for key in ['Portrait','Terrace','Dusk','Daylight']:
    checks['vs57_'+key]=compare(key,'57/'+key)
out=root/'Review/Stats';out.mkdir(parents=True,exist_ok=True)
(out/'difference.json').write_text(json.dumps(checks,indent=2))
for key,result in checks.items():
    print(key, 'MAE',result['rgb_mean_abs_8bit'],'changes >10',result['above_10_8bit'])
for key in ('portrait_direct','face_sdf','world_indirect','world_reflection'):
    if not checks[key]['above_10_8bit']: raise RuntimeError('No visible response '+key)
