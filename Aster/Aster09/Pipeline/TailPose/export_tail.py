"""Read the Laseta TailCurl animation and export world-space deltas for the
Terrace actor. Run on an isolated background copy, without saving the scene.
"""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Matrix

here=Path(__file__).resolve().parent
scene=bpy.context.scene
rig=bpy.data.objects['Laseta_Rig']
clip=bpy.data.actions['Laseta_TailCurl']
bones=['LD_TailAim']+[f'LD_Tail{i:02}' for i in range(1,13)]+['LD_TailEnd']
assert all(n in rig.pose.bones for n in bones)
assert rig.animation_data.action is None and not list(rig.animation_data.nla_tracks)
assert len(clip.slots)==1
assert len([d for d in rig.animation_data.drivers if 'Tail curl' in d.data_path and d.driver.type=='SUM'])==12
# Scene basis maps Blender in metres into Unreal world (yaw -90 degrees).
C=np.array(((0.,-1.,0.),(-1.,0.,0.),(0.,0.,1.)))
S=150.

def update():
    rig.update_tag(refresh={'OBJECT'})
    scene.frame_set(1)
    bpy.context.view_layer.update()

def values():
    dep=bpy.context.evaluated_depsgraph_get()
    obj=rig.evaluated_get(dep)
    result={}
    for n in bones:
        b=obj.pose.bones[n]
        result[n]=(np.array(obj.matrix_world@b.head),np.array(obj.matrix_world@b.tail),np.array((obj.matrix_world@b.matrix).to_quaternion().to_matrix()))
    return result

def as_list(a):
    return np.asarray(a,dtype=np.float64).round(10).tolist()

assert rig['Tail curl']==0.
rig['Tail clearance']=0.
update()
straight=values()
rig['Tail curl']=1.
update()
constraint=values()
rig['Tail curl']=0.
rig.animation_data.action=clip
rig.animation_data.action_slot=clip.slots[0]
update()
curled=values()
assert rig['Tail curl']==0.
assert max(abs(rig.pose.bones[n].constraints[0].influence) for n in bones[1:13])<1e-5

record={'source':Path(bpy.data.filepath).name,'rig':rig.name,'action':clip.name,'frame':1,'ue_actor_yaw_deg':-90,'ue_actor_scale':1.5,'world_ue_cm_per_blender_m':S,'blender_to_ue_world_basis':as_list(C),'bones':[]}
out=['// Aster 0.8 - Laseta_TailCurl, frame 1. Terrace world space, UE quaternion order XYZW.',
     '// LD_TailAim stays at rest. Convert each adjacent delta to a relative rotation before blending.',
     'static const FQuat TailWorldDelta[12] = {']
last_q=np.array([0.,0.,0.,1.])
last_pos=None
max_error=0.
action_error=0.
driver_error=0.
for i,n in enumerate(bones):
    b=rig.data.bones[n]
    parent=b.parent.name
    assert parent==('J_Bip_C_Hips' if not i else bones[i-1])
    h,t,r=straight[n]
    g,k,s=curled[n]
    db=s@r.T
    dw=C@db@C.T
    assert np.linalg.det(dw)>.99998
    quat=Matrix(dw).to_quaternion().normalized()
    q=np.array((quat.x,quat.y,quat.z,quat.w))
    if last_q@q<0:q=-q
    last_q=q
    recon=np.array(quat.to_matrix())
    if last_pos is None:last_pos=S*C@g
    last_pos+=recon@(S*C@(t-h))
    max_error=max(max_error,np.linalg.norm(last_pos-S*C@k))
    action_error=max(action_error,np.linalg.norm(S*C@(constraint[n][0]-g)),np.linalg.norm(S*C@(constraint[n][1]-k)))
    driver_error=max(driver_error,np.max(abs(constraint[n][2]-s)))
    def coords(v):
        return {'blender_m':as_list(v),'ue_cm':as_list(S*C@v)}
    d={'name':n,'parent':parent,'deform':b.use_deform,'rest_head':coords(h),'rest_tail':coords(t),'curl_head':coords(g),'curl_tail':coords(k),
       'delta_blender_world_rows':as_list(db),'delta_ue_world_rows':as_list(dw),'ue_world_xyzw':as_list(q)}
    record['bones'].append(d)
    if 1<=i<=12:
        out.append('    FQuat('+', '.join(f'{v:.10f}' for v in q)+f'), // {n}')
        print('BONE',n,as_list(S*C@k),as_list(q))
    if i==0:
        assert np.max(abs(np.eye(3)-dw))<1.e-5 and np.linalg.norm(g-h)<1.e-5
assert max_error<.001, max_error
assert action_error<.001, action_error
assert driver_error<1e-5, driver_error
record['validation']={'chain_max_error_cm':float(max_error),'driver_vs_clip_max_error_cm':float(action_error),'driver_vs_clip_max_rotation_element_error':float(driver_error)}
out.append('};')
print(record['validation'])
(here/'TailCurl.inl').write_text(chr(10).join(out)+chr(10),encoding='ascii')
(here/'TailCurl.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+chr(10),encoding='utf-8')
