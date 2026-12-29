"""Physical light receivers for the Aster 0.11.1 look-development stage.

Called from the editor after loading Terrace. The game mode alone moves Laseta
and controls the sun, test lamps, and environment. No custom shading tags.
"""
from pathlib import Path
from collections import defaultdict
from math import sin, cos, atan2, hypot, degrees, pi
import sys
import unreal as u

sys.path.insert(0, str(Path(__file__).resolve().parent))
import materials as m

FOLDER = '/Game/Light111'
STAGES = ('Eaves', 'Red', 'Blue', 'Green', 'Window', 'Neon', 'Black', 'Torch')
ORIGIN_X, PITCH, FLOOR = 32000., 4300., 1200.


def palette():
    # RGB diffuse reflectance in linear space, roughness, metallic, emission.
    # The three coloured panels are solid, fully rough and non-emissive.
    # Only the lamp diffuser and neon tubes emit. Neither is in the dark boxes.
    data = {
        'Chalk': ((.724, .732, .726), .74, 0., 0.),
        'Slab': ((.389, .448, .513), .646, 0., 0.),
        'Stone': ((.406, .416, .418), .73, 0., 0.),
        'Chamber': ((.318, .318, .318), .93, 0., 0.),
        'Floor': ((.246, .246, .246), .82, 0., 0.),
        'Joint': ((.108, .121, .135), .745, 0., 0.),
        'Red': ((.768, .047, .042), 1., 0., 0.),
        'Blue': ((.034, .236, .798), 1., 0., 0.),
        'Green': ((.064, .534, .137), 1., 0., 0.),
        'Stem': ((.029, .127, .051), .743, 0., 0.),
        'Leaf': ((.067, .315, .066), .803, 0., 0.),
        'Mint': ((.197, .597, .104), .706, 0., 0.),
        'Steel': ((.31, .407, .451), .256, .69, 0.),
        'Sea': ((.027, .139, .153), .317, .341, 0.),
        'Snow': ((.715, .787, .819), .412, .067, 0.),
        'Clay': ((.713, .158, .067), .572, .04, 0.),
        'Honey': ((.659, .381, .112), .306, .65, 0.),
        'Oak': ((.317, .167, .087), .509, .01, 0.),
        'Walnut': ((.135, .061, .037), .431, 0., 0.),
        'Linen': ((.621, .549, .415), .81, 0., 0.),
        'Paper': ((.709, .605, .433), .726, 0., 0.),
        'Lamp': ((1., .535, .195), .774, 0., 1.73),
        'Night': ((.014, .022, .057), .503, .133, 0.),
        'Slate': ((.063, .079, .131), .247, .197, 0.),
        'Rain': ((.048, .071, .101), .221, .061, 0.),
        'Cyan': ((.058, .638, 1.), .354, 0., 3.12),
        'Rose': ((1., .066, .227), .34, 0., 3.21),
        'Bulb': ((1., .538, .157), .399, 0., 2.614),
    }
    old = getattr(m, 'mat', None)
    m.mat = m.asset('M_Study', u.Material, u.MaterialFactoryNew, FOLDER)
    m.M.delete_all_material_expressions(m.mat)
    m.prop(m.mat, shading_model=u.MaterialShadingModel.MSM_DEFAULT_LIT,
           used_with_instanced_static_meshes=True, two_sided=False)
    swatch = m.vec('Swatch', (.5, .5, .5), -1210, -577)
    m.out(swatch, 'BASE_COLOR')
    m.out(m.scalar('Metal', 0., -533, -495), 'METALLIC')
    m.out(m.scalar('Roughness', .6, -529, -300), 'ROUGHNESS')
    m.out(m.scalar('Specular', .282, -530, -105), 'SPECULAR')
    power = m.scalar('Light', 0., -1210, 94)
    glow = m.node('Multiply', -596, 117)
    m.wire(swatch, glow, 'A')
    m.wire(power, glow, 'B')
    m.out(glow, 'EMISSIVE_COLOR')
    parent = m.finish()
    mats = {}
    for key, (rgb, rough, metal, emit) in data.items():
        spec = 0. if key in ('Red', 'Green', 'Blue', 'Chamber', 'Floor') else .282
        mats[key] = m.instance('Study_' + key, parent,
                               dict(Metal=metal, Roughness=rough, Specular=spec, Light=emit),
                               dict(Swatch=rgb), folder=FOLDER)
    m.mat = old
    return mats


