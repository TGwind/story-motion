"""Blender 5.x. Original Earth clock, rock field, lava & ocean shaders. All ages except modern are conceptual."""
import bpy as B, random, sys, math, argparse
from pathlib import Path
from math import cos,sin,pi,radians
from mathutils import Vector
ap=argparse.ArgumentParser()
ap.add_argument('folder',type=Path)
ap.add_argument('--proof',action='store_true')
ap.add_argument('--start',type=int,default=1)
ap.add_argument('--end',type=int,default=800)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
root=args.folder.resolve();out=root/('proof' if args.proof else 'art');out.mkdir(exist_ok=True)
B.ops.wm.read_factory_settings(use_empty=True)
s=B.context.scene;s.render.engine='BLENDER_EEVEE';s.render.fps=30
s.eevee.taa_render_samples=4 if args.proof else 6
s.render.resolution_x=1440;s.render.resolution_y=1080
s.render.resolution_percentage=70 if args.proof else 100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
s.view_settings.view_transform='AgX'
try:s.view_settings.look='AgX - Medium High Contrast'
except:pass
s.frame_end=800
s.world=B.data.worlds.new('space');s.world.color=(.002,.004,.011);s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.0015,.004,.010,1)
def obj(name,data=None,parent=None):
    a=B.data.objects.new(name,data);s.collection.objects.link(a);a.parent=parent;return a
def put(x,name,val):x.inputs[name].default_value=val
def mat(name,color=(.1,.1,.1),metal=0,rough=.5,emit=0):
    global node,link,base,coord,tree
    m=B.data.materials.new(name);m.use_nodes=True;tree=m.node_tree;node=tree.nodes.new;link=tree.links.new
    base=tree.nodes.get('Principled BSDF');coord=node('ShaderNodeTexCoord')
    put(base,'Base Color',(*color,1));put(base,'Metallic',metal);put(base,'Roughness',rough)
    if emit:put(base,'Emission Color',(*color,1));put(base,'Emission Strength',emit)
    return m
def noise(scale,detail=4,dist=.2):
    a=node('ShaderNodeTexNoise');put(a,'Scale',scale);put(a,'Detail',detail);put(a,'Roughness',.64);put(a,'Distortion',dist)
    link(coord.outputs['Generated'],a.inputs[0]);return a.outputs['Fac']
def ramp(inp,entries):
    a=node('ShaderNodeValToRGB');els=a.color_ramp.elements
    els.remove(els[1]);els[0].position=entries[0][0];els[0].color=(*entries[0][1],1)
    for k,col in entries[1:]:
        el=els.new(k);el.color=(*col,1)
    link(inp,a.inputs[0]);return a.outputs[0]
def bump(x,strength=.3,dist=.035):
    a=node('ShaderNodeBump');put(a,'Distance',dist);put(a,'Strength',strength);link(x,a.inputs['Height']);link(a.outputs[0],base.inputs['Normal'])
def air(color,power=2):
    f=node('ShaderNodeFresnel');put(f,'IOR',1.19)
    a=node('ShaderNodeEmission');put(a,'Color',(*color,1))
    b=node('ShaderNodeMath');b.operation='MULTIPLY';put(b,1,power);link(f.outputs[0],b.inputs[0]);link(b.outputs[0],a.inputs[1])
    mix=node('ShaderNodeAddShader');link(base.outputs[0],mix.inputs[0]);link(a.outputs[0],mix.inputs[1]);link(mix.outputs[0],tree.nodes.get('Material Output').inputs[0])
