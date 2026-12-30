"""Aster Liquid / Astrolabe. Run Blender 5.2 --background --factory-startup --python build_flask.py."""
from pathlib import Path
from math import pi, sin, cos, asin, acos
from bisect import bisect_left
import bpy
import bmesh
from mathutils import Vector

out = Path(__file__).resolve().parent
stem = "SM_AsterFlask"
T = 2 * pi
X, Y, Z = [Vector(v) for v in ((1,0,0),(0,1,0),(0,0,1))]
O = Vector()
verts, polygons, groups, smoothing = [], [], [], []
glass, gold, enamel, gem, cork = range(5)
palette = [
    ("Glass", (.38,.79,.94), 0., .14),
    ("Gold", (.93,.53,.12), .85,.22),
    ("Enamel", (.021,.068,.23), .32,.19),
    ("Gem", (.011,.63,.87), .32,.13),
    ("Cork", (.29,.107,.039), .0,.72),
]

def point(p):
    verts.append(tuple(p))
    return len(verts)-1

def face(indices, material, smooth=True):
    polygons.append(indices)
    groups.append(material)
    smoothing.append(smooth)

def bridge(a,b,material,smooth=True):
    for i in range(len(a)):
        j = (i+1)%len(a)
        face((a[i],a[j],b[j],b[i]),material,smooth)

def polar(angle):
    return Vector((cos(angle),sin(angle),0))

def spin(profile,material,n=64,base=O,u=X,v=Y,w=Z,loop=False,smooth=True,phase=0):
    # Exterior traversed from foot to crown. Looped profiles are metal mouldings.
    rings=[]
    basis=[cos(T*i/n+phase)*u+sin(T*i/n+phase)*v for i in range(n)]
    for radius,h in profile:
        rings.append([point(base+radius*xy+h*w) for xy in basis])
    for a,b in zip(rings,rings[1:]):
        bridge(a,b,material,smooth)
    if loop:
        bridge(rings[-1],rings[0],material,smooth)
    else:
        for row,z,order in [(rings[0],profile[0][1],-1),(rings[-1],profile[-1][1],1)]:
            center=point(base+z*w)
            for i in range(n):
                face((center,row[i],row[(i+order)%n]),material,False)

def bead(r,z,width,height,mat=gold,n=64):
    spin([(r+width*cos(T*i/8),z+height*sin(T*i/8)) for i in range(8)],mat,n,loop=True)

def star(base,u,v,w,rx,ry,depth,points=8,material=gold):
    # Tapered and bevelled radial compass rose, set on a tangent plane.
    sides=points*2
    rays=[]
    for i in range(sides):
        a=T*i/sides
        scale=(.34 if points==8 else .25) if i%2 else (.69 if points==8 and i%4==2 else 1.)
        rays.append(scale*(rx*cos(a)*u+ry*sin(a)*v))
    rows=[[point(base+p*r+depth*h*w) for p in rays] for r,h in ((.94,-.3),(1.,.15),(.87,.62))]
    bridge(rows[0],rows[1],material,False)
    bridge(rows[1],rows[2],material,False)
    lo,hi=point(base-depth*.3*w),point(base+depth*1.2*w)
    for i in range(sides):
        j=(i+1)%sides
        face((lo,rows[0][j],rows[0][i]),material,False)
        face((hi,rows[2][i],rows[2][j]),material,False)

def jewel(base,u,v,w,r,h):
    spin([(r,-h*.09),(r*1.04,h*.15),(r*.98,h*.31),(r*.82,h*.32)],gold,16,base,u,v,w)
    spin([(r*.84,h*.26),(r*.90,h*.39),(r*.62,h*.78),(r*.39,h)],gem,8,base,u,v,w,smooth=False,phase=pi/8)

def eyelet(center,u,v,a,b,size,n=12,k=6):
    w=u.cross(v).normalized()
    rows=[]
    for i in range(n):
        t=T*i/n
        p=center+u*(a*cos(t))+v*(b*sin(t))
        perp=(b*cos(t)*u+a*sin(t)*v).normalized()
        rows.append([point(p+size*(cos(T*j/k)*perp+sin(T*j/k)*w)) for j in range(k)])
    for i in range(n):
        bridge(rows[(i+1)%n],rows[i],gold)

