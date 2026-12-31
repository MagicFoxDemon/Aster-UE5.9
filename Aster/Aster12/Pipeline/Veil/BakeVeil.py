"""Local data bake for the paired VRoid 2.18.1 white shirt. Python 3.10+, NumPy.
python BakeVeil.py AvatarSample_A.vrm [测试人形.vrm]
Only reads the Tops and Bottoms meshes. No body silhouettes or screenshot colours.
"""
from pathlib import Path
import json, struct, sys, zlib
import numpy as np

N = 2048
ROOT = Path(__file__).resolve().parent


def surfaces(source):
    f = Path(source).read_bytes()
    size = int.from_bytes(f[12:16], 'little')
    j = json.loads(f[20:20+size])
    assert f[:4] == b'glTF' and j['asset']['generator'] == 'VRoid Studio-2.18.1'
    assert j['meshes'][1]['name'].startswith('Body')
    def array(index):
        a = j['accessors'][index]
        v = j['bufferViews'][a['bufferView']]
        assert not v.get('byteStride')
        base = 28+size+v.get('byteOffset',0)+a.get('byteOffset',0)
        shape = (a['count'], dict(SCALAR=1,VEC2=2,VEC3=3)[a['type']])
        return np.frombuffer(f, {5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
                             count=int(np.prod(shape)),offset=base).reshape(shape)
    out={}
    for p in j['meshes'][1]['primitives']:
        tag = j['materials'][p['material']]['name']
        kind = 'Tops' if 'Tops_01_' in tag else 'Bottoms' if 'Bottoms_01_' in tag else None
        if not kind:continue
        idx = array(p['indices']).reshape(-1,3)
        a = p['attributes']
        out[kind] = (array(a['POSITION'])[idx].astype(float)*1000,
                     array(a['TEXCOORD_0'])[idx].astype(float)*N)
    assert len(out['Tops'][0])==2934 and len(out['Bottoms'][0])==700
    return out


def png(path,rgb):
    def chunk(tag,d):
        return struct.pack('>I',len(d))+tag+d+struct.pack('>I',zlib.crc32(tag+d))
    h,w,n = rgb.shape
    assert rgb.dtype==np.uint8 and n in (3,4)
    delta=rgb.copy()
    delta[:,1:] -= rgb[:,:-1]
    raw=b''.join(b'\1'+r.tobytes() for r in delta)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6 if n==4 else 2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(raw,7))+chunk(b'IEND',b''))


def sat(t):return np.clip(t,0,1)
def smooth(a,b,t):
    t=sat((t-a)/(b-a))
    return t*t*(3-2*t)
def bell(x):return np.exp(-x*x)
def band(x,a,b,w):return smooth(a-w,a,x)*smooth(b+w,b,x)


def mesh_grid(top,uv):
    # Each triangle carries a separate island ID. Positive X is the character's left.
    ids = np.zeros((N,N),np.uint8)
    points = np.zeros((N,N,3),np.float32)
    for verts,p in zip(top,uv):
        if p[:,1].mean()>425:id_ = 1
        elif abs(p[:,0].mean()-1024)<300 and np.max(np.abs(verts[:,0]))<75:id_ = 7
        else:id_ = 3 if verts[:,0].mean()>0 else 4
        x,y = p.T-.5
        yy,xx=np.mgrid[int(np.ceil(y.min())):int(np.floor(y.max()))+1,
                       int(np.ceil(x.min())):int(np.floor(x.max()))+1]
        d=(x[0]-x[2])*(y[1]-y[2])-(x[1]-x[2])*(y[0]-y[2])
        if not abs(d)>1e-6:continue
        a=((xx-x[2])*(y[1]-y[2])-(yy-y[2])*(x[1]-x[2]))/d
        b=((yy-y[2])*(x[0]-x[2])-(xx-x[2])*(y[0]-y[2]))/d
        c=1-a-b
        use=(a>=-1e-6)&(b>=-1e-6)&(c>=-1e-6)
        points[yy[use],xx[use]]=np.stack((a[use],b[use],c[use]),1)@verts
        ids[yy[use],xx[use]]=id_
    return ids,points