def sphere(name,r,m,parent=None,quality=192):
    B.ops.mesh.primitive_uv_sphere_add(segments=quality,ring_count=quality//2,radius=r)
    o=B.context.object;o.name=name;o.parent=parent;o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def visible(o,lo,hi):
    for frame,val in [(lo-1,True),(lo,False),(hi,False),(hi+1,True)]:
        o.hide_render=val;o.keyframe_insert(data_path='hide_render',frame=frame)
def spin(o,frames):
    for f,x in frames:
        o.rotation_euler.z=radians(x);o.keyframe_insert(data_path='rotation_euler',frame=f)
gold=mat('Old gold',(.85,.435,.111),.72,.25,.35)
pale=mat('Light gold',(.99,.74,.385),.45,.32,.6)
jade=mat('Jade',(.14,.85,.68),.45,.22,.66)
star=mat('Far suns',(.77,.84,.99),0,.6,2)
def mesh(name,vs,fs,m,parent=None):
    data=B.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
    o=obj(name,data,parent);data.materials.append(m);return o
rng=random.Random(42)
vs=[];fs=[]
for i in range(3700):
    x,y,z=rng.uniform(-16,16),rng.uniform(6,14),rng.uniform(-10,10)
    r=rng.uniform(.0019,.012)*(2.3 if i%31==0 else 1)
    j=len(vs);vs.extend([(x-r,y,z),(x,y,z-r),(x+r,y,z),(x,y,z+r)]);fs.append((j,j+1,j+2,j+3))
sky=mesh("Star field",vs,fs,star)
def paths(name,strokes,r,m,parent=None):
    data=B.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=r;data.bevel_resolution=2;data.use_fill_caps=True
    for pts in strokes:
        sp=data.splines.new('POLY');sp.points.add(len(pts)-1)
        for p,a in zip(sp.points,pts):p.co=(*a,1)
    o=obj(name,data,parent);data.materials.append(m);return o
def ringpt(r,a):return r*sin(a),0,r*cos(a)
clock=obj("Twenty-four hours")
clock.rotation_euler.x=.12
hands=[]
for radius,width,m in [(3.45,.013,gold),(3.55,.004,pale),(3.98,.012,pale),(4.02,.007,gold)]:
    hands.append(paths('Dial',[[ringpt(radius,j*pi/192) for j in range(385)]],width,m,clock))
for k,limit,line,m in [(0,3.56,.018,pale),(1,3.77,.009,gold),(2,3.87,.006,pale)]:
    hands.append(paths("Time marks",[[ringpt(r,j*pi/120) for r in (limit,3.93)] for j in range(240) if (0 if j%10==0 else 1 if j%5==0 else 2)==k],line,m,clock))
for f,scale in [(1,1),(75,1),(98,1.75),(99,.0001),(684,.0001),(685,1.35),(720,1),(800,1)]:
    clock.scale=(scale,)*3;clock.keyframe_insert(data_path='scale',frame=f)
# One Earth, independent materials and rotations per epoch.
planet=obj('Axial tilt');planet.rotation_euler.y=radians(19)
earth=mat('NASA Blue Marble 2004',rough=.51)
tex=node('ShaderNodeTexImage');tex.image=B.data.images.load(str(root/'earth.jpg'));tex.image.pack()
link(coord.outputs['UV'],tex.inputs[0])
cloud=noise(7.2,7,.91)
white=(.95,.975,1)
mix=node('ShaderNodeMixRGB');put(mix,2,(*white,1));link(tex.outputs[0],mix.inputs[1])
link(ramp(cloud,[(.46,(0,0,0)),(.52,(.05,)*3),(.59,(.52,)*3),(.66,(.94,)*3)]),mix.inputs[0])
link(mix.outputs[0],base.inputs[0]);bump(cloud,.37,.063);air((.062,.49,1),2.15)
blue=sphere('Modern Earth',3.15,earth,planet,256)
for f,val in [(1,False),(160,False),(161,True),(555,True),(556,False)]:
    blue.hide_render=val;blue.keyframe_insert(data_path='hide_render',frame=f)
spin(blue,[(1,-65),(100,-128),(160,-159),(556,102),(684,13),(685,-12),(800,-66)])
hot=mat('Molten rock',rough=.64)
n=noise(4.6,8,.66)
link(ramp(n,[(.3,(.01,.005,.006)),(.43,(.062,.008,.003)),(.57,(.047,.016,.017)),(.71,(.001,.001,.001))]),base.inputs[0])
link(ramp(n,[(.34,(1,.41,.055)),(.427,(.92,.086,.001)),(.48,(.15,.008,.001)),(.516,(.009,.0006,0)),(.57,(.001,0,0)),(.72,(.016,.0006,0))]),base.inputs['Emission Color'])
put(base,'Emission Strength',3.2);bump(n,.53,.25);air((1,.094,.002),1.82)
lava=sphere('Hadean study',3.15,hot,planet);visible(lava,161,335);spin(lava,[(161,-20),(335,96)])
sea=mat('Early oceans study',rough=.41)
ocean=noise(4.7,8,.36)
link(ramp(ocean,[(.25,(.001,.016,.057)),(.5,(.005,.098,.21)),(.59,(.052,.26,.29)),(.615,(.17,.152,.083)),(.664,(.45,.314,.195)),(.71,(.71,.62,.5))]),base.inputs[0])
bump(ocean,.46,.16);air((.13,.57,.99),2.65)
water=sphere('Oceans',3.15,sea,planet)
visible(water,336,555);spin(water,[(336,93),(555,-62)])
rock=mat('Impact ejecta',rough=.79)
grain=noise(6,7,.32);link(ramp(grain,[(.24,(.007,.003,.002)),(.52,(.097,.071,.052)),(.7,(.4,.34,.25))]),base.inputs[0]);bump(grain,.69,.21)
orb=obj('Debris orbit');orb.rotation_euler=(radians(18),radians(17),0)
field=obj('Accretion',parent=orb)
B.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1)
seed=B.context.object;seed.data.materials.append(rock);seed.hide_render=True
for vert in seed.data.vertices:vert.co*=rng.uniform(.75,1.18)
for j in range(180):
    a=rng.random()*2*pi;r=rng.uniform(3.4,7.55);q=.022+.154*rng.random()**4
    ob=obj('Fragment',seed.data,field);ob.scale=(q,q*rng.uniform(.58,1.32),q*.8);ob.location=(r*cos(a),r*sin(a),rng.gauss(0,.38))
    ob.rotation_euler=tuple(rng.random()*3.14 for k in range(3));visible(ob,161,286)
