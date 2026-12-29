"""Bake the packed, linear Aster 0.8 scale field for Laseta. Requires NumPy + Pillow."""
import argparse
from pathlib import Path
import struct
import zlib
import numpy as np
from PIL import Image

SOURCE = Path('C:/Drives/3DArt/三维美术资产/角色模型/拉塞塔/龙翼直尾精修版/Paint/LD_Scales.psd')
W, H = 4096, 1024


def read_planes(path):
    """Read only the three scalar planes used in this particular 8-bit ZIP PSD."""
    data = path.read_bytes()
    if struct.unpack_from('>4sH6xHIIHH', data) != (b'8BPS', 1, 3, H, W, 8, 3):
        raise ValueError('Expected original 4096x1024 RGB8 LD_Scales.psd')
    offset = 26
    for _ in range(2):
        offset += 4 + struct.unpack_from('>I', data, offset)[0]
    count = abs(struct.unpack_from('>h', data, offset + 8)[0])
    offset += 10
    planes = []
    for i in range(count):
        *bounds, n = struct.unpack_from('>4iH', data, offset)
        offset += 18
        for _ in range(n):
            channel, size = struct.unpack_from('>hI', data, offset)
            offset += 6
            planes.append((i, channel, size, bounds))
        offset += 16 + struct.unpack_from('>I', data, offset + 12)[0]
    wanted = {(0, 1): 'pigment', (2, -2): 'joint', (3, -2): 'edge'}
    result = {}
    for i, channel, size, bounds in planes:
        if (i, channel) in wanted:
            if bounds != [0, 0, H, W] or data[offset:offset + 2] != b'\x00\x02':
                raise ValueError('Expected full-resolution ZIP layers without prediction')
            plane = zlib.decompress(data[offset + 2:offset + size])
            result[wanted[i, channel]] = np.frombuffer(plane, np.uint8).reshape(H, W)
        offset += size
    return result


def plate_ids(interior):
    """4-connected interior regions, using horizontal spans and a wrapped dorsal seam."""
    labels = np.zeros(interior.shape, np.int32)
    links = [0]

    def root(i):
        while links[i] != i:
            links[i] = links[links[i]]
            i = links[i]
        return i

    for row, mask in enumerate(interior):
        spans = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)
        for x0, x1 in spans:
            prev = np.unique(labels[row - 1, x0:x1])
            prev = prev[prev != 0]
            if prev.size:
                idx = root(prev[0])
                for p in prev[1:]:
                    links[root(p)] = idx
            else:
                idx = len(links)
                links.append(idx)
            labels[row, x0:x1] = idx
    for a, b in zip(labels[10], labels[H - 11]):
        if a and b:
            links[root(b)] = root(a)
    _, packed = np.unique([root(k) for k in range(len(links))], return_inverse=True)
    return packed[labels].astype(np.int32)


