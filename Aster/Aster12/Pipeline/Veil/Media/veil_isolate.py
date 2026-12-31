"""Pack the backlight control takes, without grading or interpolating UE renders."""
import sys, json
from pathlib import Path
from PIL import Image,ImageDraw
import veil_show as show
from veil_tracks import read,alignment,need

root,out=Path(sys.argv[1])/'Isolate',Path(sys.argv[2])
order=['ThroughOff','InnerOff','Full']
labels=['关闭逆光透射','关闭内层取色','双层完整效果']
tracks={k:read(root/k/'track.csv') for k in order}
check={}
for k,rows in tracks.items():
    check[k]=alignment(rows,tracks['Full'],k)
    need(all((r['captures']==0)==(k=='InnerOff') and r['scene']=='Sunset' for r in rows),'Capture '+k)
    need(max(check[k][p] for p in ['impact','trail','immersion','film'])<.01,'Different water state')
w,h,pad=854,1000,10
body=Image.new('RGB',(3*w+4*pad,2*h+254),show.BG)
show.text(body,29,46,'Aster Veil   /   夕阳逆光',36)
show.text(body,body.width-28,46,'新版模型　·　同一动作与光照　·　每列仅切换一项',26,show.MID,'rm')
draw=ImageDraw.Draw(body)
stats={}
for row,(n,name) in enumerate([(0,'干态'),(270,'浸水')]):
    y=95+(h+76)*row
    frames=[]
    for col,k in enumerate(order):
        x=pad+(w+pad)*col
        show.text(body,x+12,y+23,labels[col],30,(show.MARK[show.TWO] if col==2 else show.FG))
        show.text(body,x+w-14,y+23,name+'   /   '+str(n//30)+' s',26,show.MID,'rm')
        shot=show.center(show.read(root/k/(f'{n:04}.png')),w)
        body.paste(shot,(x,y+56))
        frames.append(shot.crop((w//2-162,330,w//2+162,810)))
    stats[n]={k:round(show.error(frames[i],frames[2]),4) for i,k in enumerate(order[:2])}
    need(min(stats[n].values())>.15,'No visible change in control take '+str(n))
show.save(body,out/'Isolation.jpg')
(out/'Isolation.json').write_text(json.dumps(dict(track_abs_deltas=check,center_crop_rgb8_mae_vs_full=stats),indent=2),'utf8')
print('VEIL_ISOLATE_OK',stats)