spin(field,[(161,0),(286,81)])
moonmat=mat('Moon',rough=.88)
lunar=noise(5.8,7,.26)
link(ramp(lunar,[(.21,(.055,.05,.043)),(.51,(.32,.31,.29)),(.76,(.78,.73,.68))]),base.inputs[0])
bump(lunar,.66,.22)
moon=sphere('Moon / scale illustrative',.77,moonmat,None,112);visible(moon,287,395)
for f,pos in [(287,(2.85,-3.8,1.03)),(335,(3.88,-1.2,1.64)),(395,(8.22,1.6,2.37))]:
    moon.location=pos;moon.keyframe_insert(data_path='location',frame=f)
def lamp(name,loc,power,size,color):
    data=B.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    a=obj(name,data);a.location=loc;a.rotation_euler=(-a.location).to_track_quat('-Z','Y').to_euler()
lamp('Solar',(4,-5,6),1470,4,(1,.93,.81))
lamp('Limb',(-2,5,2),1900,2,(.32,.63,1))
lamp('Scatter',(-6,-4,1),208,6,(.43,.66,1))
cam=obj('Camera',B.data.cameras.new('Earth camera'));s.camera=cam;cam.data.type='ORTHO';cam.rotation_euler=(pi/2,0,0)
for f,x,z,w in [(1,-1.8,-.18,12.2),(74,-1.95,-.22,11.55),(98,-1.57,.21,8.34),(160,-1.36,1.39,5.62),
    (161,-1.55,1.86,5.56),(238,-1.72,-.2,11.28),(286,-1.15,-.28,10.41),(287,-.51,-.15,11.59),(335,-.62,-.21,12.07),
    (336,-.62,-.21,12.07),(400,-1.82,.04,10.48),(469,-1.3,1.14,7.38),(555,-1.42,-.26,11.76),
    (556,-.09,2.14,4.56),(626,-1.16,.99,7.88),(684,-1.83,-.2,10.68),(685,-1.83,-.2,10.68),(732,-1.86,-.19,11.89),(800,-1.8,-.18,12.2)]:
    cam.location=(x,-20,z);cam.data.ortho_scale=w
    cam.keyframe_insert(data_path='location',frame=f);cam.data.keyframe_insert(data_path='ortho_scale',frame=f)
for f,name in [(1,'24h'),(161,'Accretion'),(287,'Moon'),(336,'Ocean'),(556,'Modern'),(685,'Return')]:s.timeline_markers.new(name,frame=f)
s.frame_set(1)
if args.proof:
    for n in [1,79,144,175,240,311,360,439,532,575,665,739]:
        s.frame_set(n);s.render.filepath=str(out/f'g{n:06}.jpg');B.ops.render.render(write_still=True)
else:
    s.render.filepath='//art/g######'
    if not (root/'planet.blend').exists():B.ops.wm.save_as_mainfile(filepath=str(root/'planet.blend'))
    s.frame_start=args.start;s.frame_end=args.end;s.render.use_overwrite=False
    s.render.filepath=str(out/'g######');B.ops.render.render(animation=True)
