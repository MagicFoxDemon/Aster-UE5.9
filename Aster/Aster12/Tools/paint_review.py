#!/usr/bin/env python3
"""Generate a self-contained comparison UI beside the original UE PNGs.

    python paint_review.py Review/BloomPaint
    python paint_review.py Review/BloomPaint --verify

Folders Original, Before and After must contain the matched 16 UE stills
of the first release, preceding revision and current paint respectively.

No image operations touch the source PNGs. Both columns of each sheet
share a crop and a resampling kernel. No tone, brightness or hue changes.
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Normalized centers and magnification apply equally to the three takes.
SHOTS = [
    ("Warm","室内暖灯","正面偏 −12°","先看肩颈到上臂的过渡，再放大腰腹。切到第一版，比较肋弓、腰侧与肚脐的画法。",
     dict(face=(.50,.35,2.8),waist=(.50,.838,2.95),collar=(.50,.516,3.2),arm=(.355,.63,2.90),shoulder=(.604,.542,3.5))),
    ("Waist","腰腹近景","正午斜光 +18°","对照脐周的边缘和反光，留意正午大块投影里保留了多少结构。",
     dict(waist=(.50,.585,1.97),arm=(.254,.315,2.07),collar=(.492,.097,2.54))),
    ("Collar","锁骨近景","窗边 −29°","沿颈根看向肩头，比较领甲旁的亮边、腋下的折痕和上臂内侧的暖色。",
     dict(collar=(.517,.617,1.85),face=(.517,.344,1.75),arm=(.689,.737,2.12),shoulder=(.636,.679,2.3))),
    ("Arm","手臂近景","廊下斜阳 −37°","顺着上臂外缘看到肘部，观察亮点长短和内肘的柔和转折。",
     dict(arm=(.573,.544,1.76),waist=(.396,.85,2.42),face=(.40,.186,3.33),collar=(.431,.313,2.30),shoulder=(.499,.40,2.55))),
    ("Legs","腿部近景","正午 +27°","从腰带看到膝甲，比较两条腿的冷暖、宽亮面和关节附近的短转折。",
     dict(leg=(.480,.735,1.89),waist=(.49,.134,3.12))),
    ("Breeze","腿部迎光","低角度日光 −19°","看斜光怎样掠过膝甲上缘，对比大腿迎光面、内侧回色与小腿亮面。",
     dict(leg=(.502,.684,1.92))),
    ("LowSun","低角度日光","正面偏 −7°","同时观察脸、锁骨、肩峰和身上的受光，再检查亮暗交界内侧的细小变化。",
     dict(face=(.50,.34,2.87),waist=(.50,.816,2.8),collar=(.50,.494,2.84),arm=(.34,.603,2.66))),
    ("Wide","树影","正面偏 −9°","沿树影看上臂和腰侧，观察肤色变化能否在强光里保留下来。",
     dict(face=(.50,.325,3.15),waist=(.494,.763,3.18),collar=(.508,.471,3.40),arm=(.374,.574,3.08))),
    ("Noon","正午","正面","检查肩窝、肘尖和腰腹。正光下，形体细节应留在完整的明暗分区里。",
     dict(face=(.50,.36,2.8),waist=(.50,.837,3.08),collar=(.50,.52,3.15),arm=(.35,.658,2.90))),
    ("Side","正午侧光","侧面 +46°　转头 +19°","对照侧腹、肋弓和手臂的受光边缘，留意从锁骨到肩头的色彩连续性。",
     dict(face=(.49,.355,2.8),waist=(.49,.83,3.02),collar=(.505,.51,3.0),arm=(.368,.667,3.10))),
    ("Neck","窗边侧光","近景 −22°　转头 −16°","放大脸颈与肩部，观察下颌投影、领甲附近的肤色和肩峰高光。",
     dict(face=(.513,.635,1.8),collar=(.52,.892,2.8),arm=(.685,.918,3.35))),
    ("Halo","夕照逆光","侧面 +26°","在背光下看肋弓与腰侧。大暗面里的反光和暖色应保持克制。",
     dict(face=(.495,.34,2.95),waist=(.51,.806,3.15),collar=(.502,.490,3.50),arm=(.371,.616,3.02))),
    ("Neon","双色霓虹","正面","检查紫红暗面是否干净，亮斑是否只落在迎光一边。",
     dict(face=(.50,.36,2.8),waist=(.499,.847,2.95),collar=(.50,.526,3.22),arm=(.35,.63,2.85))),
    ("NeonSide","霓虹侧光","侧面 +43°","从斜侧比较手臂背光面的层次和锁骨内侧的反光。",
     dict(face=(.49,.415,2.6),waist=(.49,.915,3.50),collar=(.494,.584,3.06),arm=(.338,.786,2.67))),
    ("Moon","弱月光","侧面 −28°","检查阴影内部的色彩是否连贯，关节暖色和反光是否过亮。",
     dict(face=(.5,.335,2.95),waist=(.497,.790,3.14),collar=(.506,.486,3.30),arm=(.636,.546,2.97))),
    ("Full","月下全身","全身 +8°","先看全身的视觉重心，再对照腰部、腿部和膝甲边缘的亮度与色温。",
     dict(face=(.50,.235,4.75),waist=(.5,.462,4.96),collar=(.50,.318,4.86),arm=(.432,.37,4.53),leg=(.50,.707,3.5))),
]

# Each frame uses one crop, expressed as center x, center y, fraction of image height.
PANELS = {
    "Waist": ("腰腹与脐周", "#ffb899", [
        ("Waist",(.50,.589,.610),"肚脐与腰侧"),
        ("Warm",(.50,.84,.307),"腰腹中央的留白"),
        ("Wide",(.495,.760,.363),"树影下的亮面"),
        ("Neon",(.50,.848,.342),"霓虹里的暗面"),
    ]),
    "Collar": ("锁骨与肩腋", "#f2bea8", [
        ("Collar",(.557,.584,.654),"领口、肩头和腋下"),
        ("Arm",(.502,.42,.485),"肩峰与上臂内侧"),
        ("Warm",(.50,.494,.392),"下颌至肩峰"),
        ("Moon",(.50,.449,.425),"冷光下的颈肩"),
    ]),
    "Limbs": ("手臂与腿部", "#9addd5", [
        ("Arm",(.542,.55,.681),"上臂到肘部"),
        ("Breeze",(.507,.665,.556),"低角度暖光与亮点"),
        ("Legs",(.481,.681,.635),"大腿与膝甲"),
        ("Full",(.50,.682,.345),"月光下的腿部"),
    ]),
    "Highlights": ("身体肤色重绘", "#99e1db", [
        ("Collar",(.592,.638,.495),"锁骨与腋下"),
        ("Warm",(.50,.827,.323),"腰侧与肚脐"),
        ("Moon",(.502,.619,.677),"弱光中的身体明暗"),
    ]),
}


def records(folder):
    rows = []
    for name, title, angle, cue, focus in SHOTS:
        files = [f"{side}/{name}.png" for side in ("Original", "Before", "After")]
        sizes = []
        for path in files:
            with Image.open(folder / path) as img:
                if img.format != "PNG":
                    raise ValueError(f"Expected PNG: {path}")
                img.verify()
                sizes.append(img.size)
        if len(set(sizes)) != 1:
            raise ValueError(f"{name} has unmatched resolutions: {sizes}")
        for region,(cx,cy,zoom) in focus.items():
            assert 0 <= cx <= 1 and 0 <= cy <= 1 and 1 <= zoom <= 5,(name,region)
        rows.append(dict(key=name, title=title, angle=angle, cue=cue, focus=focus,
                         files=files, w=sizes[0][0], h=sizes[0][1]))
    return rows


def font(px, bold=False, latin=False):
    names = (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]) if latin else (
        ["msyhbd.ttc", "Dengb.ttf", "NotoSansCJK-Bold.ttc", "msyh.ttc"] if bold else
        ["msyh.ttc", "Deng.ttf", "NotoSansCJK-Regular.ttc"])
    for name in names:
        try:
            return ImageFont.truetype(name, px)
        except OSError:
            pass
    raise RuntimeError("Install Microsoft YaHei or Noto Sans CJK for the comparison sheets.")


def frame(image, wh, crop):
    cx, cy, height = crop
    w, h = image.size
    target = wh[0] / wh[1]
    sh = min(h * height, w / target)
    sw = target * sh
    x = min(w-sw, max(0, w*cx-sw*.5))
    y = min(h-sh, max(0, h*cy-sh*.5))
    return image.convert("RGB").resize(wh, Image.Resampling.LANCZOS, box=(x, y, x+sw, y+sh))


def plate(folder, rows, label, title, accent, shots):
    compact=label=="Highlights"
    cell = (730,380) if compact else (833,484)
    pad,gap = 25,10
    width=pad*2+gap+cell[0]*2
    start,cap,end = 132,57,48
    image=Image.new("RGB",(width,start+(cell[1]+cap)*len(shots)+end),"#111822")
    ink=ImageDraw.Draw(image)
    blue,mint,white="#aebfd6","#9ee8d9","#fffaf6"

    def write(x, y, val, face, fill=white, right=False):
        assert ink.textlength(val,font=face) <= (x if right else width-x),val
        ink.text((x,y),val,font=face,fill=fill,anchor="rm" if right else "lm")

    ink.rounded_rectangle((pad,22,pad+10,62), radius=5,fill=accent)
    write(pad+28,40,"Aster Bloom Skin",font(37,True,True))
    write(pad+363,41,"拉塞塔　/　"+title,font(29,True),accent)
    write(width-pad,42,"UE 5.9　 /　实机对照",font(22),blue,True)
    ink.line((pad,82,width-pad,82),fill="#324252",width=2)
    for i,(name,sub,col) in enumerate([("上一轮精修","02   /   BEFORE",blue),("本轮重绘","03   /   AFTER",mint)]):
        x=pad+i*(cell[0]+gap)
        write(x+3,106,name,font(25,True),col)
        write(x+cell[0]-3,106,sub,font(17,True,True),col,True)
    for i,(name,box,cue) in enumerate(shots):
        row=next(r for r in rows if r["key"]==name)
        y=start+(cap+cell[1])*i
        for j,file in enumerate(row["files"][1:]):
            with Image.open(folder/file) as raw:
                im=frame(raw,cell,box)
                image.paste(im,(pad+(cell[0]+gap)*j,y))
        cy=y+cell[1]+27
        write(pad,cy,f"{i+1:02}",font(23,True,True),accent)
        write(pad+52,cy,cue,font(24,True))
        write(width-pad,cy,row["title"]+"　/　"+row["angle"],font(22),blue,True)
    ink.line((pad,image.height-end,width-pad,image.height-end),fill="#324252",width=2)
    write(pad,image.height-24,"左右同步裁切　·　交互页可切换第一版与三版原图",font(19),blue)
    write(width-pad,image.height-24,"ASTER     /     BLOOM SKIN",font(18,True,True),blue,True)
    image.save(folder/(label+".jpg"),quality=96,subsampling=0,optimize=True)


HTML = r"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<title>Aster Bloom Skin　·　拉塞塔身体肤色重绘对照</title>
<style>
:root{
 color-scheme:dark;--bg:#0d121e;--back:#131c2c;--edge:#2f3c51;--text:#f6f7fc;
 --muted:#a7b8ce;--mint:#93ebdc;--peach:#ffc5b9;--g:clamp(10px,1.2vw,20px);
 background:var(--bg);color:var(--text);font:15px/1.55 "Segoe UI","Microsoft YaHei UI","Microsoft YaHei",sans-serif
}
*{box-sizing:border-box}
body{margin:auto;max-width:1740px;padding:0 clamp(14px,3.1vw,55px) 22px}
header,footer,.row,.modes,.controls,.group,.legend,.caption,.status,.nav{display:flex;align-items:center;gap:10px}
header,footer,.controls,.legend,.caption{justify-content:space-between}
header{border-bottom:1px solid var(--edge);padding:17px 0;gap:18px}
h1{font:650 clamp(21px,2vw,31px)/1.2 "Segoe UI",sans-serif;margin:0;letter-spacing:-.023em}
h1 i{color:var(--peach);font-style:normal}
.small,.legend,.caption small,footer,.step{font-size:13px;color:var(--muted)}
.hero{display:flex;align-items:center;gap:13px;flex:none}
.emblem{width:37px;aspect-ratio:1;border-radius:50%;background:linear-gradient(115deg,#fff0d6,#ffbaa6 47%,#ed836f 48%,#ed836f 53%,#bc7c98 54%,#aa9aca)}
.controls{padding:13px 0 7px;flex-wrap:wrap;row-gap:8px}
.baseline{display:flex;align-items:center;gap:7px}
.baseline .step{display:inline}
.baseline button{padding:5px 10px}
.baseline button[aria-pressed=true]{background:#b6c9ed;border-color:#b6c9ed;color:#101827}
.modes{flex-wrap:wrap}
.regions{justify-content:space-between;margin-bottom:9px;padding:3px 0;flex-wrap:wrap;row-gap:7px}
.regions .group{flex-wrap:wrap}
#ang{font-size:14px;color:#c0cfe2;letter-spacing:.03em}
.regions button{padding:4px 11px;font-size:14px}
.regions button[aria-pressed=true]{background:var(--peach);border-color:var(--peach);color:#311d29}
#cue{line-height:1.5}
@media(max-width:820px){header{flex-wrap:wrap}.row{flex-wrap:wrap}}

.group{gap:5px}
button,a,select{font:inherit;color:#deebfc}
button,select,.link{padding:6px 12px;background:transparent;border:1px solid var(--edge);border-radius:6px;cursor:pointer;transition:background-color .12s}
select{padding:6px 8px;width:min(250px,45vw);background:var(--back)}
a{color:#d2def1;text-underline-offset:4px;text-decoration-color:#677895}
.link{text-decoration:none;white-space:nowrap}
button:hover:not(:disabled),.link:hover,a:hover{background-color:#243249;color:white}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--mint);outline-offset:3px}
button:disabled{opacity:.38;cursor:default}
button[aria-pressed=true],button[aria-pressed=true]:hover{background:var(--mint);border-color:var(--mint);color:#081e24}
.modes{gap:0}
.modes button{border-radius:0}
.modes button+button{margin-left:-1px}
.modes button:first-child{border-radius:6px 0 0 6px}
.modes button:last-child{border-radius:0 6px 6px 0}
input{accent-color:var(--mint);cursor:pointer}
#zoom{width:clamp(72px,7vw,145px)}
#zval{width:3.4em;text-align:center;font:14px Consolas,monospace;color:var(--muted)}
#frame{
 --r:1.24;--side:2;max-width:min(100%,calc(var(--side)*var(--r)*59vh));margin:0 auto;
}
#stage{
 position:relative;display:grid;grid-template-columns:repeat(var(--side),minmax(0,1fr));gap:4px;background:#304255;
 border-radius:8px;overflow:hidden;user-select:none;isolation:isolate
}
.legend{padding:0 2px 7px}
.trio .legend{display:grid;grid-template-columns:repeat(3,1fr);text-align:center}
.trio #cut{display:none}
.trio .legend b{font-size:14px}
#legendO{color:#ffcfbc}
.legend b{font-size:14px;letter-spacing:.02em;font-weight:600}
#legendB{color:var(--muted)}#legendA{color:var(--mint)}
#cut{font:13px Consolas,monospace;color:var(--muted)}
#stage figure{position:relative;overflow:hidden;aspect-ratio:var(--r);background:#080b12;margin:0}
#stage img{
 position:absolute;max-width:none;display:block;pointer-events:none;
 width:100%;height:100%;object-fit:contain;user-select:none;-webkit-user-drag:none
}
#stage.drag{cursor:grab;touch-action:none}#stage.moving{cursor:grabbing}
#stage[data-mode=wipe] #panelA{position:absolute;inset:0;clip-path:inset(0 0 0 var(--p));aspect-ratio:auto}
#stage[data-mode=after] #panelB,#stage[data-mode=before] #panelA,[hidden]{display:none!important}
#split{position:absolute;top:0;bottom:0;left:var(--p);transform:translateX(-50%);width:40px;cursor:ew-resize;touch-action:none}
#split:before{content:"";position:absolute;top:0;bottom:0;width:2px;left:19px;background:white;box-shadow:0 0 6px #060b18cc}
#split:after{content:"‹  ›";position:absolute;left:2px;top:48%;color:white;font:700 22px/34px Arial;text-align:center;width:36px;height:36px;background:#122033e6;border:1px solid #ffffff95;border-radius:50%}
#split:focus-visible:after{outline:3px solid var(--mint)}
#loading{position:absolute;inset:0;display:grid;place-items:center;font-weight:600;background:#101b2ccc;z-index:3;padding:18px}
.caption{margin:12px 0 14px;gap:16px}
.caption p{margin:0;font-size:15px}
.status{font-size:14px;white-space:nowrap}
#counter{color:var(--peach);font:14px Consolas,monospace;white-space:nowrap}
.film{border-top:1px solid var(--edge);padding:14px 0 8px;display:flex;gap:8px;overflow-x:auto;scrollbar-width:thin;scrollbar-color:var(--edge) transparent}
.film button{
 text-align:left;min-width:106px;flex:1 0 0;overflow:hidden;padding:4px 4px 6px;
 border:1px solid transparent;font-size:13px;line-height:1.5;background:var(--back)
}
.film button[aria-current=true]{color:var(--mint);border-color:var(--mint);background:#1a333d}
.film img{width:100%;border-radius:3px;height:clamp(50px,8.5vh,98px);object-fit:cover;object-position:center 44%;background:#080c12;display:block;margin-bottom:5px}
.film span{display:block;padding-left:3px;text-overflow:ellipsis;overflow:hidden;white-space:nowrap}
.film i{font:12px Consolas,monospace;color:#9eb2c8;display:inline-block;padding-right:6px}
footer{margin-top:4px;padding-top:10px;gap:15px;line-height:1.8}
kbd{font-family:Consolas,monospace;font-size:12px;border:1px solid var(--edge);padding:1px 4px;border-radius:4px}
@media(max-width:1210px){.controls{gap:8px}.step{display:none}.caption{flex-wrap:wrap}.link{font-size:14px}.controls button,select{padding:5px 8px}}
@media(max-width:720px){
 header{flex-wrap:wrap;gap:10px;padding:14px 0}.hero{gap:10px}.emblem{width:30px}
 .row{gap:7px}.controls{justify-content:flex-start}.modes{order:2}.small{font-size:12px}
 .caption{gap:7px}.caption p{font-size:14px}footer{font-size:12px;display:block}
 .modes button{font-size:14px}.legend b{font-size:13px}#zoom{width:80px}
 #frame.paired{max-width:min(100%,calc(43vh*var(--r)))}
 #frame.trio{max-width:min(100%,calc(30vh*var(--r)))}
 #frame.trio .legend{gap:0}
 #frame.trio .legend b{font-size:12px}
 .legend{gap:4px}
 .status{gap:8px;flex-wrap:wrap;font-size:13px}
 .baseline{gap:4px}
 .modes button{padding-inline:7px}
 #frame.paired #stage{grid-template-columns:1fr}
 .film{padding-top:9px}#frame.paired .legend{font-size:11px}
}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
<header>
 <div class="hero"><div class="emblem"></div><div><h1>Aster <i>Bloom Skin</i></h1>
 <div class="small">拉塞塔　/　身体肤色重绘　·　UE 5.9 着甲实拍</div></div></div>
 <div class="row"><span class="step">对照拼板</span><a class="link" href="Highlights.jpg" target="_blank" rel="noopener">精选 ↗</a><a class="link" href="Collar.jpg" target="_blank" rel="noopener">肩颈 ↗</a><a class="link" href="Waist.jpg" target="_blank" rel="noopener">腰腹 ↗</a><a class="link" href="Limbs.jpg" target="_blank" rel="noopener">四肢 ↗</a></div>
</header>
<main>
<div class="controls">
 <div class="group" aria-label="选镜头">
 <button id="prev" title="上一个镜头" aria-label="上一个镜头">←</button>
 <select id="shots" aria-label="光照与角度"></select>
 <button id="next" title="下一个镜头" aria-label="下一个镜头">→</button></div>
 <div class="baseline" aria-label="切换基准"><span class="step">基准</span>
 <button data-ref="0">第一版</button><button data-ref="1">上一轮精修</button></div>
 <div class="modes" aria-label="比较方式">
 <button data-mode="pair">并排</button><button data-mode="wipe">分割线</button>
 <button data-mode="before">仅基准</button><button data-mode="after">仅重绘</button>
 <button data-mode="trio">三版同看</button></div>
 <div class="group" aria-label="观察区域">
 <button id="reset">全幅</button>
 <input id="zoom" type="range" aria-label="同步放大" min="100" max="500" step="5" value="100">
 <output id="zval" for="zoom">1.00×</output></div>
</div>
<div class="row regions"><div class="group" id="zones" aria-label="局部放大">
 <span class="step">定位</span>
 <button data-focus="waist" title="W · 腰腹">腰腹</button>
 <button data-focus="collar" title="C · 锁骨">锁骨</button>
 <button data-focus="shoulder" title="S · 肩腋">肩腋</button>
 <button data-focus="arm" title="A · 手臂">手臂</button>
 <button data-focus="leg" title="L · 腿部">腿部</button>
 <button data-focus="face" title="Z · 脸颈">脸颈</button>
</div><span id="ang"></span></div>
<div id="frame">
 <div class="legend"><b id="legendO" hidden>第一版</b><b id="legendB">上一轮精修</b><span id="cut"></span><b id="legendA">本轮重绘</b></div>
 <div id="stage" data-mode="pair" style="--p:50%">
 <figure id="panelO" hidden><img id="rawO" draggable="false" alt="第一版"></figure>
 <figure id="panelB"><img id="rawB" draggable="false" alt="上一轮精修"></figure>
 <figure id="panelA"><img id="rawA" draggable="false" alt="本轮重绘"></figure>
 <div id="split" role="slider" aria-label="分割线，左右移动对照基准与重绘" tabindex="0" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50" hidden></div>
 <div id="loading" role="status">载入实拍原图…</div>
 </div>
</div>
<div class="caption">
 <p id="cue" aria-live="polite"></p>
 <div class="status"><span id="counter"></span><span class="step">原图</span><a id="original" target="_blank" rel="noopener">第一版 ↗</a><a id="old" target="_blank" rel="noopener">上一轮 ↗</a><a id="new" target="_blank" rel="noopener">本轮 ↗</a></div>
</div>
<nav id="film" class="film" aria-label="全部镜头"></nav>
</main>
<footer>
 <span><kbd>←</kbd> <kbd>→</kbd> 镜头　 <kbd>1–5</kbd> 对照方式　 <kbd>B</kbd> 切换基准　 <kbd>W C S A L Z</kbd> 放大　 <kbd>0</kbd> 全幅</span>
 <span>双击放大局部，拖动可平移。当前部位未入镜时，自动转到对应的近景。</span>
</footer>
<script>
const shots=__DATA__;

const $=id=>document.getElementById(id), el=id=>document.createElement(id);
const stage=$("stage"),frame=$("frame"),split=$("split");
const narrow=matchMedia("(max-width:720px)");
const clip=(v,a,b)=>Math.min(b,Math.max(a,v)), n2=v=>String(v).padStart(2,"0");
const modes=["pair","wipe","before","after","trio"];
const versions=["第一版","上一轮精修","本轮重绘"];
const ids=["O","B","A"];
const refs=[...document.querySelectorAll("button[data-ref]")];
let baseline=1;
let pos=0, mode=narrow.matches?"wipe":"pair", preset="body", view=[.5,.5,1], percent=50, serial=0, gesture=null, scale=null;
const buttons=[];
const zones={waist:"腰腹",collar:"锁骨",shoulder:"肩腋",arm:"手臂",leg:"腿部",face:"脸颈"};
const zoneKey={w:"waist",c:"collar",s:"shoulder",a:"arm",l:"leg",z:"face"};
const jump={waist:"Waist",collar:"Collar",shoulder:"Collar",arm:"Arm",leg:"Legs",face:"Neck"};
const targets=[...document.querySelectorAll("button[data-focus]")];
function hashState(){
 const title="#"+shots[pos].key+(Object.hasOwn(zones,preset)?"/"+preset:"");
 try{history.replaceState(null,"",title);}catch(e){}
}
function setSplit(v){
 percent=clip(v,0,100);
 stage.style.setProperty("--p", percent+"%");
 split.setAttribute("aria-valuenow",Math.round(percent));
}
function project(){
 const row=shots[pos], aspect=row.w/row.h;
 const trio=mode==="trio", pair=mode==="pair", grid=pair||trio, center=grid&&preset!=="full";
 frame.classList.toggle("paired",grid);
 frame.classList.toggle("trio",trio);
 frame.style.setProperty("--r",center?Math.min(trio?1.04:1.24,aspect):aspect);
 frame.style.setProperty("--side",trio?3:pair?2:1);
 stage.dataset.mode=mode;
 const order=trio?[0,1,2]:mode==="after"?[2]:mode==="before"?[baseline]:[baseline,2];
 ids.forEach((suffix,i)=>{
   const hidden=!order.includes(i), legend=$("legend"+suffix);
   $("panel"+suffix).hidden=hidden;
   legend.hidden=hidden;
   const prefix=narrow.matches&&grid?(trio?["上","中","下"]:["上","下"])[order.indexOf(i)]:"";
   legend.textContent=(prefix?prefix+" · ":"")+(trio&&narrow.matches?["初版","上轮","重绘"][i]:versions[i]);
 });
 refs.forEach(b=>b.ariaPressed=String(!trio&&Number(b.dataset.ref)===baseline));
 const panel=$("panel"+ids[order[0]]);
 const vw=panel.clientWidth, vh=panel.clientHeight;
 if(!vw||!vh)return;
 const zoom=view[2], h=Math.max(vw/aspect,vh)*zoom,w=h*aspect;
 const x=clip(vw/2-view[0]*w,vw-w,0), y=clip(vh/2-view[1]*h,vh-h,0);
 scale={w,h,x,y,vw,vh};
 for(const node of ids.map(id=>$("raw"+id))){
  Object.assign(node.style,{width:w+"px",height:h+"px",left:x+"px",top:y+"px"});
 }
 const moveable=w>vw+.5 || h>vh+.5;
 stage.classList.toggle("drag",moveable);
 split.hidden=mode!=="wipe";
 $("cut").textContent=(Object.hasOwn(zones,preset)?zones[preset]:zoom>1?"局部":center?"同步裁切":"全幅")+(narrow.matches?"":"   /   "+row.w+" × "+row.h);
 for(const b of targets){
   const target=b.dataset.focus;
   b.ariaPressed=String(preset===target);
   b.textContent=zones[target]+(row.focus[target]?"":" ↗");
 }
 $("reset").ariaPressed=String(preset==="full");
 $("zoom").value=Math.round(zoom*100);
 $("zval").textContent=zoom.toFixed(2)+"×";
 document.querySelectorAll("button[data-mode]").forEach(b=>b.ariaPressed=String(b.dataset.mode===mode));
}
function focusView(type){
 preset=type;
 if(Object.hasOwn(zones,type)&&!shots[pos].focus[type]){
   selectShot(shots.findIndex(s=>s.key===jump[type]));return;
 }
 view=Object.hasOwn(zones,type)?[...shots[pos].focus[type]]:[.5,.5,1];
 hashState();project();
}
function chooseMode(next){
 mode=next;
 if(mode==="wipe"&&(percent<1||percent>99))setSplit(50);
 project();
}
function chooseRef(n){
 baseline=n;
 chooseMode(mode==="trio"||mode==="after"?"pair":mode);
}
function selectShot(value){
 pos=(value+shots.length)%shots.length;
 const row=shots[pos], n=++serial;
 $("shots").selectedIndex=pos;
 $("cue").textContent=row.cue;
 $("ang").textContent=row.title+"　·　"+row.angle;
 $("counter").textContent=n2(pos+1)+" / "+n2(shots.length);
 $("original").href=row.files[0];$("old").href=row.files[1];$("new").href=row.files[2];
 buttons.forEach((b,i)=>b.setAttribute("aria-current",String(i===pos)));
 const rail=$("film"),box=buttons[pos].getBoundingClientRect(),limit=rail.getBoundingClientRect();
 if(box.right>limit.right||box.left<limit.left)rail.scrollLeft+=box.left-limit.left-(limit.width-box.width)*.5;
 const pending=$("loading");pending.textContent="载入实拍原图…";pending.hidden=false;
 if(Object.hasOwn(zones,preset))focusView(row.focus[preset]?preset:"body");else project();
 const swap=row.files.map((src,i)=>{
  const image=new Image(); image.draggable=false;
  image.id="raw"+ids[i];
  image.alt=row.title+" · "+row.angle+" · "+versions[i];
  image.src=src;
  return image;
 });
 Promise.all(swap.map(img=>img.decode())).then(()=>{
   if(n!==serial)return;
   swap.forEach(img=>$(img.id).replaceWith(img));
   project();pending.hidden=true;
 }).catch(()=>{if(n===serial)pending.textContent="载入失败，请核对网页旁的 Original、Before 和 After 原图目录。"});
 hashState();
}
shots.forEach((s,i)=>{
 const label=s.title+" · "+s.angle;
 $("shots").add(new Option(n2(i+1)+"　"+label,i));
 const b=el("button"),image=el("img"),text=el("span"),number=el("i");
 b.title=label;b.ariaLabel=label;image.src=s.files[2];image.loading="lazy";image.alt="";
 number.textContent=n2(i+1);text.append(number,s.title);
 b.append(image,text);buttons.push(b);$("film").append(b);b.onclick=()=>selectShot(i);
});
$("shots").onchange=e=>selectShot(e.target.selectedIndex);
$("prev").onclick=()=>selectShot(pos-1);$("next").onclick=()=>selectShot(pos+1);
document.querySelectorAll("button[data-mode]").forEach(b=>b.onclick=()=>chooseMode(b.dataset.mode));
refs.forEach(b=>b.onclick=()=>chooseRef(Number(b.dataset.ref)));
targets.forEach(b=>b.onclick=()=>focusView(preset===b.dataset.focus?"body":b.dataset.focus));
$("reset").onclick=()=>focusView(preset==="full"?"body":"full");
$("zoom").oninput=e=>{view[2]=Number(e.target.value)/100;preset="manual";hashState();project();};
stage.ondblclick=e=>{
 if(e.target===split || !scale)return;
 if(view[2]>1.05){focusView("body");return;}
 const rect=(e.target.closest("figure")||$("panel"+ids[baseline])).getBoundingClientRect();
 view=[clip((e.clientX-rect.left-scale.x)/scale.w,0,1),clip((e.clientY-rect.top-scale.y)/scale.h,0,1),2.5];
 preset="manual";hashState();project();
};
function moveSplit(e){
 const box=stage.getBoundingClientRect();
 setSplit((e.clientX-box.left)*100/box.width);
}
stage.addEventListener("pointerdown",e=>{
 if(!e.isPrimary||e.button!==0||!scale)return;
 const dragCut=mode==="wipe"&&(e.target===split||!stage.classList.contains("drag"));
 if(!dragCut&&!stage.classList.contains("drag"))return;
 if(dragCut)moveSplit(e);
 gesture={dragCut,id:e.pointerId,dx:e.clientX,dy:e.clientY,start:scale};
 stage.setPointerCapture(e.pointerId);
 stage.classList.toggle("moving",!dragCut);
});
stage.addEventListener("pointermove",e=>{
 if(!gesture||e.pointerId!==gesture.id)return;
 if(gesture.dragCut){moveSplit(e);return;}
 const {w,h,x,y,vw,vh}=gesture.start;
 const left=clip(x+e.clientX-gesture.dx,vw-w,0),top=clip(y+e.clientY-gesture.dy,vh-h,0);
 view=[(vw/2-left)/w,(vh/2-top)/h,view[2]];
 preset="manual";hashState();project();
});
function clear(){gesture=null;stage.classList.remove("moving");}
for(const type of ["lostpointercapture","pointerup","pointercancel"])stage.addEventListener(type,clear);
document.onkeydown=e=>{
 if(e.ctrlKey||e.altKey||e.metaKey)return;
 if(["INPUT","SELECT"].includes(e.target.tagName))return;
 const key=e.key;
 if(e.target===split&&key.startsWith("Arrow")){
  e.preventDefault();setSplit(percent+(key==="ArrowRight"||key==="ArrowUp"?2:-2));return;
 }
 if(key==="ArrowRight"||key==="ArrowLeft"){e.preventDefault();selectShot(pos+(key==="ArrowRight"?1:-1));}
 else if(["1","2","3","4","5"].includes(key))chooseMode(modes[Number(key)-1]);
 else if(key.toLowerCase()==="b")chooseRef(1-baseline);
 else if(key==="0")focusView("full");
 else if(zoneKey[key.toLowerCase()])focusView(zoneKey[key.toLowerCase()]);
};
window.addEventListener("resize",project);
new ResizeObserver(project).observe(stage);
const [shotSlug,region]=location.hash.slice(1).split("/");
if(Object.hasOwn(zones,region))preset=region;
selectShot(Math.max(0,shots.findIndex(s=>s.key===shotSlug)));
</script>
</html>
"""


def main():
    arg=argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg.add_argument("folder", type=Path)
    arg.add_argument("--verify", action="store_true", help="Check PNG pairs, HTML and JPEGs without writing.")
    args=arg.parse_args()
    rows=records(args.folder)
    doc=HTML.replace("__DATA__",json.dumps(rows,ensure_ascii=False,separators=(",",":")))
    page=args.folder/"index.html"
    if args.verify:
        if page.read_text("utf-8")!=doc:
            raise RuntimeError("index.html is out of date")
        for key in PANELS:
            with Image.open(args.folder/(key+".jpg")) as sheet:
                if sheet.format!="JPEG":
                    raise RuntimeError("Invalid contact sheet")
                sheet.verify()
    else:
        for key,(title,accent,shots) in PANELS.items():
            plate(args.folder,rows,key,title,accent,shots)
        page.write_text(doc,encoding="utf-8")
    print("Verified" if args.verify else "Built",len(rows),"sets of three at",page)


if __name__=="__main__":
    main()