def shell():
    # One closed boundary. The shader supplies the cavity, liquid and air.
    R=7.38
    ph0,ph1=asin(-6.34/R),acos(2.60/R)
    angles=[ph0*(1-i/19.) for i in range(19)]+[ph1*i/22. for i in range(23)]
    profile=[(3.54,-6.4),(3.66,-6.39)]
    profile += [(R*cos(t),R*sin(t)) for t in angles]
    profile += [(2.51,6.952),(2.45,7.015),(2.43,7.10),(2.43,9.53),(2.51,9.64),
                (2.57,9.68),(2.61,9.77),(2.61,10.26),(2.57,10.35),(2.52,10.40)]
    spin(profile,glass,96)
    # Rolled brass foot, with a midnight enamel strip.
    spin([(3.56,-6.4),(3.76,-6.4),(3.88,-6.36),(4.24,-6.13),(4.30,-6.05),
          (4.30,-6.00),(4.25,-5.98),(4.16,-5.99),(3.56,-6.30)],gold,80,loop=True)
    spin([(3.97,-6.317),(4.18,-6.18),(4.19,-6.15),(4.11,-6.13),(3.93,-6.28)],enamel,80,loop=True)

def stopper():
    # Neck binding and removable lid.
    spin([(2.39,7.45),(2.53,7.45),(2.56,7.53),(2.56,7.98),(2.52,8.05),(2.39,8.05)],enamel,64,loop=True)
    for z in (7.46,8.045):
        bead(2.54,z,.074,.065)
    spin([(2.03,10.41),(2.37,10.44),(2.36,10.76)],cork,64)
    spin([(2.41,9.64),(2.67,9.64),(2.72,9.70),(2.72,9.85),(2.68,9.91),(2.58,9.91)],gold,64,loop=True)
    spin([(2.5,10.23),(2.75,10.25),(2.83,10.31),(2.84,10.43),(2.77,10.49),(2.43,10.49)],gold,64,loop=True)
    spin([(2.62,10.67),(2.86,10.70),(2.96,10.83),(2.98,11.05),(2.98,11.79),(2.92,12.03),
          (2.78,12.13),(2.55,12.20),(2.00,12.28),(1.36,12.31),(.48,12.34)],enamel,72)
    bead(2.92,10.81,.128,.112,n=72)
    bead(2.94,11.975,.125,.108,n=72)
    bead(2.53,12.20,.058,.046,n=72)
    star(Z*12.33,X,Y,Z,2.32,2.32,.19)
    jewel(Z*12.535,X,Y,Z,.68,.43)
    for i in range(16):
        a=T*i/16
        f=polar(a)
        tangent=Z.cross(f)
        loc=2.991*f+Z*11.405
        if i%4==0:
            star(loc,tangent,Z,f,.56,.56,.095)
            jewel(loc+.101*f,tangent,Z,f,.205,.128)
        else:
            star(loc,tangent,Z,f,.145,.28 if i%2 else .38,.067,4)

def chain():
    # Tiny alternating eyelets lie along the shoulder on two converging arcs.
    a0=.52
    def arc(t,angle):
        a=angle+(a0-angle)*(1-cos(t*pi*.5))
        phi=1.235-(1.235-.899)*(t**.76)
        p=polar(a)
        normal=cos(phi)*p+sin(phi)*Z
        return normal*(7.57+.39*max(0.,1-4*t)**2)
    for a in (-.31,1.14):
        f=polar(a)
        anchor=2.56*f+7.70*Z
        jewel(anchor,Z.cross(f),Z,f,.192,.15)
        eyelet(2.65*f+Z*7.505,f,Z,.12,.21,.046)
        line=[arc(j/256,a) for j in range(257)]
        lens=[0.]
        for p,q in zip(line,line[1:]):
            lens.append(lens[-1]+(q-p).length)
        count=round(lens[-1]/.24)
        for i in range(count):
            dist=lens[-1]*i/count
            j=max(1,bisect_left(lens,dist))
            p=line[j-1].lerp(line[j],(dist-lens[j-1])/(lens[j]-lens[j-1]))
            u=(line[j]-line[j-1]).normalized()
            side=p.normalized().cross(u).normalized()
            angle=.20 if i%2==0 else 1.48
            v=cos(angle)*side+sin(angle)*u.cross(side)
            eyelet(p,u,v,.157,.092,.031,10)
    eyelet(arc(1.,a0),polar(a0),Z,.112,.151,.042)
    f=polar(a0)
    u=Z.cross(f)
    w=cos(.743)*f+sin(.743)*Z
    v=w.cross(u)
    base=7.525*w
    eyelet(7.57*(cos(.866)*f+sin(.866)*Z),u,v,.124,.184,.045)
    star(base,u,v,w,.64,1.01,.15,4)
    star(base+w*.122,u,v,w,.381,.704,.09,4,enamel)
    jewel(base+w*.207,u,v,w,.227,.154)

