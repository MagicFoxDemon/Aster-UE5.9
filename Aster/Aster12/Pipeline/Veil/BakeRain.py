"""White shirt: ray-free rest clearance, hand-shaped pull folds and broken highlight ribbons."""
import sys, json
from pathlib import Path
import numpy as np
from BakeVeil import surfaces, mesh_grid, edge_dist, smooth, sat, bell, png, N
ROOT=Path(__file__).resolve().parent
source=Path(sys.argv[1])
def mesh(src,material):
    f=src.read_bytes()
    n=int.from_bytes(f[12:16],'little')
    data=json.loads(f[20:20+n])
    def get(k):
        a=data['accessors'][k]
        b=data['bufferViews'][a['bufferView']]
        nc={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        return np.frombuffer(f,dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*nc).reshape(-1,nc)
    pr=next(p for p in data['meshes'][1]['primitives'] if p['material']==material)
    return get(pr['attributes']['POSITION'])[get(pr['indices']).reshape(-1,3)].astype(float)*1000.

def distance(p,tris):
    """Minimum Euclidean distance in mm to edges or projected interiors."""
    a,b,c=tris.transpose(1,0,2)
    dot=lambda x,y: np.einsum('...i,...i->...',x,y)
    normal=np.cross(b-a,c-a)
    norm2=dot(normal,normal)
    target=[]
    for start in range(0,len(p),32):
        x=p[start:start+32,None,:]
        ok=norm2>1.e-8
        d=dot(normal,x-a)**2/np.maximum(1.e-10,norm2)
        best=1.e7
        for u,v in [(a,b),(b,c),(c,a)]:
            e=v-u; delta=x-u
            aux=np.cross(e,delta)
            ok=ok & (dot(aux,normal)>=-1.e-6)
            closest=delta-sat(dot(e,delta)/np.maximum(1.e-9,dot(e,e)))[...,None]*e
            best=np.minimum(best,dot(closest,closest))
        target.append(np.sqrt(np.min(np.where(ok,d,best),axis=1)))
    return np.concatenate(target)

geo=surfaces(source)
p,uv=geo['Tops']
# Filter Body to visible alpha > 128 triangles (skin + blue bra, torso + arms + shoulders)
from PIL import Image
body_img=np.asarray(Image.open(ROOT/'Color'/'T_V_BodyNew.png').convert('RGBA'))
f_raw=source.read_bytes(); n_j=int.from_bytes(f_raw[12:16],'little'); j_data=json.loads(f_raw[20:20+n_j])
def get_attr(k):
    a=j_data['accessors'][k]; b=j_data['bufferViews'][a['bufferView']]
    nc={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
    return np.frombuffer(f_raw,dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],offset=28+n_j+b.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*nc).reshape(-1,nc)
bpr=next(pr for pr in j_data['meshes'][1]['primitives'] if pr['material']==7)
bidx=get_attr(bpr['indices']).reshape(-1,3)
bpos=get_attr(bpr['attributes']['POSITION'])[bidx].astype(float)*1000.
buv=get_attr(bpr['attributes']['TEXCOORD_0'])[bidx].astype(float)
bh,bw=body_img.shape[:2]
buvc=buv.mean(axis=1)
b_alpha=body_img[np.clip((buvc[:,1]*(bh-1)).astype(int),0,bh-1), np.clip((buvc[:,0]*(bw-1)).astype(int),0,bw-1), 3]
body=bpos[b_alpha>128]
body=body[(body[:,:,1].max(1)>770.)&(body[:,:,1].min(1)<1360.)]
skirt=geo['Bottoms'][0]
all_under=np.concatenate([body,skirt],axis=0)
coords,inv=np.unique(np.round(p.reshape(-1,3),4),axis=0,return_inverse=True)
x,y,z=coords.T
sleeve=(np.abs(x)>175)&(y>1130)
front_torso=(z>0)&(np.abs(x)<=175)&(y>=930)&(y<=1260)
back_torso=(z<=0)&(np.abs(x)<=175)&(y>=930)&(y<=1260)
lower=(y<995)
# Exact point-to-triangle minimum Euclidean distance in mm across all Tops vertices
g=distance(coords,all_under)
# Hard safety invariant: leave at least 3.8 mm clearance everywhere (zero clipping!)
room_mm=np.maximum(0.,g-3.8)
sl=smooth(175.,265.,abs(x))*smooth(544.,488.,abs(x))*sleeve
# Under-bust, sternum hollow, waist & belly hug snugly (8.5 mm), bust crown drapes gently (4.5 mm)
bust_crown=smooth(1125.,1160.,y)*smooth(1225.,1190.,y)*smooth(28.,62.,abs(x))*smooth(100.,65.,abs(x))*smooth(58.,85.,z)
front_env=smooth(930.,995.,y)*smooth(1265.,1205.,y)*smooth(175.,125.,abs(x))*front_torso
front_mm=front_env*(8.5-4.0*bust_crown)
back_env=smooth(930.,995.,y)*smooth(1265.,1200.,y)*smooth(175.,115.,abs(x))*back_torso
back_mm=back_env*8.0
hem_mm=smooth(995.,900.,y)*smooth(798.,839.,y)*lower*5.0
# Isolate split UV vertices from the water displacement so seams stay watertight.
texture_ids=np.round(uv.reshape(-1,2),2)
vmin=np.full((len(coords),2),np.inf);vmax=-vmin.copy()
np.minimum.at(vmin,inv.ravel(),texture_ids)
np.maximum.at(vmax,inv.ravel(),texture_ids)
keep=(np.ptp(np.stack([vmin,vmax]),axis=0).max(1)<1.)
joint=.40+.60*smooth(5.,59.,abs(abs(x)-376.))
desired_mm=np.maximum.reduce([7.5*sl*joint, front_mm, back_mm, hem_mm])
travel_mm=np.minimum(desired_mm, room_mm)*keep
# Normalize R channel to 10.0 mm max travel
travel=sat(travel_mm/10.0)
print('Region mm (min med max):',
      'sleeve', np.round(np.quantile(travel_mm[sleeve],[0,.5,1]),2),
      'front', np.round(np.quantile(travel_mm[front_torso],[0,.5,1]),2),
      'back', np.round(np.quantile(travel_mm[back_torso],[0,.5,1]),2),
      'hem', np.round(np.quantile(travel_mm[lower],[0,.5,1]),2))
assert np.all(travel*10.0<=room_mm+.001)
val=travel[inv.reshape(-1,3)]
ids,interp=mesh_grid(np.stack([val,val,val],axis=-1),uv)
v,u=np.nonzero(ids)
s=np.minimum(u,N-1-u).astype('f')+.5
t=v.astype('f')+.5
sleeve=(ids[v,u]>=3)&(ids[v,u]<=4)
trunk=ids[v,u]==1
dist=edge_dist(ids)[v,u]
fade=smooth(1.,17.,dist)
ridge=np.zeros_like(s)
ink=np.zeros_like(s)
strip=np.zeros_like(s)
def stroke(group,x,y,X,Y,width,curve,amplitude,taper=.68):
    dx=X-x;dy=Y-y;L=np.hypot(dx,dy)
    w=((s-x)*dx+(t-y)*dy)/L**2
    ix=np.flatnonzero(group&(w>0)&(w<1))
    f=w[ix]
    a=np.sin(f*np.pi)**taper
    b=4*f*(1-f)*curve
    h=((t[ix]-y)*dx-(s[ix]-x)*dy)/L-b
    scaled=h/(1.+width*a*(1.15-.52*f))
    j=amplitude*a
    ridge[ix]+=j*(.62*bell((scaled-.72)*1.82)-.78*bell((scaled+.20)*1.06))
    # Crisp, broken bright tension ridge crest (lifted off wet skin/bra)
    v_cr=bell((scaled-.73)*5.2)*j
    ink[ix]=np.maximum(ink[ix],v_cr)
    strip[ix]=np.maximum(strip[ix],j*bell((scaled-.30)*2.2)*smooth(.24,.72,.48+.52*np.sin(13*f+x*.8)))
# Sleeves: upper arm, elbow bend & forearm diagonal pull folds
for a in [(242,378,365,277,14,8,.94),(249,351,293,319,5,1,.62),
          (242,185,315,238,9,-7,.68),(264,55,342,165,11,-11,.67),
          (341,395,467,228,16,14,1.0),(384,398,449,299,6,5,.69),
          (500,373,437,293,11,-11,.64),(579,368,471,243,15,-24,.61),
          (523,385,494,329,6,-3,.84),(468,32,540,141,14,11,.71),
          (392,18,432,157,14,8,.9),(508,62,461,200,7,-4,.82),
          (693,284,549,249,11,-10,.85),(638,34,535,174,14,16,.6)]:
    stroke(sleeve,*a)
# Front chest & bust contour, under-bust arcs, sternum tension, waist & lower hem
for a in [
          # Upper chest & shoulder-to-bust tension arcs (refs 18C4A642, 85348AE9)
          (732,565,945,672,13,16,.78),(748,625,968,722,10,12,.72),
          (762,535,882,638,11,-10,.62),(858,548,978,618,9,8,.56),
          # Bust-to-sternum & under-bust clinging folds (signature anime wet-shirt look!)
          (724,728,962,796,14,22,.92),(742,768,944,832,10,16,.84),
          (786,812,986,846,12,18,.88),(842,742,988,765,8,10,.70),
          (754,845,938,894,13,14,.76),(895,705,992,745,7,-6,.58),
          # Side-seam to waist & belly diagonals
          (706,911,950,1108,19,19,.86),(735,922,840,1007,8,-7,.62),
          (722,958,951,1159,9,19,.79),(718,1042,876,1173,12,11,.74),
          (716,1080,792,1185,7,-4,.42),
          # Lower hem vertical-diagonal wet drapes
          (755,1228,811,1159,16,9,.50),(818,1280,850,1170,11,-4,.69),
          (967,1301,936,1169,14,-9,.58),
          # Back upper torso: shoulder-blade & bra-strap diagonals (ref B934ABAA)
          (672,568,468,698,13,-14,.74),(654,642,422,765,15,-18,.80),
          (638,722,395,848,14,-16,.82),(562,625,375,718,10,12,.64),
          (688,808,452,932,13,-15,.78),(518,795,332,912,11,11,.66),
          # Back waist & lower hem
          (627,954,363,1154,17,-20,.79),(686,987,521,1159,11,-10,.86),
          (605,1272,474,1108,13,3,.78),(313,1342,425,1135,14,-9,.82),
          (561,1302,515,1115,9,-14,.88)]:
    stroke(trunk,*a)
# Gently suppress folds on center placket, pocket, cuffs and collar seam so structure stays crisp
placket_keep=1.-.80*smooth(994.,1012.,s)*trunk
pocket_keep=1.-.78*smooth(1072.,1084.,u)*smooth(1208.,1196.,u)*smooth(682.,694.,v)*smooth(798.,786.,v)*trunk
collar_keep=np.where(trunk,smooth(496.,548.,t),1.)
seal=fade*np.where(sleeve,smooth(245.,279.,s),collar_keep*placket_keep*pocket_keep)
out=np.zeros((N,N,4),np.uint8)
out[...,1]=128
out[v,u]=np.clip(np.column_stack((interp[v,u,0],.5+.46*ridge*seal,ink*seal,strip*seal))*255+.5,0,255).astype('u1')
seen=ids>0
for _ in range(9):
    for axis,delta in [(0,1),(0,-1),(1,1),(1,-1)]:
        q=np.roll(seen,delta,axis)&~seen
        i,j=np.where(q)
        out[i,j]=out[(i-(axis==0)*delta)%N,(j-(axis==1)*delta)%N]
        seen|=q
png(ROOT/'T_VeilPull.png',out)
print('RAIN_BAKE_OK',len(coords),'moved',int((travel>0).sum()),'max_mm',round(np.max(travel)*10.,2))
