"""Original tabletop bas-relief. Run in Blender 5, background, with -- PROJECT_FOLDER."""
import bpy as B, math, random, sys, json, argparse, hashlib
from pathlib import Path
from mathutils import Vector
from math import pi, sin, cos, sqrt
ap=argparse.ArgumentParser()
ap.add_argument('project', type=Path)
mode=ap.add_mutually_exclusive_group()
mode.add_argument('--preview',action='store_true')
mode.add_argument('--still',nargs='+',type=int,metavar='FRAME',help='One or more Blender frames, starting at 1')
ap.add_argument('--style',type=int,choices=range(1,6),default=1)
ap.add_argument('--start',type=int,default=0)
ap.add_argument('--end',type=int)
ap.add_argument('--samples',type=int,default=8)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
root=args.project.resolve()
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
from storykit.surfaces import finish
p=json.loads((root/'plan.json').read_text(encoding='utf8'))
assert p['ratio']=='4:3' and p['fps']==30 and p['frames']==320, "Retarget the camera schedule before changing the relief template"
ids={v['id']:v for v in p['events']}
if args.still:
    if args.start or args.end is not None:ap.error('--still uses explicit frame numbers, omit --start/--end')
    if args.samples<1:ap.error('Positive samples required')
    if any(f<1 or f>p['frames'] for f in args.still):ap.error('Expected Blender frames 1 to 320')
    if len(set(args.still))!=len(args.still):ap.error('Duplicate still frame')
    folder=root/f'still-{args.style}'
    folder.mkdir(exist_ok=True)
    if any((folder/f'{f:06}.png').exists() for f in args.still):
        raise FileExistsError('Still already exists. Use a fresh project for a new pass.')
else:
    folder=root/(('proof-'+str(args.style)) if args.preview else 'plates')
    folder.mkdir(exist_ok=True)
if not (args.preview or args.still):
    if not 0<=args.start<(args.end or p['frames'])<=p['frames']:raise ValueError('Invalid frame range')
    if args.samples<1:raise ValueError('Positive samples required')
    stamp=folder/'render.json'
    spec={'model':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'storykit':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((root/'storykit').glob('*.py'))},
          'plan':hashlib.sha256((root/'plan.json').read_bytes()).hexdigest(),'samples':args.samples,
          'style':args.style,'blender':B.app.version_string}
    if stamp.exists():
        if json.loads(stamp.read_text())!=spec:raise ValueError('Use a fresh project for modified model, storykit, plan, style, or samples')
    else:
        if any(folder.iterdir()) or (root/'relief.blend').exists():raise FileExistsError('Use a new project folder')
        with stamp.open('x') as f:json.dump(spec,f,indent=2)
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
sc.render.engine='BLENDER_EEVEE'
sc.eevee.taa_render_samples=4 if args.preview else max(1,args.samples)
sc.render.resolution_x=1440;sc.render.resolution_y=1080
sc.render.resolution_percentage=66 if args.preview else (85 if args.still else 100)
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=12
sc.render.fps=30
sc.frame_start=1;sc.frame_end=p['frames']
sc.render.film_transparent=False
sc.view_settings.view_transform='AgX'
try:sc.view_settings.look='AgX - Medium High Contrast'
except TypeError:pass
world=B.data.worlds.new('Twilight');world.color=(.25,.285,.335);sc.world=world
# The warm base follows the original five palettes. Different veneers are cut from
# independent regions of the same grain. Reduce specular veiling on the tabletop.
def veneer(n,h,style,scale,seed):
    m=finish(style,name=n,tint=h,scale=scale,seed=seed)
    bs=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    if style=='walnut':
        # Fine veneers catch the light less than the carved frame. Keep gilding readable.
        if n not in ('Walnut','Ebony'):
            ramp=bs.inputs['Base Color'].links[0].from_node.color_ramp
            for stop in ramp.elements:
                stop.color=tuple(.57*x+.43*y for x,y in zip(stop.color,m.diffuse_color))
            bs.inputs['Normal'].links[0].from_node.inputs['Strength'].default_value=.145
        bs.inputs['Coat Weight'].default_value=.055
        bs.inputs['Specular IOR Level'].default_value=.24 if n!='Ebony' else .13
    if style=='enamel':
        bs.inputs['Coat Weight'].default_value=.22
    return m
