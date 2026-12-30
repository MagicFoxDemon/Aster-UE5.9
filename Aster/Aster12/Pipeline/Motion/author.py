"""Articulated stress test for the Laseta neutral armature. Run in Blender 5.2.
blender -b Laseta.blend -P author.py -- TailCurl.inl Laseta.mot
All positions below are centimetres in the sample's forward/right/up frame.
"""
import bpy, struct, re, sys
from pathlib import Path
from math import sin, cos, radians, pi, sqrt
from mathutils import Vector as V, Quaternion as Q
tailfile, dest=map(Path,sys.argv[sys.argv.index('--')+1:])
tail=[]
for entry in re.findall(r'FQuat\((.*?)\)',tailfile.read_text('utf-8')):
    x,y,z,w=map(float,entry.split(','))
    tail.append(Q((w,x,y,z)).normalized())
assert len(tail)==12
def axis(v,d):return Q(v,radians(d))
def rx(a):return axis((1,0,0),a)
def ry(a):return axis((0,1,0),a)
def rz(a):return axis((0,0,1),a)
def rot(pitch=0,yaw=0,roll=0):return rz(yaw)@ry(-pitch)@rx(-roll)
def clip(u):return min(max(u,0.),1.)
def smooth(a,b,t):
    u=clip((t-a)/(b-a))
    return u*u*(3.-2.*u)
def pulse(t,a,b,c,d):return smooth(a,b,t)*(1.-smooth(c,d,t))
def blend(a,b,k):return a+(b-a)*k
def key(t,*values):
    prev,v=values[0]
    for x,n in values[1:]:
        if t<x:return blend(v,n,smooth(prev,x,t))
        prev,v=x,n
    return v
def curve(t,knots):
    # Monotone Hermite interpolation. Endpoint speed is zero at rest.
    if t<=knots[0][0]:return knots[0][1]
    for i in range(len(knots)-1):
        x,a=knots[i];y,b=knots[i+1]
        if t>y:continue
        def tangent(j):
            if j==0 or j==len(knots)-1:return 0.
            left,m=knots[j-1];right,n=knots[j+1]
            return (n-m)/(right-left)
        u=(t-x)/(y-x)
        return blend(a,b,u*u*(3-2*u))+(y-x)*u*(1-u)*((1-u)*tangent(i)-u*tangent(i+1))
    return knots[-1][1]
def lim(x,a,b):return max(a,min(b,x))
def point(v):return V((-150*v.y,-150*v.x,150*v.z))
rig=bpy.data.objects['Laseta_Rig']
rest={bone.name:point(rig.matrix_world@bone.head_local) for bone in rig.data.bones}
hip='J_Bip_C_Hips'
forward=V((1,0,0)); up=V((0,0,1))
heading=74.
travel=rz(heading)@forward
# Each touchdown is attached to a fixed point on the floor. Adjacent stance
# intervals overlap during the walk and separate into flight during the run.
# end-time, planted side, distance, yaw, rise, swing seconds
contacts=[
 (15.82,1,0,37,4.0,.37),(16.27,-1,10,74,6.,.42),
 (16.77,1,34,74,8.,.444),(17.31,-1,62,74,8.,.464),
 (17.85,1,90,74,8.,.464),(18.36,-1,119,74,8.4,.449),
 (18.84,1,149,74,10.,.431),(19.25,-1,183,74,13.,.40),
 (19.60,1,220,74,18.,.418),(19.944,-1,257,74,19.,.424),
 (20.284,1,294,74,19.5,.428),(20.63,-1,331,74,18.,.423),
 (20.978,1,364,74,15.,.398),(21.338,-1,389,74,9.,.357),
 (21.71,1,381,74,5.,.298)]
distkeys=[(15.39,0),(15.85,1),(16.27,6),(16.77,20),(17.31,48),(17.85,76),
 (18.36,104),(18.84,133),(19.25,165),(19.60,201),(19.944,238),(20.284,275),
 (20.63,312),(20.978,347),(21.338,374),(21.71,383),(22.,384)]
