"""Bake Laseta's non-directional skin controls into the UV0 atlas.

Input: skin_data.npz from Pipeline/AO/Skin/export_skin.py on Laseta.blend.
Output: linear 8-bit RGBA + validation record. Dependencies: NumPy, Pillow.
All painted landmarks are in rest-pose millimetres, shared across UV seams.
No illumination, garment occlusion or view direction is baked.
"""
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image

ZERO = 128 / 255.
NEUTRAL = np.array([0., ZERO, 0., ZERO], np.float32)
SIZE = 2048

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0., 1.)
    return t * t * (3. - 2. * t)

def lobe(*axes):
    return np.exp(-sum(t * t for t in axes))

def skin(p):
    # Laseta stands facing -Y in Blender. Mirror the anatomical accents only.
    xs, y, z = p.T
    x = abs(xs)
    ax = np.sqrt(x * x + 4.) - 2.
    neutral_neck = smooth(829., 806., z)
    # Deltoid, biceps, elbow and forearm frame along the rest-pose arm axis.
    along = .648 * (x - 75.) - .762 * (z - 791.)
    outer = .762 * (x - 75.) + .648 * (z - 791.)
    arm = smooth(66., 89., x) * smooth(-34., -21., outer) * smooth(584., 611., z)
    arm_front = smooth(21., -4., y)
    cap = lobe((x-88.)/25., (z-794.)/27., (y-7.)/36.)
    cap_tip = lobe((x-94.)/15., (z-795.)/18., (y-5.)/21.)
    cap_crease = lobe((x-69.)/9., (z-774.)/20., (y+8.)/28.)
    deltoid = arm * lobe((along-35.)/29., (outer-2.)/21.)
    bicep = arm * lobe((along-78.)/48.)
    radius = arm * lobe((along-180.)/32.)
    inside = smooth(1., -19., outer)
    elbow = arm * lobe((along - 137.)/27.)
    tip = arm * lobe((along-137.)/15., (outer-15.)/17., (y-14.)/29.)
    crease = arm * lobe((along - 136. + .18*outer)/5.8, (outer+11.)/9., (y+3.)/15.)
    wrist = arm * lobe((along-227.)/19.)

    # Clavicles: two shallow tapered hollows separated from the sternum notch.
    front = smooth(6., -18., y)
    thorax = smooth(86., 57., x)
    notch = lobe(x/8., (z-794.5)/5.4) * front
    collar_z = 789.6 + .176 * ax + .00145 * ax * ax
    collar = lobe((x-31.)/23.) * smooth(3., 13., x) * smooth(66., 43., x) * front
    hollow = collar * lobe((z-collar_z-6.4)/6.8)
    collar_ridge = collar * lobe((z-collar_z)/3.7)
    collar_below = collar * lobe((z-collar_z+4.5)/7.)
    clavicle = lobe((x-39.)/34., (z-790.-.11*ax)/20.) * front
    neckline = lobe((x-19.-.36*(z-810.))/5.8, (z-808.)/16.) * front
    chest = thorax * front * lobe((z-756.)/48.)
    back = smooth(16., 41., y)
    blade = back * lobe((x-36.)/22., (z-760.)/39.)
    spine = back * lobe(x/10., (z-695.)/116.)

    # Broken flank arcs, soft abdominal plane and paired iliac crests.
    front_core = smooth(-12., -48., y) * thorax
    arch_z = 688. - .48*ax - .006*ax*ax
    arch = front_core * smooth(3., 19., x) * lobe((x-30.)/21.)
    rib = arch * lobe((z-arch_z)/9.8)
    rib_edge = arch * lobe((z-arch_z-9.)/11.)
    waist = lobe((x-55.)/19., (z-650.)/41., (y+20.)/37.)
    hip_z = 594. + .60*ax
    iliac = lobe((x-47.)/22., (z-hip_z)/12., (y+38.)/26.)
    hip = lobe((x-62.)/24., (z-588.)/39., (y+23.)/51.)
    belly = lobe(x/35., (z-631.)/56.) * front_core
    oblique = lobe((x-35.+.10*(z-633.))/10., (z-633.)/25.) * front_core
    navel = lobe(x/6.6, (z-626.)/9.) * front_core
    linea = lobe(x/4.8, (z-661.)/25.) * front_core

    # Interrupted front plane of thigh. Kneecap contrasts with soft inner knee.
    thigh_x = x - (47. + .044*(z-362.))
    thigh = lobe((z-439.)/77.)
    front_leg = smooth(14., -27., y)
    quad = thigh * lobe((thigh_x-4. + .06*(z-430.))/25.) * front_leg
    adductor = thigh * lobe((thigh_x+34.)/14., (y+12.)/44.)
    side_leg = thigh * lobe((thigh_x-40.)/17., y/35.)
    inner_knee = lobe((x-24.)/16., (z-337.)/27., (y+9.)/32.)
    knee = lobe((z-311.)/38.)
    patella = lobe((x-46.)/24., (z-313.)/23., (y+22.)/23.)
    knee_tip = lobe(((x-46.)/16.)**2, (z-319.+.15*(x-46.))/12., (y+23.)/16.)
    knee_fold = lobe((x-46.)/26., (z-300.-.009*(x-46.)**2)/7., (y+16.)/19.)
    hock = lobe((x-46.)/23., (z-315.)/25., (y-41.)/19.)
    calf = lobe((z-245.)/47.)
    shin = lobe((x-53.)/12., (z-253.)/43., (y+4.)/15.)

    # R: warm pigment. B stays independent, especially at the elbow.
    warm = (.031 + .30*cap + .063*cap_crease + .078*deltoid
            + .085*bicep*(.48+.52*inside) + .057*radius + .49*elbow
            + .119*tip + .060*crease + .15*wrist + .135*clavicle
            + .058*notch + .058*neckline + .048*chest + .054*blade
            + .13*waist + .069*rib + .16*iliac + .055*belly
            + .062*hip + .114*navel + .05*thigh + .108*adductor
            + .073*side_leg + .265*knee + .325*patella + .17*inner_knee
            + .06*hock + .039*calf)
    # G: anatomy around a neutral centre. Broad volumes, sparse short recesses.
    form = (.089*cap - .194*cap_crease + .11*deltoid*arm_front
            + .122*bicep*(arm_front*.9-inside*.84) + .081*radius*arm_front
            - .053*elbow + .101*tip - .165*crease - .05*wrist
            - .261*notch - .202*hollow + .167*collar_ridge - .084*collar_below
            + .054*neckline + .047*chest + .082*blade - .088*spine
            - .126*rib + .093*rib_edge - .157*waist + .131*iliac
            + .073*belly - .088*oblique - .135*navel - .056*linea
            + .102*quad - .126*adductor - .075*side_leg
            - .057*inner_knee + .065*patella + .099*knee_tip
            - .141*knee_fold - .127*hock + .080*shin)
    # B: gloss eligibility only. The light/view response is evaluated in UE.
    gloss = (.267 + .218*cap + .47*cap_tip - .121*cap_crease
             + .097*deltoid + .159*bicep*arm_front + .128*radius
             - .085*elbow + .121*tip - .081*crease
             + .255*collar_ridge - .143*hollow - .142*notch
             + .070*blade + .060*chest + .105*rib_edge - .053*rib
             - .105*waist + .176*iliac + .068*belly - .199*navel
             + .136*quad - .126*adductor + .16*patella
             + .475*knee_tip - .123*knee_fold - .167*hock + .142*shin)
    # Local sheen eligibility. Short, paired daubs stay registered to an
    # anatomical high point. UE still decides whether there is any highlight.
    shoulder_dash = lobe((x-92.)/5.1, (z-785.+.61*(x-92.))/1.72, (y+10.)/10.)
    shoulder_dot = lobe((x-99.)/1.60, (z-779.)/1.85, (y+8.)/10.)
    arm_dash = lobe((along-54.)/9.3, (outer-7.5+.008*(along-54.)**2)/1.82, (y+10.)/10.)
    hip_gloss = lobe((x-44.)/8., (z-618.-.46*(x-44.))/2.45, (y+46.)/10.)
    thigh_dash = lobe((x-56.+.13*(z-439.))/3.6, (z-439.)/14., (y+47.)/8.)
    gloss = np.minimum(gloss*.91,.79)
    dab = np.maximum.reduce([shoulder_dash, shoulder_dot, arm_dash, hip_gloss, thigh_dash])
    gloss += (1.-gloss)*smooth(.06,.64,dab)
    # A: local softness of the form transition only, never the cast shadow.
    softness = (.112*cap + .152*bicep + .086*radius - .147*elbow
                - .074*crease - .119*clavicle - .075*notch - .104*collar_ridge
                + .103*chest + .092*belly - .044*rib - .049*iliac
                + .148*thigh - .159*knee - .086*patella + .114*calf)
    t = np.stack([warm, form, gloss, softness], axis=-1)
    return np.clip(NEUTRAL + t * neutral_neck[:,None], 0., 1.)