schemes=[
  ['191a1b','472824','ecc893','c4331b','8ca496','317e7c','134252','237681','0c2b31'],
  ['1a1017','371423','f4d6a5','e56222','bd7246','a83821','59151e','73242a','351b28'],
  ['101f36','193847','bac6cf','ec934a','779baa','3e728f','224364','176591','091e36'],
  ['201916','592f16','f5d19c','b85221','c1864a','ab6037','60331f','b27647','3c271e'],
  ['181a1f','242328','d2cbb3','bc2730','a7a493','757873','434550','676970','1c2227']]
colors=schemes[args.style-1]
names='Ebony Walnut Birch Lacquer Sage Jade Indigo River Ink'.split()
finishes='walnut walnut walnut lacquer walnut walnut walnut enamel walnut'.split()
density=(.36,.64,.26,.60,.32,.37,.41,.48,.39)
table,wood,sky,sun,far,mid,near,water,dark=[
    veneer(n,h,k,d,18+i) for i,(n,h,k,d) in enumerate(zip(names,colors,finishes,density))]
gold=finish('brass',name='Brushed brass',tint='e7ab4b',scale=.63)
bright=finish('brass',name='Champagne',tint='ffdf91',scale=.7)
line=finish('brass',name='Copper inlay',tint='c08542',scale=.5)
# Gilding with a scattering binder keeps hairlines legible outside the key reflection.
for metal,fraction in ((gold,.81),(bright,.53),(line,.61)):
    bs=next(q for q in metal.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    bs.inputs['Metallic'].default_value=metal.metallic=fraction
snow=finish('paper',name='Silk',tint='ffedc5',scale=.87)
teal=veneer('Lichen','468988','walnut',.59,43)
red=finish('lacquer',name='Vermilion',tint='d73d24',scale=.72)
def obj(n,data,parent=None):
    o=B.data.objects.new(n,data);sc.collection.objects.link(o);o.parent=parent;return o
groups={key:obj(key,None) for key in ids}
def mesh(n,vs,fs,m,bevel=0,parent=None):
    me=B.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update()
    o=obj(n,me,parent);me.materials.append(m)
    if bevel:
        mod=o.modifiers.new("Rounded edge","BEVEL");mod.width=bevel;mod.segments=4
        mod.limit_method='ANGLE';mod.harden_normals=True
        o.modifiers.new("Face normals","WEIGHTED_NORMAL")
    return o
def poly(points,z,h,m,g=None,b=.009,name="Inlay"):
    a=list(points)
    if sum(x*j-i*y for (x,y),(i,j) in zip(a,a[1:]+a[:1]))<0:a.reverse()
    n=len(a)
    return mesh(name,[(x,y,z1) for z1 in [z-h,z] for x,y in a],
       [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m,b,g)
def circle(x,y,r,z,h,m,g=None,b=.01,verts=144):
    return poly([(x+r*cos(pi*2*i/verts),y+r*sin(pi*2*i/verts)) for i in range(verts)],z,h,m,g,b,"Roundel")
def ring(r,w,z,h,m,g=None,x=0,y=0,b=.008):
    n=192
    vs=[(x+rr*cos(2*pi*i/n),y+rr*sin(2*pi*i/n),zz) for rr,zz in [(r,z-h),(r,z),(r-w,z),(r-w,z-h)] for i in range(n)]
    fs=[]
    for j in range(4):
        for i in range(n):
            f=lambda a,d:((j+a)%4)*n+(i+d)%n
            fs.append((f(0,0),f(0,1),f(1,1),f(1,0)))
    return mesh("Bezel",vs,fs,m,min(b,w*.32,h*.32),g)
def lines(strokes,z,w,m,g=None):
    cv=B.data.curves.new("Etching",'CURVE');cv.dimensions='3D';cv.bevel_depth=w;cv.bevel_resolution=2;cv.use_fill_caps=True
    for pts in strokes:
        if len(pts)<2:continue
        sp=cv.splines.new("POLY");sp.points.add(len(pts)-1)
        for point,(x,y) in zip(sp.points,pts):point.co=(x,y,z,1)
    o=obj("Etching",cv,g);cv.materials.append(m);return o
rng=random.Random(88)
poly([(-24,-24),(24,-24),(24,24),(-24,24)],-.53,.2,table)
circle(0,0,4.13,-.065,.465,wood,None,.08)
ring(4.14,.045,-.1,.065,gold)
ring(4.136,.022,-.248,.034,line)
ring(4.136,.022,-.305,.013,bright)
ring(4.02,.106,.014,.083,line)
ring(3.91,.035,.04,.11,bright)
circle(0,0,3.89,.006,.07,sky,groups['disc'],.026)
# The ring comes down from above the assembled relief.
g=groups['ring']
ring(4.09,.28,.705,.77,wood,g,b=.046)
ring(4.065,.042,.714,.062,gold,g)
ring(3.901,.068,.724,.056,gold,g)
ring(3.834,.023,.725,.047,bright,g)
lines([[(r*cos(i*pi/60),r*sin(i*pi/60)) for r in [3.96,4.005 if i%5 else 4.035]] for i in range(120)],.71,.008,bright,g)
# A fine inner wire and twelve inlaid diamonds around the bezel.
ring(3.935,.012,.711,.031,line,g)
for j in range(12):
    a=pi*j/6
    poly([((3.967+u)*cos(a)-v*sin(a),(3.967+u)*sin(a)+v*cos(a))
          for u,v in [(-.030,0),(0,.026),(.029,0),(0,-.026)]],.721,.018,bright,g,.003,'Lozenge')
# A cut sun, gilt rims and stylized cloud ribbons.
g=groups['sun']
circle(.43,1.63,.84,.144,.13,sun,g,.035)
ring(.876,.039,.135,.10,bright,g,.43,1.63)
ring(.972,.012,.032,.022,gold,g,.43,1.63)
lines([[(.43+r*cos(i*pi/24),1.63+r*sin(i*pi/24)) for r in [1.012,1.17 if i%3==0 else 1.068]] for i in range(48)],.031,.009,line,g)
g=groups['wisps']
def cloud(x,y,k,z):
    a=[(-1,0),(-.66,.035),(-.56,.16),(-.46,.18),(-.37,.12),(-.2,.14),(-.07,.29),(.1,.32),(.23,.23),(.35,.105),(.64,.095),(1.06,.01),(.66,-.03),(-.74,-.035)]
    poly([(x+k*i,y+j*k) for i,j in a],z,.064,snow,g,.014)
    lines([[(x+k*i,y+j*k) for i,j in seg] for seg in [[(-1.2,-.11),(.45,-.11)],[(-.22,-.175),(.8,-.175)]]],z,.012,gold,g)
cloud(-1.53,2.21,.94,.202);cloud(1.61,1.91,1.12,.206);cloud(-.34,1.36,.87,.20)
for x,y,w in [(-.75,2.88,.29),(-1.34,2.64,.19),(-.17,3.03,.145)]:
    poly([(x+i*w,y+j*w) for i,j in [(-1,.41),(-.41,.35),(0,.07),(.43,.52),(1,.63),(.48,.36),(0,-.23),(-.44,.18)]],.12,.065,dark,g,.007)
R=3.79
def f(x,knots):
    for (a,b),(d,e) in zip(knots,knots[1:]):
        if x<=d:return b+(e-b)*(x-a)/(d-a)
    return knots[-1][1]
def layer(id,knots,base,m,noise,edge):
    pts=[]
    for i in range(211):
        x=R*(2*i/210-1);l=sqrt(max(0,R*R-x*x))
        y=f(x,knots)+noise*(.073*sin(9*x+base)+.05*cos(x*28)+.042*sin(x*51)+rng.uniform(-.029,.029))
        if y>-l:pts.append((x,min(l,y)))
    bottom=[(x,-sqrt(max(0,R*R-x*x))) for x,y in pts[1:-1]]
    g=groups[id]
    poly(pts+bottom[::-1],base,.085,m,g,.01,id)
    if edge:lines([pts],base+.005,.013,edge,g)
    return pts
def ridge(id,knots,z,m,edge,noise=1):
    pts=layer(id,knots,z,m,noise,edge)
    a=[]
    for i,(x,y) in enumerate(pts[4:-2:2]):
        d=rng.uniform(.05,.75)
        if abs(x)>3.48:continue
        a.append([(x,y-.018),(x-.05,y-d*.38),(x-.11,y-d*.66),(x-.12-rng.random()*.05,y-d)])
    # Secondary veins split from occasional ridges.
    veins=[]
    for i,path in enumerate(a):
        if i%5 or len(path)<4:continue
        x,y=path[1]; u,v=path[3]
        if y-v>.17 and x*x+y*y<11.8:
            veins.append([(x,y),(x+.042,y-(y-v)*.29),(u+.126,v+.046)])
    lines(veins,z+.002,.0035,edge,groups[id])
    lines(a,z+.002,.0045,edge,groups[id])
k1=[(-4,.4),(-3.35,1.14),(-2.83,1.76),(-2.44,1.52),(-1.82,1.91),(-.89,1.29),(-.69,1.42),(.3,.7),(.78,.95),(1.41,.49),(2.61,1.5),(3.05,1.33),(4,.3)]
k2=[(-4,.32),(-3,.71),(-2.13,1.47),(-1.63,.92),(-1.12,.64),(-.78,.1),(-.19,.44),(.47,-.12),(.9,.33),(1.78,1.18),(2.25,.66),(2.82,1.23),(4,.09)]
k3=[(-4,.77),(-3.35,1.14),(-2.65,.3),(-2.32,.46),(-1.49,-.24),(-1.16,-.14),(-.51,-.67),(.04,-.56),(.45,-.77),(1.36,-.26),(1.77,-.34),(2.3,.14),(3.29,.67),(4,.4)]
ridge("ridge1",k1,.263,far,bright,.86)
ridge("ridge2",k2,.36,mid,bright)
ridge("ridge3",k3,.455,near,line,.86)
g=groups["stream"]
layer("stream",[(-4,-.84),(4,-.84)],.55,water,0,bright)
wake=[];light=[]
for j in range(80):
    y=-.93-rng.random()*2.6;l=sqrt(R*R-y*y)*.91
    x=rng.uniform(-l,l);w=min(l-x,rng.uniform(.06,.63))
    if w>.02:wake.append([(x,y),(x+w,y+.012)])
for j in range(34):
    y=-.9-j*.069;w=rng.uniform(.06,.67);x=.43+rng.uniform(-.37,.11)
    light.append([(x-w*.34,y),(x+w*.74,y+.009)])
lines(wake,.557,.008,teal,g);lines(light,.564,.012,bright,g)
g=groups["bank"]
ridge("bank",[(-4,.55),(-3.48,.03),(-3.05,-.56),(-2.42,-.8),(-2.04,-1.22),(-.93,-1.48),(-1.12+.5,-1.64),(-.3,-1.88),(.42,-2.69),(.84,-2.85),(1.38,-2.23),(1.96,-1.74),(2.45,-1.59),(3.08,-1.02),(3.63,-.24),(4,.08)],.648,dark,line,.42)
# Tiered, asymmetrical pine canopies with individual needles.
g=groups['pine']
def pine(x,y,k):
    def tr(points):return [(x+i*k,y+j*k) for i,j in points]
    poly(tr([(-.17,-.11),(-.02,.48),(-.14,.94),(.05,1.43),(.11,1.94),(.18,1.53),(-.01,.95),(.14,.47),(.12,-.1)]),.749,.09,wood,g)
    # Carved roots join the bank at its face rather than casting a floating shadow.
    poly(tr([(-.23,-.131),(-.115,.02),(.062,.13),(.26,-.125),(.135,-.161),(-.04,-.127)]),.735,.087,wood,g,.013,'Root flare')
    lines([tr([(-.19,-.112),(-.04,.08),(.024,.14),(.166,-.102)])],.75,.0068,line,g)
    lines([tr([(-.08,0),(.04,.46),(-.07,.9),(.08,1.4),(.13,1.94)])],.757,.012,gold,g)
    for i,(cx,cy,w) in enumerate([(-.52,.92,.58),(.58,1.18,.51),(-.35,1.57,.49),(.27,1.88,.45),(.11,2.17,.28)]):
        lines([tr([(0,cy-.4),(cx*.57,cy-.12),(cx,cy)])],.74,.047*k,wood,g)
        a=[(cx+j*w/20,cy+.41*w*sqrt(max(0,1-(j/20)**2))+.089*rng.random()) for j in range(-20,21)]
        poly(tr(a+[(cx+.63*w,cy-.04),(cx-w*.8,cy-.05)]),.802,.06,teal if i%2 else near,g,.005)
        lines([tr(a)],.812,.009,bright,g)
        shoots=[]
        for j in range(5,37,4):
            x0,y0=a[j]
            root=(cx+(x0-cx)*.85,cy-.012)
            for dx in (-.047,0,.047):
                shoots.append(tr([root,(x0+dx*w,cy+.73*(y0-cy))]))
        lines(shoots,.804,.0038*k,teal if not i%2 else near,g)
pine(-2.32,-1.53,.97);pine(-1.72,-1.62,.6);pine(2.75,-1.52,.67)
g=groups['sail']
def boat(x,y,k):
    def tr(points):return [(x+i*k,y+j*k) for i,j in points]
    poly(tr([(-.71,.15),(-.39,-.072),(.44,-.072),(.73,.23),(.26,.09),(-.49,.09)]),.676,.092,wood,g)
    lines([tr([(-.71,.15),(-.35,.09),(.42,.09),(.73,.23)]),tr([(0,0),(0,1.25)])],.699,.021,bright,g)
    poly(tr([(-.044,.23),(-.57,.28),(-.39,.69),(-.044,1.14)]),.714,.046,snow,g)
    poly(tr([(.056,1.12),(.39,.74),(.53,.34),(.056,.25)]),.715,.042,red,g)
    lines([tr([(.05,.46),(.464,.51)]),tr([(.05,.71),(.375,.74)]),tr([(-.44,.50),(-.06,.47)]),tr([(-.3,.778),(-.06,.75)])],.728,.011,gold,g)
    # Pinned brass rub rail, sail seams, bindings and a gilt masthead.
    lines([tr([(-.52,.023),(-.36,-.017),(.415,-.017),(.606,.123)])],.679,.008,line,g)
    for dx in [-.365,-.18,0,.18,.365]:
        circle(x+k*dx,y+k*.037,.012*k,.686,.014,bright,g,.002,16)
    lines([tr([(-.084,.285),(-.084,1.027)]),tr([(.095,.304),(.095,1.017)]),
           tr([(-.524,.31),(-.36,.667),(-.097,1.007)]),
           tr([(.099,1.02),(.35,.707),(.478,.378)])],.717,.0055,line,g)
    lines([tr([(-.034,v),(.034,v+.014)]) for v in (.184,.216,1.078,1.111)],.72,.008,gold,g)
    circle(x,y+1.27*k,.029*k,.749,.051,bright,g,.006,32)
    poly(tr([(0,1.26),(-.31,1.21),(0,1.12)]),.73,.035,red,g)
boat(.99,-1.78,.87)
# Each parent lands on the same project frame as its synthesized impact.
def key(o,at,loc,rot=(0,0,0)):
    o.location=loc;o.rotation_euler=rot
    o.keyframe_insert(data_path='location',frame=at+1);o.keyframe_insert(data_path='rotation_euler',frame=at+1)
for idx,(name,o) in enumerate(groups.items()):
    e=ids[name];at=e['frame'];s=1 if idx%2 else -1
    pos=(0,0,0)
    key(o,0,(-.35,.04,0) if name=='sail' else pos);key(o,59,pos)
    step=17 if name!='sun' else 12
    origin=(s*(1.65+idx*.1),9.5,3.5)
    if name=="disc": origin=(0,4.7,3.8)
    rot=(.39,.24*s,-.26*s)
    coming_up=name in ('ridge1','ridge2','ridge3','stream','bank','pine')
    if coming_up:
        origin=(s*2.3,-11.8,3.5)
        rot=(-.48,.15*s,-.22*s)
    key(o,60,origin,rot)
    if at-step>60:key(o,at-step,origin,rot)
    dist=.86 if name not in ['sail','sun'] else .46
    key(o,at-(5 if name=='disc' else 7),(s*.26,-.96 if coming_up else .22,dist),(.087,.078*s,-.051*s))
    key(o,at-2,(s*.032,-.15 if coming_up else .024,.19),(.015,0,-.011*s))
    key(o,at,pos)
    key(o,at+2,(0,0,.038*e['weight']));key(o,at+5,pos)
    if name=='sail':
        key(o,319,(-.35,.04,0))
for x in p['events']:sc.timeline_markers.new(x['id'],frame=1+x['frame'])
# Softbox highlights plus raking shadows.
def lamp(name,loc,power,size,col):
    a=B.data.lights.new(name,'AREA');a.energy=power;a.shape='DISK';a.size=size;a.color=col
    ob=obj(name,a);ob.location=loc;ob.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
lamp('Key',(-5.9,2.35,7.4),1140,4.55,(1,.84,.65))
lamp('Fill',(4.9,-4.1,6.7),715,5.7,(.61,.79,1))
lamp('Rim',(5.4,4.7,2.7),650,2.8,(1,.67,.33))
lamp('Silk',(-2.4,-6.9,3.5),280,3.8,(.62,.85,1))
cam=obj('Camera',B.data.cameras.new('Optics'));sc.camera=cam
cam.data.type='ORTHO';cam.data.clip_end=100
def camera(n,x,y,zoom,pitch,yaw,roll):
    a=math.radians(pitch);b=math.radians(yaw)
    target=Vector((x,y,.33))
    pos=target+Vector((sin(a)*sin(b),-sin(a)*cos(b),cos(a)))*19
    cam.location=pos;cam.rotation_euler=(target-pos).to_track_quat('-Z','Y').to_euler()
    cam.rotation_euler.rotate_axis('Z',math.radians(roll))
    cam.data.ortho_scale=zoom
    for path in ['location','rotation_euler']:cam.keyframe_insert(data_path=path,frame=n+1)
    cam.data.keyframe_insert(data_path='ortho_scale',frame=n+1)
for row in [(0,-1.77,-.16,13.2,24,-9,7),(19,-1.74,-.1,12.35,21,-5,5),
            (20,-.55,-1.05,6.5,47,14,-9),(39,-.07,-.58,5.6,39,11,-8),
            (40,-1.86,-.1,13.6,26,4,-3),(59,-1.84,-.1,12.7,19,1,-1),
            (60,-1.5,.12,12.9,35,-9,6),(93,-1.5,.4,11.45,31,-6,4),(119,-1.56,.55,11.08,25,-3,2),
            (120,-1.32,.67,9.48,41,-8,7),(159,-1.41,.57,10.38,32,4,-2),(179,-1.7,.24,12.2,24,7,-4),
            (180,-1.7,-.32,12.28,33,11,-8),(219,-1.32,-.71,10.13,35,4,-3),(239,-1.45,-.61,10.35,29,0,0),
            (240,-.48,-1.29,5.43,46,-13,10),(249,-.6,-1,5.87,39,-10,8),
            (250,-1.82,-.12,13.9,23,4,-3),(260,-1.82,-.12,13.23,20,2,-2),(290,-1.78,-.1,12.8,13,0,0),(319,-1.77,-.16,13.2,24,-9,7)]:
    camera(*row)
sc.render.filepath=str(folder/'######')
if args.still:
    sc.render.use_overwrite=False
    for n in args.still:
        sc.frame_set(n)
        sc.render.filepath=str(folder/f'{n:06}.png')
        B.ops.render.render(write_still=True)
elif args.preview:
    for n in ((0,32,63,65,77,94,109,112,116,121,143,195,226,238,247,252,256,260,296) if args.style==1 else (296,)):
        sc.frame_set(n+1);sc.render.filepath=str(folder/f'{n+1:06}.png')
        B.ops.render.render(write_still=True)
else:
    sc.frame_set(1)
    file=root/'relief.blend'
    if not file.exists():
        sc.render.filepath="//plates/######"
        B.ops.wm.save_as_mainfile(filepath=str(file))
        sc.render.filepath=str(folder/'######')
    sc.frame_start=args.start+1
    sc.frame_end=min(p['frames'],args.end or p['frames'])
    sc.render.use_overwrite=False
    B.ops.render.render(animation=True)
