"""Laseta neutral body UV0, artwork-only revision. No garment landmarks.
Input is the measured surface from Pipeline/AO/Skin/export_skin.py.
Reuses the UV rasterizer only. Never blends in old pigment or form fields."""
from pathlib import Path
import sys,argparse,json
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from bake_skin_control import raster, expand, sample, lobe as g, smooth as s, SIZE, NEUTRAL

def window(x,a,b,c,d):
    return s(a,b,x)*s(d,c,x)

def leaf(long,across,soft=.84):
    return s(1.,1.-soft,long**2+across**2)

def paint(p):
    xs,y,z=p.T
    x=np.abs(xs)
    side=np.sign(xs)
    f=s(9.,-18.,y)
    neck=s(829.,811.,z)
    # Clear foundation. A little variation across large planes is enough.
    warmth=np.full(x.shape,.037,np.float32)
    shape=np.zeros_like(warmth)
    gloss=np.full(x.shape,.209,np.float32)
    width=np.full(x.shape,.019,np.float32)

    # Neck root is 809 mm. The skin here sits several mm above the joint.
    # Keep a soft crescent about the outer third, taper before the shoulder.
    sc=s(7.,-13.,y)*window(x,6.,15.,43.,60.)
    axis=z-(801.25+.134*x-.00132*(x-24.)**2+.77*np.sin((x-13.)*.14))
    hollow=sc*g((axis-2.8)/3.45,(x-28.)/18.)
    collar=sc*g((axis+.21)/1.66,(x-34.)/16.)
    lip=sc*g((axis+1.71)/2.28,(x-31.)/17.)
    socket=f*g(x/6.,(z-801.9)/4.3)
    warmth+=.088*hollow+.056*lip+.087*socket
    shape+=.118*collar-.153*hollow-.067*lip-.14*socket
    gloss+=.18*collar+.269*sc*leaf((x-35.)/7.,(axis+.12)/1.03)
    width-=.04*collar
    # Transition from the upper arm into the front fold and side wall.
    # Follow the Y-shaped surface across the arm and chest UV islands.
    along=.648*(x-75.)-.762*(z-791.)
    outside=.762*(x-75.)+.648*(z-791.)
    arm=s(64.,86.,x)*s(-33.,-18.,outside)*s(569.,626.,z)
    shoulder=g((x-94.)/20.,(y+6.)/24.,(z-790.)/24.)
    armEdge=arm*g((outside+14.)/10.,(along-80.)/64.)
    upperFace=arm*s(18.,-5.,y)*g((outside-2.)/16.,(along-62.)/56.)
    under=g((x-70.2)/12.,(y+10.)/19.,(z-773.5)/15.)
    seam=x-(66.4+.46*(z-774.)-.011*(z-774.)**2)
    crease=g(seam/1.76,(z-775.)/8.3,(y+15.)/13.)
    crease2=g((seam-2.9)/3.4,(z-777.)/8.5,(y+12.)/14.)
    soft=g((seam+3.9)/5.8,(z-771.)/9.,(y+20.)/16.)
    shallow=g((x-79.+.36*(z-766.))/5.4,(z-766.)/12.,(y-1.)/14.)
    warmth+=.258*shoulder+.132*armEdge+.037*upperFace+.248*under+.203*crease+.068*soft+.085*shallow
    shape+=.054*shoulder+.063*upperFace-.037*armEdge-.076*under-.136*crease+.090*crease2+.053*soft-.053*shallow
    gloss+=.24*shoulder+.12*upperFace+.136*soft-.113*under
    width+=.082*shoulder+.073*upperFace-.044*crease
    # Shoulder glints and elbow crease are independent from pigment intensity.
    gloss+=g((y+9.)/16.)*(.65*leaf((x-93.)/4.3,(z-785.+.49*(x-93.))/1.52)
          +.55*leaf((x-99.)/1.36,(z-780.4)/1.03))
    af=arm*s(19.,-4.,y)
    gloss+=af*.597*leaf((along-55.-side*3.)/9.9,(outside-5.6+.013*(along-54.)**2)/2.1,.97)
    elbow=arm*g((along-134.)/26.)
    elbowCrease=af*g((along-134.+.24*outside+.024*outside**2)/3.71,(outside+8.)/7.)
    rim=af*g((along-128.+.16*outside)/6.5,(outside+7.)/9.)
    warmth+=.443*elbow+.108*elbowCrease+.071*arm*g((along-190.)/38.)
    shape+=.059*rim-.057*elbowCrease
    gloss-=.091*elbow
    width-=.113*elbow

    # A broad, unlined transition over the sternum. Restrict the centre
    # value to where the geometry separates, never extend toward the collar.
    thorax=f*s(78.,55.,x)
    plane=thorax*g((z-768.)/36.)
    centre=thorax*window(z,718.,741.,754.,769.)*g(x/(2.78+.006*(z-740.)**2))
    lean=thorax*window(z,724.,744.,754.,765.)*g((xs-.29-.024*(z-754.))/1.69)
    crest=thorax*g((x-19.)/14.,(z-754.+.105*x)/20.)
    returnArc=x-(58.6+.094*(z-754.)-.006*(z-754.)**2)
    outer=g(returnArc/9.,(z-752.)/22.)*s(-7.,-40.,y)
    sidewall=g((x-62.)/11.,(z-745.)/24.,(y+30.)/24.)
    bridge=thorax*g((x-41.)/18.,(z-778.+.29*x)/13.)
    warmth+=.042*plane+.207*centre+.076*lean+.146*outer+.062*sidewall+.042*bridge
    shape+=.054*crest-.15*centre-.038*lean-.102*outer-.041*sidewall+.033*bridge
    gloss+=.076*plane+.076*bridge-.101*centre-.045*outer
    width+=.066*plane

    # Large low-frequency tones, no paired rib stripes and no diagonal
    # iliac highlights at the level of the navel. The flanks are round.
    front=s(-9.,-48.,y)*s(85.,64.,x)
    flank=g((x-55.)/17.6,(y+18.)/32.,(z-636.)/57.)
    belly=front*g((x-9.)/32.,(z-626.)/47.)
    sidewash=front*g((x-35.)/19., (z-643.)/42.)
    below=front*g(x/47.,(z-596.)/31.)
    warmth+=.113*flank+.037*belly+.064*sidewash+.047*below
    shape+=.058*belly-.099*flank-.065*sidewash+.043*below
    gloss+=.091*belly+.027*below
    width+=.078*belly+.038*flank
    # Tiny, separated glints at the rounded outer turn. No directional
    # slash linking that plane to the hip crease further down.
    shining=front*g((y+47.)/15.)
    gloss+=shining*((.78-.06*side)*leaf((x-37.-2.0*side)/2.22,(z-612.-4.*side-.28*(x-37.))/(3.58+.39*side),.94)
                  +(.53+.12*side)*leaf((x-32.-1.8*side)/1.31,(z-613.-4.*side)/1.48))
    # A shallow horizontal upper curve on the actual front surface.
    # The lower lip and the tiny highlight do not share the core's centre.
    u=xs+.03
    h=z-626.57
    foldCenter=h-(.48-.194*u*u+.258*u)
    near=g((y+57.)/12.)
    bowl=near*g((u+.31)/6.91,(h-.66-.29*u)/6.78)
    cusp=near*g(u/2.31,(h-.57-.12*u)/1.38)
    core=near*leaf(u/1.96,foldCenter/.765,.8)
    low=near*g((u-.16)/2.44,(h+1.23-.102*u*u)/1.09)
    dot=near*leaf((u-.43)/1.33,(h+1.34-.077*u)/.99,.87)
    warmth+=.231*bowl+.22*cusp+.176*core
    shape+=-.076*bowl-.156*cusp-.24*core+.349*low
    gloss+=-.19*bowl+.438*low+.90*dot
    width-=.036*core

    # The pelvis-to-thigh transition follows the actual limb weights.
    # Keep it below the waistband. Recede before reaching the leg UV split.
    tx=(x-32.)/26.
    groinZ=526.+.64*(x-31.)-.010*(x-31.)**2
    joint=front*window(x,10.,20.,42.,62.)*window(z,497.,508.,544.,555.)
    root=joint*g((z-groinZ)/5.5,tx/.97)
    hip=front*g((x-57.)/19.,(z-559.)/20.)
    warmth+=.084*root+.065*hip
    shape+=-.068*root+.039*hip
    gloss+=.067*hip

    # Keep the limbs close to the quieter first edition.
    dx=x-48.-.044*(z-355.)
    leg=window(z,311.,370.,462.,506.)
    legFront=s(15.,-28.,y)
    quad=leg*legFront*g((dx-2.+.053*(z-429.))/26.)
    inside=leg*g((dx+29.)/16.,(y+17.)/36.)
    outsideLeg=leg*g((dx-32.)/15.,(y+15.)/33.)
    patella=g((z-331.)/37.,dx/26.,(y+29.)/30.)
    knee=g((z-316.)/40.)
    calf=g((z-254.)/24.,(x-46.)/16.,(y+8.)/21.)
    warmth+=.055*leg+.098*inside+.054*outsideLeg+.289*patella+.215*knee+.061*calf
    shape+=.091*quad-.046*inside-.046*outsideLeg+.051*calf
    gloss+=.131*quad+.18*patella+.115*calf
    zh=z-416.-4.*side
    gloss+=legFront*((.57+.047*side)*leaf(zh/(12.+side*2.),(dx-3.+.105*zh+.004*zh**2)/3.7,.99)
                 +(.21+.16*side)*leaf((zh+16.)/2.86,(dx-4.)/1.41))
    width+=.122*leg-.118*knee
    # All channels share the neck seam of the face material.
    # Pigment attenuation only. The pressure mask occupies R of the
    # auxiliary field. RGB paint fits the three remaining channels.
    fine=near*leaf((u-.07)/1.77,foldCenter/.537,.86)
    accent=near*leaf((u+.13)/1.04,(foldCenter-.06)/.39,.7)
    pitLine=g((seam-.25)/.90,(z-774.1)/5.3,(y+15.)/10.5)
    paint=np.ones((len(xs),3),np.float32)
    paint-=fine[:,None]*np.array([.629,.571,.535],np.float32)
    paint-=accent[:,None]*np.array([.225,.246,.256],np.float32)
    paint-=cusp[:,None]*np.array([.075,.092,.093],np.float32)
    paint-=pitLine[:,None]*np.array([.082,.143,.121],np.float32)
    paint-=lean[:,None]*np.array([.023,.078,.076],np.float32)
    paint-=soft[:,None]*np.array([.006,.024,.022],np.float32)
    return (np.clip(NEUTRAL+np.stack([warmth,shape,gloss,width],axis=1)*neck[:,None],0.,1.),
            np.clip(paint,.022,1.))