def raster(uv, tri):
    atlas = np.full((SIZE,SIZE,3), np.nan, dtype=np.float32)
    for t, p in zip(uv * SIZE - .5, tri):
        x0, y0 = np.maximum(np.ceil(t.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.floor(t.max(0)).astype(int) + 1, SIZE)
        if x0>=x1 or y0>=y1:
            continue
        (bx,by),(cx,cy) = t[1:] - t[0]
        det = bx * cy - by * cx
        if abs(det)<1e-10:
            continue
        u = np.arange(x0,x1)[None,:] - t[0,0]
        v = np.arange(y0,y1)[:,None] - t[0,1]
        b = (u * cy - v * cx) / det
        c = (v * bx - u * by) / det
        h = (b>=-1e-7) & (c>=-1e-7) & (b+c<=1.0000001)
        atlas[y0:y1,x0:x1][h] = p[0] + b[h,None]*(p[1]-p[0]) + c[h,None]*(p[2]-p[0])
    return atlas

def expand(a, hit, pixels):
    # Extend each shell to its nearest frontier before mip generation.
    known = hit.copy()
    for _ in range(pixels):
        pads = np.pad(known,1)
        touch = np.zeros_like(known)
        for i in range(3):
            for j in range(3):
                touch |= pads[i:i+SIZE,j:j+SIZE]
        y,x = np.nonzero(touch & ~known)
        if not len(y):
            break
        total = np.zeros((len(y),4), dtype=np.float32)
        w = np.zeros(len(y), dtype=np.float32)
        for dy in [-1,0,1]:
            for dx in [-1,0,1]:
                if dx==0 and dy==0:
                    continue
                xx,yy=np.clip(x+dx,0,SIZE-1),np.clip(y+dy,0,SIZE-1)
                weight = known[yy,xx].astype(np.float32) * (1. if dx*dy==0 else .7071)
                total += a[yy,xx] * weight[:,None]
                w += weight
        a[y,x] = total / w[:,None]
        known |= touch

def sample(a, uv):
    x, y = (uv*SIZE-.5).T
    i,j = np.floor(x).astype(int),np.floor(y).astype(int)
    u,v = (x-i)[:,None], (y-j)[:,None]
    return ((1.-u)*a[j,i]+u*a[j,i+1])*(1.-v)+((1.-u)*a[j+1,i]+u*a[j+1,i+1])*v

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('data',type=Path)
    ap.add_argument('--out', type=Path, default=Path(__file__).parent)
    args=ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    f=np.load(args.data,allow_pickle=False)
    mats=f['names'][f['mat']]
    body=mats=='LS Body'
    idx=f['idx'][body]
    uv=f['uv'][body]
    neck=np.intersect1d(idx,f['idx'][mats=='LS Face SDF'])
    assert len(neck)==62 and len(idx)==14094 and uv.min()>.001 and uv.max()<.999, 'Calibrate landmarks to this mesh first'
    p=f['pos'][idx]*1000
    atlas=raster(uv,p)
    hit=np.isfinite(atlas[:,:,0])
    image=np.empty((SIZE,SIZE,4),dtype=np.float32)
    image[:]=NEUTRAL
    y,x=np.nonzero(hit)
    for start in range(0,len(y),196608):
        sl=slice(start,start+196608)
        image[y[sl],x[sl]]=skin(atlas[y[sl],x[sl]])
    expand(image,hit,18)
    data=np.rint(np.clip(image,0.,1.)*255).astype('u1')
    out=args.out/'SkinControl.png'
    Image.fromarray(data).save(out,compress_level=5)
    assert np.array_equal(data,np.asarray(Image.open(out)))
    # Compare bilinear values at all duplicate UV corners at a shared vertex.
    corners=uv.reshape(-1,2)
    ids=idx.ravel()
    samples=sample(data,corners)
    lo=np.full((len(f['pos']),4),np.inf)
    hi=np.full((len(f['pos']),4),-np.inf)
    np.minimum.at(lo,ids,samples)
    np.maximum.at(hi,ids,samples)
    split=np.unique(np.column_stack((ids,corners)),axis=0)
    vertices,count=np.unique(split[:,0].astype(int),return_counts=True)
    seam=vertices[count>1]
    error=hi[seam]-lo[seam]
    nerr=abs(samples[np.isin(ids,neck)]-np.rint(NEUTRAL*255))
    s=data[hit]
    stats={'size':SIZE,'pixels':len(s),'padding':18,'triangles':len(idx),
           'neck_points':len(neck),'neck_error_8bit':round(float(nerr.max()),4),
           'split_points':len(seam),'seam_error_mean_8bit':np.mean(error,axis=0).round(3).tolist(),
           'seam_error_max_8bit':np.max(error,axis=0).round(3).tolist(),
           'percentiles_0_5_50_95_100':np.percentile(s,[0,5,50,95,100],axis=0).round(2).tolist()}
    print(json.dumps(stats,indent=2))
    (args.out/'skin_control_stats.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf-8')
    assert len(s)>2500000 and nerr.max()<1. and error.max()<6., 'Inspect body UVs and seam errors'
if __name__=='__main__':
    main()
