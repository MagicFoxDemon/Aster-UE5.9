"""Build original forked broadleaf tree, hedge and flowering grasses, in centimetres.
Run with Blender 5.2 --background --factory-startup --python-exit-code 2 -P grow.py
"""
import bpy,random,math,json
from pathlib import Path
from mathutils import Vector as V
from math import sin,cos,sqrt,pi
DIR=Path(__file__).resolve().parent
U=V((0,0,1))
S=V((1,0,0))
N=V((0,1,0))
def polar(a):return V((cos(a),sin(a),0.))
def clamp(k):return max(.0,min(1.,k))
def axis(d):
    k=U.cross(d)
    if k.length<.001:k=S.cross(d)
    return k.normalized()

class Plant:
    def __init__(self,name,seed,height):
        self.name=name
        self.r=random.Random(seed)
        self.rnd=self.r.uniform
        self.h=height
        self.verts=[];self.faces=[];self.normal=[];self.uv=[];self.pins=[]
    def vertex(self,p,n,k,value,sway=0.):
        i=len(self.verts)
        self.verts.append(tuple(p))
        self.normal.append(tuple(n.normalized()))
        self.uv.append(((k+.09+.82*clamp(value))*.125,1.-(.07+.86*clamp(sway))))
        return i
    def branch(self,pts,radii,num=7,kind=0):
        # Transport the section orientation to avoid knots where branches turn.
        pts=list(map(V,pts))
        ring=[self.rnd(.89,1.13) for _ in range(num)]
        shades=[self.rnd(.12,.84) for _ in range(num)]
        last=None
        for i,(c,r) in enumerate(zip(pts,radii)):
            d=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            ex=axis(d) if not i else (ex-d*ex.dot(d)).normalized()
            ey=d.cross(ex).normalized()
            a=[]
            for j in range(num):
                angle=2*pi*j/num+.07*i
                n=ex*cos(angle)+ey*sin(angle)
                p=c+r*n*ring[j]
                shade=.33+shades[j]*.49+self.rnd(-.061,.061)+.11*clamp(p.z/self.h)
                a.append(self.vertex(p,n,kind,shade,(clamp(p.z/self.h)**1.84)*(.92 if kind else .76)))
            if last:
                for j in range(num):
                    self.faces.extend([(last[j-1],last[j],a[j]),(a[j],a[j-1],last[j-1])])
            else:
                for j in range(1,num-1):self.faces.append((a[0],a[j+1],a[j]))
            last=a
        for j in range(1,num-1):self.faces.append((a[0],a[j],a[j+1]))
    def leaf(self,p,d,side,L,w,n,kind,base,flex,arching=.09):
        # Folded lanceolate form. Positive Z and radiating normals blend across a spray.
        d=d.normalized()
        q=side-d*d.dot(side)
        q=q.normalized() if q.length>.001 else axis(d)
        if self.name=='Bush' or kind==3:
            # Rounded lamina and petals. Three softly varying lateral pairs
            # interpolate around a raised midrib. Keep the existing UV payload.
            petal=kind==3
            wobble=sin(p.x*.32+p.y*.23+p.z*.73+d.x*7)
            if not petal:
                w*=.84
                base+=.12*(clamp(p.z/self.h)-.62)
            ortho=d.cross(q).normalized()
            if ortho.dot(n)<0:
                q=-q
                ortho=-ortho
            normal=(n.normalized()*.84+ortho*.16).normalized()
            def blade(t,y,curve,shade):
                point=p+d*(t*L)+q*w*(y+.094*wobble*t*t)
                point+=U*L*(.11*4*t*(1-t)-arching*t*t)
                point+=ortho*w*(curve+.13*wobble*(t-.44)*y)
                nn=normal+q*(.185*y)+d*((t-.5)*.245)
                val=base-.177+.317*t+shade
                return self.vertex(point,nn,kind,val,flex+.107*t)
            profile=[(.22,.46),(.54,.91),(.86,.79)] if petal else [(.205,.68),(.481,1.),(.751,.713)]
            center=blade(.52,0,.186,.069)
            perimeter=[blade(0.,0.,0.,-.034)]
            for side in (-1,1):
                for t,width in (profile if side==-1 else profile[::-1]):
                    perimeter.append(blade(t,width*side*(1.+side*.058*wobble),0.,side*.025))
                if side==-1:perimeter.append(blade(1.,0.,0.,.061))
            for i in range(len(perimeter)):self.faces.append((center,perimeter[i-1],perimeter[i]))
            return
        tip=p+d*L-U*(L*arching)
        mid=p+d*(L*.46)+U*(L*.042)
        basep=self.vertex(p,n,kind,base-.099,flex)
        a=self.vertex(mid+q*w,n+.126*q,kind,base+.014,flex+.044)
        b=self.vertex(mid-q*w,n-.126*q,kind,base-.02,flex+.03)
        top=self.vertex(tip,n+.088*U,kind,base+.113,flex+.117)
        if d.cross(q).dot(n)<0:a,b=b,a
        self.faces.extend([(basep,b,top),(basep,top,a)])
    def cluster(self,c,rx,ry,rz,amount,scale,level):
        # Divergent sprays sharing a sculpted 3-D crown normal, never a billboard.
        rng=self.rnd
        phase=rng(0,2*pi)
        for i in range(amount):
            z=rng(-.76,.98)
            a=i*2.399963+phase+rng(-.11,.11)
            o=polar(a);s=polar(a+pi/2)
            m=sqrt(1.-z*z)
            rad=rng(.37,.98)
            if i%5==0:rad=rng(.085,.37)
            wave=1.+.13*sin(4*a+phase)+.11*cos(3*a+phase*3.)
            off=V((o.x*rx*m*wave,o.y*ry*m*wave,z*rz))*rad
            p=c+off
            outer=(o*(m*.82)+U*(z*.87+.46)).normalized()
            n=(outer+.25*U).normalized()
            hue=.095+.38*level+.20*(z+.63)+.13*rad+rng(-.11,.1)
            hue+=.09*cos(3*a+phase)+.035*sin(8*a)
            if rad<.38:hue-=.19
            size=scale*rng(.72,1.16)
            width=size*rng(.192,.326)
            flex=.78*clamp(p.z/self.h)**1.84
            for j in (-1,0,1):
                f=o*cos(j*.78)+s*sin(j*.78)
                vec=f+U*(.19+.60*z+rng(-.30,.35))
                side=U.cross(f)+U*rng(-.68,.68)
                self.leaf(p,vec,side,size*rng(.81,1.18),width,n+.10*f,
                        1,hue+rng(-.042,.04),flex,.17+(.06 if j else .0))
    def tree(self):
        rng=self.rnd
        core=[(0,0,-4),(-.9,.5,9),(-3,2,39),(-2,4,96),(4,4,171),(5,0,218),(0,-5,272),(-22,-5,355),(-19,11,414),(-6,17,464),(5,19,531),(27,26,559)]
        self.branch(core,[24,19,15.9,15.1,14.6,13.6,11.,8.4,6.,4.,2.8,.92],13)
        for j in range(8):
            d=polar(j*.785+rng(-.12,.12))
            self.branch([U*38+d*8,U*10+d*15,-U*3+d*31,-U*4+d*49],[5,7,4.6,1.1],5)
        # The three rotated scaffold tiers leave pockets of open sky.
        for i,(a,index,reach,h,thick) in enumerate([
            (.07,5,166,334,8.9),(2.96,5,163,360,9.1),(-1.32,6,141,351,7.7),
            (1.23,6,171,378,8.3),(2.28,6,155,411,8.),(-2.34,6,180,402,8.),
            (-.54,7,163,437,6.9),(.57,7,142,448,6.1),(3.17,7,153,461,6.),
            (-1.73,7,114,471,5.8),(1.70,8,126,501,5.2),(-2.65,8,105,507,4.4),
            (.01,8,118,515,5.),(-.98,9,68,543,3.3),(2.24,9,71,537,3.2)]):
            d=polar(a);v=polar(a+pi*.5)
            source=V(core[index])
            end=d*reach+U*h+V((6,2,0))
            arm=[source,source.lerp(end,.23)+U*16+v*rng(-8,8),
                 source.lerp(end,.47)+U*rng(12,23)+v*rng(-9,9),
                 source.lerp(end,.79)+v*rng(-10,10)-U*rng(3,18),end]
            self.branch(arm,[thick,thick*.84,thick*.61,thick*.33,1.1],7)
            for j in [-1,0,1]:
                root=arm[2] if j else arm[3]
                p=end+d*(rng(-54,-7) if j else rng(0,19))+v*j*rng(33,66)+U*(rng(-21,43) if j else rng(-10,17))
                self.branch([root,root.lerp(p,.55)+v*(j*7)-U*7,p],[2.53,1.54,.56],5)
                self.cluster(p,*[rng(46,67),rng(44,64),rng(27,48)],81,rng(18,28),clamp((p.z-282)/284))
                if j and i%2==0:
                    q=p.lerp(root,.73)+U*rng(13,41)
                    self.cluster(q,37,36,25,44,17.,clamp((q.z-300)/290))
        self.cluster(V(core[-1]),67,69,40,143,22.,.96)
    def bush(self):
        for j in range(10):
            a=j*2.399;d=polar(a)
            p=d*self.rnd(28,49)+U*self.rnd(38,62)
            p.x*=1.32
            self.branch([d*13-U*2,p*.48+d*6,p],[1.9,1.2,.53],5)
            self.cluster(p,self.rnd(18,27),self.rnd(14,24),self.rnd(15,24),52,12.,self.rnd(.29,.72))
        self.cluster(U*64,32,30,20,82,12.,.82)
        for j in range(7):
            p=polar(j*2.399+.75)*self.rnd(34,47)+U*self.rnd(17,30)
            p.x*=1.22
            self.cluster(p,18,14,14,16,9.,.26)
    def grass(self):
        rng=self.rnd
        for i in range(17):
            d=polar(i*2.399)
            p=d*rng(6.,38.)-U*.7;p.x*=1.13
            for j in range(10):
                a=rng(0,pi*2)
                s=polar(a)
                self.leaf(p,s*rng(.21,1.34)+U,polar(a+pi*.5),rng(17,38),rng(.73,1.79),
                          (.44*U+s).normalized(),2,rng(.25,.71),.017,.26)
            if i%3==0:continue
            start=p+polar(i)*3
            q=start+U*rng(26,43)+d*rng(2,11)
            self.branch([start,start.lerp(q,.6)-d*2,q],[.24,.21,.18],4,2)
            n=(U+d*rng(.43,1.58)).normalized()
            h=axis(n);k=n.cross(h)
            for j in range(7):
                a=j*2*pi/7
                ray=h*cos(a)+k*sin(a)
                self.leaf(q,ray+n*rng(.14,.31),n.cross(ray),rng(2.47,3.36),rng(.89,1.24),n,3,.66,.68,.08)
            self.branch([q+n*.07,q+n*.57,q+n*.72],[.61,.83,.45],7,4)
    def save(self):
        name='SM_Grove'+self.name
        low=min(v[2] for v in self.verts);high=max(v[2] for v in self.verts)
        sc=self.h/high
        pos=[(x*sc,y*sc,z*sc) for x,y,z in self.verts]
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(pos,[],self.faces)
        mesh.update()
        assert not mesh.validate()
        for face in mesh.polygons:face.use_smooth=True
        uv=mesh.uv_layers.new(name='Ink')
        uv.data.foreach_set('uv',[c for k in mesh.loops for c in self.uv[k.vertex_index]])
        mesh.normals_split_custom_set_from_vertices(self.normal)
        obj=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(bpy.data.materials.new('GroveSlot'))
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.context.view_layer.update()
        print('MESH',name,len(mesh.vertices),len(mesh.polygons),tuple(obj.dimensions),low*sc)
        ok=bpy.ops.export_scene.fbx(filepath=str(DIR/(name+'.fbx')), use_selection=True,object_types={'MESH'},
            use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=False,apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',axis_forward='-Y',axis_up='Z',mesh_smooth_type='FACE',
            use_tspace=False,use_custom_props=False,global_scale=1.)
        assert ok=={'FINISHED'}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=.01
for name,seed,height in [('Tree',8407,600.),('Bush',713,90.),('Grass',887,45.)]:
    pl=Plant(name,seed,height)
    getattr(pl,name.lower())()
    pl.save()