def smooth(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def diffuse(a, radius, passes=2):
    # Symmetric finite impulse response, edge clamp. Zero stays zero outside support.
    n = 2 * radius + 1
    for _ in range(passes):
        for _axis in range(2):
            p = np.pad(a, ((0, 0), (radius + 1, radius)), mode='edge')
            s = np.cumsum(p, axis=1, dtype=np.float64)
            a = ((s[:, n:] - s[:, :-n]) / n).T.astype(np.float32)
    return a


def bake(pigment, joint, edge):
    x = np.arange(W, dtype=np.float32)[None, :]
    y = np.arange(H, dtype=np.float32)[:, None]
    # 01 固有色 has disjoint green ranges on the two sides of the painted outline.
    # Use its actual antialiasing at the boundary. 03 节理暗边 bounds every cell.
    outside = np.minimum(y, H - 1 - y)
    boundary = (pigment[:H // 2] > 100).argmax(0)
    if boundary.min() != 347 or boundary.max() != 355:
        raise ValueError('Belly region does not match the original paint')
    delta = outside - boundary[None, :] + 0.5
    belly = np.where(np.abs(delta) <= 1, smooth(69, 132, pigment.astype(np.float32)),
                     (delta > 0).astype(np.float32))
    dark = joint.astype(np.float32)
    cap = smooth(25, 182, x) * (1 - smooth(4008, 4078, x))
    seam = smooth(44, 168 + 19 * belly, dark) * cap
    # At the red/gold transition the outline peaks lower than the scale grooves.
    cross = 1 - smooth(1, 4, np.abs(delta))
    seam = np.maximum(seam, cross)
    # Keep the RGB payload of the scale interiors out of transparent-PNG fill.
    alpha = np.maximum(1 / 255, belly + (1 - 2 * belly) * (0.4 * seam))

    ids = plate_ids(joint < 109)
    n = int(ids.max())
    plates = np.unique(ids[H // 2])
    if n != 395 or len(plates[plates > 0]) != 21:
        raise ValueError(f'Unexpected topology: {n} cells')
    # One stable scalar per scale or scute. Ease to neutral only in the creases.
    values = np.random.Generator(np.random.PCG64(8047)).random(n + 1, dtype=np.float32)
    values[0] = 0.5
    variation = diffuse(values[ids], 2)
    variation = 0.5 + (variation - 0.5) * cap

    # 04 纹样与刻线 is the bright lip offset towards the tip. Model a slight
    # ridge there, a hollow at 03, then a much broader convex crown. No AO.
    lip = smooth(18, 190, edge.astype(np.float32))
    shoulder = smooth(0, 45, dark)
    relief = (0.39 * diffuse(lip, 2) - 0.73 * diffuse(seam, 2)
              - 0.77 * diffuse(shoulder, 5) - 1.14 * diffuse(shoulder, 13))
    dy, dx = np.gradient(relief)
    # dP/du : dP/dv in texels, measured from LD_Scales UV0 triangle Jacobians.
    # Turn the relief gradients towards the taper, keeping the strength bounded.
    metric = np.interp(x, [180, 300, 500, 800, 1100, 1300, 1500, 1750, 2000,
                           2250, 2500, 2750, 3000, 3250, 3500, 3750, 3900, 4010],
                       [1.269, 1.039, .961, .968, .981, 1.002, 1.028, 1.075, 1.137,
                        1.209, 1.307, 1.490, 1.669, 1.974, 2.375, 3.102, 3.794, 4.764])
    dy *= smooth(10, 21, outside)
    mag = np.sqrt(dx * dx + dy * dy)
    dy *= metric.astype(np.float32)
    scale = -0.186 * np.tanh(mag / 0.20) / np.sqrt(dx * dx + dy * dy + 1e-9)
    scale *= cap * (1 - .31 * belly) * (.89 + .22 * variation)
    packed = np.stack((.5 + .5 * dx * scale, .5 + .5 * dy * scale, variation, alpha), axis=-1)
    # The dorsal UV cut sits between rows 9/10 and 1013/1014. Match its two
    # sides exactly, including the guard band used by the bilinear sampler.
    for i in range(11):
        packed[i] = packed[-1-i] = .5 * (packed[i] + packed[-1-i])
    return np.clip(np.rint(255 * packed), 0, 255).astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--psd', type=Path, default=SOURCE)
    parser.add_argument('--out', type=Path, default=Path(__file__).with_name('ScaleField.png'))
    args = parser.parse_args()
    packed = bake(**read_planes(args.psd))
    if packed[:, :, 3].min() != 1 or not np.array_equal(packed[10], packed[H - 11]):
        raise ValueError('Missing alpha guard or mismatched dorsal seam')
    Image.fromarray(packed).save(args.out)
    with Image.open(args.out) as test:
        if test.mode != 'RGBA' or not np.array_equal(np.asarray(test), packed):
            raise IOError('RGBA8 round trip failed')
    print('LD_Scales: 374 dorsal/flank cells, 21 ventral plates, 4096x1024 RGBA8')
    print('min/max', packed.min((0, 1)), packed.max((0, 1)))


if __name__ == '__main__':
    main()
