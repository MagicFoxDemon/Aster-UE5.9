"""Local conversion of the two 2.18.1 test exports. Blender 5.2 with --factory-startup."""
from pathlib import Path
import bpy, numpy as np, json, sys, struct
from mathutils import Matrix,Vector
from math import sin,cos,pi,radians
D=bpy.data
C=bpy.context
base=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
source=Path(args[0])
slots='Mouth Iris Highlight Face White Brow Eyeline Body Shoes Tops Tie Bottoms Hair1 Hair2 Hair3 Hair4'.split()
C3=np.array([[1,0,0],[0,0,-1],[0,1,0]],np.float64)
def xform(vec):return (vec@C3.T)
def load(f):
 global gl,buf
 raw=f.read_bytes();size=struct.unpack_from('<I',raw,12)[0]
 gl=json.loads(raw[20:20+size]);buf=memoryview(raw)[28+size:]
def read(i):
 a=gl['accessors'][i];v=gl['bufferViews'][a['bufferView']];k={'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1,'MAT4':16}[a['type']]
 assert not v.get('byteStride') and not a.get('sparse')
 return np.frombuffer(buf,dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*k).reshape(a['count'],k)

def create_rig():
 data=D.armatures.new('Armature')
 arm=D.objects.new('Armature',data)
 C.collection.objects.link(arm)
 C.view_layer.objects.active=arm
 arm.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 j=gl['skins'][0]['joints']
 assert j==list(range(109))
 rest=np.linalg.inv(read(gl['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(np.float64))
 for skin in gl['skins'][1:]:
  assert j==skin['joints'] and np.allclose(read(gl['skins'][0]['inverseBindMatrices']),read(skin['inverseBindMatrices']),atol=5e-6)
 par={c:i for i in j for c in gl['nodes'][i].get('children',[]) if c in j}
 names=[gl['nodes'][i]['name'] for i in j]
 assert len(set(names))==109 and names[0]=='Root'
 for i,name in enumerate(names):
  b=data.edit_bones.new(name)
  if i in par:b.parent=data.edit_bones[names[par[i]]]
  b.head=(0,0,0);b.tail=(0,1,0)
  bm=Matrix((C3@rest[i,:3,:3]).tolist()).to_4x4()
  bm.translation=Vector(xform(rest[i,:3,3])*100.)
  b.matrix=bm
  children=[k for k in gl['nodes'][i].get('children',[]) if k in j]
  b.length=min(9,max(.45,float(np.linalg.norm(rest[children[0],:3,3]-rest[i,:3,3]))*100)) if children else 1.1
 bpy.ops.object.mode_set(mode='OBJECT')
 error=max((Vector(xform(rest[i,:3,3])*100)-data.bones[n].head_local).length for i,n in enumerate(names))
 assert error<.0002,error
 print('BIND_OK',len(j),error,data.bones['J_Bip_C_Head'].head_local)
 return arm,names

def mesh_for(label,arm,names,proxy=False):
 vsets=[];nsets=[];uall=[];groups=[];weights=[];alltri=[];matids=[];ofs=0
 for mesh in gl['meshes']:
  prim=mesh['primitives']
  attrs=prim[0]['attributes']
  assert all(p['attributes']==attrs for p in prim)
  v=xform(read(attrs['POSITION']))*100.
  if proxy and not any(p['material']==7 for p in prim):continue
  joint=read(attrs['JOINTS_0']);weight=read(attrs['WEIGHTS_0'])
  assert np.max(abs(weight.sum(1)-1))<.0001
  if proxy:
   valid=(v[:,2]>60.)
  for p in prim:
   slot=p['material']
   if proxy and slot not in (7,11):continue
   tr=read(p['indices']).reshape(-1,3).astype(np.int32)
   if proxy and slot==7:tr=tr[valid[tr].all(axis=1)]
   alltri.append(tr+ofs);matids.extend(([0 if slot==7 else 1] if proxy else [slot])*len(tr))
  vsets.append(v);nsets.append(xform(read(attrs['NORMAL'])));groups.append(joint);weights.append(weight)
  uv=read(attrs['TEXCOORD_0']).copy()
  uv[:,1]=1.-uv[:,1]
  uall.append(uv);ofs+=len(v)
 tris=np.vstack(alltri);used,rev=np.unique(tris.ravel(),return_inverse=True);tris=rev.reshape(-1,3)
 vals,norms,uv,joints,strengths=[np.vstack(x)[used] for x in (vsets,nsets,uall,groups,weights)]
 m=D.meshes.new(label)
 m.from_pydata(vals.tolist(),[],tris.tolist());m.update()
 assert len(m.polygons)==len(tris)
 matnames=['Liner','Bottoms'] if proxy else slots
 for n in matnames:
  mat=D.materials.new(n)
  if n=='Liner':mat.diffuse_color=(.022,.053,.14,1)
  if n=='Bottoms':mat.diffuse_color=(.036,.035,.062,1)
  m.materials.append(mat)
 m.polygons.foreach_set('material_index',np.asarray(matids,np.int32))
 m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool))
 for name,u in [('UV0',uv),('RestXZ',np.column_stack((vals[:,0]/200.+.5,vals[:,2]/200.))),('RestY',np.column_stack((vals[:,1]/200.+.5,np.full(len(vals),.5))))]:
  layer=m.uv_layers.new(name=name)
  layer.data.foreach_set('uv',np.ascontiguousarray(u[tris.ravel()],np.float32).ravel())
 m.uv_layers.active_index=0;m.uv_layers['UV0'].active_render=True
 m.normals_split_custom_set_from_vertices(norms.tolist())
 obj=D.objects.new(label,m);C.collection.objects.link(obj)
 gr=[obj.vertex_groups.new(name=x) for x in names]
 for idx,(js,ws) in enumerate(zip(joints,strengths)):
  for bone,w in zip(js,ws):
   if w>0:gr[int(bone)].add([idx],float(w),'REPLACE')
 obj.parent=arm;obj.modifiers.new('Skin','ARMATURE').object=arm
 if not proxy:
  face=gl['meshes'][0]
  obj.shape_key_add(name='Basis')
  for morph,index in [('Blink',13),('SmileMouth',32),('BrowSmile',7)]:
   key=obj.shape_key_add(name=morph)
   delta=read(face['primitives'][0]['targets'][index]['POSITION'])
   arr=vals.copy();good=used<len(delta);arr[good]+=xform(delta[used[good]])*100.
   key.data.foreach_set('co',np.ascontiguousarray(arr,np.float32).ravel())
 print('SURFACES',label,len(m.vertices),dict(zip(matnames,np.bincount(matids).tolist())))
 return obj

def rot(w,c):return Matrix.Rotation(radians(w),3,c)
def X(a):return rot(a,'X')
def Y(a):return rot(a,'Y')
def Z(a):return rot(a,'Z')
def smooth(u):
 t=max(0,min(1,u));return t*t*(3-2*t)
def animate(arm,obj):
 rest={b.name:b.matrix_local.to_3x3().normalized() for b in arm.data.bones}
 previous={}
 def setq(key,mat):
  pb=arm.pose.bones[key]
  q=(rest[key].transposed()@mat@rest[key]).to_quaternion().normalized()
  if key in previous and previous[key].dot(q)<0:q.negate()
  previous[key]=q.copy()
  pb.rotation_mode='QUATERNION';pb.rotation_quaternion=q
  pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=key)
 for frame in range(1,182):
  t=(frame-1)/30.;theta=2*pi*t/6
  wave=smooth((t-.54)/.94)*(1.-smooth((t-2.49)/1.04))
  wave1=sin(2*pi*(t-1.40)*1.40)
  drift=sin(theta);breath=sin(2*theta)
  turn=sin(theta-.15)
  setq('J_Bip_C_Spine',Y(-1.7*drift)@Z(2.25*turn))
  setq('J_Bip_C_Chest',Z(2.4*turn)@Y(-1.05*drift)@X(.75*breath))
  setq('J_Bip_C_UpperChest',Z(.84*turn)@X(.42*breath))
  setq('J_Bip_C_Neck',Z(-4.4*turn)@Y(.8*drift)@X(.3*sin(3*theta)))
  setq('J_Bip_C_Head',Z(-8.*turn)@Y(2.1*sin(theta+.2))@X(1.0*sin(2*theta-.42)+.9))
  for side,k in [('L',1),('R',-1)]:
   w=wave if k<0 else 0.
   pref='J_Bip_'+side+'_'
   ad=68.8+1.35*sin(2*theta-k*.35)-w*54.3
   angle=ad-4.5-89.*w-4.*wave1*w
   shoulder=Y(-k*3.5*w)@Z(-k*2.4*w)
   # Elbow comes forward and out, wrist turns towards the viewer as the palm opens.
   upper=Z(-k*(3.4+2.7*breath))@Y(k*ad)@X(-44.*w-5.2)
   lower=X(-15.+3.4*sin(theta-k*.45)+29.*w)@Y(k*angle)@X(-69.*w-10.)
   hand=lower@Y(-k*(4.+12.*w*wave1))@Z(-k*3.1*w)
   setq(pref+'Shoulder',shoulder);setq(pref+'UpperArm',shoulder.transposed()@upper)
   setq(pref+'LowerArm',upper.transposed()@lower);setq(pref+'Hand',lower.transposed()@hand)
   for finger,inc,fanning in [('Index',10,6),('Middle',14,1),('Ring',17,-4),('Little',20,-10)]:
    for j in range(1,4):
     setq(pref+finger+str(j),Y(k*((inc+3*sin(theta))*(1.-w)+w*3)*(1.03 if j==2 else .76))@Z((-k*fanning*w) if j==1 else 0))
  for i in range(1,8):
   setq('J_Sec_Hair1_%02d'%i,Y(.95*sin(2*theta-.4*i))@X(.63*cos(theta-.35*i)))
  for key in obj.data.shape_keys.key_blocks:
   if key.name=='Basis':continue
   blink=max(1.-smooth(abs(t-T)/.124) for T in (.40,3.00,5.42))
   key.value=blink if key.name=='Blink' else .35+.51*wave if key.name=='SmileMouth' else .25*wave
   key.keyframe_insert(data_path='value',frame=frame)
 C.scene.frame_set(1)
 C.view_layer.update()

def build(label,src,proxy=False):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=C.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.01
 sc.render.fps=30;sc.render.fps_base=1;sc.frame_start=1;sc.frame_end=181
 load(source/src)
 arm,names=create_rig()
 obj=mesh_for(label,arm,names,proxy)
 if not proxy:animate(arm,obj)
 C.view_layer.update()
 bpy.ops.object.select_all(action='DESELECT')
 obj.select_set(True);arm.select_set(True);C.view_layer.objects.active=arm
 path=base/(label+'.fbx')
 status=bpy.ops.export_scene.fbx(filepath=str(path),check_existing=False,use_selection=True,object_types={'ARMATURE','MESH'},global_scale=1.,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=not proxy,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_step=1.,bake_anim_simplify_factor=0.,path_mode='STRIP',embed_textures=False,mesh_smooth_type='OFF',use_triangles=False,use_tspace=True)
 assert 'FINISHED' in status
 print('EXPORTED',label,path.stat().st_size,flush=True)
 if not proxy:
  for f in [1,48,70,109,153]:
   sc.frame_set(f);C.view_layer.update()
   print('POSE',f,*(tuple(round(v,2) for v in arm.pose.bones['J_Bip_'+k].head) for k in ['R_UpperArm','R_LowerArm','R_Hand','L_Hand','C_Head']))
if __name__=='__main__':
 for label,src in [('VOld','测试人形.vrm'),('VNew','AvatarSample_A.vrm'),('VLining','AvatarSample_A.vrm')]:
  if len(args)==1 or label in args[1:]:
   build(label,src,label=='VLining')
