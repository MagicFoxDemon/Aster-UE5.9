#!/usr/bin/env python3
"""Build a local comparison page from matched Laseta captures.

    python bloom_review.py Review/Bloom
    python bloom_review.py Review/Bloom --verify

The page always reads the supplied PNGs. Only the three labelled contact sheets
are resampled. Nothing is written under Before/ or After/.
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# name, label, angle, attention cue, face/neck crop (x, y, magnification)
SHOTS = [
    ("Wide", "树影", "正面偏 −9°", "看树影经过手臂和腰侧时，亮面能否保留肤色，暗面能否连成一块。", (.50, .325, 3.15)),
    ("Noon", "正午", "正面", "对照肩峰、上臂与腰腹的亮部，检查最亮的地方还剩多少色彩。", (.50, .36, 2.8)),
    ("Side", "正午侧光", "侧面 +46°　转头 +19°", "沿下颌看到颈侧和肩头，检查转头时的明暗边缘与皮肤光泽。", (.49, .355, 2.8)),
    ("Neck", "窗边侧光", "近景 −22°　转头 −16°", "放大下巴和颈部交界，观察肤色、投影轮廓与衣领附近的过渡。", (.513, .635, 1.8)),
    ("Halo", "夕照逆光", "侧面 +26°", "对照背光侧的冷暖变化，注意受光轮廓和锁骨的反光。", (.495, .34, 2.95)),
    ("Warm", "室内暖灯", "正面偏 −12°", "观察暖灯下的皮肤底色，比较脸颊、颈侧与手臂的明暗关系。", (.50, .35, 2.8)),
    ("Neon", "双色霓虹", "正面", "从下颌沿着颈部看到肩头，检查冷暖分色与窄暖边的位置。", (.50, .36, 2.8)),
    ("NeonSide", "双色霓虹", "侧面 +43°", "从斜侧角度比较亮斑位置、皮肤反光和手臂背光侧的色彩。", (.49, .415, 2.6)),
    ("Moon", "弱月光", "侧面 −28°", "在微弱的冷光下检查脸颈衔接、肩头和关节的局部暖色。", (.5, .335, 2.95)),
    ("Full", "月下全身", "全身 +8°", "先看脸与身体的视觉重心，再对照腰腹、大腿和膝盖的明度。", (.50, .235, 4.75)),
]
PANELS = {
    "Day": ("日光与窗边侧光", ["Wide", "Side", "Neck"]),
    "Night": ("室内暖灯与夜色", ["Warm", "Neon", "Moon"]),
    "Neck": ("脸颈与肩部衔接", ["Neck", "Warm", "NeonSide"]),
}
NECK_CROPS = {
    "Neck": (.514, .702, .424), "Warm": (.50, .38, .248),
    "NeonSide": (.485, .45, .265),
}
# The same crop rectangle is used for both images of each shot.
# Values are x, y and the visible fraction of the image height.
PLATE_CROPS = {
    "Wide": (.5, .52, .955), "Side": (.50, .48, .94),
    "Neck": (.5, .59, .81), "Warm": (.50, .52, .965),
    "Neon": (.50, .52, .965), "Moon": (.5, .52, .965),
}


def records(folder):
    rows = []
    for name, title, angle, cue, face in SHOTS:
        files = [f"{side}/{name}.png" for side in ("Before", "After")]
        sizes = []
        for path in files:
            with Image.open(folder / path) as img:
                if img.format != "PNG":
                    raise ValueError(f"Expected PNG: {path}")
                img.verify()
                sizes.append(img.size)
        if sizes[0] != sizes[1]:
            raise ValueError(f"{name} has unmatched resolutions: {sizes}")
        rows.append(dict(key=name, title=title, angle=angle, cue=cue, face=face,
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


def plate(folder, rows, label, title, names):
    pad, gap = 34, 8
    cell = (870, 604)
    width = pad*2 + gap + cell[0]*2
    start, cap, end = 146, 61, 50
    image = Image.new("RGB", (width, start+(cell[1]+cap)*len(names)+end), "#101521")
    ink = ImageDraw.Draw(image)
    pale, blue, mint, white = "#ffc5b9", "#adc0d7", "#93ebdc", "#f5f6ff"
    accent = pale if label == "Day" else mint

    def write(x, y, val, face, fill=white, right=False):
        ink.text((x, y), val, fill=fill, font=face, anchor="rm" if right else "lm")

    ink.rounded_rectangle((pad, 25, pad+12, 69), radius=6, fill=accent)
    write(pad+32, 45, "Aster Bloom Skin", font(43, True, True))
    write(pad+430, 49, "拉塞塔　/　"+title, font(31, True))
    write(width-pad, 49, "UE 5.9   /   实机对照", font(24), blue, True)
    ink.line((pad, 88, width-pad, 88), fill="#314054", width=2)
    for i, (name, subtitle, col) in enumerate([("原版", "BEFORE", blue), ("Bloom Skin", "AFTER", mint)]):
        x = pad+i*(cell[0]+gap)
        write(x+3, 115, name, font(30, True), col)
        write(x+cell[0]-3, 116, subtitle, font(21, True, True), col, True)
    for i, name in enumerate(names):
        row = next(r for r in rows if r["key"] == name)
        y = start + (cap + cell[1])*i
        for j, file in enumerate(row["files"]):
            with Image.open(folder / file) as raw:
                im = frame(raw, cell, (NECK_CROPS if label == "Neck" else PLATE_CROPS)[name])
                image.paste(im, (pad+(cell[0]+gap)*j, y))
        cy = y+cell[1]+28
        write(pad, cy, f"{i+1:02}", font(26, True, True), accent)
        write(pad+60, cy, row["title"], font(26, True))
        write(width-pad, cy, row["angle"], font(25), blue, True)
    ink.line((pad, image.height-end, width-pad, image.height-end), fill="#314054", width=2)
    write(pad, image.height-25, "左右采用相同裁切，完整画幅见交互页。", font(20), blue)
    write(width-pad, image.height-25, "ASTER    /    BLOOM SKIN", font(19, True, True), blue, True)
    image.save(folder / (label+".jpg"), quality=96, subsampling=0, optimize=True)

HTML = r"""<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<title>Aster Bloom Skin　·　拉塞塔身体肤色实机对照</title>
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
.controls{padding:14px 0 12px;flex-wrap:wrap}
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
 --r:1.24;--side:2;max-width:min(100%,calc(var(--side)*var(--r)*62vh));margin:0 auto;
}
#stage{
 position:relative;display:grid;grid-template-columns:repeat(var(--side),minmax(0,1fr));gap:4px;background:#304255;
 border-radius:8px;overflow:hidden;user-select:none;isolation:isolate
}
.legend{padding:0 2px 7px}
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
kbd{font:12px inherit;border:1px solid var(--edge);padding:1px 4px;border-radius:4px}
@media(max-width:1040px){.controls{gap:8px}.step{display:none}.caption{flex-wrap:wrap}.link{font-size:14px}.controls button,select{padding:5px 8px}}
@media(max-width:720px){
 header{flex-wrap:wrap;gap:10px;padding:14px 0}.hero{gap:10px}.emblem{width:30px}
 .row{gap:7px}.controls{justify-content:flex-start}.modes{order:2}.small{font-size:12px}
 .caption{gap:7px}.caption p{font-size:14px}footer{font-size:12px;display:block}
 .modes button{font-size:14px}.legend b{font-size:13px}#zoom{width:80px}
 #frame.paired{max-width:min(100%,calc(43vh*var(--r)))}
 #frame.paired #stage{grid-template-columns:1fr}
 .film{padding-top:9px}#frame.paired .legend{font-size:11px}
}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
<header>
 <div class="hero"><div class="emblem"></div><div><h1>Aster <i>Bloom Skin</i></h1>
 <div class="small">拉塞塔　/　身体肤色与脸颈衔接　·　UE 5.9 实机</div></div></div>
 <div class="row"><span class="step">对照拼板</span><a class="link" href="Day.jpg" target="_blank" rel="noopener">日光 ↗</a><a class="link" href="Night.jpg" target="_blank" rel="noopener">暖灯与夜色 ↗</a><a class="link" href="Neck.jpg" target="_blank" rel="noopener">脸颈近景 ↗</a></div>
