"""Reusable light collections. No world, renderer, camera or color-management side effects."""
from math import isfinite
from mathutils import Vector
import bpy

# Position, energy, rectangular width/height, linear RGB. Camera looks along +Y.
RIGS = {
    "soft": (
        ((-1.6,-1.4,2.5),141, 1.8,1.55, (1,.86,.69)),
        ((1.55,-.65,1.3),54,1.12,1.9, (.57,.78,1)),
        ((-1.35,1.68,1.99),93,1.23,.41, (1,.83,.62)),
        ((-1.9,.53,.82),28,.24,.87, (.46,.76,1))),
    "edge": (
        ((-1.15,-1.65,1.7),106,.6,2.2, (1,.87,.73)),
        ((1.76,-.8,.9),48,.4,1.9, (.32,.64,1)),
        ((.82,1.87,1.39),111,1.84,.31, (1,.58,.22)),
        ((-1.51,1.43,1.12),65,.26,1.55, (.33,.77,1))),
}

def rig(collection, *, style="soft", radius=1., target=(0,0,0), power=1.):
    """Rig for an object of given radius in BU. Scale emitter area and flux together."""
    if style not in RIGS or not (isfinite(radius) and radius>0 and isfinite(power) and power>0):
        raise ValueError("Use soft or edge and positive radius and power")
    target=Vector(target)
    if len(target)!=3 or not all(map(isfinite,target)):
        raise ValueError("Expected a finite 3-D target")
    root=bpy.data.objects.new("Studio · "+style,None)
    collection.objects.link(root)
    root.location=target
    root.empty_display_size=.1*radius
    for key,(pos,energy,sx,sy,color) in zip(("Key","Fill","Kicker","Edge"),RIGS[style]):
        d=bpy.data.lights.new(style+" · "+key,'AREA')
        d.shape='RECTANGLE'
        d.size=radius*sx
        d.size_y=radius*sy
        d.energy=energy*radius**2*power
        d.color=color
        o=bpy.data.objects.new(d.name,d)
        collection.objects.link(o)
        o.parent=root
        o.location=Vector(pos)*radius
        o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
    return root
