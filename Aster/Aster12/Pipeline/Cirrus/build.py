"""Aster 0.10. Periodic optical coverage and wind data for upper cloud layers.
Python 3.10+, NumPy and Pillow. No source image, painting, scene or third-party asset.
"""
from pathlib import Path
import argparse
from time import perf_counter
import hashlib
import struct

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
UNIT = 2048
PI = np.float32(np.pi)
F = np.float32

def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)

def lattice(n, freq):
    # Periodic cardinal interpolation of Gaussian value noise. The ghost cells
    # on either side of each axis are the samples at the opposite end.
    x = (np.arange(n,dtype=F)+.5)*F(freq/n)
    k=x.astype(np.int32)
    t=(x-k.astype(F)).reshape((-1,1))
    return k%freq, t, (k-1)%freq, (k+1)%freq, (k+2)%freq

def interpolate(data,axis):
    k,t,i,j,h=axis
    a,b,c,d=data[i],data[k],data[j],data[h]
    return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d)))

def noise(n,rng,u,v=None):
    v=v or u
    small=rng.standard_normal((v,u),dtype=F)
    tmp=interpolate(small.T,lattice(n,u))
    field=interpolate(tmp.T,lattice(n,v))
    field-=field.mean()
    field*=F(1/max(float(field.std()),.001))
    return field

def layers(n,rng,coeffs):
    out=np.zeros((n,n),dtype=F)
    for a,u,v in coeffs:
        out+=a*noise(n,rng,u,v)
    return out

def periodic_sample(field,x,y):
    # x and y are continuous texel indices, i.e. zero is the centre of texel 0.
    n=field.shape[0]
    x=np.remainder(x,n)
    y=np.remainder(y,n)
    xi=x.astype(np.int32)
    yi=y.astype(np.int32)
    u=x-xi.astype(F)
    v=y-yi.astype(F)
    xj=(xi+1)%n
    yj=(yi+1)%n
    xi%=n
    yi%=n
    return ((1-v)*((1-u)*field[yi,xi]+u*field[yi,xj])
            +v*((1-u)*field[yj,xi]+u*field[yj,xj]))

def knots(f,n,seq):
    # A compactly supported vortex displaces both channels continuously across
    # the torus. Cloudlets pass through the same vortex as the parent mass.
    for x,y,r,spin in seq:
        scale=n/UNIT
        ix=np.arange(int(np.floor((x-r)*scale)),int(np.ceil((x+r)*scale)),dtype=np.int32)
        iy=np.arange(int(np.floor((y-r)*scale)),int(np.ceil((y+r)*scale)),dtype=np.int32)
        dx=(ix[None,:].astype(F)+.5-x*scale)
        dy=(iy[:,None].astype(F)+.5-y*scale)
        turn=spin*smooth(1.-(dx*dx+dy*dy)/((r*scale)**2))
        angle=np.sin(turn)
        loss=np.cos(turn)-1.
        inds=np.ix_(iy%n,ix%n)
        f[0][inds]+=loss*dx-angle*dy
        f[1][inds]+=angle*dx+loss*dy

def warp(a,n,rng,xf,yf,eddies):
    x=layers(n,rng,xf)*F(n/UNIT)
    y=layers(n,rng,yf)*F(n/UNIT)
    knots((x,y),n,eddies)
    x+=np.arange(n,dtype=F)[None,:]
    y+=np.arange(n,dtype=F)[:,None]
    return periodic_sample(a,x,y)

def trace(buf,n,x,y,span,drift,bend,half,opacity,attack,phase):
    # A curved brush with a pointed leading edge, a denser swollen foot and
    # an extended, fraying tail. Stamp in unwrapped space, then fold onto UV0.
    z=n/UNIT
    xs=np.arange(int(np.floor(x*z)),int(np.ceil((x+span)*z)))
    q=np.clip(((xs.astype(F)+.5)/z-x)/span,0.,1.)
    path=y+drift*q+bend*4*q*(1-q)+.12*bend*np.sin(q*(2*PI)+phase)
    profile=smooth(q/attack)*(1-q**1.8)**.77
    radius=half*(.77+.23*np.cos(q*PI*2+phase))*profile
    ys=np.arange(int(np.floor((path.min()-half*1.9)*z)),int(np.ceil((path.max()+half*1.9)*z)))
    dist=(((ys[:,None].astype(F)+.5)/z-path)/(radius+.63/z))
    optical=opacity*profile**.63*np.exp(-dist*dist*1.75)
    buf[np.ix_(ys%n,xs%n)]+=optical

