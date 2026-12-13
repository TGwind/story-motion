"""Generate an offline Blender Asset Browser library and stills. Run from Blender in background mode."""
import sys, argparse, uuid
from pathlib import Path

import bpy as B
from mathutils import Vector

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT/'assets'))
import storykit as kit

NAMES={'soft':'柔光静物','edge':'冷暖轮廓光'}
VIEWS={
    "compass":((.10,-2.2,3.66),(0,.05,.115),2.50),
    "drive":((-.79,-2.62,3.64),(0,0,.138),3.03),
    "rotor":((1.63,-2.20,3.08),(0,0,.236),2.32),
    "bamboo":((.67,-2.10,3.24),(0,.01,.105),2.50),
}
CATEGORIES={'Parts':'标准件','Mechanics':'机械传动','Objects':'器物','Finishes':'材质','Lights':'灯光'}
CAT={k:str(uuid.uuid5(uuid.NAMESPACE_URL,'story-motion/storykit/'+k)) for k in CATEGORIES}


def collection(name):
    return B.data.collections.new(name)


def mark(item,key,category,title,still):
    item.asset_mark()
    item.asset_data.description=title+' / '+key
    item.asset_data.author="Story Motion"
    item.asset_data.catalog_id=CAT[category]
    for tag in ('StoryKit',key,title,CATEGORIES[category]):
        item.asset_data.tags.new(tag)
    with B.context.temp_override(id=item):
        if 'FINISHED' not in B.ops.ed.lib_id_load_custom_preview(filepath=str(still)):
            raise RuntimeError('Cannot load preview '+str(still))
    item["story_key"]=key
    if not item.preview or min(item.preview.image_size)<32:
        raise RuntimeError('Missing thumbnail '+key)


