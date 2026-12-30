"""Read-only inventory. Run in a disposable Blender background process, or Python for VRM."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys


def vrm_inventory(path):
    with path.open("rb") as stream:
        magic, version, size, length, tag = struct.unpack("<4sIIII", stream.read(20))
        if (magic, version, tag) != (b"glTF", 2, 0x4E4F534A) or size != path.stat().st_size:
            raise ValueError("Not a complete GLB 2.0 container")
        if length > size - 20:
            raise ValueError("Invalid JSON chunk size")
        doc = json.loads(stream.read(length))
    extensions = doc.get("extensions", {})
    vr = extensions.get("VRMC_vrm")
    if not vr:
        raise ValueError("No VRMC_vrm extension. Use the project's VRM 0.x tools for a legacy avatar.")
    nodes, meshes = doc.get("nodes", []), doc.get("meshes", [])
    def index(items, i):
        return items[i] if type(i) is int and 0 <= i < len(items) else None

    invalid, expressions = [], {}
    for category in ("preset", "custom"):
        table = expressions[category] = {}
        for name, entry in vr.get("expressions", {}).get(category, {}).items():
            binds = entry.get("morphTargetBinds", [])
            seen = set()
            for bind in binds:
                node = index(nodes, bind.get("node")) or {}
                mesh = index(meshes, node.get("mesh")) or {}
                pair = (bind.get("node"), bind.get("index"))
                primitives = mesh.get("primitives", [])
                if (pair in seen or not primitives or
                        any(index(p.get("targets", []), pair[1]) is None for p in primitives)
                        or not 0 <= bind.get("weight", 1) <= 1):
                    invalid.append([category, name, pair])
                seen.add(pair)
            table[name] = len(binds)
    sb = extensions.get("VRMC_springBone", {})
    chains = sb.get("springs", [])
    groups = sb.get("colliderGroups", [])
    colliders = sb.get("colliders", [])
    for i, group in enumerate(groups):
        if any(index(colliders, v) is None for v in group.get("colliders", [])):
            invalid.append(["colliderGroup", i])
    for i, col in enumerate(colliders):
        if index(nodes, col.get("node")) is None:
            invalid.append(["collider", i])
    for i, spring in enumerate(chains):
        joints = spring.get("joints", [])
        if (len(joints) < 2 or any(index(nodes, j.get("node")) is None for j in joints)
                or any(index(groups, v) is None for v in spring.get("colliderGroups", []))):
            invalid.append(["spring", i])
    def active_weights(values):
        return any(abs(v) > 1e-6 for v in values)
    return dict(kind="vrm", version=vr.get("specVersion"), meshes=len(meshes),
                materials=len(doc.get("materials", [])), images=len(doc.get("images", [])),
                humanoid=list(vr.get("humanoid", {}).get("humanBones", {})),
                expression_bind_counts=expressions, look_at=vr.get("lookAt"),
                nonzero_morph_defaults=[o.get("name", "") for o in nodes + meshes
                                        if active_weights(o.get("weights", []))],
                springs=len(chains), effective_segments=sum(max(0, len(s.get("joints", []))-1)
                                                            for s in chains),
                colliders=len(colliders), invalid_references=invalid,
                scope="Structure only. Verify expression playback, eye direction and physics in a runtime.")


def armature_summary(obj):
    data = obj.data
    lengths = [b.length for b in data.bones]
    result = dict(name=obj.name, bones=len(data.bones),
                  roots=[b.name for b in data.bones if not b.parent],
                  deform=sum(b.use_deform for b in data.bones),
                  very_short=sum(v < 1e-7 for v in lengths),
                  pose_position=data.pose_position,
                  non_identity_pose=sum(
                      max(abs(float(x) - float(i == j)) for i, row in enumerate(b.matrix_basis)
                          for j, x in enumerate(row)) > 1e-5 for b in obj.pose.bones))
    ext = getattr(data, "vrm_addon_extension", None)
    if ext and hasattr(ext, "spring_bone1"):
        sb = ext.spring_bone1
        result["spring_bone"] = dict(chains=len(sb.springs), colliders=len(sb.colliders),
                                     live=sb.enable_animation)
    return result


def mesh_summary(obj, limit):
    mesh, rig = obj.data, obj.find_armature()
    keys = mesh.shape_keys
    faces = Counter(len(f.vertices) for f in mesh.polygons)
    users = Counter(e for f in mesh.polygons for e in f.edge_keys)
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active
    uv_errors = Counter()
    if uv:
        from mathutils import Vector
        coords = [Vector(a.uv) for a in uv.data]
        for t in mesh.loop_triangles:
            a, b, c = [coords[i] for i in t.loops]
            det = (b-a).cross(c-a)
            if not math.isfinite(det):
                uv_errors["nonfinite"] += 1
            elif abs(det) <= 1e-12:
                uv_errors["collapsed"] += 1
            elif det < 0:
                uv_errors["negative"] += 1
        uv_errors["outside_0_1_loops"] = sum(any(v < -1e-6 or v > 1.000001 for v in p) for p in coords)
    slots = list(mesh.materials)
    anim = keys.animation_data if keys else None
    report = dict(name=obj.name, verts=len(mesh.vertices), faces=len(mesh.polygons),
                  triangles=len(mesh.loop_triangles), quads=faces[4],
                  boundary_edges=sum(v == 1 for v in users.values()),
                  multi_face_edges=sum(v > 2 for v in users.values()),
                  loose_edges=len(mesh.edges)-len(users),
                  uv_layers=list(mesh.uv_layers.keys()), active_uv=uv.name if uv else None,
                  uv_observations=dict(uv_errors), materials=[m.name if m else None for m in slots],
                  shape_keys=[b.name for b in keys.key_blocks[1:]] if keys else [],
                  active_shapes={b.name:round(b.value, 4) for b in keys.key_blocks[1:]
                                 if abs(b.value)>1e-6} if keys else {},
                  drivers=len(anim.drivers) if anim else 0,
                  armature=rig.name if rig else None,
                  modifiers=[m.type for m in obj.modifiers],
                  dimensions=[round(x, 6) for x in obj.dimensions],
                  negative_scale=obj.matrix_world.to_3x3().determinant() < 0)
    if rig:
        names = {b.name for b in rig.data.bones if b.use_deform}
        ids = {g.index for g in obj.vertex_groups if g.name in names}
        counts = Counter()
        for v in mesh.vertices:
            weights = [x.weight for x in v.groups if x.group in ids and x.weight > 1e-7]
            if not weights:
                counts["zero"] += 1
            elif abs(sum(weights)-1) > 1e-4:
                counts["not_normalized"] += 1
            if len(weights) > limit:
                counts["above_limit"] += 1
            counts["max_influences"] = max(counts["max_influences"], len(weights))
        report["weights"] = dict(counts)
    return report


def inspect_blender(path, limit, enable_vrm):
    import bpy
    if not bpy.app.background:
        raise RuntimeError("Run in a fresh background Blender process only")
    if enable_vrm:
        import addon_utils
        addon = next((m for m in addon_utils.modules() if m.bl_info.get("name") == "VRM format"), None)
        if not addon:
            raise RuntimeError("VRM add-on not found. Omit --enable-vrm for geometry only.")
        bpy.ops.preferences.addon_enable(module=addon.__name__)
    ext = path.suffix.lower()
    if ext == ".blend":
        result = bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext == ".fbx":
            result = bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False,
                                              use_custom_normals=True, ignore_leaf_bones=False)
        elif ext in {".glb", ".gltf"}:
            result = bpy.ops.import_scene.gltf(filepath=str(path))
        else:
            raise ValueError("Expected .blend, .fbx, .glb, .gltf or .vrm")
    if "FINISHED" not in result:
        raise RuntimeError("Could not load asset")
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    meshes = [mesh_summary(o, limit) for o in scene.objects if o.type == "MESH"]
    rigs = [armature_summary(o) for o in scene.objects if o.type == "ARMATURE"]
    missing = [im.name for im in bpy.data.images if im.source == "FILE" and not im.packed_file
               and not Path(bpy.path.abspath(im.filepath, library=im.library)).is_file()]
    return dict(kind=ext[1:], blender=bpy.app.version_string, scene=scene.name, frame=scene.frame_current,
                unit_scale=scene.unit_settings.scale_length, influence_limit=limit, armatures=rigs,
                meshes=meshes, missing_images=missing, packed_images=sum(bool(i.packed_file) for i in bpy.data.images),
                scope="Active scene, base meshes. No UV overlap, pose quality or collision verdict.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--report", type=Path, help="Optional new JSON path, never overwritten")
    ap.add_argument("--limit", type=int, default=4, help="Flag more than N deform influences")
    ap.add_argument("--enable-vrm", action="store_true", help="Load the installed VRM add-on for .blend")
    args = ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
    path = args.input.resolve(strict=True)
    if args.limit < 1:
        ap.error("--limit must be positive")
    output = args.report.resolve() if args.report else None
    if output and (output.suffix.lower() != ".json" or output.exists()):
        ap.error("Supply a new .json output path")
    report = (vrm_inventory(path) if path.suffix.lower() == ".vrm"
              else inspect_blender(path, args.limit, args.enable_vrm))
    report["source"] = str(path)
    payload = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
    if output:
        with output.open("x", encoding="utf-8") as stream:
            stream.write(payload+"\n")
        print("REPORT", output, "meshes", len(report["meshes"]) if isinstance(report["meshes"], list) else report["meshes"])
    else:
        print(payload)


if __name__ == "__main__":
    main()
