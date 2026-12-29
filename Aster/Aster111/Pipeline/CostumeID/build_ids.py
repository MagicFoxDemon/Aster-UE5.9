"""Build discrete 8-bit ID data from Laseta chart metadata; no colour sampling.
Python 3.10+, NumPy & Pillow. See README.md for the UV verification procedure.
"""
from pathlib import Path
from collections import Counter
import argparse,csv,json
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PAINT = Path("C:/Drives/3DArt/三维美术资产/角色模型/拉塞塔/龙翼直尾精修版/Paint")
RES = {"LA_Breastplate":2048, "LA_Pauldron":2048, "LA_Trim":1024,
       "LA_Pleats":4096, "LL_Gauntlet_Boot":4096, "LS_Lining":2048}
LABELS = ["unused","blue steel","polished silver","brown leather","cloth","amber","gold","dark sole"]
N=1024
def identify(group,name):
    if group=="LS_Lining": return 4
    if group=="LA_Breastplate":
        return 1 if name in ("银胸甲与背板","立领护颈") else 2
    if group=="LA_Pauldron":
        return 1 if name in ("右肩主甲","臂侧下层护片") or "铰轴" in name else 2
    if group=="LA_Trim":
        if name=="琥珀主石": return 5
        if name=="后颈连接钉": return 6
        if "银扣" in name or "铆钉" in name or name=="胸针托座":return 2
        if name.startswith("扣眼"):return 7
        return 3
    if group=="LA_Pleats":
        if "裙" in name:return 4
        if "胯侧银甲" in name:return 1
        if any(s in name for s in ("银钉","扣钉","银腰扣")):return 2
        return 3
    if group=="LL_Gauntlet_Boot":
        if name in ("鞋底与沿条","叠跟"):return 7
        if name in ("银色护臂","折棱护膝","靴口银护片") or "膝甲关节" in name:return 1
        if any(s in name for s in ("镶钉","银钉","铆钉","扣框","扣舌","鞋眼","银包边","银衬","葉纹","扣针")):return 2
        return 3
    raise ValueError(group)

def read_charts(folder):
    rects={k:[] for k in RES}
    for csvname in ("Armor_Index.csv","Lower_Index.csv"):
        with (folder/csvname).open(encoding="utf-8-sig",newline="") as f:
            reader=csv.reader(f);next(reader)
            for a,b,*r in reader:
                rects[a].append([b,identify(a,b),*map(int,r)])
    # CSV tables cover armour, gauntlets, skirt and boots. The glove and lining
    # UV0 charts are from the evaluated Laseta.blend geometry.
    rects["LL_Gauntlet_Boot"].append(["左右共用手套",3,2408,1876,4015,3403])
    rects["LS_Lining"].append(["共用里布",4,8,388,2040,1330])
    return rects

def build(key,rects,folder):
    length=RES[key]; scale=N/length
    a=(np.arange(N,dtype=np.float32)+.5)/scale
    nearest=np.full((N,N),np.inf,dtype=np.float32)
    values=np.zeros((N,N),dtype=np.uint8)
    margin=N
    for i,(name,ident,l,t,r,b) in enumerate(rects):
        assert 0<=l<r<=length and 0<=t<b<=length and 1<=ident<=7
        for other,c,x0,y0,x1,y1 in rects[:i]:
            if c==ident:continue
            gap=np.hypot(max(l-x1,x0-r,0),max(t-y1,y0-b,0))*scale
            assert gap>1.42,(key,name,other,gap)
            margin=min(margin,gap/2)
        dx=(a-a.clip(l,r))**2
        dy=(a-a.clip(t,b))**2
        d2=dx[None,:]+dy[:,None]
        take=d2<nearest
        values[take]=32*ident
        np.minimum(nearest,d2,out=nearest)
    assert np.all((values>0)&(values%32==0))
    for name,k,l,t,r,b in rects:
        assert np.all(values[int(t*scale):int(b*scale)+1,int(l*scale):int(r*scale)+1]==k*32),(key,name)
    png=folder/(key+"ID.png")
    Image.fromarray(values).save(png,compress_level=9)
    with Image.open(png) as chk:
        assert chk.mode=="L" and chk.size==(N,N) and np.array_equal(np.array(chk),values)
    return {"source_size":length,"min_padding_px":None if margin==N else round(float(margin),3),
            "id_counts":dict(sorted(Counter(row[1] for row in rects).items())),
            "charts":rects}

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--paint",type=Path,default=PAINT)
    cli.add_argument("--out",type=Path,default=HERE)
    args=cli.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    rects=read_charts(args.paint)
    atlas={k:build(k,parts,args.out) for k,parts in rects.items()}
    (args.out/"charts.json").write_text(json.dumps({"resolution":N,"scale":32,"labels":LABELS,"atlases":atlas},ensure_ascii=False,indent=2),encoding="utf-8")
    for k,v in atlas.items():print(k,v["id_counts"],v["min_padding_px"])