def model(stage):
    """Produce deterministic object-space groups. Positive Y is camera left."""
    batches = defaultdict(list)

    def box(c, x, y, z, width, depth, height, yaw=0., tilt=0., roll=0., cast=True, geo='Cube'):
        assert min(width, depth, height) > 0.
        batches[c, geo, cast].append((x, y, z, width, depth, height, yaw, tilt, roll))

    def rod(c, a, b, r, cast=True):
        x, y, z = (b[i] - a[i] for i in range(3))
        xyz = tuple((a[i] + b[i]) * .5 for i in range(3))
        box(c, *xyz, 2*r, 2*r, hypot(x, y, z), degrees(atan2(y, x)),
            degrees(atan2(z, hypot(x, y))) - 90., 0., cast, 'Cylinder')

    def drum(c, x, y, z, r, h, cast=True):
        box(c, x, y, z, 2*r, 2*r, h, cast=cast, geo='Cylinder')

    def circle(c, x, y, z, radius, tube, n=32, start=0., end=2*pi):
        def point(j):
            angle = start + (end-start)*j/n
            return x, y + radius*cos(angle), z + radius*sin(angle)
        for j in range(n):
            rod(c, point(j), point(j+1), tube, False)

    def balcony(x, y0, y1, metal, rim, offset=0):
        span = y1-y0
        box('Snow', x, (y0+y1)*.5, offset+10, 21, span, 20)
        for k in range(int(span/108)+1):
            y = y0 + k*span/int(span/108)
            drum(metal, x, y, offset+56, 2.7, 94)
            drum('Steel', x, y, offset+22, 4.8, 4.)
        for h, r, colour in [(40, 1.4, metal), (70, 1.4, metal), (103, 3., rim)]:
            rod(colour, (x, y0, offset+h), (x, y1, offset+h), r)

    def planter(x, y, size):
        drum('Snow', x, y, size*.55, size*.43, size*1.10)
        drum('Sea', x, y, size*1.05, size*.446, size*.079)
        drum('Walnut', x, y, size*1.11, size*.399, size*.047)
        for j in range(12):
            a = j * 2.399
            box('Mint' if j%3==1 else 'Leaf', x+size*.32*cos(a), y+size*.32*sin(a),
                size*(1.383+.058*(j%5)), size*1.095, size*.23, size*.051,
                yaw=degrees(a), tilt=18+6*(j%7), geo='Sphere')

    if stage == 'Eaves':
        box('Slab', 0, 0, -19, 1010, 1520, 36.)
        for i in range(-5, 5):
            for j in range(-8, 8):
                box('Snow' if (i+j)%5==0 else 'Chalk', 50+i*100, 47.5+j*95, -.612,
                    99.6, 94.6, 1.224, cast=False)
        balcony(-398, -748, 748, 'Sea', 'Steel')
        # The leading edge crosses both the head and armour under a 34 degree sun.
        box('Slab', 186, 350, 287, 1150, 837, 18, yaw=-28.)
        box('Sea', -8.6, -16, 292, 1151, 8, 8, yaw=-28.)
        for y in (-259, 394):
            box('Chalk', -327, y, 218, 38, 38, 436)
            box('Slab', -327, y, 19, 42, 42, 38)
            box('Sea', -327, y, 39, 43, 43, 4)
            box('Steel', -327, y, 195, 39, 39, 6)
        box('Chalk', -327, 0, 373, 51, 1500, 36)
        box('Sea', -327, 0, 352, 49, 1500, 4)
        for y in (-222, 347):
            planter(-232, y, 42)
        box('Oak', -289, 292, 48, 43, 146, 9)
        for y in (235,349):
            box('Sea', -289, y, 22, 36, 6, 44)

    elif stage in ('Red', 'Blue', 'Green'):
        box('Stone', 80, 190, -24, 908, 874, 48)
        for x in range(-342, 520, 91):
            box('Joint', x, 153, .038, .61, 640, .07, cast=False)
        for y in range(-104, 582, 87):
            box('Joint', 78, y, .064, 897, .54, .06, cast=False)
        # Main single-sided test wall, 30 cm thick, exact same geometry for all colours.
        box(stage, 27.5, -155, 150, 495, 30, 300)
        box('Chalk', 27.5, -155, 304, 506, 36, 8)
        box('Slab', 27.5, -138.6, 10, 496, 3, 20)
        for x in (-224,279):
            box('Chalk', x, -154, 150, 8, 39, 300)
        # White gallery with repeated tall openings. Witness panels show the colour spill.
        box('Chalk', -308, 125, 76, 36, 680, 152)
        box('Snow', -308, 125, 156, 42, 680, 8)
        box('Chalk', -308, 125, 318, 42, 680, 42)
        for y in (-182,-69,199,330,462):
            box('Chalk', -308, y, 229, 39, 14, 138)
        for z in (31, 91, 141):
            box('Slab', -289.6, 125, z, 1.1, 678, .47, cast=False)
        for y in (-76,80,236,392):
            box('Slab', -289.58, y, 78, .97, .47, 148, cast=False)
        if stage == 'Green':
            for x in (-194,-116,-36,44,124,204,258):
                for j in range(8):
                    base=x+6.4*sin(1.3*j+x)
                    z=295.-j*24.-12.*cos(x)
                    rod('Stem',(base,-133,z),(x+6.4*sin(1.3*(j+1)+x),-133,z-24),.84)
                    for sign in (-1,1):
                        box('Leaf' if (j+sign)%3 else 'Mint', base+sign*9.2,-132,z-5.1,
                            27.4,3.5,13.8,tilt=-sign*(24+11*sin(j+x)),geo='Sphere')
            for x in (-195,-81,44,169,241):
                box('Brush',x,-132,3.,72,60,72,geo='Bush')

    elif stage == 'Window':
        # Side window inner face y=-215, no invisible panes impeding light.
        box('Walnut',20,0,-23,880,590,44)
        for i in range(-6,8):
            box('Oak' if i%4 else 'Walnut', i*60+27,18,-.74,59.5,517,1.48)
        box('Linen',35,27,342,850,600,48)
        box('Linen',-349,27,162,40,576,340)
        box('Linen',35,267,162,860,44,340)
        box('Linen',438,27,162,40,576,340)
        box('Chalk',28,-237,24,866,44,56)
        box('Chalk',28,-237,306,866,44,50)
        box('Chalk',-300,-237,166,248,44,336)
        box('Chalk',349,-237,166,224,44,336)
        box('Walnut',31,-207,50,441,26,6)
        for x in (-175,4,135,236):
            box('Snow',x,-219,167,6,18,230)
        box('Snow',30,-219,237,412,17,6)
        for z in (14,293):
            box('Walnut',-327,16,z,5,475,12)
        # Shelf furniture kept behind the silhouette of the character.
        for y in (186,-137):
            box('Walnut',-300,y,121,54,114,242)
            box('Oak',-271,y,119,6,107,227)
            for i in range(5):
                z=24+i*43
                box('Walnut',-257,y,z,29,114,5)
                for j in range(10):
                    h=18+(j*13+i*7)%18
                    book=('Linen','Sea','Clay','Paper','Slab','Oak')[(i*7+j*5)%6]
                    box(book,-253,y-42+j*9.1,z+2.5+h*.5,18,8.25,h)
                    box('Honey',-243.6,y-42+j*9.1,z+9.7,.97,7.5,1.6,cast=False)
        box('Oak',-87,173,77,84,143,9)
        for x in (-119,-54):
            for y in (121,228):
                box('Walnut',x,y,36.25,8,8,72.5)
        drum('Honey',-84,156,84,14,4)
        drum('Honey',-84,156,104,1.8,38)
        drum('Lamp',-84,156,133,22.5,29,False)
        drum('Honey',-84,156,147,22.96,2.6,False)
        drum('Honey',-84,156,119,22.96,2.6,False)
        for j,c in enumerate(('Sea','Paper','Clay')):
            box(c,-72,197,83.4+4.2*j,29,32,4.,yaw=2-8*j)
        box('Walnut',-324,54,178,8,108,70)
        box('Paper',-319,54,178,3,98,60)
        box('Sea',-316.8,54,168,2,84,22)
        circle('Honey',-315,67,188,8,1.6,18)

    elif stage == 'Neon':
        box('Rain',0,0,-19,1220,1460,38)
        box('Night',-234,0,198,54,1400,410)
        for y in range(-533,570,85):
            box('Slate',-204,y,145,8,80,237)
            box('Steel',-197,y-42,148,4,3,245)
        for z in (21,268):
            box('Night',-198,0,z,19,1200,19)
        box('Night',-178,230,169,13,113,171)
        box('Night',-178,-151,169,13,108,179)
        # Two pared-back marks, a crest and a ringed sun.
        circle('Cyan',-168,230,176,38,2.7)
        for j in range(3):
            last=None
            for k in range(18):
                p=(-167.,197.+k*3.75,159.+j*11.+4.*sin(.43*k+j*.26))
                if last:rod('Cyan',last,p,1.85,False)
                last=p
        circle('Rose',-168,-151,181,33,3.4)
        circle('Rose',-168,-151,181,22,2.6,18,.22,2.6)
        for j in range(5):
            rod('Rose',(-168,-187+j*4,142-j*7),(-168,-115-j*4,142-j*7),1.71,False)
        for side in (-1,1):
            for y in range(6):
                x=-23+y*101
                yy=side*345
                drum('Night',x,yy,138,4.,276)
                drum('Bulb',x,yy,247,9.,20,False)
            rod('Steel',(-200,side*345,270),(526,side*345,270),4)
        for y in (-270,305):
            box('Night',-90,y,37,74,92,74)
            box('Steel',-90,y,76,77,98,7)

    else:
        # Closed 64 cm grey room. Black and Torch are geometrically identical.
        box('Floor',0,0,-32,976,716,64)
        box('Chamber',0,0,364,976,716,64)
        for sign in (-1,1):
            box('Chamber',sign*449,0,166,64,716,332)
            box('Chamber',0,sign*322,166,834,64,332)
        box('Joint',-414,0,8,6,575,16)
        for sign in (-1,1):
            box('Joint',0,sign*287,8,828,6,16)
    return batches


