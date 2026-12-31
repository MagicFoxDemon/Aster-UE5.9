"""Blender 5.2: blender -b --disable-autoexec ../Motion/Laseta-Motion.blend -P BakePleats.py
Read only the original UV0 rest mesh. No evaluated animation, camera or reference image.
"""
from pathlib import Path
import struct, zlib
import bpy
import numpy as np

W, H = 2048, 1024
output = Path(__file__).resolve().with_name('T_LasetaPleats.png')


def rings():
    obj = bpy.data.objects['LA_Pleats']
    mesh = obj.data
    uv0 = mesh.uv_layers[0].data
    rows = {}
    panels = 0
    for f in mesh.polygons:
        if mesh.materials[f.material_index].name != 'LA_Pleats':
            continue
        uv = [(uv0[i].uv.x, 1.0-uv0[i].uv.y) for i in f.loop_indices]
        # The belt and inset armour share this slot. Keep only ID 4's chart.
        if not all(9 <= v*4096 <= 1503 for _, v in uv):
            continue
        panels += 1
        for vert, (u, v) in zip(f.vertices, uv):
            rows.setdefault(v, {})[u] = np.array(obj.matrix_world @ mesh.vertices[vert].co) * 150.
    vs = np.array(sorted(rows))
    us = np.array(sorted(rows[vs[0]]))
    assert len(vs) == 35 and len(us) == 193 and panels == 6528, 'Unexpected skirt topology'
    xyz = np.array([[rows[v][u] for u in us] for v in vs])
    assert np.allclose(xyz[:, 0], xyz[:, -1], atol=.002), 'Open circumferential seam'
    return us, vs, xyz


def profiles(us, vs, xyz):
    # Detect the concave turns and flanking ridges from the tangent angle
    # in the horizontal plane. Distances use full 3D lengths along the ring.
    e = np.diff(xyz, axis=1)
    d = np.linalg.norm(e, axis=-1)
    arc = np.column_stack((np.zeros(len(vs)), np.cumsum(d, axis=1)))
    prev = np.roll(e, 1, axis=1)
    cross = prev[..., 0]*e[..., 1] - prev[..., 1]*e[..., 0]
    turns = np.degrees(np.arctan2(cross, (prev[..., :2]*e[..., :2]).sum(-1)))
    # Detect longitudinal fold lines once; never let the response switch sides
    # along the height of the skirt. Continue through the hem onto the reverse.
    turn = np.median(turns, axis=0)
    valley = np.flatnonzero(turn < -32.)
    crest = np.flatnonzero((turn > 31.) & (turn > np.roll(turn, 1)) & (turn > np.roll(turn, -1)))
    assert len(crest) == 32 and len(valley) == 16
    px = (np.arange(W)+.5)/W
    profile = np.zeros((len(vs), W, 3))
    for k, (s, angles) in enumerate(zip(arc, turns)):
        along = np.interp(px, us, s)
        def distance(seeds):
            # Circular signed distance, in centimetres, protects the back seam.
            delta = (along[:, None]-s[seeds]+.5*s[-1]) % s[-1] - .5*s[-1]
            nearest = np.argmin(np.abs(delta), axis=1)
            return delta[np.arange(W), nearest], seeds[nearest]
        dc, ic = distance(crest)
        dv, iv = distance(valley)
        # Broaden only onto the exposed face. Inside each fold, keep both
        # lobe and slope quiet to avoid painting bright V-shaped marks.
        direction = np.sign(angles[(ic+1) % len(angles)]-angles[ic-1])
        outward = dc*direction
        width = np.where(outward > 0, .80, .31)
        level = np.clip((xyz[0, :, 2].mean()-xyz[k, :, 2].mean())/11., 0., 1.)
        taper = (.54+.46*level) * (1. if k <= 14 else .66 if k==15 else .34)
        weight = taper*np.clip(angles[ic]/62., .54, 1.)
        hollow = np.exp(-.5*(dv/.42)**2)*taper*np.clip(-angles[iv]/105., .45, 1.)
        band = np.exp(-.5*(dc/width)**2) * weight
        profile[k, :, 0] = band*(1.-.70*hollow)
        profile[k, :, 1] = hollow
        profile[k, :, 2] = np.clip(1.64*((dc/width)*band-.36*dv/.42*hollow), -1., 1.)
    y = (np.arange(H)+.5)/H
    lower = np.clip(np.searchsorted(vs, y)-1, 0, len(vs)-2)
    t = np.clip((y-vs[lower])/(vs[lower+1]-vs[lower]), 0., 1.)[:, None, None]
    tex = (1.-t)*profile[lower]+t*profile[lower+1]
    tex[y>vs[-1]+5./H] = 0.
    tex[:, :, 2] = (128.+127.*tex[:, :, 2])/255.
    assert np.isfinite(tex).all() and np.max(tex[:, :, 0])>.80
    print('WEAVE_CHANNELS', np.round(tex.min((0, 1)), 3), np.round(tex.max((0, 1)), 3))
    return np.rint(tex*255.).astype(np.uint8)


def write_png(tex):
    # RGB8, no transfer function. PNG Sub runs on each independent top-down row.
    def chunk(name, data):
        return (struct.pack('>I', len(data)) + name + data +
                struct.pack('>I', zlib.crc32(name+data)))
    delta = tex.copy()
    delta[:, 1:] = tex[:, 1:] - tex[:, :-1]
    lines = b''.join(b'\1'+row.tobytes() for row in delta)
    output.write_bytes(b'\x89PNG\r\n\x1a\n' +
                       chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
                       chunk(b'IDAT', zlib.compress(lines, 9)) + chunk(b'IEND', b''))


if __name__ == '__main__':
    write_png(profiles(*rings()))
    print('WEAVE_BAKE_READY', W, H, str(output))