def feathers(n):
    rng=np.random.default_rng(81027)
    density=np.zeros((n,n),dtype=F)
    # Island composition in a periodic 2048-unit domain. Each brush has a
    # unique chord, fall, curvature, curl, width and optical depth.
    brushes=[
       (1570,116,885,58,-47,67,.59),
       (100,263,575,-51,46,28,.41),
       (696,74,766,160,28,32,.45),
       (-90,635,1546,-229,-78,82,.93),
       (440,684,825,-192,4,41,.49),
       (1412,508,451,33,-42,32,.56),
       (985,902,1040,-173,-28,56,.78),
       (1403,910,702,-113,24,24,.43),
       (84,1120,686,-147,-41,44,.61),
       (597,1210,1415,92,94,89,.94),
       (752,1370,780,85,21,29,.40),
       (1777,1578,1138,106,63,63,.70),
       (214,1740,685,-8,-8,24,.37),
       (902,1740,848,-152,27,57,.71),
       (1222,1890,621,-117,-6,27,.35),
    ]
    for x,y,length,drift,bend,radius,power in brushes:
        phase=rng.uniform(0,PI*2)
        trace(density,n,x,y,length,drift,bend,radius*1.5,.28*power,.18,phase)
        for i in range(42):
            start=rng.uniform(-.038,.54)
            extent=rng.uniform(.24,.87)
            if i<5:
                start*=.35
                extent=rng.uniform(.72,1.1)
            offset=rng.normal(0.,.76)
            gap=rng.uniform(.26,.91)
            # Restrict each sub-stroke to a subcurve of the mother filament.
            begin=drift*start+4*bend*start*(1-start)
            slope=extent*(drift+4*bend*(1-2*start-extent))
            spread=(-offset*gap+rng.normal(0.,.34))*radius
            w=radius*(rng.uniform(.25,.66) if i<5 else rng.uniform(.016,.135))
            trace(density,n,x+length*start,y+begin+offset*radius,length*extent,
                  slope+spread,bend*extent**2+radius*rng.normal(0,.21),w,
                  power*rng.uniform(.23,.63),rng.uniform(.04,.31),phase+rng.normal(0.,.56))
    # Ragged flow-aligned breaks at four different wavelengths. Opacity and
    # optical depth remain distinct so bright knots have a soft shoulder.
    tear=layers(n,rng,[(.68,9,33),(.57,19,83),(.46,42,171),(.31,109,404)])
    density*=np.clip(.68+tear*.54,0.,1.66)
    density*=np.clip(.85+.26*noise(n,rng,7,9),.08,1.32)
    a=warp(density,n,rng,[(12.,8,18),(5.,21,41),(1.2,66,115),(.44,142,330)],
           [(22.,4,5),(5.3,11,15),(2.4,19,38),(1.16,43,95),(.39,95,286)],
           [(75,629,163,-.37),(1678,108,91,.48),(718,1245,121,.41),(1118,923,127,-.32),
            (2030,1610,133,.23),(302,1048,87,-.37)])
    base=1.-np.exp(-np.maximum(0.,a-.042)*1.33)
    return .73*base+.17*smooth((base-.20)*4.5)+.10*smooth((base-.51)*5.)

def puff(buf,n,cx,cy,rx,ry,tilt,strength):
    z=n/UNIT
    ix=np.arange(int(np.floor((cx-rx)*z)),int(np.ceil((cx+rx)*z)))
    iy=np.arange(int(np.floor((cy-ry-abs(tilt))*z)),int(np.ceil((cy+ry+abs(tilt))*z)))
    u=((ix.astype(F)+.5)/z-cx)/rx
    v=((iy[:,None].astype(F)+.5)/z-cy-tilt*u)/ry
    k=np.ix_(iy%n,ix%n)
    # Nested softened unions sustain a visible curl without drawing a ring.
    h=np.maximum(0.,1-u*u-v*v)
    extra=strength*smooth(h*1.67)*(.76+.24*h)
    buf[k]=np.maximum(buf[k],extra)

def flocks(n):
    rng=np.random.default_rng(7036)
    m=np.zeros((n,n),dtype=F)
    groups=[
      (5,284,277,50,-55),(725,170,161,30,-22),(1160,291,325,76,29),
      (1532,531,222,32,16),(439,699,403,69,-32),(901,584,142,36,22),
      (2010,887,277,82,-28),(1580,1028,201,53,22),(1000,903,245,52,44),
      (532,1113,170,28,-36),(731,1354,507,100,-103),(1834,1422,274,55,-15),
      (220,1656,191,30,31),(1344,1698,415,73,-94),(735,1852,255,58,33),
      (1733,2018,180,37,-55)]
    swirls=[]
    for x,y,span,depth,slope in groups:
        depth*=.81
        bend=rng.uniform(-.75,.75)*depth
        phase=rng.uniform(-.4,.4)
        for j in range(13):
            u=rng.uniform(-1,1)
            fall=1-.65*u*u
            p=x+span*u
            q=y+slope*u-bend*(1.-u*u)+depth*rng.normal(phase,.54)
            radius=depth*rng.uniform(.27,.98)*fall
            length=radius*rng.uniform(1.47,3.64)
            intensity=rng.uniform(.52,1.19)
            puff(m,n,p,q,length,radius,length*slope/span,intensity)
            for count in range(6):
                v=rng.uniform(-1.37,1.37)
                size=radius*rng.uniform(.18,.59)
                puff(m,n,p+length*v,q+radius*rng.normal(-.36,.65)+length*slope/span*v,
                     size*rng.uniform(1.08,2.26),size,size*slope/span,intensity*rng.uniform(.74,1.12))
        for dr in (-.68,-.08,.68):
            swirls.append((x+dr*span,y+slope*dr-depth*.74,depth*rng.uniform(.62,1.45),rng.choice([-1,1])*rng.uniform(.54,1.09)))
    a=warp(m,n,rng,[(11.,8,15),(6.,19,31),(4.,48,60),(2.,95,154),(.96,237,269)],
           [(8.,10,11),(3.,24,33),(2.4,50,73),(1.47,116,153),(.93,276,309)],swirls)
    p=layers(n,rng,[(.125,14,23),(.104,29,52),(.071,59,94),(.042,120,188),(.022,255,301)])
    return smooth((a-.05+p*(.29+.71*smooth(a*3)))*1.07)*np.clip(.83+.13*p+.089*noise(n,rng,12,13),.55,1.)

