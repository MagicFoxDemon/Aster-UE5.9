"""Blender 5.2. Read a base mesh, emit a separate UV overlay and painting hints.

blender -b character.blend --python-exit-code 1 -P bloom_uv.py -- \
    --object Body --material Skin --uv 0 --out guide
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import struct
import sys
import zlib

import bpy
import numpy as np


def wireframe(edges, size):
    """White lines with coverage in alpha. Use no scene or color management."""
    img = np.zeros((size, size), np.uint8)
    for pair in edges:
        a, b = np.asarray(pair) * (size - 1)
        steps = int(np.ceil(np.max(np.abs(b - a)))) + 1
        x, y = np.linspace(a, b, steps).T
        ix, iy = x.astype(int), y.astype(int)
        for col in (ix, np.minimum(ix + 1, size - 1)):
            for row in (iy, np.minimum(iy + 1, size - 1)):
                alpha = (1 - abs(col - x)) * (1 - abs(row - y))
                np.maximum.at(img, (row, col), np.rint(255 * alpha).astype(np.uint8))
    raw = np.full((size, 2 * size + 1), 255, np.uint8)
    raw[:, 0], raw[:, 2::2] = 0, img

    def chunk(name, data):
        return (struct.pack('>I', len(data)) + name + data
                + struct.pack('>I', zlib.crc32(name + data)))

    header = struct.pack('>IIBBBBB', size, size, 8, 4, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT', zlib.compress(raw.tobytes())) + chunk(b'IEND', b''))


def check_texture(path, seams, boundary):
    # Four independent data channels, including the alpha channel.
    image = bpy.data.images.load(str(path.resolve()), check_existing=False)
    try:
        image.alpha_mode = 'CHANNEL_PACKED'
        image.colorspace_settings.name = 'Non-Color'
        w, h = image.size
        if not w or not h or image.depth != 32:
            raise ValueError('Expected RGBA8 data texture')
        rgba = np.empty(w * h * 4, np.float32)
        image.pixels.foreach_get(rgba)
        pixels = rgba.reshape(h, w, 4)[::-1] * 255

        def sample(points):
            p = np.asarray(points) * [w, h] - .5
            x, y = np.floor(p).astype(int).T
            u, v = (p - np.floor(p)).T[:, :, None]
            x0, x1 = x.clip(0, w-1), (x+1).clip(0, w-1)
            y0, y1 = y.clip(0, h-1), (y+1).clip(0, h-1)
            return ((1-v) * ((1-u)*pixels[y0, x0] + u*pixels[y0, x1])
                    + v * ((1-u)*pixels[y1, x0] + u*pixels[y1, x1]))

        delta = [np.ptp(sample(points), axis=0) for points in seams.values()]
        report = dict(size=[w, h], material_edges={})
        if delta:
            report['seam_max_delta'] = np.max(delta, axis=0).round(3).tolist()
            report['seam_mean_delta'] = np.mean(delta, axis=0).round(3).tolist()
            report['max_vertex_per_channel'] = np.array(list(seams))[np.argmax(delta, axis=0)].tolist()
        for name, points in boundary.items():
            values = sample(points)
            report['material_edges'][name] = dict(min=values.min(0).round(3).tolist(),
                                                   max=values.max(0).round(3).tolist())
        return report
    finally:
        bpy.data.images.remove(image)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--object', required=True)
    ap.add_argument('--material', help='exact material name, otherwise all polygons')
    ap.add_argument('--uv', default='0', help='zero-based index or layer name')
    ap.add_argument('--size', type=int, default=2048)
    ap.add_argument('--evaluated', action='store_true',
                    help='use viewport modifiers and current pose; verify the pose first')
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--maps', type=Path, nargs='+', default=[])
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    obj = bpy.data.objects[args.object]
    if obj.type != 'MESH' or not 64 <= args.size <= 8192:
        ap.error('Specify a mesh object and a size from 64 to 8192.')
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        ap.error('Output directory must be empty or new.')
    if len(set(p.name for p in args.maps)) != len(args.maps):
        ap.error('Texture filenames must be distinct.')
    if args.evaluated:
        obj = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = obj.data
    uv = mesh.uv_layers[int(args.uv) if args.uv.isdigit() else args.uv]
    coords, other = defaultdict(set), defaultdict(set)
    edges = set()
    count = 0
    for face in mesh.polygons:
        name = obj.material_slots[face.material_index].name if obj.material_slots else ''
        if args.material and name != args.material:
            other[name].update(face.vertices)
            continue
        count += 1
        points = []
        for i in face.loop_indices:
            u, v = uv.data[i].uv
            if not (0 <= u <= 1 and 0 <= v <= 1):
                ap.error('UV outside [0,1]. Isolate the desired tile before exporting.')
            pt = (u, 1 - v)
            coords[mesh.loops[i].vertex_index].add(pt)
            points.append(pt)
        for a, b in zip(points, points[1:]+points[:1]):
            edges.add((min(a, b), max(a, b)))
    if not count:
        ap.error('No matching polygons. Check the material name.')
    groups = defaultdict(list)
    positions = {i: tuple(obj.matrix_world @ mesh.vertices[i].co) for i in coords}
    for i in coords:
        for item in mesh.vertices[i].groups:
            if item.weight > 0:
                groups[obj.vertex_groups[item.group].name].append((i, item.weight))
    hints = {}
    for name, items in groups.items():
        ids, weights = zip(*items)
        xyz = np.asarray([positions[i] for i in ids])
        center = np.average(xyz, weights=weights, axis=0)
        # A UV centroid can fall outside the shell. Anchor to a weighted vertex.
        index = np.argmin(np.linalg.norm(xyz-center, axis=1)/np.maximum(weights, 1e-6))
        i = ids[index]
        hints[name] = dict(weighted_center_world=center.tolist(), vertex=i,
                           world=positions[i], weight=weights[index], uv=sorted(coords[i]))
    seams = {i:sorted(ps) for i, ps in coords.items() if len(ps)>1}
    shared = {name:sorted(ids & coords.keys()) for name, ids in other.items() if ids & coords.keys()}
    boundary = {name:[pt for i in ids for pt in coords[i]] for name, ids in shared.items()}
    report = dict(object=obj.name, material=args.material, uv_layer=uv.name,
                  uv_origin='top-left', source='evaluated' if args.evaluated else 'base mesh',
                  meters_per_unit=bpy.context.scene.unit_settings.scale_length,
                  polygons=count, vertices=len(coords), split_vertices=len(seams),
                  material_edge_vertices=shared, groups=hints,
                  maps={p.name:check_texture(p, seams, boundary) for p in args.maps})
    overlay = wireframe(edges, args.size)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out/'UV.png').open('xb') as file:
        file.write(overlay)
    with (args.out/'landmarks.json').open('x', encoding='utf8') as file:
        json.dump(report, file, indent=2, ensure_ascii=False, allow_nan=False)
    print('BLOOM_UV', count, len(coords), len(seams), len(hints), report['maps'])


if __name__ == '__main__':
    main()
