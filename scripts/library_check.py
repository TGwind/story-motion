"""Blender-only static checks. Run in an isolated background process on a trusted local library."""
import argparse, json, math, sys
from pathlib import Path
import bpy as B
import bmesh
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'assets'))
import storykit as kit

PARTS = {'box','disk','ring','lathe','socket_screw','gear'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def collection_check(c, scene, key):
    """Validate the actual objects with modifiers evaluated. Font glyphs are not solid parts."""
    if not scene.collection.children.get(c.name):
        scene.collection.children.link(c)
    B.context.view_layer.update()
    graph=B.context.evaluated_depsgraph_get()
    all_objects=set(c.all_objects)
    roots=[o for o in all_objects if o.parent is None]
    require(len(roots)==1 and roots[0].type=='EMPTY',f'{key} needs one root')
    require(all(o.parent in all_objects or o is roots[0] for o in all_objects),'External parent')
    bottom=math.inf
    cache={}
    tris=meshes=0
    for ob in sorted(all_objects,key=lambda o:o.name):
        require(ob.type in {'EMPTY','MESH','FONT'},'Unexpected prop member '+ob.name)
        require(all(math.isfinite(q) for row in ob.matrix_world for q in row),'Invalid pose')
        if ob.type!='MESH':
            continue
        require(len(ob.data.materials)>0 and all(ob.data.materials),'Missing finish '+ob.name)
        require(ob.matrix_world.to_3x3().determinant()>0, 'Non-positive scale '+ob.name)
        ev=ob.evaluated_get(graph)
        meshes+=1
        bottom=min(bottom,*((ev.matrix_world@Vector(p)).z for p in ev.bound_box))
        # Linked repeats have identical topology but may have distinct modifier settings.
        modkey=tuple((m.type,getattr(m,'width',0),getattr(m,'segments',0),
                      getattr(m,'angle_limit',0),m.show_viewport) for m in ob.modifiers)
        idx=(ob.data.as_pointer(),modkey)
        if idx not in cache:
            bm=bmesh.new()
            try:
                bm.from_mesh(ev.data)
                require(len(bm.faces)>0 and all(e.is_manifold and e.is_contiguous for e in bm.edges),
                        f'Open or flipped edges in {ob.name}')
                require(all(v.link_faces for v in bm.verts),'Loose geometry in '+ob.name)
                require(all(f.calc_area()>1e-13 for f in bm.faces),'Zero area in '+ob.name)
                require(bm.calc_volume(signed=True)>0,'Nonpositive volume in '+ob.name)
                cache[idx]=sum(len(f.verts)-2 for f in bm.faces)
            finally:
                bm.free()
        tris+=cache[idx]
    require(meshes>0 and -.002<bottom<.002,'Ground height for '+key+': '+str(bottom))
    if key=='drive':
        controls={o.get("story_control"):o for o in all_objects if "story_control" in o}
        wheel,pinion=controls['input'],controls['output']
        old=wheel.rotation_euler.z
        try:
            for angle in (0.,.32,-1.9,7.1):
                wheel.rotation_euler.z=angle
                B.context.view_layer.update()
                expected=kit.gear_angles(angle,wheel['teeth'],pinion['teeth'])
                require(abs(pinion.evaluated_get(graph).rotation_euler.z-expected)<2e-5,
                        'Invalid gear driver at '+str(angle))
        finally:
            wheel.rotation_euler.z=old
            B.context.view_layer.update()
    return dict(meshObjects=meshes,uniqueMeshes=len(cache),trianglesWithRepeats=tris,baseBU=round(bottom,6))


def check_file(path):
    B.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=B.context.scene
    libraries=B.data.libraries
    require(not libraries and not any(i.source=='FILE' and not i.packed_file for i in B.data.images),
            'The library has unpacked data')
    cats=(path.parent/'blender_assets.cats.txt').read_text(encoding='utf-8')
    active={line.split(':')[0] for line in cats.splitlines() if ':' in line}
    found={}
    for blocks in (B.data.objects,B.data.collections,B.data.materials):
        for x in blocks:
            if not x.asset_data:
                continue
            key=x["story_key"]
            require(key not in found and x.asset_data.catalog_id in active,'Category '+key)
            require(x.preview and min(x.preview.image_size)>=32,'No thumbnail for '+key)
            require(x.asset_data.description and len(x.asset_data.tags)>=2,'No tags for '+key)
            found[key]=x
    expected=set(kit.PRESETS)|set(kit.MODELS)|set(kit.RIGS)|PARTS
    require(set(found)==expected, 'Mismatch '+str(set(found)^expected))
    for k in kit.PRESETS:
        require(found[k].node_tree and found[k]["story_finish"]==k,'Material '+k)
    for k in kit.RIGS:
        require(sum(o.type=='LIGHT' for o in found[k].objects)==4,'Light '+k)
    for k in PARTS:
        require(found[k].type=='MESH' and found[k].parent is None,'Part '+k)
    return dict(assets=len(found),catalogs=len(active),keys=sorted(found),
                previews=min(min(a.preview.image_size) for a in found.values()),
                props={k:collection_check(found[k],s,k) for k in kit.MODELS})


def check_source(level):
    B.ops.wm.read_factory_settings(use_empty=True)
    s=B.context.scene
    mats=kit.palette(level)
    result={}
    for k in kit.MODELS:
        col=B.data.collections.new(k)
        kit.build(k,col,materials=mats,detail=level)
        result[k]=collection_check(col,s,k)
    pair=kit.validate_mesh_pair(32,20,.04,detail=level,phases=48)
    require(not pair["intersections"],'Drive tooth interference')
    tricky=kit.validate_mesh_pair(8,24,.04,detail=level)
    require(tricky['intersections'],'Expected the small-pinion regression sample to fail')
    return dict(models=result,drive=pair,smallPinionExampleHits=len(tricky['intersections']))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--blend',type=Path,help='Optional trusted StoryKit.blend to reopen')
    ap.add_argument('--report',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not B.app.background or not args.report.is_absolute() or args.report.exists():
        ap.error('Use a separate background Blender process and a fresh absolute report path')
    report=dict(blender=B.app.version_string)
    if args.blend:
        report['library']=check_file(args.blend.resolve(strict=True))
    report['generated']={k:check_source(k) for k in kit.LEVELS}
    with args.report.open('x',encoding='utf8') as out:
        json.dump(report,out,indent=2,ensure_ascii=False)
    print('Static checks passed',args.report)
