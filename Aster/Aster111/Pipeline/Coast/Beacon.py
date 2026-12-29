"""Aster 0.11. Local centimetres relative to the seawall, water level -330."""
from math import sin,cos,radians

def build(box,rod):
    X,Y=-8200.,-6100.
    def drum(mat,x,y,z0,z1,d,cast=True):
        box(mat,x,y,(z0+z1)*.5,d,d,z1-z0,cast=cast,shape='Cylinder')
    def globe(mat,x,y,z,d,h):
        box(mat,x,y,z,d,d,h,shape='Sphere')
    def polar(r,a,z):
        a=radians(a)
        return (X+r*cos(a),Y+r*sin(a),z)
    def panel(mat,r,a,z,depth,w,h,cast=True):
        x,y,_=polar(r,a,z)
        box(mat,x,y,z,depth,w,h,yaw=a,cast=cast)
    def hoop(mat,r,z,bar,n=18,first=0,end=360):
        path=[polar(r,first+(end-first)*i/n,z) for i in range(n+1)]
        for a,b in zip(path,path[1:]):rod(mat,a,b,bar,cast=False)

    # Reinforced caisson with a continuous blue-black tide line. Leave the
    # head circular: use a shallow overlap at the tangent point, no coplanar tops.
    box('Stone',-3860,Y,-412,7720,430,418)
    box('Wall',-3860,Y,-151,7720,428,110)
    box('Stone',-3860,Y,-213,7720,432,19)
    box('Zinc',-3860,Y,-100,7720,434,9)
    for i in range(19):
        x=-203.-406*i
        box('Wall',x,Y,-90,403,428,15)
        box('Wall',x,Y-169,-35,403,82,98)
        box('Ivory',x,Y-169,17,403,86,8)
        box('Stone',x,Y+197,-73,403,30,19)
        box('Ivory',x,Y+154,-81,402,7,4,cast=False)
        if i%3==1:
            box('Yellow',x,Y+197,-61,145,29,5,cast=False)
            for offset in (-46.,0.,46.):
                box('Indigo',x+offset,Y+197,-58,15,29,2,yaw=-19,cast=False)
        if i<18:
            box('Stone',x-203,Y+214,-146,4,3,94,cast=False)
    # Landing steps at the mainland, with a pair of handrails.
    for i in range(6):
        top=-13.7*i
        box('Stone',-21-42*i,Y+9,(-82.+top)*.5,42,196,top+82.5)
        box('Ivory',-36-42*i,Y+9,top+1,10,196,2,cast=False)
    for y in (Y-96,Y+114):
        for i in (0,2,4,6):
            x=-10-42*i
            rod('Zinc',(x,y,-82),(x,y,94-13.7*i),3)
        rod('Indigo',(-7,y,95),(-269,y,10),4)
    for x in (-835,-2140,-3860,-5610,-6980):
        y=Y+144
        box('Indigo',x,y,-79,58,56,8)
        drum('Indigo',x,y,-76,-42,31)
        drum('Yellow',x,y,-43,-36,48)
        box('Stone',x,Y+220,-201,74,17,195)
        box('Indigo',x,Y+235,-201,45,21,179)
        box('Yellow',x,Y+248,-142,40,6,18,cast=False)
    # Two rescue ladders. Top ends hook back onto the quay.
    for x in (-2820,-6330):
        for sign in (-1,1):
            px=x+sign*29
            rod('Zinc',(px,Y+244,-362),(px,Y+244,1),3.4)
            rod('Zinc',(px,Y+244,1),(px,Y+177,1),3.4)
            rod('Zinc',(px,Y+177,1),(px,Y+177,-80),3.4)
        for k in range(10):
            z=-58-k*29
            rod('Yellow',(x-29,Y+244,z),(x+29,Y+244,z),2.7,cast=False)
    # A few small lamps, safely below the lens and horizon.
    for x in (-1196,-3470,-5830,-7490):
        y=Y-155
        drum('Indigo',x,y,18,43,26)
        drum('Lamp',x,y,43,64,21,False)
        drum('Zinc',x,y,64,69,28)

    # Circular apron, masonry panels, rail opening towards the connecting pier.
    for m,b,t,d in [('Stone',-662,-277,1060),('Indigo',-277,-252,1057),
                    ('Stone',-252,-146,1054),('Wall',-146,-98,1058),
                    ('Ivory',-98,-81,1060)]:
        drum(m,X,Y,b,t,d)
    for i in range(24):
        a=25+i*(310./23)
        rod('Indigo',polar(491,a,-82),polar(491,a,15),3.6)
        panel('Zinc',493,a,-77,18,19,9)
        if i%4==1:
            panel('Stone',526,a,-206,17,38,150)
            panel('Yellow',536,a,-152,6,34,17,False)
    hoop('Indigo',491,16,4.1,23,25,335)
    hoop('Zinc',491,-31,2.4,23,25,335)
    for a in (57,160,248,304):
        x,y,_=polar(405,a,0)
        drum('Stone',x,y,-81,-60,47)
        drum('Indigo',x,y,-60,-23,26)
        drum('Yellow',x,y,-23,-16,39)

    # Slight taper in courses, vermilion panels separated by a pale central band.
    rings=[
        ('Stone',-81,-39,600), ('Wall',-39,4,556), ('Ivory',4,26,512),
        ('Indigo',26,56,481), ('Coral',56,266,466), ('Coral',266,433,448),
        ('Ivory',433,457,452), ('Ivory',457,706,435), ('Ivory',706,846,417),
        ('Coral',846,1070,405), ('Coral',1070,1215,390),
        ('Indigo',1215,1235,411), ('Coral',1235,1261,461),
        ('Ivory',1261,1282,516), ('Indigo',1282,1293,519),
        ('Ivory',1293,1346,326), ('Coral',1346,1369,349),
        ('Glass',1369,1517,309), ('Indigo',1517,1538,347),
        ('Coral',1538,1557,397), ('Coral',1557,1570,356)]
    for m,b,t,d in rings:drum(m,X,Y,b,t,d)
    for z,d in ((262,472),(431,452),(705,440),(846,424),(1065,412)):
        drum('Zinc' if z==431 else 'Coral' if z in (262,1065) else 'Ivory',X,Y,z,z+5,d)
    # Narrow observation ports with recessed-looking reveals, a small lintel and sill.
    for z,r,a in ((348,224,28),(348,224,116),(563,217,2),(563,217,92),
                  (769,208,36),(962,202,9),(962,202,99),(1136,195,43),(1136,195,133)):
        panel('Indigo',r,a,z,11,48,82)
        panel('Glass',r+6,a,z,4,34,64)
        panel('Zinc',r+10,a,z,3,35,4,False)
        panel('Ivory',r+5,a,z-42,23,62,8)
        panel('Ivory',r+4,a,z+42,17,58,7)
    door=26
    panel('Ivory',225,door,140,22,128,229)
    panel('Indigo',239,door,137,13,102,218)
    panel('Glass',248,door,190,8,61,44)
    panel('Zinc',251,door,95,9,64,8)
    panel('Indigo',257,door,254,93,158,10)
    panel('Lamp',249,door,239,14,51,11,False)
    for i in range(4):
        panel('Stone',268+35*i,door,-28-13*i,35,144,107-26*i)
    # Pipe on the shaded flank, gallery brackets and handrail.
    for z,r in ((198,241),(559,228),(756,217),(959,210),(1136,203)):
        panel('Zinc',r,78,z,25,17,9,False)
    rod('Zinc',polar(249,78,35),polar(208,78,1225),5.5)
    for i in range(16):
        a=i*22.5
        rod('Indigo',polar(243,a,1292),polar(243,a,1391),3.)
        if i%2==0:rod('Coral',polar(192,a,1160),polar(239,a,1263),7.)
    hoop('Indigo',243,1391,4.,16)
    hoop('Zinc',243,1344,2.,16)
    # Framed Fresnel room. Bright panes are only the small optical core.
    for i in range(12):
        a=7.5+i*30
        panel('Indigo',155,a,1442,14,10,151)
        panel('Lamp',152,a+15,1446,7,63,104,False)
        panel('Beam',158,a+15,1448,6,49,37,False)
    for z in (1384,1503):hoop('Zinc',160,z,4,12,7.5,367.5)
    globe('Coral',X,Y,1563,337,132)
    drum('Indigo',X,Y,1616,1645,57)
    drum('Coral',X,Y,1644,1657,75)
    rod('Zinc',(X,Y,1657),(X,Y,1704),4)
    globe('Beam',X,Y,1709,13,13)
    # Fixed mooring buoys arranged along the outside of the harbour mouth.
    for i,(x,y) in enumerate(((-9280,-4560),(-10340,-1515),(-11950,1500),(-14925,-8550))):
        paint='Coral' if i%2==0 else 'Yellow'
        drum('Indigo',x,y,-369,-308,115)
        drum(paint,x,y,-308,-275,107)
        drum('Ivory',x,y,-275,-259,90)
        for sign in (-1,1):
            rod(paint,(x+24*sign,y,-260),(x+10*sign,y,-172),5.)
        drum(paint,x,y,-177,-166,47)
        drum('Lamp',x,y,-166,-138,22,False)
        drum('Indigo',x,y,-138,-132,31)
