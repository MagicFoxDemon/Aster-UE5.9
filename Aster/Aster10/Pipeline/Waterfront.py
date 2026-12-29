"""Additive Terrace waterfront. Call build() before the caller saves the level."""
import random
import math
import unreal as u

def old_towers():
    # Advance the city.py generator exactly, without changing the original actors.
    r=random.Random(702)
    rows=[]
    for i in range(106):
        y=r.uniform(-25000,26000)
        x=r.uniform(-17500,-2600)
        if abs(y)<abs(x)*.28 and abs(x)<11800:
            continue
        w=r.uniform(450,1370)
        d=r.uniform(530,1600)
        top=r.uniform(-890,1500)*min(1,abs(x)/11200)
        if abs(y/x)<.5:top*=.28
        if i%8==0 and abs(y/x)>.35:top*=2.05
        r.choice(range(5))
        r.choice(range(3))
        rows.append((x,y,w,d,top))
    return rows

def build():
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    tag='Waterfront10'
    if any(tag in [str(v) for v in a.tags] for a in editor.get_all_level_actors()):
        u.log('WATERFRONT_SKIPPED')
        return
    rng=random.Random(61534)
    uniform=rng.uniform
    pick=rng.choice
    groups={}
    def block(name,x,y,base,w,d,h,shadow=False,shape='Cube'):
        assert min(w,d,h)>0
        tr=u.Transform(location=[x,y,base+h*.5],rotation=u.Rotator(),scale=[w*.01,d*.01,h*.01])
        groups.setdefault((name,shape,shadow),[]).append(tr)
    # The sea in city.py finishes at X=5500. Continue it beyond the sunrise view.
    block('Lagoon',40000,0,-1950,69000,136000,120)
    block('Lagoon',-64750,0,-1950,18500,136000,120)
    # Deck underside is Z=-19.6. All new terrace trim stays below it.
    block('Concrete',180,0,-1910,1356,2360,1890,True)
    block('Cloudline',180,0,-110,1392,2402,89)
    for i in range(5):
        z=-262-i*298
        for sign in (-1,1):
            for side in (-1,1):
                block('Window',180+sign*679,side*561,z,9,963,127)
            block('Cobalt',180,sign*1181,z,1144,9,127)
        block('Porcelain',180,0,z-38,1380,2384,21)
    for x in (-507,867):
        for y in range(-1020,1021,170):block('Plaster',x,y,-1510,24,17,1474)
    # A quay underneath the deck and narrow headlands protect the open central bay.
    block('Cloudline',-76,0,-1920,4030,7350,701)
    old=old_towers()
    blocked=[(x,y,w,d) for x,y,w,d,z in old]
    blocked.append((180,0,1730,2870))
    # Irregular, contiguous strips parallel to the shore, a pair of tidal canals.
    lots=[]
    for j in range(-13,14):
        y=j*2030
        west=-uniform(13200,18250)
        if abs(j)<=2:west=-uniform(3680.,6260.)
        elif abs(j)<=4:west=-uniform(9720.,13240.)
        elif j in (-10,8):west=-10500.
        east=uniform(810,3020)
        gap=480 if j in (-9,6) else 0
        edge=y-1015+gap
        depth=2030-gap
        mid=edge+.5*depth
        base=-1220
        block('Cloudline',(east+west)*.5,mid,-1930,east-west,depth,base+1930)
        block('Concrete',west+38,mid,base,78,depth,32)
        block('Concrete',east-38,mid,base,78,depth,32)
        block('Concrete',(east+west)*.5,edge+74,base,east-west-157,148,6)
        for line in range(2):
            cy=edge+494+line*820+uniform(-48,48)
            x=west+176
            while x<east-740:
                w=uniform(378,946)
                d=uniform(383,636)
                if x+w<east-146:lots.append((x+.5*w,cy,w,d))
                x+=w+uniform(110,323)
    # Support isolated existing towers that stand outside the stepped shoreline.
    # A piled dock runs under each building even where the tidal channels cross.
    for i,(x,y,w,d,top) in enumerate(old):
        z=-1279+6*(i%6)
        block('Cloudline',x,y,-1940,w+415,d+391,z+1940)
        block('Concrete',x,y,z,w+417,d+393,21)
        if x<-8050 and abs(y)<6650:
            inner=-2270
            block('Cloudline',(inner+x)*.5,y,-1900,inner-x,274,601)
            block('Concrete',(inner+x)*.5,y,-1299,inner-x,287,15)
    sides=('Plaster','Concrete','Cloudline','Porcelain','Plaster')
    built=0
    for x,y,w,d in lots:
        if rng.random()<.18:continue
        if any(abs(x-a)<.5*(w+c)+143 and abs(y-b)<.5*(d+e)+143 for a,b,c,e in blocked):continue
        stories=pick((1,2,2,2,3,3,3,4,4,5))
        if abs(y)<5600 and x>-6400:stories=min(stories,3)
        if x>-1700:stories=min(stories,3)
        pitch=uniform(244,301)
        top=-1220+stories*pitch
        wall=pick(sides)
        block(wall,x,y,-1220,w,d,top+1220,True)
        block(pick(('Porcelain','Cloudline','Concrete','Island')),x,y,top,w+24,d+24,29)
        glass=pick(('Cobalt','Window','Window'))
        for i in range(stories):
            t=top-i*pitch-192
            for face in (-1,1):
                block(glass,x+face*(w*.5+2),y,t,9,d*.813,109)
            block(glass,x,y+(-1 if y>0 else 1)*(d*.5+2),t,w*.748,9,109)
        if rng.random()<.52:
            block('Concrete',x+w*.216,y-d*.2,top+29,w*.29,d*.343,uniform(65,127))
        if rng.random()<.18:
            tx=x-w*.235
            block('Cobalt',tx,y,top+29,136,136,28)
            block('Porcelain',tx,y,top+57,122,122,146,False,'Cylinder')
            block('Cobalt',tx,y,top+203,133,133,13)
        if rng.random()<.27:
            tx=x+w*.27
            ty=y+d*.3
            h=uniform(170,323)
            block('Ink',tx,ty,top+29,8,8,h)
            for k in (0,32):block('Ink',tx,ty,top+h+7-k,111-k,6,6)
            if h>239:block('Sunset',tx,ty,top+h+29,16,16,24)
        built+=1
    # A few distant points of land. Keep an unobstructed channel toward the sea.
    for sx,sy,span in [(-35800,-25100,16500),(-40000,23700,20500),(-29100,41800,12100),(20600,-37500,21500)]:
        block('Island',sx,sy,-1970,3550,span,342)
        y=sy-span*.485
        while y<sy+span*.47:
            w=uniform(565,1030)
            d=uniform(485,960)
            h=uniform(300,1070)
            if rng.random()<.17:h*=1.73
            tx=sx+uniform(-806,806)
            block(pick(('Cloudline','Concrete','Island')),tx,y,-1628,w,d,h)
            if h>965:block('Cloudline',tx,y,-1628+h,w*.46,d*.6,127)
            y+=d+uniform(78,300)
    library=u.EditorAssetLibrary
    mats={k:library.load_asset('/Game/Sky10/MI_Coast_'+k) for k,_,_ in groups}
    shapes={k:library.load_asset('/Engine/BasicShapes/'+k) for _,k,_ in groups}
    assert all(mats.values()) and all(shapes.values())
    for (k,shape,sh),instances in groups.items():
        o=editor.spawn_actor_from_class(u.Actor,u.Vector(0,0,0))
        o.set_actor_label('Waterfront_'+k+'_'+shape+('_Solid' if sh else ''))
        o.set_folder_path('Waterfront10')
        o.set_editor_property('tags',[u.Name(tag)])
        assert u.AsterTools.add_batch(o,shapes[shape],mats[k],instances,sh)
    u.log('WATERFRONT_READY houses=%d batches=%d instances=%d'%(built,len(groups),sum(map(len,groups.values()))))