def skirt_shell(verts):
    # Rasterize triangle intersections with radial XZ rays at each height.
    # The skirt is star-shaped about the bind-space Y axis. Use the nearest
    # OUTER textile intersection at each height, never a hidden body layer.
    count=2048
    h=np.arange(700.,1041.,.5)
    phi=np.arange(count)*np.pi*2/count
    grid=np.zeros((h.size,count),np.float32)
    for tri in verts:
        angles=np.unwrap(np.arctan2(tri[:,0],tri[:,2]))
        idx=np.arange(np.floor(angles.min()*count/(2*np.pi)),np.ceil(angles.max()*count/(2*np.pi))+1,dtype=int)%count
        y=np.flatnonzero((h>=tri[:,1].min())&(h<=tri[:,1].max()))
        if not len(y):continue
        uk,vk=np.meshgrid(idx,y)
        origin=np.stack((np.zeros_like(vk),h[vk],np.zeros_like(vk)),axis=-1)
        ray=np.stack((np.sin(phi[uk]),np.zeros_like(uk),np.cos(phi[uk])),axis=-1)
        e1,e2=tri[1]-tri[0],tri[2]-tri[0]
        p=np.cross(ray,e2)
        det=p@e1
        mask=np.abs(det)>1e-7
        det=np.where(mask,det,1)
        d=origin-tri[0]
        q=np.cross(d,e1)
        a=(d*p).sum(-1)/det
        b=(q*ray).sum(-1)/det
        r=(q@e2)/det
        mask&=(a>=-1e-5)&(b>=-1e-5)&(a+b<=1.00001)&(r>0)
        grid[vk[mask],uk[mask]]=np.maximum(grid[vk[mask],uk[mask]],r[mask])
    return grid


def skirt_transfer(x,y,z,shirt,shell):
    # Retain a few millimeters of feather near the upper edge.
    a=np.floor(np.arctan2(x,z)*shell.shape[1]/(2*np.pi)+.5).astype(int)%shell.shape[1]
    h=np.clip(np.rint((y-700)*2).astype(int),0,len(shell)-1)
    distance=np.sqrt(x*x+z*z)-shell[h,a]
    top=(len(shell)-1-np.argmax(shell[::-1]>0,axis=0))*.5+700
    gain=(1.-smooth(6.,46.,distance))*.81+.13
    value=gain*smooth(-3.,16.,top[a]-y)*(shell[h,a]>0)*(distance>=-.5)*shirt
    return value,distance


def fbm(x,y,z):
    # 3-D field, continuous across sleeve and center-back UV seams.
    gen=np.random.default_rng(431)
    val=np.zeros_like(x)
    for freq,amp in ((71,.19),(35,.15),(17,.117),(8,.094),(4,.058),(2,.042)):
        table=gen.uniform(-1,1,size=(64,64,64)).astype('f')
        a=x/freq;b=y/(1.21*freq);c=z/freq
        i=np.floor(a).astype(int);j=np.floor(b).astype(int);k=np.floor(c).astype(int)
        dx=smooth(0,1,a-i);dy=smooth(0,1,b-j);dz=smooth(0,1,c-k)
        for u in [0,1]:
            for v in [0,1]:
                for w in [0,1]:
                    val+=amp*table[(i+u)%64,(j+v)%64,(k+w)%64]*(dx if u else 1-dx)*(dy if v else 1-dy)*(dz if w else 1-dz)
    return sat(.50+1.45*val)