def bake():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mesh',type=Path)
    ap.add_argument('--contact',type=Path,default=Path(__file__).resolve().parents[2]/'OutfitTouch.png')
    ap.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    opts=ap.parse_args()
    f=np.load(opts.mesh,allow_pickle=False)
    names=f['names'][f['mat']]
    idx=f['idx'][names=='LS Body']
    uv=f['uv'][names=='LS Body']
    pos=f['pos']
    neck=np.intersect1d(idx,f['idx'][names=='LS Face SDF'])
    assert len(idx)==14094 and len(neck)==62
    grid=raster(uv,pos[idx]*1000.)
    hit=np.isfinite(grid[:,:,0])
    y,x=np.where(hit)
    img=np.full((SIZE,SIZE,4),NEUTRAL,np.float32)
    paintLayer=np.ones((SIZE,SIZE,4),np.float32)
    for start in range(0,len(x),131072):
        s0=slice(start,start+131072)
        img[y[s0],x[s0]],paintLayer[y[s0],x[s0],1:]=paint(grid[y[s0],x[s0]])
    expand(img,hit,18)
    expand(paintLayer,hit,18)
    fine=np.rint(paintLayer*255).astype('u1')
    fine[:,:,0]=np.asarray(Image.open(opts.contact))
    packed=np.rint(img*255).astype('u1')
    points=uv.reshape(-1,2)
    samples=sample(packed,points)
    low=np.full((len(pos),4),np.inf)
    high=np.full((len(pos),4),-np.inf)
    np.minimum.at(low,idx.ravel(),samples)
    np.maximum.at(high,idx.ravel(),samples)
    distinct=np.unique(np.c_[idx.ravel(),points],axis=0)
    keys,n=np.unique(distinct[:,0].astype(int),return_counts=True)
    seams=keys[n>1]
    delta=high[seams]-low[seams]
    neck_error=np.max(np.abs(samples[np.isin(idx.ravel(),neck)]-np.rint(NEUTRAL*255)))
    record=dict(resolution=SIZE,texels=len(x),neck=len(neck),neck_max=float(neck_error),
                seams=len(seams),mean_8bit=delta.mean(axis=0).round(3).tolist(),
                max_8bit=delta.max(axis=0).round(3).tolist(),
                quantile_0_05_50_95_100=np.percentile(packed[hit],[0,5,50,95,100],axis=0).astype(int).tolist())
    print(record)
    assert len(x)==2580650 and neck_error<1. and delta.max()<8.
    opts.out.mkdir(parents=True,exist_ok=True)
    assert np.allclose(sample(fine,uv[np.isin(idx,neck)]),[0,255,255,255])
    Image.fromarray(fine).save(opts.out/'PaintAndContact.png')
    Image.fromarray(packed).save(opts.out/'SkinPaint.png')
    (opts.out/'atlas.json').write_text(json.dumps(record,indent=2)+'\n','utf8')

if __name__=='__main__':
    bake()
