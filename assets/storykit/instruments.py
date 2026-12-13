"""Editable assemblies. Local Z is up, local +Y is north. Size is in scene units."""
from math import pi, tau, cos, sin
import bpy
from . import parts


class Assembly:
    def __init__(self, name, collection, materials, detail):
        self.c, self.m, self.lod = collection, materials, detail
        self.options = dict(collection=collection, detail=detail)
        self.root = self.add(name, None)
        self.parent = self.root

    def add(self, name, data):
        o = bpy.data.objects.new(name, data)
        self.c.objects.link(o)
        o.parent = getattr(self, 'parent', None)
        if data is None:
            o.empty_display_size = .09
        return o

    def part(self, fn, name, mat, z, *dims, **kwargs):
        o = fn(name, *dims, self.m[mat], **self.options, **kwargs)
        o.parent = self.parent
        o.location.z = z
        return o

    def bead(self, radius, depth, z, mat, name="Band"):
        return self.part(parts.disk, name, mat, z, radius, depth)

    def band(self, outer, inner, depth, z, mat, name="Inlay"):
        return self.part(parts.ring, name, mat, z, outer, inner, depth)

    def array(self, o, radius, count, phase=0., spin=0., skip=None):
        """One mesh per pattern, with independent local transforms."""
        z, first = o.location.z, True
        for k in range(count):
            if skip and k%skip == 0:
                continue
            a = phase + tau*k/count
            if first:
                q, first = o, False
            else:
                q = o.copy()
                self.c.objects.link(q)
            q.location = (radius*cos(a), radius*sin(a), z)
            q.rotation_euler.z = a+spin
        return o

    def wedge(self, name, mat, xy, z, h, bevel):
        n = len(xy)
        if sum(x*v-u*y for (x,y),(u,v) in zip(xy,xy[1:]+xy[:1])) < 0:
            xy = xy[::-1]
        verts = [(x,y,level) for level in (z,z+h) for x,y in xy]
        faces = [tuple(range(n))[::-1],tuple(range(n,n*2))]
        faces.extend((k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n))
        o = parts._build(name, verts, faces, self.m[mat], self.c, self.lod, bevel)
        o.parent = self.parent
        return o

    def label(self, text, r, angle, z, size, mat, rotate=False):
        d = bpy.data.curves.new("Graduation "+text, "FONT")
        d.body, d.size, d.extrude = text, size, .00125
        d.align_x = d.align_y = 'CENTER'
        d.materials.append(self.m[mat])
        o = self.add("Dial · "+text, d)
        o.location = (sin(angle)*r,cos(angle)*r,z)
        o.rotation_euler.z = -angle if rotate else 0
        return o