</header>
<main>
<div class="controls">
 <div class="group" aria-label="选镜头">
 <button id="prev" title="上一个镜头" aria-label="上一个镜头">←</button>
 <select id="shots" aria-label="光照与角度"></select>
 <button id="next" title="下一个镜头" aria-label="下一个镜头">→</button></div>
 <div class="modes" aria-label="比较方式">
 <button data-mode="pair">并排</button><button data-mode="wipe">拖动对照</button>
 <button data-mode="before">原版</button><button data-mode="after">精修</button></div>
 <div class="group" aria-label="观察区域">
 <button id="focus">脸颈</button><button id="reset">全幅</button>
 <input id="zoom" type="range" aria-label="同步放大" min="100" max="500" step="5" value="100">
 <output id="zval" for="zoom">1.00×</output></div>
</div>
<div id="frame">
 <div class="legend"><b id="legendB">原版</b><span id="cut"></span><b id="legendA">Bloom Skin</b></div>
 <div id="stage" data-mode="pair" style="--p:50%">
 <figure id="panelB"><img id="rawB" draggable="false" alt="原版"></figure>
 <figure id="panelA"><img id="rawA" draggable="false" alt="精修"></figure>
 <div id="split" role="slider" aria-label="分割线，左右移动对照原版与精修" tabindex="0" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50" hidden></div>
 <div id="loading" role="status">载入实拍原图…</div>
 </div>
