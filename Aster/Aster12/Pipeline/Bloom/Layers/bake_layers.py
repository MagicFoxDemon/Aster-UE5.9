"""UV0 body control painting in the neutral pose of Laseta. Coordinates in mm.
Run on the NPZ produced by Pipeline/AO/Skin/export_skin.py. This is an
independent bake: the first Bloom atlas and the outfit field remain unchanged."""
from pathlib import Path
import argparse,json,sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import bake_skin_control as first
from bake_skin_control import smooth as s, lobe as g, ZERO, NEUTRAL, SIZE

def window(x,a,b,c,d):
    return s(a,b,x)*s(d,c,x)

def brush(u,v,w,soft=.66):
    # Tapered, slightly curved strokes. Falloff on both axes survives mipmapping.
    t=u*u+np.square(v/w)
    return s(1.,1.-soft,t)

def paint(points):
    xs,y,z=points.T
    x=np.abs(xs)
    neutral=s(829.,808.,z)
    front=s(9.,-19.,y)
    torso=s(80.,57.,x)*front
    trunk=s(-10.,-47.,y)*s(83.,64.,x)
    # Broad planes from the original brushwork, smaller in the hollows.
    src=first.skin(points)
    r=src[:,0]*.76
    f=(src[:,1]-ZERO)*.45
    b=np.minimum(src[:,2],.48)*.68
    a=(src[:,3]-ZERO)*.82
    # Clavicles rise slightly toward the acromion. The clavicular ridge has a
    # shorter bright lip. The hollow above it fades before the shoulder seam.
    t=(x-36.)/23.
    q=z-(784.5+.17*x+1.88*t*t-.82*t*t*t+.58*np.sin(4.*t))
    shelf=front*window(x,15.,28.,45.,63.)
    ridge=shelf*g(q/(1.86+.93*g((t-.20)/.57)))
    well=shelf*g((q-4.0)/4.8,t/.89)
    fold=shelf*g((q+2.74)/1.36,(t+.20)/.63)
    wedge=shelf*g((q+4.5)/6.9,t/1.05)
    bridge=torso*g((x-9.)/6.,(z-782.-.30*x)/3.4)
    pit=torso*g(x/7.,(z-781.)/4.5)
    crook=front*g((x-57.)/9., (z-784.+.56*(x-58.))/10.)
    f+=.236*ridge-.197*well-.113*fold-.055*wedge+.145*bridge-.202*pit-.14*crook
    r+=.076*well+.107*fold+.043*wedge+.093*pit+.079*crook
    a-=.066*ridge
    edge1=front*brush((x-36.4)/7.9,q-.42,.88,.95)
    edge2=front*brush((x-48.)/1.65,q+.03,.98)
    b+=.243*ridge+.52*edge1+.46*edge2
    # Soft oblique planes below the ribs, with an interruption at centre.
    # The navel itself is drawn in the material so it retains sub-pixel AA.
    arc=z-(678.4-.28*x-.006*x*x+1.7*np.sin((x-13.)/9.))
    ribGate=trunk*window(x,7.,21.,32.,50.)
    rib=ribGate*g(arc/(5.7+4.2*s(21.,40.,x)))
    lip=ribGate*g((arc-5.4)/4.8)
    ribPoint=trunk*g((x-23.)/7.5, (arc+1.6)/2.1)
    core=z-630.
    valley=trunk*g((x-(33.4+.006*core*core+.066*core))/7.5,(core-2.)/23.)
    side=g((x-54.)/14.,(y+28.)/30.,(z-643.)/35.)
    arc2=z-(594.+.46*x+.0037*x*x)
    wing=trunk*g((x-43.)/17.,arc2/8.2)
    notch=trunk*g((x-40.)/16.,(arc2-8.8)/5.2)
    lip2=trunk*g((x-39.)/13.,(arc2-1.2)/2.3)
    mid=trunk*g(x/20.,(z-636.)/42.)
    line=trunk*g(x/4.5,(z-661.)/18.)
    pelvic=trunk*g((x-17.)/15.,(z-605.+.031*x*x)/23.)
    crescent=trunk*g((x-46.)/7.2,(arc2-4.7)/2.2)
    r+=.042*rib+.034*ribPoint+.077*valley+.124*side+.073*notch+.154*wing+.042*pelvic
    f+=.117*lip-.114*rib-.042*ribPoint-.133*valley-.16*side+.136*wing-.071*notch+.047*lip2
    f+=.114*mid-.112*line+.062*pelvic
    # Leave a small bridge of clean pigment between the two oblique turns.
    topTurn=trunk*g((x-22.)/15.,(z-650.+.55*(x-22.))/13.)
    lowerTurn=trunk*g((x-24.)/9.,(z-603.-.055*(x-18.)**2)/15.)
    rimTurn=trunk*g((x-8.)/10.,(z-617.-.010*x*x)/10.)
    f+=.106*topTurn-.083*lowerTurn+.088*rimTurn
    r+=.042*lowerTurn+.03*rimTurn
    b+=.065*rimTurn+.051*topTurn
    b+=.126*lip+.107*mid+.17*wing+.18*crescent
    # The paired marks only permit sheen. Their visibility depends on the light.
    gesture=np.sign(xs)
    b+=trunk*(.66*brush((x-42.-1.25*gesture)/(6.5+.7*gesture),arc2-1.1-.9*gesture,1.7,.94)
              +.48*brush((x-50.5)/1.63,arc2-1.,.98))
    a+=.060*mid-.024*lip
    # Arm, rest pose axis. Preserve a clean patch on the front of the biceps.
    along=.648*(x-75.)-.762*(z-791.)
    outer=.762*(x-75.)+.648*(z-791.)
    arm=s(64.,88.,x)*s(-34.,-20.,outer)*s(572.,615.,z)
    af=arm*s(21.,-4.,y)
    crown=g((x-91.)/18.,(z-789.)/20.,(y+5.)/25.)
    hollow=g((x-69.)/7.2,(z-776.)/17.,(y+14.)/24.)
    deltoid=af*g((along-30.)/23.,(outer-3.)/12.)
    split=af*g((along-45.+1.47*outer)/7.,(outer+4.)/8.)
    bicep=af*g((along-81.)/40.,(outer+1.)/10.)
    border=arm*g((along-81.)/54.,(outer+14.)/10.)
    fore=af*g((along-149.)/17.,(outer-3.)/9.)
    elbow=arm*g((along-134.)/19.)
    inside=af*g((along-134.+.28*outer+.018*outer*outer)/2.65,(outer+7.5)/8.2)
    plane=af*g((along-127.+.28*outer)/6.,(outer+5.)/10.)
    edge=af*g((along-137.+.40*outer)/3.5,(outer+8.)/6.2)
    r+=.192*crown+.102*hollow+.081*split+.102*border+.162*elbow+.145*inside+.06*edge
    f+=.145*crown-.142*hollow+.188*deltoid-.136*split+.137*bicep-.151*border
    f+=.15*fore-.127*inside+.137*plane+.073*edge
    b+=.215*crown+.118*deltoid+.12*bicep+.107*fore
    shoulder=g((y+10.)/14.)
    b+=shoulder*(.65*brush((x-91.)/5.3,z-785.+.61*(x-92.)+.036*(x-92.)**2,1.55)+
                 .64*brush((x-98.)/1.7,z-779.8,1.3))
    b+=af*(.69*brush((along-56.)/10.4,outer-4.1+.014*(along-56.)**2,1.73,.94)
          +.54*brush((along-116.)/5.,outer-3.5,1.28,.89))
    a+=.118*deltoid+.05*bicep-.08*inside
    # The top of the knee guard is just below z=350. Use a broad asymmetric
    # turn of the thigh, the small dip above the patella, and a calf sliver.
    d=x-47.-.055*(z-355.)
    thigh=window(z,319.,360.,454.,502.)
    frontLeg=s(12.,-24.,y)
    quad=thigh*frontLeg*g((d-4.+.062*(z-405.))/21.)
    adductor=thigh*g((d+24.+.056*(z-410.))/13.,(y+22.)/29.)
    outerLeg=thigh*g((d-29.+.0012*(z-412.)**2)/13.,(y+18.)/29.)
    overKnee=g((z-358.-.24*d)/18.,d/26.,(y+28.)/27.)
    kneefold=g((z-360.+.023*(d+1.)**2)/3.1,(d+9.)/11.,(y+31.)/17.)
    vastus=frontLeg*g((z-371.+.52*d)/12.,(d+13.)/13.)
    calf=g((z-254.)/15.,(x-47.)/12.,(y+7.)/14.)
    kneeTop=frontLeg*g((z-358.-.19*d)/9.,(d-4.)/18.)
    tendon=frontLeg*g((z-373.+.08*d)/19.,(d-19.+.12*(z-390.))/5.6)
    lower=frontLeg*g((z-381.+.17*d)/14.,(d-3.)/18.)
    rim=frontLeg*g((z-409.)/33.,(d-22.-.0012*(z-404.)**2)/8.)
    r+=.105*adductor+.091*outerLeg+.193*overKnee+.058*kneefold+.081*calf+.031*thigh+.061*kneeTop+.064*tendon
    f+=.199*quad-.127*adductor-.144*outerLeg+.137*vastus-.081*kneefold+.167*calf
    f+=.063*kneeTop-.069*tendon-.038*lower-.068*rim
    b+=.193*quad+.12*vastus+.195*calf
    # Offset the secondary glint and break its rhythm across paired limbs.
    # The relief remains mirrored. Only sheen eligibility has a handed gesture.
    zh=z-(410.+4.5*gesture)
    b+=frontLeg*(.68*brush(zh/(12.5+2.*gesture),d-5.0+.13*zh+.006*zh*zh,3.1+.5*gesture,.98)
                +(.33+.17*gesture)*brush((zh+17.)/3.,d-5.6,1.4))
    # Add a few tapered warm marks. Sizes are surface-space millimetres.
    for k in range(3):
        f0=(k-1)*2.05
        flick=af*g((along-130.-f0-.43*outer)/.56, (outer+3.)/3.1)
        flick+=frontLeg*g((d+8.-f0+.50*(z-364.))/.57,(z-364.)/2.8)
        r+=.126*flick
    a+=.061*quad-.05*overKnee
    layers=np.stack([r,f,b,a],axis=-1)
    return np.clip(NEUTRAL+layers*neutral[:,None],0.,1.)

