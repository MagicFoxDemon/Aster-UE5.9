"""Periodic material data, linear RGBA, centimetre-scale stone and asphalt."""
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parent
rng=np.random.default_rng(110401)
N=1024
def field(n,m=None):
    m=m or n
    u=np.arange(N,dtype='f')*n/N
    v=np.arange(N,dtype='f')*m/N
    i=u.astype(int);j=v.astype(int)
    x=u-i;y=(v-j)[:,None];x=x*x*(3-2*x);y=y*y*(3-2*y)
    p=rng.normal(0,1,(m,n)).astype('f')
    row=p[:,i]*(1-x)+p[:,(i+1)%n]*x
    a=row[j]*(1-y)+row[(j+1)%m]*y
    return ((a-a.mean())/a.std()).astype('f')
def norm(a):
    return np.clip((a-a.mean())/a.std()*.167+.5,.0,1.)
def save(name,planes):
    data=np.rint(np.stack(planes,-1).clip(0,1)*255).astype('uint8')
    data[:,:,3]=np.maximum(1,data[:,:,3])
    Image.fromarray(data).save(root/(name+'.tga'))
    print(name,data.min((0,1)),data.max((0,1)),data.mean((0,1)))
base=field(6)+.65*field(13)+.43*field(28)+.27*field(64)+.145*field(160)+.095*field(327)
grit=field(252)*.33+field(512)*.34+field(1024)*.68
bits=np.maximum(0,field(292)-1.28)+.53*np.maximum(0,field(538)-1.73)
pores=np.minimum(1.,np.maximum(0,field(479)-1.56)**.6)
stone=.37*field(25,142)+.24*field(13,276)+.23*field(76,138)+.14*field(9,783)+.47*field(128)+.48*field(460)+.18*grit-.87*pores
height=grit*.34+bits*.53-.65*pores+.16*base
x,y=[np.roll(height,1,a)-np.roll(height,-1,a) for a in (1,0)]
save('Mineral',[norm(base),norm(grit*.66+.86*bits-.46*pores),norm(stone),norm(.82*field(7,3)+.49*field(21,11)+.24*field(47,24)+.14*field(110,56)+.075*field(230,111))])
save('Grain',[norm(x),norm(y),norm(.58*field(147,14)+.27*field(638,25)+.22*field(100,5)+.31*base+.15*grit),norm(field(210)+.76*field(898)+.27*bits-1.66*pores)])
