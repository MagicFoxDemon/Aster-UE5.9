"""Build an independent Laseta .blend with an editable 30 Hz Laseta motion take.

Run with Blender 5.2, the neutral Laseta master and a new destination:
blender -b --factory-startup --disable-autoexec Laseta.blend --python-exit-code 1
    -P to_blender.py -- Laseta.mot Laseta-Motion.blend
The take is a skeletal preview. The materials stay those of the Blender master.
"""
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


ROOT = 'Root'
HIPS = 'J_Bip_C_Hips'
FPS = 30
S = np.array(((0., -1., 0.), (-1., 0., 0.), (0., 0., 1.)))
SEGMENTS = (
    (0., '01  重心转移'),
    (2., '02  招手'),
    (4.5, '03  双手上举'),
    (7.2, '04  前伸与交叉'),
    (10.6, '05  转体与侧弯'),
    (13.3, '06  下蹲'),
    (16., '07  行走'),
    (19., '08  跑步与急停'),
)


def read_track(path):
    buf = path.read_bytes()
    magic, fps, samples, count = struct.unpack_from('<4I', buf)
    if (magic, fps, samples) != (0x31545341, 60, 1321) or not 0 < count <= 256:
        raise ValueError('Expected AST1, 60 Hz, [0,22] seconds')
    offset = 16 + 48 * count
    stride = 8 + 4 * count
    if len(buf) != offset + samples * stride * 4:
        raise ValueError('Unexpected track length')
    names = [raw.partition(b'\x00')[0].decode('utf8')
             for (raw,) in struct.iter_unpack('48s', buf[16:offset])]
    if len(set(names)) != count or ROOT in names or HIPS not in names:
        raise ValueError('Invalid bone list')
    block = np.frombuffer(buf, '<f4', offset=offset).reshape((samples, stride))
    if not np.isfinite(block).all():
        raise ValueError('Track contains non-finite values')
    pose = block[::fps//FPS].astype(float)
    rotations = pose[:, 8:].reshape((-1, count, 4))
    length = np.linalg.norm(rotations, axis=2, keepdims=True)
    if np.max(np.abs(length - 1.)) > 1.e-3:
        raise ValueError('Input is not a unit quaternion')
    return names, pose[:, :8], rotations / length


def action_for(target, name):
    ad = target.animation_data_create()
    if ad.action:
        ad.action.use_fake_user = True
    for track in ad.nla_tracks:
        track.mute = True
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    slot = action.slots.new(target.id_type, target.name)
    layer = action.layers.new('Baked 30 fps')
    curves = layer.strips.new(type='KEYFRAME').channelbag(slot, ensure=True).fcurves
    ad.action = action
    ad.action_slot = slot
    return action, curves


def keys(curves, path, group, values):
    values = np.asarray(values, dtype=np.float32).reshape(len(values), -1)
    frames = np.arange(1, len(values)+1, dtype=np.float32)
    for j, component in enumerate(values.T):
        fc = curves.new(path, index=j, group_name=group)
        k = fc.keyframe_points
        k.add(count=len(frames))
        k.foreach_set('co', np.column_stack((frames, component)).ravel())
        for item in k:
            item.interpolation = 'LINEAR'
        fc.update()


def basis(arm, name):
    return np.asarray(arm.data.bones[name].matrix_local.to_quaternion().to_matrix())


def set_rotation(arm, curves, name, delta):
    pb = arm.pose.bones[name]
    pb.rotation_mode = 'QUATERNION'
    # Delta is XYZW in UE's *rest* frame. Reflecting across S flips the sign
    # of the axial vector. Equivalent to inv(B) @ S @ Delta @ inv(S) @ B.
    orientation = basis(arm, name)
    values = np.column_stack((delta[:, 3], -delta[:, :3] @ S.T @ orientation))
    flip = np.sum(values[1:] * values[:-1], axis=1) < 0.
    values[1:] *= np.cumprod(np.where(flip, -1., 1.))[:, None]
    keys(curves, pb.path_from_id('rotation_quaternion'), name, values)


def animate(arm, names, data, deltas):
    if not np.allclose(np.asarray(arm.matrix_world), np.identity(4), atol=1.e-5):
        raise ValueError('Expected neutral Laseta armature transform')
    missing = set(names) - set(arm.data.bones.keys())
    if missing:
        raise ValueError('Missing bones: ' + str(sorted(missing)))
    arm.data.pose_position = 'POSE'
    for pb in arm.pose.bones:
        if pb.name.startswith('LD_Tail'):
            for c in pb.constraints:
                c.mute = True
    if arm.animation_data:
        for drv in arm.animation_data.drivers:
            if drv.data_path.startswith('pose.bones["LD_Tail'):
                drv.mute = True
    action, curves = action_for(arm, 'Laseta | 22s Motion Study')
    half = np.deg2rad(data[:, 2]) * .5
    yaw = np.zeros((len(half), 4))
    yaw[:, 2] = np.sin(half)
    yaw[:, 3] = np.cos(half)
    set_rotation(arm, curves, ROOT, yaw)
    translation = np.column_stack((data[:, :2], np.zeros_like(half))) @ S.T / 150.
    # The neutral Blender Root joint is offset 2 mm from the object origin.
    # Rotate that offset about the origin to match UE actor-space yaw.
    a, b, _ = arm.data.bones[ROOT].head_local
    cs, sn = np.cos(2*half), np.sin(2*half)
    pivot = np.column_stack((cs*a + sn*b - a, -sn*a + cs*b - b, np.zeros_like(half)))
    root_local = (translation + pivot) @ basis(arm, ROOT)
    hips_local = data[:, 3:6] @ S.T @ basis(arm, HIPS) / 150.
    for name, loc in [(ROOT, root_local), (HIPS, hips_local)]:
        if not arm.data.bones[name].use_local_location:
            raise ValueError('Local bone locations required for '+name)
        keys(curves, arm.pose.bones[name].path_from_id('location'), name, loc)
    for j, name in enumerate(names):
        set_rotation(arm, curves, name, deltas[:, j])
    # The main head's existing drivers propagate to all eye and mouth pieces.
    head = bpy.data.objects['Head'].data.shape_keys
    _, face = action_for(head, 'Laseta | Blink and smile')
    head.key_blocks['SmileEye'].value = 0.
    for name, weight in (('Blink', data[:, 6]), ('SmileMouth', data[:, 7]), ('Brow_Smile', data[:, 7]*.68)):
        keys(face, head.key_blocks[name].path_from_id('value'), 'Face', np.clip(weight, 0., 1.))
    return action, translation


def setup_scene(arm, action, translation):
    sc = bpy.context.scene
    sc.render.fps, sc.render.fps_base = FPS, 1.
    sc.frame_start, sc.frame_end = 1, len(translation)-1
    sc.use_preview_range = False
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.render.resolution_percentage = 100
    for sec, name in SEGMENTS:
        frame = 1+round(sec*FPS)
        sc.timeline_markers.new(name, frame=frame)
        action.pose_markers.new(name).frame = frame
    # An independent viewing camera follows translation, leaving the root
    # motion editable. No light or geometry is baked into the source rig.
    lens = bpy.data.cameras.new('Motion Study')
    cam = bpy.data.objects.new('Motion Study | Follow', lens)
    sc.collection.objects.link(cam)
    sc.camera = cam
    lens.type = 'ORTHO'
    lens.ortho_scale = 2.46
    lens.clip_start = .025
    lens.clip_end = 100.
    offset = np.array([.46, -3.1, .80])
    cam.rotation_euler = (Vector((0., 0., .585))-Vector(offset)).to_track_quat('-Z', 'Y').to_euler()
    _, curves = action_for(cam, 'Laseta | Preview camera')
    keys(curves, 'location', 'Follow', translation + offset)
    for a in bpy.context.screen.areas:
        if a.type == 'VIEW_3D':
            sp = a.spaces.active
            sp.camera = cam
            sp.region_3d.view_perspective = 'CAMERA'
            sp.region_3d.view_camera_zoom = 21
            sp.region_3d.view_camera_offset = (0,0)
            sp.overlay.show_overlays = False
            sp.show_gizmo = False
            sp.shading.type, sp.shading.light, sp.shading.color_type = 'SOLID', 'FLAT', 'TEXTURE'
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    sc.frame_set(1)
    bpy.context.view_layer.update()


def main():
    track, output = map(lambda x: Path(x).resolve(), sys.argv[sys.argv.index('--')+1:])
    if output.exists() or output.suffix.lower() != '.blend':
        raise ValueError('Provide a new .blend path')
    names, data, quats = read_track(track)
    rig = bpy.data.objects['Laseta_Rig']
    action, translation = animate(rig,names,data,quats)
    setup_scene(rig,action,translation)
    for im in bpy.data.images:
        if im.source == 'FILE' and not im.packed_file:
            im.pack()
        if im.source == 'FILE' and not im.packed_file:
            raise ValueError('Missing map: '+im.name)
    # Batch exports do not need a desktop icon cached under the user's profile.
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    result = bpy.ops.wm.save_as_mainfile(filepath=str(output), copy=True,
                                        compress=True, relative_remap=True, check_existing=False)
    if 'FINISHED' not in result:
        raise RuntimeError(result)
    print('ASTER_MOTION_BLEND',len(names),'bones',len(data),'samples',output.name)

if __name__ == '__main__':
    main()