def folds(x,y,shirt,sleeve):
    # Broad, interrupted brush-like facets. Use the actual UV islands; the lines
    # originate at cuffs, shoulder joins, side seams, and the hanging lower hem.
    shadow=np.zeros_like(x)
    crest=shadow.copy()
    def mark(u,v,a,b,depth,width,bend,mask):
        p,q=b[0]-a[0],b[1]-a[1]
        length=np.hypot(p,q)
        u=u-a[0];v=v-a[1]
        s=(p*u+q*v)/length**2
        ix=np.flatnonzero(mask&(s>0)&(s<1))
        r=s[ix]
        if not len(r):return
        offset=(p*v[ix]-q*u[ix])/length-bend*4*r*(1-r)
        taper=np.power(sat(np.sin(r*np.pi)),.63)
        w=.92+width*taper*(1.32-.70*r)
        xw=offset/w
        shade=bell(xw*np.where(xw<0,.86,1.76))
        lamp=bell((xw-.84)*1.54)
        shadow[ix]+=depth*taper*(-.37*shade+.135*lamp)
        crest[ix]=np.maximum(crest[ix],sat(depth*taper*(.38*lamp+.66*bell((xw-.70)*3.73))))
    for sign in [-1,1]:
        sx=1024+(x-1024)*sign
        # Diagonals pulled inwards from side seams, long folds toward hem.
        marks=[((1314,753),(1193,876),.63,15,11),
               ((1308,814),(1226,869),.55,9,1.5),
               ((1331,872),(1134,1024+16*sign),.64,22,18*sign),
               ((1310,929),(1195,996),.76,11,-5),
               ((1318,998),(1092+20*sign,1182),.85,24,-14),
               ((1295,1084),(1238,1244),.8,13,9*sign),
               ((1112,1304),(1135,1136),.99,17,5*sign),
               ((1189,1297),(1224,1109),.74,24,8*sign),
               ((1219,1281),(1242,1196),.81,9,-3),
               ((1273,1281),(1295,1174),.72,14,-2),
               ((1076,1287),(1075,1187),.54,12,-5),
               ((1107,469),(1213,646),.60,16,-10),
               ((1238,451),(1191,601),.62,16,-11),
               ((1285,472),(1233,639),.71,14,-6),
               ((1271,648),(1238,740),.53,9,4),
               ((1339,785),(1469,920),.72,18,7),
               ((1348,900),(1522,1158),.62,28,-20),
               ((1351,963),(1443,1046),.62,12,3),
               ((1374,1254),(1436,1077),.78,12,-5),
               ((1442,1303),(1481,1120),.81,17,-6),
               ((1536,1325),(1544,1004),.81,26,9),
               ((1583,1339),(1599,1151),.59,15,8),
               ((1410,457),(1472,699),.57,18,-16),
               ((1455,466),(1470,617),.51,11,-4)]
        for a,b,depth,width,bend in marks:mark(sx,y,a,b,depth,width,bend,shirt)
        tx=2048-sx
        marks=[((220,395),(339,276),.63,14,-12),
               ((261,392),(324,319),.76,9,-5),
               ((252,22),(295,95),.65,12,-5),
               ((250,125),(315,238),.77,11,7),
               ((254,223),(372,274),.63,17,7),
               ((394,393),(467,229),.78,14,13),
               ((450,401),(426,330),.96,8,7),
               ((477,393),(438,266),.68,13,-10),
               ((415,17),(468,116),.60,15,6),
               ((452,52),(472,184),.52,12,-3),
               ((710,379),(541,255),.74,17,-10),
               ((760,287),(624,267),.7,17,13),
               ((714,86),(590,186),.38,16,7),
               ((692,168),(586,243),.49,15,7)]
        for a,b,depth,width,bend in marks:mark(tx,y,a,b,depth,width,bend,sleeve)
    return sat(.5+shadow),crest


def edge_dist(ids,steps=20):
    mask=ids>0
    d=np.zeros(ids.shape,np.uint8)
    for _ in range(steps):
        d+=mask
        mask=mask&np.roll(mask,1,0)&np.roll(mask,-1,0)&np.roll(mask,1,1)&np.roll(mask,-1,1)
    return d


def load_image_rgba(path):
    """Read an 8-bit PNG into a float32 [0,1] RGBA array without external deps."""
    from PIL import Image
    return np.asarray(Image.open(path).convert('RGBA'), dtype=np.float32) / 255.0


def load_under_sources(source):
    f = Path(source).read_bytes()
    size = int.from_bytes(f[12:16], 'little')
    j = json.loads(f[20:20+size])
    def array(index):
        a = j['accessors'][index]
        v = j['bufferViews'][a['bufferView']]
        assert not v.get('byteStride')
        base = 28+size+v.get('byteOffset',0)+a.get('byteOffset',0)
        shape = (a['count'], dict(SCALAR=1,VEC2=2,VEC3=3)[a['type']])
        return np.frombuffer(f, {5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],
                             count=int(np.prod(shape)),offset=base).reshape(shape)
    out = {}
    for p in j['meshes'][1]['primitives']:
        tag = j['materials'][p['material']]['name']
        kind = 'Body' if 'Body_00_' in tag else 'Tops' if 'Tops_01_' in tag else 'Bottoms' if 'Bottoms_01_' in tag else None
        if not kind: continue
        idx = array(p['indices']).reshape(-1, 3)
        a = p['attributes']
        out[kind] = (
            array(a['POSITION'])[idx].astype(np.float32) * 1000.0,
            array(a['NORMAL'])[idx].astype(np.float32),
            array(a['TEXCOORD_0'])[idx].astype(np.float32),
        )
    return out


