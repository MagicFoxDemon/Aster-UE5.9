"""Blender helper for an aligned, unbound garment. Computes first, then creates a NEW object on request."""
import math
import bpy
from mathutils.bvhtree import BVHTree


def _vertex_weights(vertex, group_names):
    return {group_names[g.group]: g.weight for g in vertex.groups
            if g.group in group_names and g.weight > 0 and math.isfinite(g.weight)}


def _barycentric(p, a, b, c):
    u, v, r = b-a, c-a, p-a
    uu, uv, vv = u.dot(u), u.dot(v), v.dot(v)
    det = uu*vv - uv*uv
    if det <= uu*vv*1e-12:
        raise ValueError("Degenerate source triangle")
    s = (vv*r.dot(u)-uv*r.dot(v))/det
    t = (uu*r.dot(v)-uv*r.dot(u))/det
    return [max(0.0, 1-s-t), max(0.0, s), max(0.0, t)]


def transfer(body, clothing, *, region=None, limit=4, max_gap=None, create=False):
    """Return (new_object_or_None, stats). Original objects, actions and files stay untouched.

    Inputs must share a rest space. Positions and distance thresholds are in scene world units.
    Use create=False to preview only. Never substitute unrelated bones for missing weights.
    """
    if body == clothing or body.type != "MESH" or clothing.type != "MESH":
        raise ValueError("Expected two distinct mesh objects")
    if limit < 1 or not isinstance(limit, int) or (max_gap is not None and
            (not math.isfinite(max_gap) or max_gap < 0)):
        raise ValueError("Invalid influence limit or max_gap")
    bpy.context.view_layer.update()
    rigs = {m.object for m in body.modifiers if m.type == "ARMATURE" and m.object and m.use_vertex_groups}
    if len(rigs) != 1:
        raise ValueError("Source needs one vertex-group armature")
    rig = rigs.pop()
    if rig.data.pose_position != "REST" and any(
        max(abs(float(x) - float(i == j)) for i, row in enumerate(p.matrix_basis)
            for j, x in enumerate(row)) > 1e-5 for p in rig.pose.bones):
        raise ValueError("Use the unposed bind space or switch the rig to REST on a work copy")
    for obj in (body, clothing):
        if obj.mode != "OBJECT":
            raise ValueError("Use object mode")
        if obj.data.shape_keys and any(abs(k.value) > 1e-6 for k in obj.data.shape_keys.key_blocks[1:]):
            raise ValueError("Clear active shapes on a work copy before transferring")
    if clothing.find_armature() or any(m.type == "ARMATURE" for m in clothing.modifiers):
        raise ValueError("Choose an unbound garment. Do not overwrite existing rigging.")
    bone_names = {b.name for b in rig.data.bones if b.use_deform}
    conflicts = [g.name for g in clothing.vertex_groups if g.name in bone_names]
    if conflicts:
        raise ValueError("Target already has matching groups: " + ", ".join(conflicts[:8]))
    if not clothing.data.vertices:
        raise ValueError("Empty garment")
    mapping = {g.index: g.name for g in body.vertex_groups if g.name in bone_names}
    if not mapping:
        raise ValueError("No matching deform groups")
    mask = body.vertex_groups[region].index if region else None
    coords = [body.matrix_world @ v.co for v in body.data.vertices]
    weights = [_vertex_weights(v, mapping) for v in body.data.vertices]
    include = [mask is None or any(g.group == mask and g.weight >= 0.5 for g in v.groups)
               for v in body.data.vertices]
    body.data.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in body.data.loop_triangles
            if t.area > 0 and all(include[i] for i in t.vertices)]
    if not tris:
        raise ValueError("No source triangles in the requested region")
    tree = BVHTree.FromPolygons(coords, tris, all_triangles=True)
    samples, gaps, unresolved = [], [], []
    for vertex in clothing.data.vertices:
        p, _, ix, gap = tree.find_nearest(clothing.matrix_world @ vertex.co)
        if ix is None or not math.isfinite(gap):
            raise ValueError("Nearest surface not found")
        ids = tris[ix]
        factors = _barycentric(p, *(coords[j] for j in ids))
        candidates = {}
        for j, factor in zip(ids, factors):
            if factor > 1e-5 and not weights[j]:
                unresolved.append(vertex.index)
            for name, val in weights[j].items():
                candidates[name] = candidates.get(name, 0) + val*factor
        top = sorted(candidates.items(), key=lambda item: (-item[1], item[0]))[:limit]
        total = sum(x for _, x in top if x > 1e-7)
        if total < 1e-7:
            unresolved.append(vertex.index)
        samples.append({n: w/total for n, w in top if w > 1e-7})
        gaps.append(gap)
    ordered = sorted(gaps)
    far = [] if max_gap is None else [i for i, x in enumerate(gaps) if x > max_gap]
    bad = sorted(set(unresolved))
    stats = dict(source=body.name, target=clothing.name, rig=rig.name, region=region,
                 vertices=len(gaps), source_triangles=len(tris), max_influences=max(map(len, samples)),
                 groups=sorted({n for row in samples for n in row}), gap_median=ordered[len(gaps)//2],
                 gap_p95=ordered[math.ceil(.95*len(gaps))-1], gap_max=ordered[-1],
                 gap_limit=max_gap, too_far=len(far), far_examples=far[:16],
                 unresolved=len(bad), unresolved_examples=bad[:16])
    if not create:
        return None, stats
    if bad or far:
        raise ValueError("Unresolved source weights or max_gap exceeded. No object created. " + str(stats))
    if clothing.animation_data or clothing.constraints or clothing.parent_type != "OBJECT":
        raise ValueError("Resolve target transform animation, constraints, or bone parenting separately")
    if clothing.library or clothing.override_library:
        raise ValueError("Use a local editable garment")
    matrix = clothing.matrix_world.copy()
    result = clothing.copy()
    result.data = clothing.data.copy()
    result.name = clothing.name + "_Skin"
    result.parent = rig
    result.matrix_parent_inverse = rig.matrix_world.inverted()
    result.matrix_world = matrix
    groups = {n: result.vertex_groups.new(name=n) for n in stats["groups"]}
    for i, row in enumerate(samples):
        for name, value in row.items():
            groups[name].add([i], value, "REPLACE")
    modifier = result.modifiers.new("Outfit skin", "ARMATURE")
    modifier.object = rig
    modifier.use_vertex_groups = True
    modifier.use_bone_envelopes = False
    bpy.context.collection.objects.link(result)
    bpy.context.view_layer.update()
    return result, stats
