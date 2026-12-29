"""Tideway. Local Z=0 promenade, open sea to the west, dimensions in cm."""
import sys,math,random
from pathlib import Path
import unreal as u
from collections import defaultdict,Counter
sys.path.insert(0,str(Path(__file__).parent))
import Beacon
def build(surfaces,plants):
    E=u.get_editor_subsystem(u.EditorActorSubsystem)
    library=u.EditorAssetLibrary
    groups=defaultdict(list)
    rng=random.Random(11008)
    U=rng.uniform
    def box(mat,x,y,z,w,d,h,yaw=0,pitch=0,roll=0,cast=True,shape='Cube'):
        assert mat in surfaces and min(w,d,h)>0,(mat,w,d,h)
        tr=u.Transform(location=[x-23000.,y,z-1500.],rotation=u.Rotator(roll=roll,pitch=pitch,yaw=yaw),scale=[w*.01,d*.01,h*.01])
        groups[(mat,shape,cast)].append(tr)
    def rod(mat,a,b,radius,cast=True):
        x,y,z=(b[i]-a[i] for i in range(3))
        length=math.sqrt(x*x+y*y+z*z)
        if length<.005:return
        mid=[(a[i]+b[i])*.5 for i in range(3)]
        box(mat,*mid,2*radius,2*radius,length,yaw=math.degrees(math.atan2(y,x)),
            pitch=math.degrees(math.atan2(z,math.hypot(x,y)))-90.,cast=cast,shape='Cylinder')
    def plant(k,x,y,z=0,s=1.,yaw=None):
        ay=U(0,360) if yaw is None else yaw
        tr=u.Transform(location=[x-23000.,y,z-1500.],rotation=u.Rotator(yaw=ay),scale=[s,s*U(.88,1.09),s*U(.91,1.08)])
        groups[(k,'Grove',k!='Grass')].append(tr)
    def hedge(x,y,length,r=1.,z=0.):
        n=max(1,round(length/(116*r)))
        for j in range(n):
            yy=y+length*((j+.5)/n-.5)
            plant('Bush',x+U(-8,8),yy,z-2.,U(.8,1.14)*r,U(67,112))
        for j in range(n*2+2):
            yy=U(y-length*.51,y+length*.51)
            plant('Grass',x+U(-79,81)*r,yy,z-.7,U(.65,1.04)*r)
    # Landscaped stone promenade. The road is 15 cm below the walking surfaces.
    box('Stone',2450,0,-288,4900,15600,512)
    box('Wall',237,0,-20,474,15600,34)
    box('Walk',258,0,-1.97,423,15600,4.0)
    box('Asphalt',835,0,-24,696,15600,18)
    box('Stone',834,0,-34,692,15599,7)
    box('Paver',3045,0,-18.15,3716,15600,36.3)
    for x in [477,1192]:
        for k in range(-60,60):
            y=k*130+65
            box('Wall',x,y,-9.85,22.,129.4,20.7,cast=False)
            if k%5==0:
                dx=x+(-1 if x>900 else 1)*26.
                box('Steel',dx,y,-14.72,29,68,.49,cast=False)
                for j in range(10):box('Rubber',dx,y-29+j*6.4,-14.38,21,3.9,.23,cast=False)
    for x in (541,1128):
        box('Stripe',x,0,-14.78,10,15550,.4,cast=False)
    for y in range(-7560,7750,360):
        if -760<y<70 or 1740<y<2570:continue
        box('GoldStripe',835,y,-14.66,10,171,.56,cast=False)
        for off in [153,201]:box('Yellow',835,y+off,-14.15,8,13,1.39,cast=False)
    for y in [-402,2114,-4890,5270]:
        for j in range(9):
            box('Stripe',835+(j-4)*65,y,-14.59,38,311,.52,cast=False)
        for sign in [-1,1]:
            box('Stripe',835+142*sign,y+259*sign,-14.67,273,36,.54,cast=False)
    # Seawall, alternating panels, pier ladder, a steel fence and brass footings.
    box('Stone',14,0,-252,29,15600,397)
    box('Wall',18,0,-58,42,15599,155)
    box('Ivory',18,0,22,50,15600,7)
    for j in range(-30,31):
        y=j*260
        box('Indigo',18,y,70,7,7,93)
        box('Zinc',18,y,29,13,13,7,cast=False)
        box('Salt',18,y,117,10,10,6,cast=False)
        if j%6==0:
            box('Yellow',18,y,103,7.3,7.3,7,cast=False)
    for h,r,mat in [(114,3.15,'Teal'),(86,1.6,'Indigo'),(64,1.45,'Indigo'),(41,1.44,'Indigo')]:
        rod(mat,(18,-7800,h),(18,7800,h),r)
    for y in (-1016,1529,4173):
        for yy in (y-23,y+23):
            rod('Zinc',(-23,yy,-354),(-23,yy,76),2.42)
            rod('Zinc',(-23,yy,76),(15,yy,76),2.42)
        for h in range(-343,61,29):rod('Zinc',(-23,y-22,h),(-23,y+22,h),1.85,False)
    # Pergola trees and sunlit flowers. Leave an open light well around the model.
    for y in (-7160,-6140,-5070,-3930,-3010,-1640,-772,873,1718,3200,4300,5310,6370,7410):
        x=371+U(-13,10)
        box('Stone',x,y,.7,151,272,1.5,cast=False)
        for side in (-1,1):
            box('Wall',x+side*75,y,6,6,281,12)
            box('Wall',x,y+side*139,6,155,6,12)
        plant('Tree',x,y,-2,U(.884,1.154))
        hedge(x,y,235,.772,1.4)
    plant('Tree',104,406,-1,1.103,88)
    hedge(107,444,361,.823)
    for yc,length in [(-5420,751),(-2474,421),(-1066,396),(1394,434),(2615,585),(5527,632)]:
        hedge(109,yc,length,.715)
    hedge(379,1353,402,.93)
    for j in range(30):
        plant('Grass',U(277,326),U(1180,1515),0,U(.55,1.24))
    for j in range(15):
        plant('Grass',U(50,94),U(92,225),0,U(.58,.886))
    # Seats and local illumination
    for y in (-3282,-1460,2042,3270,5160):
        for yy in (y-71,y+71):
            for xx in (100,140):box('Steel',xx,yy,23,6,7,46)
            box('Teal',120,yy,43,56,6,7)
            box('Teal',146,yy,66,6,6,64,pitch=-7)
        for j in range(5):box('Wood',96+j*11,y,49,10,188,4)
        for j in range(3):box('Wood',147+1.6*j,y,65+j*11,4,188,9,pitch=-7)
    for y in range(-7170,7640,1250):
        x=421
        rod('Indigo',(x,y,0),(x,y,388),5.8)
        rod('Teal',(x,y,0),(x,y,49),10.)
        rod('Yellow',(x,y,63),(x,y,71),6.2,False)
        rod('Indigo',(x,y,380),(x-74,y,349),3.2)
        rod('Indigo',(x,y,336),(x-74,y,349),2.)
        rod('Steel',(x-74,y,350),(x-74,y,329),3.)
        box('Indigo',x-74,y,330,47,47,11,shape='Cylinder')
        box('Lamp',x-74,y,321,32,32,9,shape='Cylinder',cast=False)
        box('Ivory',x-74,y,325,42,42,2,shape='Cylinder',cast=False)
    # Enamelled roadside signs, lane reflectors and stop poles.
    for y in (-709,1518,3333,-4555):
        x=463
        rod('Zinc',(x,y,0),(x,y,284),3.6)
        rod('Steel',(x,y,0),(x,y,53),5.)
        box('Zinc',x,y,257,67,67,4,pitch=90,yaw=90,shape='Cylinder')
        for k in [-1,1]:
            box('Ivory',x,y+k*2.5,257,62,62,1.5,pitch=90,yaw=90,shape='Cylinder')
            box('Blue',x,y+k*3.6,257,56,56,1.4,pitch=90,yaw=90,shape='Cylinder')
            box('Ivory',x,y+k*4.65,255,5,1,30,cast=False)
            for sign in [-1,1]:box('Ivory',x+sign*6,y+k*4.65,264,20,1,5,pitch=-sign*43,cast=False)
        box('Ivory',x,y,203,37,7,21,cast=False)
        box('Blue',x,y-4,199,31,1,4,cast=False)
    for y in [-678,-240,132,1731,2350,2971]:
        x=1220
        rod('Steel',(x,y,0),(x,y,71),5.)
        for z in (55,63):rod('Yellow',(x,y,z),(x,y,z+3),5.18,False)
    def canopy(y,z,w,c):
        for j in range(13):
            cloth='Ivory' if j%2==0 else c
            box(cloth,1478,y+(j-6)*w/13,z,165,w/13+.04,6,pitch=12)
            box(cloth,1398,y+(j-6)*w/13,z-24,6,w/13+.04,15)
        for a in [-1,1]:rod('Steel',(1558,y+a*w*.46,z-63),(1401,y+a*w*.46,z-20),1.9)
    def architecture(y,width,floors,variant):
        top=337*floors+36.
        wall=['Ivory','Wall','Brick','Salt','Ivory','Wall'][variant]
        panel=['Glass','BlueGlass','Glass','Glass','BlueGlass','Glass'][variant]
        frame=['Steel','Indigo','Wood','Teal','Zinc','Indigo'][variant]
        box(wall,2056,y,top*.5,992,width,top)
        for i in range(floors):
            z=i*337
            height=269 if i==0 else 207
            span=width-98
            zc=z+(148 if i==0 else 172)
            box(frame,1554,y,zc,13,span+13,height+14)
            box(panel,1545,y,zc,8,span,height)
            n=max(3,round(span/142))
            for j in range(n+1):
                a=y-span*.5+j*span/n
                box(frame,1538,a,zc,8,6.5,height+6)
                box('Zinc',1533,a-2,zc,2,1.42,height,cast=False)
            box(frame,1536,y,zc+height*.28,10,span,5)
            box('Zinc',1530,y,zc+height*.28+1.,2,span-7.,1.5,cast=False)
            box('Ivory' if variant%2 else 'Wall',1539,y,z+318,57,width+28,24)
            box(frame,1510,y,z+310,4,width+26,4)
            box('Wall',1540,y,zc-height*.5-12,43,span+12,10)
            for end in (-1,1):box(wall,1541,y+end*(width-37)*.5,z+153,41,37,306)
            if i and variant in (1,4,5):
                box('Ivory',1490,y,z+20,146,width-23,20)
                for end in [-1,1]:box('Wall',1487,y+end*(width*.5-26),z+74,139,24,100)
                rod('Steel',(1420,y-width/2+20,z+137),(1420,y+width/2-20,z+137),3.8)
                for j in range(1,n*4):
                    yy=y-width*.5+16+(width-32)*j/(4*n)
                    rod('Teal',(1420,yy,z+29),(1420,yy,z+137),1.9,False)
                if i==1:
                    for t in (-.28,.31):
                        box('Stone',1460,y+width*t,z+50,61,153,40)
                        plant('Bush',1460,y+width*t,z+65,.69,90)
            if i==0:
                for side in [-1,1]:
                    rod('Zinc',(1522,y+side*13,97),(1522,y+side*13,157),2.6,False)
                    for h in [101,153]:rod('Steel',(1522,y+side*13,h),(1541,y+side*13,h),1.8,False)
                if variant in [2,4,5]:
                    canopy(y,268,width*.86,'Coral' if variant==2 else 'Teal')
                else:
                    box('Steel',1443,y,304,233,width-14,11)
                    box('Ivory',1443,y,296,234,width-16,8)
                    for j in range(-2,3):box('Lamp',1395,y+j*width*.156,290,12,62,3,cast=False)
        box(wall,2068,y,top+27,1040,width+13,62)
        box('Zinc',2068,y,top+61,1048,width+19,9)
        box('Ivory',2117,y+12,top+153,320,414,195)
        box('Stone',2117,y+12,top+259,337,421,19)
        if variant%2==0:
            rod('Steel',(1960,y,top+172),(1960,y,top+532),4)
            for j in (0,43,77):
                rod('Zinc',(1960,y-104+j*.48,top+500-j),(1960,y+104-j*.48,top+500-j),1.67)
            box('Coral',1960,y,top+531,10,10,21)
        else:
            box('Teal',2142,y,top+371,216,216,226,shape='Cylinder')
            for h in [285,307,464,484]:box('Zinc',2142,y,top+h,221,221,7,shape='Cylinder')
        for sign in [-1,1]:
            rod('Zinc',(1543,y+sign*(width*.5-4),0),(1543,y+sign*(width*.5-4),top),5.)
            for i in range(floors):
                box(panel,2024,y+sign*(width*.5+4),i*337+182,810,7,172)
                box(frame,2024,y+sign*(width*.5+10),i*337+278,853,19,13)
                for off in range(-2,3):box(frame,2024+off*139,y+sign*(width*.5+11),i*337+180,7,15,177)
    for args in [(0,1192,4,0),(1190,1100,3,4),(2290,993,5,2),(3670,1473,4,5),(5100,1207,6,1),(6460,1098,3,3),(-1910,867,4,2),(-2985,1148,3,4),(-4250,1171,5,1),(-5566,1130,4,3),(-6870,1137,3,5)]:
        architecture(*args)
    box('Wall',2002,-1018,372,884,768,744)
    box('Wall',1556,-1066,187,29,649,374)
    box('Steel',1542,-1066,14,7,649,28)
    box('Zinc',1554,-1018,749,37,794,11)
    for j in range(6):
        box('BlueGlass',1553,-1321+j*122,578,19,94,232)
        box('Steel',1544,-1321+j*122,579,13,6,233)
    box('Wall',1525,-1018,438,109,790,23)
    for a in (-1369,-657):
        rod('Steel',(1526,a,0),(1526,a,742),4.86)
        for z in range(31,733,146):rod('Zinc',(1526,a,z),(1526,a,z+6),5.5,False)
    box('Indigo',1535,-842,177,10,137,101)
    box('Teal',1529,-842,177,2,131,95)
    box('Yellow',1525,-845,191,42,42,3,pitch=90,shape='Cylinder')
    for j in range(3):
        for k in range(39):
            phase=(k+.5)*.218+j*.47
            z=164-j*9+4*math.sin(phase)
            slope=math.degrees(math.atan(.306*math.cos(phase)))
            box('Ivory',1524,-898+2.85*(k+.5),z,3,3.55,3.3,roll=-slope,cast=False)
    box('Wall',1431,-1125,24,125,452,48)
    box('Ivory',1431,-1125,50,131,464,6)
    hedge(1432,-1125,424,.81,52)
    for y in [-1570,-950,739,1530,3060,4630,5811,-3500,-4961,-6286]:
        plant('Tree',1264,y,-1,U(.82,1.021))
        hedge(1252,y,211,.625)
    for i in range(-5,6):
        y=1610*i+1051
        if abs(y)>7660:continue
        rod('Stone',(1226,y,0),(1226,y,838),11.6)
        rod('Ivory',(1226,y,0),(1226,y,84),13.8)
        box('Steel',1226,y,777,178,13,12)
        for dx in (-70,-12,66):
            rod('Ivory',(1226+dx,y,778),(1226+dx,y,805),4.4,False)
            if y+1610>7670:continue
            prev=None
            for j in range(15):
                t=j/14
                pos=(1226+dx,y+1610*t,802.-(78+dx*.142)*4*t*(1-t))
                if prev:rod('Rubber',prev,pos,1.04,False)
                prev=pos
    # A low return wall and green shelterbelt end each stretch of street.
    for sign in [-1,1]:
        y=sign*7718
        box('Wall',870,y,51,1739,119,128)
        box('Salt',870,y,119,1724,133,12)
        for j in range(4):
            plant('Tree',293+415*j,sign*7594,-2,U(.79,1.21))
        hedge(840,sign*7472,147,1.)
        for j in range(9):box('Yellow' if j%2 else 'Indigo',834+74*(j-4),y-62*sign,62,72,6,26)
    Beacon.build(box,rod)
    for j in range(17):
        y=(j-8)*914.
        hi=U(460,1640)
        sw=rng.choice(['Salt','Ivory','Wall','Ceramic'])
        box(sw,3670,y,hi*.5,1031,829,hi)
        for z in range(123,int(hi)-76,259):
            box('BlueGlass',3152,y,z,13,655,124,cast=False)
            box('Stone',3143,y,z-69,27,678,13,cast=False)
    tag='Tideway11'
    existing={a.get_actor_label():a for a in E.get_all_level_actors() if tag in [str(q) for q in a.tags]}
    shapes={k:library.load_asset('/Engine/BasicShapes/'+k) for k in ('Cube','Sphere','Cylinder')}
    records=[]
    for (mat,shape,cast),arr in groups.items():
        shapeObj,surf=plants[mat] if shape=='Grove' else (shapes[shape],surfaces[mat])
        label='Tide_'+mat+'_'+shape+('_Sun' if cast else '_Fill')
        if label in existing:
            owner=existing.pop(label)
            comp=owner.get_component_by_class(u.InstancedStaticMeshComponent)
            assert comp
            comp.modify()
            comp.clear_instances()
            comp.add_instances(arr,False,True)
            comp.set_material(0,surf)
            comp.set_static_mesh(shapeObj)
        else:
            owner=E.spawn_actor_from_class(u.Actor,u.Vector(0,0,0))
            owner.set_actor_label(label)
            owner.set_folder_path(tag)
            owner.set_editor_property('tags',[u.Name(tag)])
            assert u.AsterTools.add_batch(owner,shapeObj,surf,arr,cast)
        records.append((label,len(arr)))
    assert not existing, list(existing)
    u.log('COAST_STREET groups='+str(len(records))+' pieces='+str(sum(a[1] for a in records)))