def setup(pixels,samples):
    B.ops.wm.read_factory_settings(use_empty=True)
    s=B.context.scene
    s.name="StoryKit · Preview"
    s.render.engine="BLENDER_EEVEE"
    s.eevee.taa_render_samples=samples
    s.render.resolution_x=s.render.resolution_y=pixels
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.world=B.data.worlds.new('Studio · charcoal')
    s.world.color=(.13,.165,.235)
    cam=B.data.objects.new("Studio camera",B.data.cameras.new("Product"))
    s.collection.objects.link(cam)
    cam.data.type='ORTHO'
    s.camera=cam
    floor=kit.finish('rubber',name='Studio · Slate',tint='222939',scale=.28,detail='standard')
    bs=next(n for n in floor.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Specular IOR Level'].default_value=.085
    ground=kit.box('Backdrop',(30,30,.075),floor,bevel=0)
    ground.location.z=-.038
    return s


def shot(scene, model, lights, view, out):
    """Use only temporary display instances. Never add camera or lighting to prop assets."""
    created=[]
    try:
        for c in (model,lights):
            o=B.data.objects.new("Lookdev · "+c.name,None)
            scene.collection.objects.link(o)
            o.instance_type='COLLECTION'
            o.instance_collection=c
            created.append(o)
        pos,look,scale=view
        cam=scene.camera
        cam.location=pos
        cam.rotation_euler=(Vector(look)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=scale
        scene.render.filepath=str(out)
        B.ops.render.render(write_still=True)
    finally:
        for o in created:
            B.data.objects.remove(o,do_unlink=True)


# Objects have central origins for assembly. Elevate the preview instance only.
def part_studies(s, lights, mat, proof, detail):
    specs=[
        ("gear","正齿轮",kit.gear,(26,.057,.205,.18),"brass",.09),
        ("socket_screw","内六角螺钉头",kit.socket_screw,(.69,.56),"steel",.28),
        ("ring","轴套",kit.ring,(.78,.58,.38),"brass",.19),
        ("box","倒角方块",kit.box,((1.38,1.18,.75),),"walnut",.375),
        ("disk","圆盘",kit.disk,(.76,.24),"enamel",.12),
        ("lathe","阶梯环",kit.lathe,([(.75,-.215),(.79,-.174),(.79,-.052),
          (.62,-.052),(.62,.158),(.55,.215),(.36,.215),(.32,.175),(.32,-.215)],),"steel",.215)]
    for k,label,fn,dims,style,offset in specs:
        c=collection("Part preview")
        part=fn("Story · "+label,*dims,mat[style],collection=c,detail=detail)
        c.instance_offset=(0,0,-offset)
        path=proof/(k+'.png')
        shot(s,c,lights['soft'],((.24,-2.45,2.27),(0,0,offset),2.03),path)
        mark(part,k,'Parts',label,path)
        B.data.collections.remove(c)


def swatch():
    import bmesh
    c=collection("Surface study")
    m=B.data.meshes.new("Shader ball")
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=96,v_segments=64,radius=.80)
    bm.to_mesh(m)
    bm.free()
    m.shade_smooth()
    ob=B.data.objects.new("Sphere",m)
    c.objects.link(ob)
    ob.location.z=.856
    return c,m


def run(args):
    if not B.app.background:
        raise RuntimeError("Run this generator in a separate Blender background process")
    dest=args.out.resolve()
    dest.mkdir(exist_ok=False,parents=True)
    proof=dest/'stills'
    proof.mkdir()
    s=setup(args.size,args.samples)
    mat=kit.palette(args.detail)
    lights={}
    for k in kit.RIGS:
        c=collection("Studio · "+NAMES[k])
        kit.rig(c,style=k,target=(0,0,.12))
        lights[k]=c
    models={}
    for k,title in kit.MODELS.items():
        if args.only and k not in args.only:
            continue
        c=collection("Story · "+title)
        kit.build(k,c,detail=args.detail,materials=mat)
        models[k]=c
        path=proof/(k+'.png')
        shot(s,c,lights['edge' if k=='rotor' else 'soft'],VIEWS[k],path)
        if not args.only:
            mark(c,k,'Mechanics' if k in ('rotor','drive') else 'Objects',title,path)
    if args.only:
        return
    for k,c in lights.items():
        path=proof/(k+'.png')
        shot(s,models['compass'],c,VIEWS['compass'],path)
        mark(c,k,'Lights',NAMES[k],path)
    test,sphere=swatch()
    kit.disk("Plinth",.635,.10,mat['graphite'],collection=test,bevel=.027).location.z=.05
    kit.ring("Trim",.622,.595,.018,mat['brass'],collection=test).location.z=.104
    s.render.resolution_x=s.render.resolution_y=min(args.size,512)
    part_studies(s,lights,mat,proof,args.detail)
    for k,title in kit.PRESETS.items():
        sphere.materials.clear()
        sphere.materials.append(mat[k])
        path=proof/(k+'.png')
        shot(s,test,lights['soft'],((1,-3,1.8),(0,0,.82),1.97),path)
        mark(mat[k],k,'Finishes',title,path)
    for o in list(test.objects):
        B.data.objects.remove(o,do_unlink=True)
    B.data.collections.remove(test)
    # Keep a composed, editable current scene. Browser source collections stay local and isolated.
    for c in (models["compass"],lights['soft']):
        s.collection.children.link(c)
    pos,look,scale=VIEWS['compass']
    s.camera.location=pos
    s.camera.rotation_euler=(Vector(look)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    s.camera.data.ortho_scale=scale
    s.render.resolution_x=s.render.resolution_y=args.size
    s.render.filepath="//preview/compass.png"
    for area in B.context.screen.areas if B.context.screen else ():
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='MATERIAL'
    catalog='VERSION 1\n'+''.join(f'{CAT[k]}:Story Motion/{title}:Story Motion-{title}\n' for k,title in CATEGORIES.items())
    (dest/'blender_assets.cats.txt').write_text(catalog,encoding='utf-8')
    B.context.view_layer.update()
    B.ops.wm.save_as_mainfile(filepath=str(dest/'StoryKit.blend'),compress=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--detail',choices=kit.LEVELS,default='hero')
    ap.add_argument('--size',type=int,default=900)
    ap.add_argument('--samples',type=int,default=32)
    ap.add_argument('--only',nargs='+',choices=tuple(kit.MODELS),help='Only render selected stills, omit library')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not (args.out.is_absolute() and args.size>=128 and args.samples>=1):
        ap.error('Use an absolute new output path, size >= 128 and samples >= 1')
    run(args)
