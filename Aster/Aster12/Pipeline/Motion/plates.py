"""Make a same-frame lighting matrix and keep a few ungraded source frames."""
import sys,shutil
from pathlib import Path
from PIL import Image, ImageDraw
from motion_encode import LIGHTS, NAMES, COLORS, font, icon, BG, INK, MUTED, TEAL
root,output=map(Path,sys.argv[1:3])
beats=[(38,'重心转移'),(108,'挥手'),(179,'双臂伸展'),(289,'交臂'),(367,'转体侧弯'),(438,'下蹲'),(526,'行走'),(600,'跑动'),(642,'急停')]
def make(rows,name,side=480):
    header=78
    label=54
    gap=4
    width=5*side
    height=header+len(rows)*(label+side)
    sheet=Image.new("RGB",(width,height),BG)
    draw=ImageDraw.Draw(sheet)
    f=font(30);fs=font(27);mono=font(25,"mono")
    for j,title in enumerate(NAMES):
        x=j*side+side//2
        left=round(x-(draw.textlength(title,font=f)+67)/2)
        sheet.paste(icon(j),(left,12))
        draw.text((left+66,38),title,font=f,anchor="lm",fill=INK)
        draw.rectangle((j*side+2,header-4,(j+1)*side-3,header-1),fill=COLORS[j])
    for i,(n,title) in enumerate(rows):
        top=header+i*(label+side)
        draw.text((30,top+label//2),title,font=fs,anchor="lm",fill=INK)
        draw.text((204,top+label//2+1),f'{n/30:05.2f} s    /    F {n:03}',font=mono,anchor="lm",fill=TEAL)
        draw.text((width-26,top+label//2+1),'ASTER    /    LASETA      ·      UE 5.9',font=mono,anchor="rm",fill=MUTED)
        for j,shot in enumerate(LIGHTS):
            source=root/shot/f'{n:04}.png'
            with Image.open(source) as im:
                im=im.convert("RGB")
                sz=side-gap
                tile=im.resize((sz,sz),Image.Resampling.LANCZOS,box=(420,0,1500,1080))
            sheet.paste(tile,(j*side+gap//2,top+label))
    sheet.save(output/(name+'.jpg'),quality=96,subsampling=0,optimize=True)
make(beats,'Keyframes')
make([beats[1],beats[7]],'Motion',396)
stills=output/'Stills'
stills.mkdir(exist_ok=True)
for scene,n in zip(LIGHTS,[179,600,367,289,108]):
    shutil.copyfile(root/scene/f'{n:04}.png',stills/f'{scene}_{n:04}.png')
