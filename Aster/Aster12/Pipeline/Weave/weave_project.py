"""Project Laseta's skinned surfaces onto the existing Motion sampling grid.
blender -b Laseta-Motion.blend -P weave_project.py -- track.csv weave_labels.npz charts.json
"""
import csv
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

trace, output, charts = map(Path, sys.argv[sys.argv.index('--') + 1:])
with trace.open(encoding='utf-8-sig') as f:
    rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
assert [r['frame'] for r in rows] == list(range(660)), 'Use a full 22 second Motion track'
# Keep the sample schedule and 6 px grid from Motion/surface_tags.py.
# Include every pose in the MotionProbe quick run.
probe = {0, 38, 86, 108, 142, 179, 202, 221, 239, 265, 289, 322, 343, 367,
         401, 438, 452, 481, 505, 526, 558, 587, 609, 623, 640, 658}
standard = set(range(0, 660, 6)) | {659, 289, 441, 367, 343, 623, 481, 239}
frames = sorted(standard | probe)
chart = json.loads(charts.read_text(encoding='utf8'))['atlases']['LA_Pleats']
names = ['other', 'face', 'upper', 'legs', 'skirt', 'belt_armor', 'armor']
material = {'LS Face SDF': 1, 'LS Body': 2, 'LA_Pleats': 4,
            'LA_Pauldron': 6, 'LA_Breastplate': 6}
# Body includes both arm and leg geometry. Classify face groups by limb weights,
# without relying on screen height while turning or crouching.
def classify(obj, mesh):
    ids = [material.get(m.name, 0) for m in mesh.materials]
    if 2 in ids:
        lower = {g.index for g in obj.vertex_groups if g.name.startswith('J_Bip_')
                 and g.name.endswith(('Leg', 'Foot', 'ToeBase'))}
        leg = [sum(g.weight for g in v.groups if g.group in lower) for v in mesh.vertices]
    if 4 in ids:
        coords = mesh.uv_layers.active.data
    for p in mesh.polygons:
        tag = ids[p.material_index]
        if tag == 2 and sum(leg[i] for i in p.vertices) > len(p.vertices) * .5:
            tag = 3
        if tag == 4:
            u, v = np.mean([coords[i].uv[:] for i in p.loop_indices], axis=0)
            x, y = u * chart['source_size'], (1 - v) * chart['source_size']
            hits = [kind for _, kind, l, t, r, b in chart['charts']
                    if l - .01 <= x <= r + .01 and t - .01 <= y <= b + .01]
            if len(hits) != 1:
                raise ValueError(f'Unrecognized LA_Pleats chart at {x}, {y}')
            tag = 4 if hits[0] == 4 else 5
        yield tag

scene = bpy.context.scene
scene.frame_set(1)
dg = bpy.context.evaluated_depsgraph_get()
pool, polygons, ids, offset = [], [], [], 0
for obj in scene.objects:
    if obj.type != 'MESH' or obj.hide_render:
        continue
    mesh = obj.evaluated_get(dg).data
    count = len(mesh.vertices)
    pool.append((obj, count))
    ids.extend(classify(obj, mesh))
    polygons.extend(tuple(offset + i for i in p.vertices) for p in mesh.polygons)
    offset += count
assert len(ids) == len(polygons) and set(ids) == set(range(len(names)))
print('Surface polygons', dict(zip(names, np.bincount(ids))), flush=True)
points = np.empty((offset, 3), np.float32)
scale = np.array(((0., -150., 0.), (-150., 0., 0.), (0., 0., 150.)))
ys, xs = np.mgrid[3:1080:6, 363:1560:6]
def project(frame):
    scene.frame_set(frame + 1)
    cursor = 0
    for obj, count in pool:
        o = obj.evaluated_get(dg)
        assert len(o.data.vertices) == count
        xyz = points[cursor:cursor+count]
        o.data.vertices.foreach_get('co', xyz.reshape(-1))
        matrix = scale @ np.array(o.matrix_world)[:3]
        xyz[:] = xyz @ matrix[:, :3].T + matrix[:, 3]
        cursor += count
    tree = BVHTree.FromPolygons(points.tolist(), polygons)
    row = rows[frame]
    yaw, pitch, fov = (math.radians(row[k]) for k in ('yaw', 'pitch', 'fov'))
    forward = np.array((math.cos(yaw)*math.cos(pitch), math.sin(yaw)*math.cos(pitch), math.sin(pitch)))
    right = np.array((-math.sin(yaw), math.cos(yaw), 0.))
    up = np.cross(forward, right)
    eye = Vector(tuple(row[k] for k in ('cx', 'cy', 'cz')))
    rays = ((xs - 960)[..., None] * right + (540 - ys)[..., None] * up
            + 960 / math.tan(fov / 2) * forward)
    cast = tree.ray_cast
    return np.array([ids[p] if p is not None else 0 for ray in rays.reshape(-1, 3).tolist()
                     for p in (cast(eye, ray)[2],)], np.uint8).reshape(xs.shape)

pose = 'cx cy cz yaw pitch fov hx hy hz head_yaw head_pitch hand_l_z hand_r_z ankle_l_z ankle_r_z hip_z root_x root_y'.split()
masks = []
for i, frame in enumerate(frames):
    masks.append(project(frame))
    if i % 20 == 0:
        print('Projected', i+1, 'of', len(frames), flush=True)
np.savez_compressed(output, x=xs.astype(np.int16), y=ys.astype(np.int16), labels=np.stack(masks),
                    frame=frames, names=names, pose=pose, standard=sorted(standard),
                    trajectory=np.array([[row[k] for k in pose] for row in rows]))
print('Weave labels saved', len(frames))