def foot_at(t,side,p):
    a=V((p.x+side*2.1,side*8.8,p.z));yaw=side*5.;tip=0.
    for time,sign,step,theta,lift,duration in contacts:
        if side!=sign:continue
        if t<time-duration:break
        b=travel*step+rz(theta)@V((p.x,side*(9.2 if time>21 else 7.1),p.z))
        finish=theta+side*(6 if time>21 else 3.2)
        if t>=time:
            a,yaw=b,finish
            continue
        u=(t-time+duration)/duration
        k=u*u*(3.-2.*u)
        arc=sin(pi*u)**2
        # A heel release precedes plantar flexion and the toe lifts for contact.
        tip=lift*(-1.42*sin(pi*u)**2+.84*sin(pi*u)**2*(2*u-1))
        a=a.lerp(b,k)+up*(lift*arc)+rz(theta)@V((-lift*.26*arc,side*arc*1.48,0))
        yaw=blend(yaw,finish,k)
        break
    return a,rz(yaw)@ry(-tip)
def ik(a,b,goal,pole):
    n=goal.normalized()
    h=(pole-n*n.dot(pole)).normalized()
    d=lim(goal.length,abs(a-b)+.01,a+b-.015)
    along=(d*d+a*a-b*b)/(2*d)
    knee=n*along+h*sqrt(max(0,a*a-along**2))
    return knee,goal-knee

