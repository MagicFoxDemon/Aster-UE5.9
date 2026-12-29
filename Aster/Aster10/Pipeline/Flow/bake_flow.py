"""Numerical LH_Hair UV0 data bake, Laseta Aster 0.4. Python 3 + NumPy + Pillow."""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
FRINGE = {
    "LH_MiddleSweep", "LH_NosePetal", "LH_Spiral", "LH_Split", "LH_CloseCurl",
    "LH_SilkFringe", "LH_SilkSplit", "LH_TempleFly.L", "LH_TempleFly.R",
}
RIGID = {"LH_Horn.L", "LH_Horn.R", "LH_Knot.L", "LH_Knot.R"}


def rings(uv, xyz):
    # Each ring's first vertex is reused at U=1. Deduplicate by actual position.
    steps = np.unique(uv[:, 1])
    loops = [np.unique(xyz[uv[:, 1] == t], axis=0) for t in steps]
    if (len(steps) < 4 or len(loops[0]) != 1 or len(loops[-1]) != 1
            or len(set(map(len, loops[1:-1]))) != 1):
        raise ValueError("Expected one tapered tube with two collapsed ends")
    axis = np.array([loop.mean(axis=0) for loop in loops])
    distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(axis, axis=0), axis=1))]
    assert np.all(np.diff(distance) > 0.)
    return steps, distance / distance[-1]


def bake(source, output, size):
    with np.load(source, allow_pickle=False) as geo:
        names = sorted(k[:-3] for k in geo if k.startswith("LH_") and k.endswith("_uv"))
        assert len(names) == 88 and (FRINGE | RIGID | {"LH_Cap"}) <= set(names)
        # mesh_data.npz is already in UE's V-down image convention.
        uvs = [geo[n + "_uv"].reshape((-1, 2)).astype(np.float64) for n in names]
        lo = np.array([uv.min(axis=0) for uv in uvs]) * size
        hi = np.array([uv.max(axis=0) for uv in uvs]) * size
        gaps = np.maximum(lo[:, None] - hi[None, :], lo[None, :] - hi[:, None]).max(axis=2)
        np.fill_diagonal(gaps, np.inf)
        guard = min(gaps.min() / 2., lo.min(), size - hi.max())
        if guard < 4.0:
            raise ValueError("Insufficient atlas separation")
        xy = np.arange(size, dtype=np.float64) + .5
        distances = np.full((size, size), np.inf, dtype=np.float32)
        result = np.zeros((size, size, 4), dtype=np.uint8)
        for key, uv, a, b in zip(names, uvs, lo, hi):
            # Voronoi padding by chart rectangle. Padding is evaluated at the
            # closest valid UV, with no color averaging between neighboring IDs.
            margin = int(np.ceil(size / 48))
            x0, y0 = np.maximum(0, np.floor(a - margin).astype(int))
            x1, y1 = np.minimum(size, np.ceil(b + margin).astype(int))
            x, y = xy[None, x0:x1], xy[y0:y1, None]
            d2 = np.maximum(abs(x - x.clip(a[0], b[0])), abs(y - y.clip(a[1], b[1])))
            nearest = distances[y0:y1, x0:x1]
            inside = d2 < nearest
            nearest[inside] = d2[inside]
            u = ((x - a[0]) / (b[0] - a[0])).clip(0, 1)
            v = ((y - a[1]) / (b[1] - a[1])).clip(0, 1)
            block = np.zeros((*d2.shape, 4), dtype=np.uint8)
            if key not in RIGID:
                if key == "LH_Cap":
                    # The cap UV is a disk. Avoid a polar seam in the width signal.
                    root = np.minimum(1., 2. * np.hypot(u - .5, v - .5))
                    side = u
                else:
                    local = (uv * size - a) / (b - a)
                    points = geo[key + "_xyz"].reshape((-1, 3)).astype(np.float64)
                    knots, distances01 = rings(local, points)
                    root = np.interp(v, knots, distances01)
                    # Project the elliptical section on its wide axis. The face
                    # spans U=.25... .75, returning continuously around the back.
                    side = .5 - .5 * np.sin(2. * np.pi * u)
                block[..., 0] = np.rint(root * 255)
                block[..., 1] = np.rint(side * 255)
                block[..., 2] = 255 * int(key in FRINGE)
                block[..., 3] = 255
            result[y0:y1, x0:x1][inside] = block[inside]
        assert np.isfinite(distances).all()
        # Verify every chart and edge after quantization, including the padding.
        for key, uv, a, b in zip(names, uvs, lo, hi):
            x0, y0 = np.ceil(a - guard + .01 - .5).astype(int)
            x1, y1 = np.floor(b + guard - .01 - .5).astype(int) + 1
            r, g, front, hair = result[y0:y1, x0:x1].transpose(2, 0, 1)
            assert np.all(front == (255 if key in FRINGE else 0)), key
            assert np.all(hair == (0 if key in RIGID else 255)), key
            if key not in RIGID and key != "LH_Cap":
                assert np.all(r[:-1] <= r[1:]) and r.min() == 0 and r.max() == 255, key
                assert g.min() <= 1 and g.max() >= 254, key
        Image.fromarray(result).save(output, compress_level=7)
        with Image.open(output) as png:
            assert "srgb" not in png.info and np.array_equal(np.asarray(png), result)
        print(f"{size}x{size} RGBA8, 88 islands, {len(FRINGE)} fringe, "
              f"{len(RIGID)} excluded. Min padding {guard:.3f}px. Checks passed.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mesh", type=Path, default=HERE.parent / "Fringe" / "mesh_data.npz")
    ap.add_argument("--out", type=Path, default=HERE / "HairFlow.png")
    ap.add_argument("--size", type=int, choices=(2048, 4096), default=2048)
    args = ap.parse_args()
    bake(args.mesh, args.out, args.size)