def rasterize_normals(nrm_tris, uv_tris):
    normals = np.zeros((N, N, 3), np.float32)
    mask = np.zeros((N, N), bool)
    uv_px = uv_tris * N
    for ntri, p in zip(nrm_tris, uv_px):
        x, y = p.T - .5
        y0, y1 = max(0, int(np.ceil(y.min()))), min(N-1, int(np.floor(y.max())))
        x0, x1 = max(0, int(np.ceil(x.min()))), min(N-1, int(np.floor(x.max())))
        if y1 < y0 or x1 < x0: continue
        yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
        d = (x[0]-x[2])*(y[1]-y[2]) - (x[1]-x[2])*(y[0]-y[2])
        if not abs(d) > 1e-6: continue
        a = ((xx-x[2])*(y[1]-y[2]) - (yy-y[2])*(x[1]-x[2])) / d
        b = ((yy-y[2])*(x[0]-x[2]) - (xx-x[2])*(y[0]-y[2])) / d
        c = 1 - a - b
        use = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        if not np.any(use): continue
        nv = a[use, None]*ntri[0] + b[use, None]*ntri[1] + c[use, None]*ntri[2]
        normals[yy[use], xx[use]] = nv
        mask[yy[use], xx[use]] = True
    ln = np.linalg.norm(normals, axis=-1, keepdims=True)
    normals[mask] /= np.maximum(1e-6, ln[mask])
    return normals


def dilate_rgba(arr, valid, passes=12):
    out = arr.copy()
    seen = valid.copy()
    for _ in range(passes):
        growth = np.zeros_like(seen)
        for axis, delta in [(0,1),(0,-1),(1,1),(1,-1)]:
            take = np.roll(seen, delta, axis) & ~seen & ~growth
            k, j = np.where(take)
            if len(k) == 0: continue
            out[k, j] = out[(k-(axis==0)*delta)%N, (j-(axis==1)*delta)%N]
            growth |= take
        seen |= growth
    return out


def sample_tex_bilinear(tex, u, v):
    h, w = tex.shape[:2]
    x = np.clip(u, 0.0, 1.0) * (w - 1)
    y = np.clip(v, 0.0, 1.0) * (h - 1)
    x0 = np.floor(x).astype(np.int32); y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1); y1 = np.minimum(y0 + 1, h - 1)
    fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    c00 = tex[y0, x0]; c10 = tex[y0, x1]; c01 = tex[y1, x0]; c11 = tex[y1, x1]
    return (c00*(1-fx) + c10*fx)*(1-fy) + (c01*(1-fx) + c11*fx)*fy