def pose(t):
    out={}
    def put(n,q):
        assert n in rest,n
        out[n]=q.normalized()
    def on(a,b,c,d):return pulse(t,a,b,c,d)
    def ease(a,b):return smooth(a,b,t)
    def wave(*p):return key(t,(-1.,0.),*p)
    weight=wave((.12,0),(.97,1.),(1.28,1.),(2.22,-.78),(3.7,-.88),(4.93,.12),(7.5,0),
                (9.54,.44),(10.53,.30),(11.32,-.84),(12.36,1.),(13.28,0),(15.4,0),(15.68,-.73),(16.13,.84),(16.61,0))
    stretch=on(4.33,5.68,6.32,7.43)
    reach=on(6.56,7.76,8.21,9.25)
    cross=on(8.26,9.36,9.96,10.96)
    twist=wave((10.36,0.),(11.34,-1.),(12.39,.82),(13.57,0.))
    bend=on(11.32,12.22,12.48,13.36)
    crouch=on(13.3,14.48,14.85,15.8)
    go=on(15.9,16.77,21.18,21.87)
    run=on(18.58,19.55,20.73,21.62)
    brake=on(20.68,21.23,21.38,21.94)
    beat=curve(t,[(15.43,0.)]+[(step[0],(i+1)*pi) for i,step in enumerate(contacts)]+[(22.,16.*pi)])
    swing=-cos(beat)*go
    pend=sin(beat)*go
    phase=cos(2.*beat)*go
    breath=sin(2*pi*t/3.7)
    yaw=wave((15.22,0.),(15.82,25.),(16.30,68.),(16.7,74.),(20.91,74.),(21.84,72.))
    origin=travel*curve(t,distkeys)
    base=rz(yaw)
    # Hip motion, with a closed leg-length bound while either foot is planted.
    pelvic=rot(-5.5*crouch-2*run+2*brake,5*weight+twist*12-4*swing,2.6*weight+1.55*pend)
    shift=V((-.5-12.8*crouch-4.*brake,3.05*weight+1.68*pend,
             -1.22-.5*weight**2-.13*breath-17.65*crouch-5.1*brake-1.78*go-1.12*run+(1.0-3.9*run)*phase+.52*stretch))
    feet={}
    for S,side in [('L',-1),('R',1)]:
        pre='J_Bip_'+S+'_'
        a,b,c=[rest[pre+j] for j in ('UpperLeg','LowerLeg','Foot')]
        f,fq=foot_at(t,side,c)
        rel=base.inverted()@(f-origin)
        socket=rest[hip]+pelvic@(a-rest[hip])
        limit=(a-b).length+(b-c).length-.04
        v=rel-socket-shift
        bound=rel.z-socket.z+sqrt(max(1.,limit**2-v.x*v.x-v.y*v.y))
        shift.z=.5*(shift.z+bound-sqrt((shift.z-bound)**2+(.36+go*1.0)**2))
        feet[S]=a,b,c,rel,base.inverted()@fq,socket
    put(hip,pelvic)
    spine=rot(-.8+1.32*breath-9*crouch-5.2*run-6.8*brake+1.7*stretch,twist*12-2*weight+4*swing,-weight*2.1-9.6*bend)
    chest=rot(1.4*breath-7*crouch-3.8*run-4*brake+2.9*stretch-3*reach,twist*12-4*weight+4*swing,-2*weight-8.7*bend)
    upper=rot(.75*breath-2*reach-3*crouch,twist*5+3*swing,-3.6*bend)
    put('J_Bip_C_Spine',spine);put('J_Bip_C_Chest',chest);put('J_Bip_C_UpperChest',upper)
    look=wave((.25,0.),(1.15,16.),(2.27,-20.),(3.19,-13.),(4.34,5.),(5.93,-7.),(7.6,3.),(9.5,14.),(10.4,-19.),(11.21,-27.),(12.23,17.),(13.62,9.),(14.82,0.),(15.9,16.),(16.68,-4.),(20.8,-5.),(21.85,-36.))
    nod=wave((.5,0.),(1.32,3.),(2.13,-5.),(3.4,3.3),(4.56,-3.),(6.1,9.),(7.97,-3.),(9.5,2.),(10.48,-4.),(12.65,1.),(13.86,-4.),(14.74,16.),(15.99,0.),(18.2,0.),(19.49,5.),(20.85,4.),(21.2,-2.),(21.65,10.),(22.,3.))
    lean=3.1*weight+6.2*bend-6.3*on(2.49,3.3,3.85,4.6)+1.4*breath
    put('J_Bip_C_Neck',rot(.34*nod,.34*look,.34*lean))
    put('J_Bip_C_Head',rot(.66*nod,.66*look,.66*lean))
    for S,side in [('L',-1.),('R',1.)]:
        tag='J_Bip_'+S+'_'
        a,b,c,rel,fq,socket=feet[S]
        pole=V((1.,side*(.099+.205*crouch),0.))
        if 15.35<t<16.58:pole=(fq@forward+forward).normalized()+V((0,side*.14,0))
        k,j=ik((a-b).length,(b-c).length,rel-socket-shift,pole)
        thigh=(b-a).rotation_difference(k)
        shin=(c-b).rotation_difference(j)
        put(tag+'UpperLeg',pelvic.inverted()@thigh)
        put(tag+'LowerLeg',thigh.inverted()@shin)
        put(tag+'Foot',shin.inverted()@fq)
        # Elevation from downward, azimuth from lateral toward forward.
        # A little shoulder girdle rotation maintains clearance around the horns.
        def armq(elev,az,twist=0.):
            return rz(-side*az)@rx(side*elev)@rz(side*twist)@rx(-side*39.45)
        hello=on(1.94,2.97,3.98,4.92) if S=='L' else 0.
        fan=sin((t-2.91)*pi*3.15)*on(2.77,3.08,3.85,4.16) if S=='L' else 0.
        raised=on(4.21+(S=='L')*.29,5.72,6.19,7.63)
        tofront=on(6.18,7.61,8.61,9.45)
        move=-go*side*cos(beat)
        blade=rot(0,-side*(9*hello+7*raised+20*reach+26*cross+10*crouch),-side*(19*hello+23*raised+5*reach+4*cross))
        put(tag+'Shoulder',blade)
        offset=max(0.,-side)*(9.*on(11.52,11.8,12.25,12.52)+3.*on(15.86,16.,16.23,16.5))
        A=armq(18.5+.9*breath+side*1.8*weight+8.*bend*max(0.,-side)+3.5*on(1.7,2.3,3.9,4.5)*max(0.,side)+offset,-8.)
        B=armq(23.5+5.*bend*max(0.,-side),30.)
        def mix(x,y,amount):
            nonlocal A,B
            A=A.slerp(x,amount)
            B=B.slerp(y,amount)
        mix(armq(84,26,-5),armq(156.-13*fan,35),hello)
        mix(armq(144,28),armq(162.,30.),raised)
        mix(armq(78,72),armq(91,87),tofront)
        mix(armq(79. if S=='L' else 46.,81),armq(104. if S=='L' else 92.,183. if S=='L' else 167.),cross)
        lift=-side*17.*cross*(1.-cross)
        A=ry(-lift)@A
        B=ry(-1.7*lift)@B
        mix(armq(30.-7*side,26),armq(32.-5*side,46),abs(twist)*.78)
        mix(armq(91,62),armq(108,96),crouch)
        # Counter-swing the arms. Bending is distributed between forearm and hand.
        upperArm=ry(move*(17.+run*17.)-5.-6.*run)@armq(18.5+2.*run,-5.)
        forearm=ry(move*(18.+run*18.)-21.-50.*run)@armq(17.+2.*run,0.)
        mix(upperArm,forearm,go)
        mix(armq(38.+side*10.,60.),armq(57.+side*6.,64.),brake*.72)
        put(tag+'UpperArm',blade.inverted()@A)
        put(tag+'LowerArm',A.inverted()@B)
        palm=armq(155.-23*fan,16.,-82.)
        hand=B.slerp(palm,hello).slerp(armq(100. if S=='L' else 88.,198.),cross)
        put(tag+'Hand',B.inverted()@hand)
        grip=.23+.49*run+.19*cross-.20*hello-.19*stretch-.13*reach
        for i,finger in enumerate(['Index','Middle','Ring','Little']):
            for n in range(1,4):
                name=tag+finger+str(n)
                put(name,rx(-side*grip*(17+2*i)*(1.21 if n==2 else .8)))
        lag=sin(beat-.53)*run
        put('LD_Wing01.'+S,rot(4.2*breath+9.*crouch,side*(5*breath+4.*lag+8*stretch),-side*(3.1*breath+7*crouch)))
        put('LD_Wing02.'+S,rot(1.8*breath,side*3.4*sin(2.2*t-.6),-side*(4.*lag+5*stretch)))
        for i in range(1,6):
            v=sin(3.2*t-.38*i)+.63*go*sin(beat-.24*i)
            put('LH_Braid_%02d.'%i+S,rot(.8*v-33*raised*(S=='R' and i==1),side*1.79*v,side*(1.22*breath+1.4*lag)))
        for stem in ['Side','Temple','Bob','Wing']:
            put('LH_'+stem+'_01.'+S,rot(1.8*breath+.93*lag,side*1.41*sin(2.8*t),.95*pend))
    for stem in ['Bangs','Back']:
        put('LH_'+stem+'_01',rot(1.1*breath+1.32*phase,-1.16*pend))
    prev=Q()
    for i,target in enumerate(tail):
        v=sin(2.05*t-.22*i)
        q=rot(1.72*v-9.*crouch-4.*brake+2.1*run*sin(beat-.20*i),
              6.*v+3.1*twist+run*4.*sin(beat-.2*i))@target
        put('LD_Tail%02d'%(i+1),prev.inverted()@q)
        prev=q
    blink=max(on(b-.09,b-.014,b+.019,b+.137) for b in [1.76,4.4,6.35,8.74,10.49,12.89,14.96,16.56,19.04,21.35])
    smile=.095+.30*on(2.,3.12,3.91,4.6)+.10*stretch+.093*cross+.16*ease(21.4,22.)
    return [origin.x,origin.y,yaw,*shift,blink,smile],out

names=list(pose(0.)[1])
with dest.open('wb') as f:
    f.write(struct.pack('<4I',0x31545341,60,1321,len(names)))
    for name in names:f.write(struct.pack('48s',name.encode()))
    for i in range(1321):
        values,bones=pose(i/60.)
        for name in names:
            q=bones[name]
            values.extend((q.x,q.y,q.z,q.w))
        f.write(struct.pack('<%df'%len(values),*values))
print('LAS_MOTION_BAKED',dest,len(names),dest.stat().st_size)