def compass(collection, materials, detail='hero'):
    a = Assembly("Compass · Case", collection, materials, detail)
    a.bead(.916,.138,.069,'walnut','Case back')
    a.band(.928,.896,.045,.061,'brass')
    a.band(.919,.880,.018,.105,'graphite')
    a.part(parts.lathe,'Stepped brass bezel','brass',0,
           [(.917,.118),(.938,.146),(.938,.204),(.906,.236),
            (.865,.236),(.847,.220),(.827,.163),(.827,.118)],bevel=.0035)
    a.band(.902,.872,.009,.237,'silk')
    a.band(.894,.889,.0025,.242,'brass')
    a.bead(.828,.028,.150,'enamel','Fired dial')
    for rad,w in ((.805,.008),(.687,.003),(.578,.006),(.555,.003),(.344,.005),(.333,.003)):
        a.band(rad,rad-w,.003,.1655,'brass')
    for i,ch in enumerate("NESW"):
        a.label(ch,.629,i*pi/2,.165,.126 if ch=='N' else .111,'lacquer' if i==0 else 'paper')
    for k in range(12):
        if k%3:
            a.label(str(k*30),.629,k*tau/12,.165,.069,'paper',True)
    for count,skip,size,mat in [(12,None,(.095,.016,.006),'brass'),
                                 (72,6,(.055,.008,.004),'paper'),
                                 (360,5,(.022,.0032,.003),'brass')]:
        if count==360 and detail!='hero':
            continue
        tick=a.part(parts.box,"Scale",mat,.164+size[2]/2,size,bevel=.00045)
        a.array(tick,.792-size[0]/2,count,skip=skip)
    for length,w,n,phase in ((.531,.069,4,0),(.419,.048,4,pi/4),(.302,.025,8,pi/8)):
        for side,m in [(1,"brass"),(-1,"graphite")]:
            o=a.wedge("Compass rose",m,[(.093,.0002*side),(length,.0002*side),(.154,w*side)],.164,.004,.00032)
            a.array(o,0,n,phase)
    if detail!='draft':
        a.array(a.part(parts.socket_screw,"Bezel pin","steel",.245,.020,.011),.886,8,pi/8)
    a.bead(.128,.036,.185,'brass')
    a.bead(.110,.021,.210,'graphite')
    a.parent=a.add("Needle · change Z bearing",None)
    a.parent['story_control']='needle'
    a.parent.location.z=.220
    a.parent.rotation_euler.z=-.73
    for direction,mat in ((1,'lacquer'),(-1,'steel')):
        for side in (1,-1):
            pts=[(.00018*side,.008*direction),(.077*side,.095*direction),(.00018*side,.708*direction)]
            needle=a.wedge('Magnetic needle',mat,pts,0,.022,.0009)
            for vertex in needle.data.vertices:
                if vertex.co.z>0 and abs(vertex.co.x)<.001:
                    vertex.co.z+=.019 if abs(vertex.co.y)<.05 else .002
            needle.data.update()
    a.bead(.083,.036,.032,'brass')
    a.bead(.062,.018,.057,'silk')
    a.part(parts.socket_screw,"Pivot","brass",.07,.042,.022)
    a.parent=a.root
    loop=a.band(.138,.096,.041,.103,'brass','Bow')
    loop.location.y=1.099
    stem=a.part(parts.disk,"Winding crown","brass",.110,.056,.100)
    stem.rotation_euler.x=pi/2
    stem.location.y=.946
    return a.root


def drive(collection, materials, detail='hero'):
    a=Assembly("Drive · Plinth",collection,materials,detail)
    a.part(parts.box,"Chamfered base","walnut",.073,(2.34,1.56,.146),bevel=.044)
    for side in (-1,1):
        a.part(parts.box,"Base trim","brass",.071,(2.265,.006,.013),bevel=.002).location.y=side*.779
        a.part(parts.box,"Side trim","brass",.071,(.006,1.485,.013),bevel=.002).location.x=side*1.169
    a.part(parts.box,"Bed","enamel",.147,(2.236,1.458,.024),bevel=.008)
    for x in (-1.032,1.032):
        for y in (-.63,.63):
            q=a.part(parts.socket_screw,"Anchor","brass",.179,.044,.04)
            q.location.xy=(x,y)
    module=.04
    for i,(n,x,mat,accent) in enumerate([(32,-.39,'brass','graphite'),(20,.65,'steel','brass')]):
        a.parent=a.root
        for rad,d,z,metal in ((.176,.038,.178,"graphite"),(.092,.180,.271,"steel")):
            a.bead(rad,d,z,metal,'Bearing').location.x=x
        hub=a.add('Pinion · 20T' if i else 'Wheel · 32T',None)
        hub.location=(x,0,.26)
        hub.rotation_euler.z=parts.gear_angles(0,32,n) if i else 0.
        hub['story_control']='output' if i else 'input'
        hub['teeth']=n
        hub['ratio_to_input']=-1.6 if i else 1.
        hub['phase']=hub.rotation_euler.z
        hub['pitch_radius']=n*module*.5
        if i == 0:
            source=hub
        else:
            # Only direct data paths and arithmetic. SINGLE_PROP preserves turns beyond 2π.
            driver=hub.driver_add('rotation_euler',2).driver
            driver.type='SCRIPTED'
            var=driver.variables.new()
            var.name='turn'
            var.type='SINGLE_PROP'
            var.targets[0].id=source
            var.targets[0].data_path='rotation_euler[2]'
            driver.expression=f"{hub['phase']:.12f} - turn * {source['teeth']} / {n}"
        a.parent=hub
        a.part(parts.gear,"Involute · "+str(n),mat,0,n,module,.094,.122)
        r=module*n/2
        a.band(r-.064,r-.079,.008,.065,accent)
        a.band(r-.089,r-.093,.006,.064,accent)
        a.band(.155,.094,.050,.086,accent)
        a.band(.166,.146,.015,.068,mat)
        a.part(parts.socket_screw,"Axle cover",mat,.117,.099,.032)
        for rad,d,z,key in ((r*.111,.008,.065,accent),(r*.097,.010,.072,'graphite')):
            a.array(a.bead(rad,d,z,key,"Bolt seat"),r*.574,6)
        a.array(a.part(parts.socket_screw,"Rim fastener",mat,.084,r*.066,.018),r*.574,6)
        if detail!='draft':
            a.array(a.part(parts.box,"Index",accent,.065,(r*.059,.009,.008)),r*.714,n,pi/n)
        # The position dot always rides on the rotating wheel.
        a.bead(.015,.007,.066,"lacquer","Reference dot").location.y=r-.072
    return a.root


