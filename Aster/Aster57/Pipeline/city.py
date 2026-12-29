"""Coastal observatory. All pieces grouped by material into static instance batches."""
import unreal as u, materials as m, random, math
def build(actor):
    cols={
      'Enamel':((.064,.256,.343),.31,.48),'Lip':((.41,.75,.74),.3,.32),
      'Roof':((.29,.425,.51),.235,.19),'Porcelain':((.58,.665,.692),.34,.06),
      'Plaster':((.81,.825,.74),.69,.01),'Concrete':((.43,.505,.57),.52,.05),
      'Ink':((.048,.103,.164),.45,.27),'Cobalt':((.067,.22,.375),.25,.42),
      'Window':((.13,.38,.55),.16,.59),'Sunset':((.96,.29,.115),.39,.15),
      'Brass':((.92,.51,.146),.29,.51),'Lagoon':((.045,.253,.36),.097,.26),
      'Island':((.09,.202,.24),.8,0),'Cloudline':((.23,.39,.49),.75,.04)}
    m.start('M_Harbour','DEFAULT_LIT')
    m.prop(m.mat,used_with_instanced_static_meshes=True)
    m.out(m.vec('Swatch',(.4,.6,.7),-420,-230),'BASE_COLOR')
    m.out(m.scalar('GlossWidth',.5,-420,100),'ROUGHNESS')
    m.out(m.scalar('Conductor',.1,-420,-60),'METALLIC')
    master=m.finish()
    surfaces={k:m.instance(k,master,dict(GlossWidth=r,Conductor=me),dict(Swatch=color),folder='/Game/Harbour') for k,(color,r,me) in cols.items()}
    items={}
    def cube(k,x,y,z,w,d,h,yaw=0,pitch=0,cast=True,shape='Cube',roll=0):
        tr=u.Transform(location=[x,y,z],rotation=u.Rotator(roll=roll,pitch=pitch,yaw=yaw),scale=[w*.01,d*.01,h*.01])
        items.setdefault((k,shape,cast),[]).append(tr)
    rng=random.Random(702)
    # Wet ceramic terrace with staggered slate joints and narrow brass inlay
    cube('Ink',180,0,-10.6,1400,2410,18)
    for i in range(-6,10):
        for j in range(-15,15):
            cube('Roof' if (i%5 or j%6) else 'Concrete',i*81+16,j*81+13,-1.,80.55,80.55,2)
    for x in [-325,-309]:
        cube('Brass',x,0,.13,3,2380,.22)
    cube('Porcelain',-420,0,8,64,2400,19)
    cube('Ink',-420,0,15,65,2400,3)
    cube('Enamel',-423,0,107,8,2400,7)
    cube('Lip',-423,0,110.8,8.5,2400,1.7)
    for y in range(-1200,1201,150):
        cube('Enamel',-423,y,58,8,8,98)
        cube('Lip',-423,y,22,16,18,12)
        cube('Brass',-423,y,29,10,10,2)
        for j in range(1,10): cube('Enamel',-423,y+j*15,60,2.,2.,87,cast=False)
    for z in (32,99): cube('Enamel',-423,0,z,4,2400,3.8)
    # Sea, two irregular headlands and a distant ridgeline
    cube('Lagoon',-25000,0,-1890,61000,136000,120,cast=False)
    # Mountain layers are distant silhouettes evaluated by the sky material.
    # Mid-ground office buildings, rooftop water tanks, glass bays, rooftop masts
    for i in range(106):
        y=rng.uniform(-25000,26000)
        x=rng.uniform(-17500,-2600)
        if abs(y)<abs(x)*.28 and abs(x)<11800: continue
        w=rng.uniform(450,1370); d=rng.uniform(530,1600)
        z=rng.uniform(-890,1500) * min(1,abs(x)/11200)
        if abs(y/x)<.5: z*=.28
        if i%8==0 and abs(y/x)>.35:z*=2.05
        above=1900+z
        color=rng.choice(('Porcelain','Concrete','Plaster','Cloudline','Cobalt'))
        glass=rng.choice(('Window','Cobalt','Ink'))
        cube(color,x,y,z-above*.5,w,d,above)
        for h in range(int(z)-183,-1650,-295):
            cube(glass,x+.5*w+5,y,h,12,.925*d,130,cast=False)
            cube('Concrete',x+.5*w+8,y,h-84,28,d,14,cast=False)
            cube(glass,x,y-(1 if y>0 else -1)*(.5*d+4),h,.926*w,12,130,cast=False)
        for s in [-.38,-.13,.13,.38]:cube(color,x+.5*w+14,y+s*d,z-above*.5,14,25,above,cast=False)
        cube('Plaster',x,y,z+17,w+18,d+18,40)
        cube('Concrete',x-w*.15,y+d*.15,z+111,w*.35,d*.32,176)
        if i%3==0:
            for dz in [0,105]:
                cube('Ink',x+w*.26,y-d*.24,z+52+dz,w*.28,d*.19,5,cast=False)
            cube('Porcelain',x+w*.26,y-d*.24,z+96,w*.25,d*.18,108,cast=False)
            for off in (.05,.16,.25,.36):
                cube('Ink',x+w*.395,y-d*.24,z+60+off*218,3,d*.18,7,cast=False)
        if i%4==0:
            cube('Ink',x,y,z+309,13,13,450,cast=False)
            cube('Sunset',x,y,z+522,22,22,39,cast=False)
    # Observatory clock arch, seats, stainless steel railings and warning paint
    for s in [-1,1]:
        x=-175; y=s*793
        for edge in (-1,1):
            yp=y+edge*83
            cube('Enamel',x,yp,196,13,13,392)
            cube('Ink',x,yp,40,20,20,75)
            cube('Porcelain',x,yp,14,30,30,28)
            for z in (78,87,224,365): cube('Lip',x,yp,z,15,15,3)
            for z in (94,107): cube('Brass',x,yp,z,14,14,6)
            cube('Lip',x+21,yp,350,7,7,66,pitch=-38)
            for xx in [x+15,x+57]:
                cube('Enamel',xx,y+edge*76,20,6,6,40)
        for j in range(6):
            cube('Brass',x+12+9*j,y,44,8,182,5)
        for z in (65,76,87): cube('Brass',x+4,y,z,5,182,9)
        cube('Enamel',x,y,385,130,226,14)
        cube('Porcelain',x,y,394,147,237,6)
        cube('Lip',x,y,398,147,237,3)
        for xx in [x+20,x+49,x-18]:
            cube('Ink',xx,y,376,8,220,4)
            cube('Porcelain',xx,y,373,6,147,3)
        # Analogue clock with glass lip and enamel numerals
        zc=305
        cube('Ink',x,y,355,7,7,64)
        cube('Lip',x,y,zc,95,95,14,pitch=90,shape='Cylinder')
        cube('Ink',x+6,y,zc,90,90,8,pitch=90,shape='Cylinder')
        cube('Plaster',x+11,y,zc,82,82,3,pitch=90,shape='Cylinder')
        for j in range(12):
            t=math.pi*j/6
            yy=y+34*math.sin(t); zz=zc+34*math.cos(t)
            cube('Ink',x+13,yy,zz,2,3 if j%3==0 else 1.5,8 if j%3==0 else 5,roll=30*j,cast=False)
        for alpha,len0,k in [(128,20,'Ink'),(-36,31,'Enamel'),(237,31,'Sunset')]:
            t=math.radians(alpha)
            cube(k,x+16,y+math.sin(t)*len0/2,zc+math.cos(t)*len0/2,1.5,3.4 if k!='Sunset' else 1.3,len0,roll=alpha,cast=False)
        cube('Brass',x+18,y,zc,7,7,3,pitch=90,shape='Cylinder')
        # Sign panel
        cube('Ink',x,y,188,7,160,46)
        cube('Plaster',x+4,y,188,3,158,42)
        cube('Enamel',x+6,y,177,1.4,158,10)
        cube('Sunset',x+7,y-52,177,1,25,10)
        cube('Cobalt',x+9,y+50,195,19,19,2,pitch=90,shape='Cylinder')
        cube('Porcelain',x+11,y+50,195,10,10,3,pitch=90,shape='Cylinder')
        for off in range(3):
            cube('Ink',x+7,y+15-off*25,195,1.3,18 if off!=0 else 11,4,cast=False)
    # Side rail at the end of the deck
    for y in [-1190,1190]:
        cube('Porcelain',200,y,8,1260,40,19)
        for h in (37,101,108): cube('Enamel',200,y,h,1260,5,4)
        for i in range(81):
            cube('Enamel',-420+i*15,y,58,3 if i%10 else 6,4,93,cast=False)
    for i in range(-18,19):
        cube('Brass',-283,i*62,0.2,7,47,.28,cast=False)
    for (k,shape,shadow),pieces in items.items():
        part=actor(u.Actor,k+'_'+shape+('' if shadow else '_Far'),folder='Architecture')
        mesh=m.A.load_asset('/Engine/BasicShapes/'+shape)
        assert u.AsterTools.add_batch(part,mesh,surfaces[k],pieces,shadow)
    u.log('ASTER city | %d batches, %d pieces'%(len(items),sum(map(len,items.values()))))