def bake():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mesh',type=Path)
    ap.add_argument('--out',type=Path,default=Path(__file__).resolve().parent)
    opts=ap.parse_args()
    f=np.load(opts.mesh,allow_pickle=False)
    names=f['names'][f['mat']]
    idx=f['idx'][names=='LS Body']
    uv=f['uv'][names=='LS Body']
    pos=f['pos']
    neck=np.intersect1d(idx,f['idx'][names=='LS Face SDF'])
    assert len(idx)==14094 and len(neck)==62
    grid=first.raster(uv,pos[idx]*1000.)
    hit=np.isfinite(grid[:,:,0])
    y,x=np.where(hit)
    img=np.full((SIZE,SIZE,4),NEUTRAL,np.float32)
    for start in range(0,len(x),131072):
        s0=slice(start,start+131072)
        img[y[s0],x[s0]]=paint(grid[y[s0],x[s0]])
    first.expand(img,hit,18)
    packed=np.rint(img*255).astype('u1')
    points=uv.reshape(-1,2)
    samples=first.sample(packed,points)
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
    Image.fromarray(packed).save(opts.out/'SkinLayers.png')
    (opts.out/'atlas.json').write_text(json.dumps(record,indent=2)+'\n','utf8')

if __name__=='__main__':
    bake()