def build():
    editor = u.get_editor_subsystem(u.EditorActorSubsystem)
    current = {obj.get_actor_label():obj for obj in editor.get_all_level_actors()
               if 'Light111' in [str(t) for t in obj.tags]}
    shapes = {k:m.A.load_asset('/Engine/BasicShapes/'+k) for k in ('Cube','Cylinder','Sphere')}
    shapes['Bush'] = m.A.load_asset('/Game/Coast11/SM_GroveBush')
    assert all(shapes.values())
    mats=palette()
    # Reuse only the leaf geometry. The display foliage's artificial sky
    # fill must not become a light source in the green-wall experiment.
    mats['Brush']=mats['Leaf']
    total=0
    grouped=0
    for n,stage in enumerate(STAGES):
        batches=model(stage)
        count=0
        for (colour,geo,cast),local in batches.items():
            ts=[u.Transform(location=[ORIGIN_X+x,PITCH*n+y,FLOOR+z],
                            rotation=u.Rotator(yaw=angle,pitch=tilt,roll=roll),
                            scale=[w*.01,d*.01,h*.01])
                for x,y,z,w,d,h,angle,tilt,roll in local]
            shape=shapes[geo]
            mat=mats[colour]
            if stage=='Eaves' and not cast and colour in ('Snow','Chalk'):
                mat=mats['Slab' if colour=='Snow' else 'Stone']
            label='Light111_'+stage+'_'+colour+'_'+geo+('_Solid' if cast else '_Detail')
            if label in current:
                obj=current.pop(label)
                comp=obj.get_component_by_class(u.InstancedStaticMeshComponent)
                assert comp, label
                comp.modify()
                comp.clear_instances()
                comp.add_instances(ts,False,True)
                comp.set_static_mesh(shape)
                comp.set_material(0,mat)
            else:
                obj=editor.spawn_actor_from_class(u.Actor,u.Vector(0,0,0))
                assert obj,label
                obj.set_actor_label(label)
                obj.set_folder_path('Light111')
                obj.set_editor_property('tags',[u.Name('Light111'),u.Name(stage)])
                assert u.AsterTools.add_batch(obj,shape,mat,ts,cast)
            count+=len(ts)
        total+=count
        grouped+=len(batches)
        u.log('LIGHT_ROOM %s batches=%d instances=%d' % (stage,len(batches),count))
    assert not current, list(current)
    u.log('LIGHT_ROOMS_READY stages=8 batches=%d instances=%d' % (grouped,total))
