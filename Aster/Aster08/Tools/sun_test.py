"""Keep a 12-orientation, three-state VSM light study from the development captures."""
from PIL import Image
import numpy as np
from pathlib import Path
import json,shutil,hashlib
root=Path(__file__).resolve().parents[1]
inp=root/'Aster/Saved/TailProbe'
out=root/'Review/Light'
out.mkdir(exist_ok=True)
record=[]
for i,(e,a) in enumerate([[9,-90],[20,-90],[31,-90],[44,-90],[56,-90],[23,-112],[23,-63],[17,-145],[31,-54],[20,90],[44,86],[25,59]]):
    rec={'camera':-91 if i<9 else 86,'elevation':e,'yaw':a}
    cx=1760 if i<9 else 800
    cy=456
    for key in ('Off','Sun','Free'):
        path=inp/(key+str(i)+'.png')
        dest=out/path.name
        if not dest.exists():shutil.copy2(path,dest)
        sha=hashlib.sha256(dest.read_bytes()).hexdigest()
        assert sha==hashlib.sha256(path.read_bytes()).hexdigest()
        with Image.open(dest) as im:
            assert im.size==(2560,1440)
            patch=np.asarray(im.crop((cx-10,cy-10,cx+11,cy+11)).convert('RGB'))
        rec[key]={'file':dest.name,'sha256':sha,'center':[cx,cy],'mean21':patch.mean(axis=(0,1)).round(2).tolist()}
    print(i,e,a,[rec[k]['mean21'] for k in ('Off','Sun','Free')])
    record.append(rec)
(out/'readings.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