def bake_under_layers(source, ids, xyz):
    """Raycast a 5-ray inward cone bundle from Tops against visible Body (skin + blue bra) and Bottoms (skirt)."""
    print('Baking true underlying layers (skin + blue bra + skirt)...', flush=True)
    under = load_under_sources(source)
    body_tex = load_image_rgba(ROOT / 'Color' / 'T_V_BodyNew.png')
    skirt_tex = load_image_rgba(ROOT / 'Color' / 'T_V_Bottoms.png')
    bpos, _, buv = under['Body']
    spos, _, suv = under['Bottoms']
    _, tnrm, tuv = under['Tops']
    nrm_grid = rasterize_normals(tnrm, tuv)

    # Filter Body triangles to visible alpha > 0.5 at centroid or vertices
    b_tri_a = np.maximum.reduce([
        sample_tex_bilinear(body_tex, buv[:, i, 0], buv[:, i, 1])[:, 3] for i in range(3)
    ] + [sample_tex_bilinear(body_tex, buv[:, :, 0].mean(1), buv[:, :, 1].mean(1))[:, 3]])
    b_keep = b_tri_a > 0.5
    bpos = bpos[b_keep]; buv = buv[b_keep]

    all_pos = np.concatenate([bpos, spos], axis=0)
    all_uv = np.concatenate([buv, suv], axis=0)
    all_is_skirt = np.concatenate([np.zeros(len(bpos), bool), np.ones(len(spos), bool)])

    # Filter out legs/head far outside shirt reach for speed
    t_ymin, t_ymax = float(under['Tops'][0][..., 1].min()) - 70.0, float(under['Tops'][0][..., 1].max()) + 70.0
    yc = all_pos[..., 1]
    keep_y = (yc.max(1) >= t_ymin) & (yc.min(1) <= t_ymax)
    all_pos = all_pos[keep_y]; all_uv = all_uv[keep_y]; all_is_skirt = all_is_skirt[keep_y]

    # Precompute triangle edge data
    ta = all_pos[:, 0]; e1 = all_pos[:, 1] - ta; e2 = all_pos[:, 2] - ta
    tmin_xy = all_pos[:, :, :2].min(1); tmax_xy = all_pos[:, :, :2].max(1)

    # Spatial 2D (X, Y) grid with cell size 36 mm and margin 42 mm
    step_mm = 36.0
    margin = 42.0
    ox = -660.0; oy = 700.0
    gx_n = int(np.ceil((660.0 - ox) / step_mm)) + 1
    gy_n = int(np.ceil((1420.0 - oy) / step_mm)) + 1
    cell_tris = {}
    c_x0 = np.clip(((tmin_xy[:, 0] - margin - ox) / step_mm).astype(int), 0, gx_n - 1)
    c_x1 = np.clip(((tmax_xy[:, 0] + margin - ox) / step_mm).astype(int), 0, gx_n - 1)
    c_y0 = np.clip(((tmin_xy[:, 1] - margin - oy) / step_mm).astype(int), 0, gy_n - 1)
    c_y1 = np.clip(((tmax_xy[:, 1] + margin - oy) / step_mm).astype(int), 0, gy_n - 1)
    for ti in range(len(all_pos)):
        for gy in range(c_y0[ti], c_y1[ti] + 1):
            for gx in range(c_x0[ti], c_x1[ti] + 1):
                cell_tris.setdefault((gx, gy), []).append(ti)
    cell_tris = {k: np.asarray(v, dtype=np.int32) for k, v in cell_tris.items()}

    # Work at 512x512 for fast 5-ray cone coverage & smooth silhouette, then bilinear upsample
    S = 512
    sub_ids = ids[2::4, 2::4]
    sub_xyz = xyz[2::4, 2::4]
    sub_nrm = nrm_grid[2::4, 2::4]
    sv, su = np.nonzero(sub_ids)
    pts = sub_xyz[sv, su]
    nrms = sub_nrm[sv, su]
    nlen = np.linalg.norm(nrms, axis=1, keepdims=True)
    nrms = np.where(nlen > 1e-4, nrms / np.maximum(nlen, 1e-4), np.array([0., 0., 1.], np.float32))

    # Build orthonormal tangent frame for 4 tilted cone rays (~18 degrees)
    ref_up = np.where(np.abs(nrms[:, 1:2]) < 0.9, np.array([[0., 1., 0.]], np.float32), np.array([[1., 0., 0.]], np.float32))
    t1 = np.cross(ref_up, nrms); t1 /= np.maximum(1e-6, np.linalg.norm(t1, axis=1, keepdims=True))
    t2 = np.cross(nrms, t1)
    ang = np.sin(np.deg2rad(18.0)); ca = np.cos(np.deg2rad(18.0))
    ray_dirs = np.stack([
        -nrms,
        -ca*nrms + ang*t1,
        -ca*nrms - ang*t1,
        -ca*nrms + ang*t2,
        -ca*nrms - ang*t2,
    ], axis=1) # (M, 5, 3)

    M = len(pts)
    pgx = np.clip(((pts[:, 0] - ox) / step_mm).astype(int), 0, gx_n - 1)
    pgy = np.clip(((pts[:, 1] - oy) / step_mm).astype(int), 0, gy_n - 1)
    cell_keys = pgx * gy_n + pgy
    order = np.argsort(cell_keys)
    sorted_keys = cell_keys[order]
    splits = np.flatnonzero(np.diff(sorted_keys)) + 1
    groups = np.split(order, splits)

    out_rgb = np.zeros((M, 3), np.float32)
    out_cov = np.zeros(M, np.float32)
    out_dist = np.full(M, 45.0, np.float32)
    out_cls = np.zeros((M, 3), np.float32) # skin, bra, skirt
    has_hit = np.zeros(M, bool)

    max_dist = 62.0
    offset_start = 2.5

    def ray_batch(orig, rdir, tids):
        """orig: (K,3), rdir: (K,3), tids: (T,) -> hit_ok, dist, u, v, tid"""
        ea1 = e1[tids]; ea2 = e2[tids]; at = ta[tids]
        # Broadcast (K, T, 3) in chunks to stay memory friendly
        K = len(orig)
        best_t = np.full(K, max_dist + offset_start, np.float32)
        best_u = np.zeros(K, np.float32)
        best_v = np.zeros(K, np.float32)
        best_idx = np.full(K, -1, np.int32)
        chunk = max(1, min(128, 260000 // max(1, len(tids))))
        for s0 in range(0, K, chunk):
            s1 = min(K, s0 + chunk)
            ro = orig[s0:s1, None, :]
            rd = rdir[s0:s1, None, :]
            pvec = np.cross(rd, ea2[None, :, :])
            det = np.einsum('kti,ti->kt', pvec, ea1)
            ok = np.abs(det) > 1e-6
            inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
            tvec = ro - at[None, :, :]
            u = np.einsum('kti,kti->kt', tvec, pvec) * inv
            qvec = np.cross(tvec, ea1[None, :, :])
            v = np.einsum('ki,kti->kt', rdir[s0:s1], qvec) * inv
            t = np.einsum('ti,kti->kt', ea2, qvec) * inv
            ok &= (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & (t >= 0.0) & (t < max_dist + offset_start)
            t_masked = np.where(ok, t, 1e9)
            arg = np.argmin(t_masked, axis=1)
            mn = t_masked[np.arange(s1 - s0), arg]
            hit = mn < 1e8
            sub_idx = np.flatnonzero(hit) + s0
            if len(sub_idx):
                harg = arg[hit]
                best_t[sub_idx] = mn[hit]
                best_u[sub_idx] = u[hit, harg]
                best_v[sub_idx] = v[hit, harg]
                best_idx[sub_idx] = tids[harg]
        return best_idx >= 0, np.maximum(0.0, best_t - offset_start), best_u, best_v, best_idx

    for grp in groups:
        k_val = int(cell_keys[grp[0]])
        gx, gy = k_val // gy_n, k_val % gy_n
        tids = cell_tris.get((gx, gy))
        if tids is None or len(tids) == 0: continue
        orig = pts[grp] + nrms[grp] * offset_start
        sum_col = np.zeros((len(grp), 3), np.float32)
        sum_cls = np.zeros((len(grp), 3), np.float32)
        sum_w = np.zeros(len(grp), np.float32)
        min_d = np.full(len(grp), 45.0, np.float32)
        hit_cnt = np.zeros(len(grp), np.float32)
        for ri in range(5):
            w_ray = 1.6 if ri == 0 else 0.85
            hk, hd, hu, hv, hi = ray_batch(orig, ray_dirs[grp, ri], tids)
            if not np.any(hk): continue
            gi = np.flatnonzero(hk)
            ti = hi[hk]
            uv_hit = (1 - hu[hk] - hv[hk])[:, None]*all_uv[ti, 0] + hu[hk, None]*all_uv[ti, 1] + hv[hk, None]*all_uv[ti, 2]
            sk_mask = all_is_skirt[ti]
            col = np.zeros((len(gi), 3), np.float32)
            cls = np.zeros((len(gi), 3), np.float32)
            if np.any(~sk_mask):
                bm = ~sk_mask
                rgba = sample_tex_bilinear(body_tex, uv_hit[bm, 0], uv_hit[bm, 1])
                rgb = rgba[:, :3]
                is_bra = (rgb[:, 2] - rgb[:, 0] > 22.0/255.0) & (rgb[:, 2] > 165.0/255.0)
                cal = rgb.copy()
                # Warm rosy-peach skin calibration
                sm = ~is_bra
                if np.any(sm):
                    cal[sm, 0] = np.clip(rgb[sm, 0] * 1.01, 0.0, 1.0)
                    cal[sm, 1] = np.clip(rgb[sm, 1] * 0.90, 0.0, 1.0)
                    cal[sm, 2] = np.clip(rgb[sm, 2] * 0.84, 0.0, 1.0)
                # Crisp sky-blue bra calibration
                if np.any(is_bra):
                    cal[is_bra, 0] = np.clip(np.power(np.maximum(rgb[is_bra, 0], 1e-3), 1.32) * 0.80, 0.0, 1.0)
                    cal[is_bra, 1] = np.clip(np.power(np.maximum(rgb[is_bra, 1], 1e-3), 1.14) * 0.91, 0.0, 1.0)
                    cal[is_bra, 2] = np.clip(np.power(np.maximum(rgb[is_bra, 2], 1e-3), 1.02) * 1.00, 0.0, 1.0)
                col[bm] = cal
                cls[bm, 0] = sm.astype(np.float32)
                cls[bm, 1] = is_bra.astype(np.float32)
            if np.any(sk_mask):
                srgba = sample_tex_bilinear(skirt_tex, uv_hit[sk_mask, 0], uv_hit[sk_mask, 1])
                col[sk_mask] = np.clip(srgba[:, :3] * np.array([0.85, 0.87, 0.97], np.float32), 0.0, 1.0)
                cls[sk_mask, 2] = 1.0
            sum_col[gi] += col * w_ray
            sum_cls[gi] += cls * w_ray
            sum_w[gi] += w_ray
            min_d[gi] = np.minimum(min_d[gi], hd[hk])
            hit_cnt[gi] += w_ray

        ok_g = sum_w > 0
        out_rgb[grp[ok_g]] = sum_col[ok_g] / sum_w[ok_g, None]
        out_cls[grp[ok_g]] = sum_cls[ok_g] / sum_w[ok_g, None]
        out_dist[grp[ok_g]] = np.clip(min_d[ok_g], 0.0, 45.0)
        frac = hit_cnt / (1.6 + 4.0 * 0.85)
        loose_atten = 1.0 - smooth(28.0, 62.0, min_d)
        out_cov[grp] = sat(frac * np.where(ok_g, 0.28 + 0.72 * loose_atten, 0.0))
        has_hit[grp] = ok_g

    # Put back into 512x512 grids, dilate hit colors into misses, then upsample to 2048x2048
    from PIL import Image
    col_s = np.zeros((S, S, 4), np.float32)
    dat_s = np.zeros((S, S, 4), np.float32)
    dat_s[..., 0] = 1.0 # default clearance = 45mm
    col_s[sv, su, :3] = out_rgb
    col_s[sv, su, 3] = out_cov
    dat_s[sv, su, 0] = out_dist / 45.0
    dat_s[sv, su, 1:4] = out_cls

    # Dilate RGB of hit pixels into non-hit shirt pixels so edges don't bleed black
    hit_mask_s = np.zeros((S, S), bool)
    hit_mask_s[sv, su] = has_hit
    rgb_only = col_s[..., :3].copy()
    seen_rgb = hit_mask_s.copy()
    for _ in range(16):
        growth = np.zeros_like(seen_rgb)
        for axis, delta in [(0,1),(0,-1),(1,1),(1,-1)]:
            take = np.roll(seen_rgb, delta, axis) & ~seen_rgb & ~growth
            k, j = np.where(take)
            if len(k) == 0: continue
            rgb_only[k, j] = rgb_only[(k-(axis==0)*delta)%S, (j-(axis==1)*delta)%S]
            growth |= take
        seen_rgb |= growth
    col_s[..., :3] = rgb_only

    # Upsample each channel independently as 'L' so Pillow never premultiplies RGB by Alpha!
    def up(arr):
        u8 = np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)
        ch = [np.asarray(Image.fromarray(u8[..., i], mode='L').resize((N, N), Image.Resampling.BILINEAR), dtype=np.uint8) for i in range(4)]
        return np.stack(ch, axis=-1)

    valid_full = ids > 0
    under_col_full = up(col_s)
    under_dat_full = up(dat_s)
    under_col_full = dilate_rgba(under_col_full, valid_full, passes=12)
    under_dat_full = dilate_rgba(under_dat_full, valid_full, passes=12)
    png(ROOT / 'T_VeilUnderColor.png', under_col_full)
    png(ROOT / 'T_VeilUnderData.png', under_dat_full)
    print('UNDER_BAKE_OK hit_pct=%.1f%% bra_pct=%.1f%% skin_pct=%.1f%% skirt_pct=%.1f%% dist_p50=%.1fmm' % (
        100*has_hit.mean(),
        100*(out_cls[:,1]>0.5).mean(),
        100*(out_cls[:,0]>0.5).mean(),
        100*(out_cls[:,2]>0.5).mean(),
        float(np.median(out_dist[has_hit])) if np.any(has_hit) else 45.0,
    ), flush=True)


def bake(geo, source):
    ids,xyz=mesh_grid(*geo['Tops'])
    dist=edge_dist(ids)
    v,u=np.nonzero(ids)
    labels=ids[v,u]
    x,y,z=xyz[v,u].T
    sleeve=(labels==3)|(labels==4)
    collar=labels==7
    trunk=labels==1
    px=u.astype('f')+.5
    py=v.astype('f')+.5
    mirrored=np.minimum(px,N-px)
    front=trunk&(mirrored>711)
    back=trunk&~front
    coat=np.where(front,1,np.where(back,2,labels)).astype('u1')
    cuff=sleeve&((mirrored<=245)|((mirrored<304)&(py>111)&(py<154)))
    coat[cuff]+=2
    hemmar=np.max(xyz[:,:,1],axis=1)
    bottoms=np.zeros(N,np.int32)
    np.maximum.at(bottoms,u,v)
    hem=(bottoms[u]-v).astype('f')
    pocket=band(px,1076,1204,5)*band(py,686,793,6)
    placket=band(px,1010.,1049.,6)
    yoke_line=618+.00047*(mirrored-400)**2
    yoke=band(py,yoke_line-4,yoke_line+5,5)*back
    cuff_edge=smooth(243,261,mirrored)*smooth(4,14,dist[v,u])
    collar_fade=smooth(494,551,py)
    side=smooth(1,16,np.abs(mirrored-711))
    sleeve_seam=smooth(9.,29.,np.minimum(py,425-py))
    double_ply=(1-.84*pocket)*(1-.82*placket)*(1-.78*yoke)
    tmask=double_ply*(.18+.82*smooth(12.,31.,hem))*(.35+.65*side)*(.06+.94*collar_fade)
    thin=(1-.82*pocket)*(1-.80*placket)*(1-.68*yoke)*(.20+.80*smooth(4.,23.,hem))*(.28+.72*side)*(.08+.92*smooth(462,524,py))
    smask=cuff_edge*sleeve_seam*(~cuff)
    pressure=smooth(8.,20.,dist[v,u])
    # Avoid the artificial seam where both sides of the center back meet.
    pressure=np.maximum(pressure,(trunk&(mirrored<426)&(py>510))*.99)
    sealed=trunk&((placket>.7)|(pocket>.7)|(yoke>.79)|(hem<15))
    coat[sealed]=8
    shade,crest=folds(px,py,trunk,sleeve)
    fiber=fbm(x,y,z)
    creases=(1.-.45*crest)*(1.-.51*smooth(.46,.12,shade))
    allow=pressure*np.where(trunk,tmask,np.where(collar,.06,.05+.95*smask*sleeve))*creases
    light=np.where(trunk,thin*pressure,np.where(collar,.08,.07+.93*smask*sleeve))*(.85+.12*fiber)*(1.-.42*crest)
    skirt,mm=skirt_transfer(x,y,z,trunk,skirt_shell(geo['Bottoms'][0]))
    # Neutral, fabric-only lining. Two subtle diagonal bands plus one narrow piped stripe.
    distance=(y-.31*x-.08*z-1081)
    band0=smooth(47.,29.,np.abs(distance))
    band1=smooth(8,2,np.abs(distance+46))
    sky=.325+.17*smooth(76.,-40.,z)+.15*(fiber-.5)
    backing=np.where(trunk,sky+.164*band0+.12*band1,.165+.13*fiber+.07*band0)
    backing=sat(backing*(1.-.61*skirt))
    backing[collar]=0.
    crease_gate=np.where(trunk,tmask,sleeve*smask)*(.45+.55*pressure)
    b=.5+(shade-.5)*crease_gate
    a=crest*crease_gate
    field=np.column_stack((allow,light,b,a))
    lining=np.column_stack((backing,skirt,fiber,coat/8.))
    print('UV pixels',len(u),'zones',np.bincount(coat).tolist())
    print('skirt overlap pixels',int((skirt>.01).sum()),'p10/50/90',np.quantile(mm[skirt>.01],[.1,.5,.9]))
    for label,data in [('T_VeilField',field),('T_VeilLining',lining)]:
        out=np.zeros((N,N,4),np.uint8)
        if label=='T_VeilField':out[...,2]=128
        out[v,u]=np.clip(data*255.+.5,0,255).astype('u1')
        seen=ids>0
        for _ in range(9):
            growth=np.zeros_like(seen)
            for axis,delta in [(0,1),(0,-1),(1,1),(1,-1)]:
                take=np.roll(seen,delta,axis)&~seen&~growth
                k,j=np.where(take)
                out[k,j]=out[(k-(axis==0)*delta)%N,(j-(axis==1)*delta)%N]
                growth|=take
            seen |= growth
        png(ROOT/(label+'.png'),out)
        print(label,np.quantile(data,[.1,.5,.9,.99],axis=0))
    touches=[]
    for U,V in [(.804,.155),(.196,.155),(.898,.155),(.102,.155),(.435,.482),(.56,.469),(.527,.54),(.44,.556),(.557,.599),(.254,.554),(.746,.554),(.42,.305),(.36,.092),(.64,.092),(.557,.352),(.504,.357),(.50,.173),(.757,.428),(.278,.43)]:
        i=int(V*N);j=int(U*N)
        q=(v==i)&(u==j)
        if not np.any(q):continue
        touches.append(dict(uv0=[U,V],zone=int(coat[q][0]),vrm_cm=(xyz[i,j].astype(float)/10).round(2).tolist(),field=np.round(field[q][0],3).tolist(),lining=np.round(lining[q][0],3).tolist()))
    (ROOT/'VeilPoints.json').write_text(json.dumps(touches,indent=2),'utf8')
    bake_under_layers(source, ids, xyz)
    assert allow[collar|cuff].max()<=0.09
    assert np.all(np.isfinite(lining)) and np.all(np.isfinite(field))
    assert all(np.any(coat==i) for i in range(1,9))


if __name__=='__main__':
    geom=surfaces(sys.argv[1])
    if len(sys.argv)>2:
        other=surfaces(sys.argv[2])
        for key in geom:
            assert all(np.array_equal(a,b) for a,b in zip(geom[key],other[key]))
    bake(geom, sys.argv[1])