def rotor(collection, materials, detail='hero'):
    a=Assembly("Turbine · Casing",collection,materials,detail)
    a.bead(.881,.114,.057,"graphite","Closed back")
    a.part(parts.lathe,"Turned shell","steel",0,
           [(.884,.012),(.922,.074),(.922,.33),(.963,.373),(.963,.448),
            (.915,.496),(.853,.496),(.804,.46),(.785,.353),(.785,.012)],bevel=.006)
    a.band(.93,.90,.105,.178,"enamel")
    for z in (.086,.105,.255,.322):
        a.band(.927,.908,.012,z,"brass")
    a.band(.91,.851,.014,.497,"graphite")
    a.band(.884,.878,.005,.505,"brass")
    a.band(.789,.715,.22,.22,"graphite")
    a.band(.785,.731,.022,.342,"brass")
    a.bead(.717,.098,.163,"rubber")
    if detail!='draft':
        a.array(a.part(parts.socket_screw,"Rim screw","steel",.509,.025,.018),.88,16,pi/16)
        a.array(a.part(parts.box,"Cooling rib","graphite",.174,(.032,.052,.135)),.93,48)
    a.parent=a.add("Impeller · rotate Z",None)
    a.parent['story_control']='impeller'
    a.parent.location.z=.212
    # Twisted vanes. Keep a radial gap to the housing, overlap only inside the hub.
    n=21
    sections={'hero':20, 'standard':10, 'draft':5}[detail]
    for layer in (0,1):
        vs,faces=[],[]
        for step in range(sections+1):
            u=step/sections
            r=.217+(.469 if not layer else .199)*u
            az=(.48*u**1.6 if not layer else -.31*u**1.4)+layer*pi/n
            sweep=(.78 if not layer else .64)*tau/n
            for side,dz in ((-1,-1),(1,-1),(1,1),(-1,1)):
                theta=az+side*sweep*.5
                z=(.066+.038*side*(1-.22*u) if not layer else .146+.018*side)+dz*.0075
                vs.append((r*cos(theta),r*sin(theta),z))
            if step:
                for k in range(4):
                    a1,b1=4*(step-1)+k,4*(step-1)+(k+1)%4
                    faces.append((a1,b1,b1+4,a1+4))
        faces.extend([(3,2,1,0),tuple(range(4*sections,4*sections+4))])
        vane=parts._build("Swept impeller",vs,faces,a.m['brass' if layer else 'steel'],collection,detail,.002)
        vane.parent=a.parent
        a.array(vane,0,n)
    a.band(.695,.674,.123,.068,'steel','Blade shroud')
    a.band(.689,.681,.009,.134,'enamel')
    a.band(.424,.409,.066,.15,'graphite')
    a.band(.423,.415,.006,.186,'brass')
    a.bead(.25,.201,.1005,"graphite")
    a.band(.24,.187,.043,.211,"brass")
    a.bead(.186,.065,.232,"enamel")
    a.band(.147,.135,.008,.266,"steel")
    a.part(parts.socket_screw,"Main collar","steel",.276,.091,.036)
    return a.root