</div>
<div class="caption">
 <p id="cue" aria-live="polite"></p>
 <div class="status"><span id="counter"></span><a id="old" target="_blank" rel="noopener">原版 PNG ↗</a><a id="new" target="_blank" rel="noopener">精修 PNG ↗</a></div>
</div>
<nav id="film" class="film" aria-label="全部镜头"></nav>
</main>
<footer>
 <span><kbd>←</kbd> <kbd>→</kbd> 切换镜头　 <kbd>1–4</kbd> 对照方式　 <kbd>Z</kbd> 脸颈　 <kbd>0</kbd> 全幅</span>
 <span>两侧同步缩放，拖动画面可移动观察区域。双击切换脸颈与全幅。</span>
</footer>
<script>
const shots=__DATA__;

const $=id=>document.getElementById(id), el=id=>document.createElement(id);
const stage=$("stage"),frame=$("frame"),split=$("split");
const narrow=matchMedia("(max-width:720px)");
const clip=(v,a,b)=>Math.min(b,Math.max(a,v)), n2=v=>String(v).padStart(2,"0");
const modes=["pair","wipe","before","after"];
let pos=0, mode=narrow.matches?"wipe":"pair", preset="body", view=[.5,.5,1], percent=50, serial=0, gesture=null, scale=null;
const buttons=[];
function setSplit(v){
 percent=clip(v,0,100);
 stage.style.setProperty("--p", percent+"%");
 split.setAttribute("aria-valuenow",Math.round(percent));
}
function project(){
 const row=shots[pos], aspect=row.w/row.h;
 const pair=mode==="pair", center=pair&&preset!=="full";
 frame.classList.toggle("paired",pair);
 frame.style.setProperty("--r",center?Math.min(1.24,aspect):aspect);
 frame.style.setProperty("--side",pair?2:1);
 stage.dataset.mode=mode;
 const panel=mode==="after"?$("panelA"):$("panelB");
 const vw=panel.clientWidth, vh=panel.clientHeight;
 if(!vw||!vh)return;
 const zoom=view[2], h=Math.max(vw/aspect,vh)*zoom,w=h*aspect;
 const x=clip(vw/2-view[0]*w,vw-w,0), y=clip(vh/2-view[1]*h,vh-h,0);
 scale={w,h,x,y,vw,vh};
 for(const node of [$("rawA"),$("rawB")]){
  Object.assign(node.style,{width:w+"px",height:h+"px",left:x+"px",top:y+"px"});
 }
 const moveable=w>vw+.5 || h>vh+.5;
 stage.classList.toggle("drag",moveable);
 split.hidden=mode!=="wipe";
 $("legendA").hidden=mode==="before";$("legendB").hidden=mode==="after";
 $("legendB").textContent=pair&&narrow.matches?"上 · 原版":"原版";
 $("legendA").textContent=pair&&narrow.matches?"下 · Bloom Skin":"Bloom Skin";
 $("cut").textContent=(preset==="face"?"脸颈局部":center?"同步裁切":zoom>1?"同步放大":"完整画面")+"   /   "+row.w+" × "+row.h;
 $("focus").ariaPressed=String(preset==="face");
 $("reset").ariaPressed=String(preset==="full");
 $("zoom").value=Math.round(zoom*100);
 $("zval").textContent=zoom.toFixed(2)+"×";
 document.querySelectorAll("button[data-mode]").forEach(b=>b.ariaPressed=String(b.dataset.mode===mode));
}
function focusView(type){
 preset=type;
 view=type==="face"?[...shots[pos].face]:[.5,.5,1];
 project();
}
function chooseMode(next){
 mode=next;
 if(mode==="wipe"&&(percent<1||percent>99))setSplit(50);
 project();
}
function selectShot(value){
 pos=(value+shots.length)%shots.length;
 const row=shots[pos], n=++serial;
 $("shots").selectedIndex=pos;
 $("cue").textContent=row.cue;
 $("counter").textContent=n2(pos+1)+" / "+n2(shots.length);
 $("old").href=row.files[0];$("new").href=row.files[1];
 buttons.forEach((b,i)=>b.setAttribute("aria-current",String(i===pos)));
 const rail=$("film"),box=buttons[pos].getBoundingClientRect(),limit=rail.getBoundingClientRect();
 if(box.right>limit.right||box.left<limit.left)rail.scrollLeft+=box.left-limit.left-(limit.width-box.width)*.5;
 const pending=$("loading");pending.textContent="载入实拍原图…";pending.hidden=false;
 if(preset==="face")focusView("face");else project();
 const swap=row.files.map((src,i)=>{
  const image=new Image(); image.draggable=false;
  image.id=i?"rawA":"rawB";
  image.alt=row.title+" · "+row.angle+" · "+(i?"Bloom Skin":"原版");
  image.src=src;
  return image;
 });
 Promise.all(swap.map(img=>img.decode())).then(()=>{
   if(n!==serial)return;
   swap.forEach(img=>$(img.id).replaceWith(img));
   project();pending.hidden=true;
 }).catch(()=>{if(n===serial)pending.textContent="加载失败，请将 Before 和 After 两个原图目录放在网页旁边。"});
 try{history.replaceState(null,"","#"+row.key);}catch(e){}
}
shots.forEach((s,i)=>{
 const label=s.title+" · "+s.angle;
 $("shots").add(new Option(n2(i+1)+"　"+label,i));
 const b=el("button"),image=el("img"),text=el("span"),number=el("i");
 b.title=label;b.ariaLabel=label;image.src=s.files[1];image.loading="lazy";image.alt="";
 number.textContent=n2(i+1);text.append(number,s.title+(s.key==="NeonSide"?" · 侧":""));
 b.append(image,text);buttons.push(b);$("film").append(b);b.onclick=()=>selectShot(i);
});
$("shots").onchange=e=>selectShot(e.target.selectedIndex);
$("prev").onclick=()=>selectShot(pos-1);$("next").onclick=()=>selectShot(pos+1);
document.querySelectorAll("button[data-mode]").forEach(b=>b.onclick=()=>chooseMode(b.dataset.mode));
$("focus").onclick=()=>focusView(preset==="face"?"body":"face");
$("reset").onclick=()=>focusView(preset==="full"?"body":"full");
$("zoom").oninput=e=>{view[2]=Number(e.target.value)/100;preset="manual";project();};
stage.ondblclick=e=>{if(e.target!==split)focusView(preset==="face"?"full":"face");};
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
 preset="manual";project();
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
 else if(["1","2","3","4"].includes(key))chooseMode(modes[Number(key)-1]);
 else if(key==="0")focusView("full");
 else if(key.toLowerCase()==="z")$("focus").click();
};
window.addEventListener("resize",project);
new ResizeObserver(project).observe(stage);
selectShot(Math.max(0,shots.findIndex(s=>s.key===location.hash.slice(1))));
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
        for key,(title,names) in PANELS.items():
            plate(args.folder,rows,key,title,names)
        page.write_text(doc,encoding="utf-8")
    print("Verified" if args.verify else "Built",len(rows),"pairs at",page)


if __name__=="__main__":
    main()