def inspect(obj):
    mesh=obj.data
    assert len(mesh.materials)==len(palette)
    assert [slot.name for slot in mesh.materials]==[name for name,*_ in palette]
    assert obj.location.length<.001 and (obj.scale-Vector((1.,1.,1.))).length<.001
    assert abs(obj.dimensions.x-14.76)<.002 and abs(obj.dimensions.y-14.76)<.002
    assert abs(min(p.co.z for p in mesh.vertices)+6.4)<.002
    assert abs(max(p.co.z for p in mesh.vertices)-12.965)<.002
    mesh.calc_loop_triangles()
    print('ASTER_FLASK CHECK cm',tuple(round(v,4) for v in obj.dimensions),
          'triangles',len(mesh.loop_triangles),'materials',[(s.name, sum(t.material_index==i for t in mesh.loop_triangles)) for i,s in enumerate(mesh.materials)])
    assert all(p.area>1e-7 for p in mesh.polygons)
    assert len(mesh.loop_triangles)<32000
    bm=bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert all((f.normal.xy.dot(f.calc_center_median().xy)>0 if f.normal.xy.length>.0001 else
                f.normal.z*f.calc_center_median().z>0) for f in bm.faces if f.material_index==0)
    bm.free()

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    scene.unit_settings.length_unit='CENTIMETERS'
    shell()
    stopper()
    chain()
    mesh=bpy.data.meshes.new(stem)
    mesh.from_pydata(verts,[],polygons)
    obj=bpy.data.objects.new(stem,mesh)
    scene.collection.objects.link(obj)
    for name,c,metal,rough in palette:
        mat=bpy.data.materials.new(name)
        mat.diffuse_color=(*c,1.)
        mat.roughness=rough
        mat.metallic=metal
        mesh.materials.append(mat)
    mesh.update()
    uv=mesh.uv_layers.new(name='Surface')
    for f,g,s in zip(mesh.polygons,groups,smoothing):
        f.material_index=g
        f.use_smooth=s
        a,b,c=(abs(v) for v in f.normal)
        axes=(0,1) if c>=max(a,b) else ((1,2) if a>=b else (0,2))
        for idx in f.loop_indices:
            pos=mesh.vertices[mesh.loops[idx].vertex_index].co
            uv.data[idx].uv=(.5+pos[axes[0]]/32,.5+pos[axes[1]]/32)
    assert not mesh.validate()
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.context.view_layer.update()
    inspect(obj)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    opts=dict(filepath=str(out/(stem+'.fbx')),use_selection=True,object_types={'MESH'},
              apply_scale_options='FBX_SCALE_UNITS',global_scale=1.,apply_unit_scale=True,
              axis_forward='Y',axis_up='Z',mesh_smooth_type='FACE',use_mesh_modifiers=False,
              bake_anim=False,add_leaf_bones=False,embed_textures=False)
    assert 'FINISHED' in bpy.ops.export_scene.fbx(**opts)
    # Export before saving so FBX source metadata does not expose the local folder.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(stem+".blend")),compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=.01
    assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=opts['filepath'])
    assert len(scene.objects)==1
    check=scene.objects[0]
    bpy.context.view_layer.update()
    inspect(check)
    assert check.matrix_world.to_euler().to_quaternion().angle<.001
    print('ASTER_FLASK FBX checked',opts['filepath'])

if __name__=='__main__':
    build()