def field(n):
    rng=np.random.default_rng(10114)
    air=layers(n,rng,[(1.,3,4),(.56,6,8),(.24,12,17),(.12,25,35)])
    air=warp(air,n,rng,[(22.,7,11),(9.,13,23)],[(14.,7,9),(7.,22,33)],[])
    dust=layers(n,rng,[(1.,25,47),(.87,52,82),(.64,109,172),(.49,218,322),(.29,424,512)])
    dust=warp(dust,n,rng,[(21.,9,13),(8.,24,46),(1.3,101,199)],
              [(11.,13,18),(5.4,28,37),(1.5,119,137)],[])
    def neutral(a):
        a=(a-a.mean())/a.std()
        return np.clip(.5+.16*a,1/255,254/255)
    out=np.stack([feathers(n),flocks(n),neutral(air),neutral(dust)],axis=-1)
    assert np.isfinite(out).all()
    return np.rint(np.clip(out,0.,1.)*255.).astype(np.uint8)

def validate(a):
    assert a.ndim==3 and a.shape[2]==4 and a.dtype==np.uint8
    for c,name in enumerate('RGBA'):
        k=a[:,:,c].astype(F)/255.
        print(name,'mean/std',round(float(k.mean()),5),round(float(k.std()),5),
              'above .05/.25/.5',np.round([(k>t).mean() for t in (.05,.25,.5)],5).tolist())
        if c>1:
            assert .47<k.mean()<.53 and .14<k.std()<.18
        else:
            assert .03<k.mean()<.31 and .01<(k>.5).mean()<.35
        for axis in (0,1):
            d=np.abs(k-np.roll(k,1,axis=axis)).mean(axis=1-axis)
            print('    ',('V','U')[axis], 'wrap / mean / p99',np.round([d[0],d.mean(),np.quantile(d,.99)],6).tolist())
            assert d[0]<max(.005,d.mean()*4.5)
    corr=float(np.corrcoef(a[:,:,0].ravel(),a[:,:,1].ravel())[0,1])
    assert abs(corr)<.1
    print('R/G correlation',round(corr,4))
    # Independently check box-filtered mip means and transition strength.
    # A tiled field has distinct first and last texels, one texel apart.
    for c,name in enumerate('RGBA'):
        image=a[:,:,c].astype(F)/255.
        mean=image.mean(dtype=np.float64)
        ratios=[]
        while image.shape[0]>=4:
            for axis in (0,1):
                change=np.abs(image-np.roll(image,1,axis=axis)).mean(axis=1-axis)
                ratios.append(float(change[0]/max(float(change.mean()),.0001)))
            dim=image.shape[0]//2
            image=image.reshape(dim,2,dim,2).mean(axis=(1,3))
            assert abs(image.mean(dtype=np.float64)-mean)<.000001
        print(name,'max wrap / mean at 2048..4',round(max(ratios),4))
        assert max(ratios)<3.5

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--check',action='store_true')
    opts=arg.parse_args()
    now=perf_counter()
    tex=field(UNIT)
    validate(tex)
    target=HERE/'Cirrus.tga'
    if not opts.check:
        Image.fromarray(tex).save(target,format='TGA',compression=None)
    buf=target.read_bytes()
    assert buf[2]==2 and struct.unpack_from('<HHB',buf,12)==(UNIT,UNIT,32)
    assert buf[17]&15==8
    direct=np.frombuffer(buf,dtype='u1',count=UNIT*UNIT*4,offset=18).reshape((UNIT,UNIT,4))
    if not (buf[17]&32):direct=direct[::-1]
    assert np.array_equal(direct[:,:,[2,1,0,3]],tex)
    with Image.open(target) as im:
        assert im.mode=='RGBA' and np.array_equal(tex,np.array(im))
    print(hashlib.sha256(buf).hexdigest(),round(perf_counter()-now,2),'sec')

if __name__=='__main__':
    main()
