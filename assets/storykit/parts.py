"""Editable Z-axis mechanical parts in Blender units, with unapplied edge finishing.

Each constructor returns one centered object, leaves selection alone, and needs
no operators. Lathe Z coordinates are taken literally to line up stepped parts.
"""
from math import atan, cos, dist, isfinite, pi, radians, sin, sqrt, tan, tau
import bpy

# Turned facets, edge segments, samples along an involute flank.
_LEVEL = {'draft': (48, 1, 3), 'standard': (96, 3, 6), 'hero': (192, 5, 10)}


def _lod(detail):
    if detail not in _LEVEL:
        raise ValueError('detail must be draft, standard or hero')
    return _LEVEL[detail]


def _positive(*values):
    if any(not isfinite(v) or v <= 0 for v in values):
        raise ValueError('dimensions must be finite and positive')


def _edge(bevel, default, maximum):
    if bevel is None:
        bevel = default
    if not isfinite(bevel) or bevel < 0:
        raise ValueError('bevel must be finite and nonnegative')
    return min(maximum, bevel)


def _build(name, verts, faces, mat, collection, detail, width, *, threshold=28):
    _, steps, _ = _lod(detail)
    target = collection if collection is not None else bpy.context.scene.collection
    mesh = bpy.data.meshes.new(name)
    obj = None
    try:
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(28))
        if mat is not None:
            mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        if width:
            mod = obj.modifiers.new('Machined edge', 'BEVEL')
            mod.limit_method = 'ANGLE'
            mod.angle_limit = radians(threshold)
            mod.width = width
            mod.segments = steps
            mod.use_clamp_overlap = True
            mod.harden_normals = True
            norm = obj.modifiers.new('Flat land normals', 'WEIGHTED_NORMAL')
            norm.keep_sharp = True
        target.objects.link(obj)
        return obj
    except Exception:
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        raise


def _loop(r, z, n):
    return [(r*cos(tau*i/n), r*sin(tau*i/n), z) for i in range(n)]


def _band(a, b, n):
    return [(a+i, a+(i+1)%n, b+(i+1)%n, b+i) for i in range(n)]


def _simple(profile):
    # Validate the planar cross-section before creating any Blender data.
    def sign(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    segments = list(zip(profile, profile[1:]+profile[:1]))
    for i, (a, b) in enumerate(segments):
        if a == b:
            return False
        p = profile[i-1]
        if sign(p, a, b) == 0 and sum((b[k]-a[k])*(p[k]-a[k]) for k in (0, 1)) > 0:
            return False
        for j in range(i+2, len(profile)):
            if i == 0 and j == len(profile)-1:
                continue
            c, d = segments[j]
            if any(max(a[k], b[k]) < min(c[k], d[k]) or max(c[k], d[k]) < min(a[k], b[k]) for k in (0, 1)):
                continue
            if sign(a,b,c)*sign(a,b,d) <= 0 and sign(c,d,a)*sign(c,d,b) <= 0:
                return False
    return True


def lathe(name, profile, mat, *, collection=None, detail='hero', bevel=None):
    """Revolve a simple closed (radius, z) contour with a through bore. No poles."""
    n = _lod(detail)[0]
    p = [(float(r), float(z)) for r, z in profile]
    if len(p) > 1 and p[0] == p[-1]:
        p.pop()
    if len(p) < 3 or not all(isfinite(z) and isfinite(r) and r > 0 for r,z in p) or not _simple(p):
        raise ValueError('expected a simple closed contour with positive radii')
    area = sum(r*y-s*z for (r,z),(s,y) in zip(p, p[1:]+p[:1]))
    if not area:
        raise ValueError('zero lathe section area')
    if area < 0:
        p.reverse()
    span = min(dist(a,b) for a,b in zip(p, p[1:]+p[:1]))
    width = _edge(bevel, span*.075, min(span*.3, min(r for r,z in p)*.25))
    verts = [v for r,z in p for v in _loop(r, z, n)]
    faces = [face for i in range(len(p)) for face in _band(i*n, ((i+1)%len(p))*n, n)]
    return _build(name, verts, faces, mat, collection, detail, width)


def ring(name, outer, inner, depth, mat, *, collection=None, detail='hero', bevel=None):
    _positive(outer, inner, depth)
    if inner >= outer:
        raise ValueError('inner radius must be smaller than outer')
    h = depth/2
    return lathe(name, [(outer,-h), (outer,h), (inner,h), (inner,-h)],
                 mat, collection=collection, detail=detail, bevel=bevel)


def disk(name, radius, depth, mat, *, collection=None, detail='hero', bevel=None):
    _positive(radius, depth)
    n = _lod(detail)[0]
    verts = _loop(radius, -depth/2, n) + _loop(radius, depth/2, n)
    faces = _band(0,n,n) + [tuple(reversed(range(n))), tuple(range(n,2*n))]
    width = _edge(bevel, min(depth*.075, radius*.04), min(depth,radius)*.32)
    return _build(name, verts, faces, mat, collection, detail, width)


def box(name, size, mat, *, collection=None, detail='hero', bevel=None):
    """Full lengths in local X, Y and Z. Object scale remains one."""
    x,y,z = size
    _positive(x,y,z)
    verts = [(i*x/2,j*y/2,k*z/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    faces = _band(0,4,4) + [(3,2,1,0),(4,5,6,7)]
    width = _edge(bevel, min(x,y,z)*.065, min(x,y,z)*.32)
    return _build(name, verts, faces, mat, collection, detail, width)


def socket_screw(name, radius, depth, mat, *, collection=None, detail='hero'):
    """Solid cap with a recessed hexagonal socket and a closed floor."""
    _positive(radius, depth)
    n = _lod(detail)[0]//2 if radius < .12 else _lod(detail)[0]
    top = depth/2
    recess = min(depth*.52, radius*.4)
    verts = _loop(radius,-top,n) + _loop(radius,top,n)
    verts += _loop(.51*radius,top,6) + _loop(.51*radius,top-recess,6)
    faces = _band(0,n,n) + [tuple(reversed(range(n)))]
    for i in range(6):
        rim = tuple(n+j%n for j in range(i*n//6, (i+1)*n//6+1))
        faces.append(rim + (2*n+(i+1)%6, 2*n+i))
    faces += _band(2*n,2*n+6,6) + [tuple(range(2*n+6,2*n+12))]
    return _build(name, verts, faces, mat, collection, detail, min(radius*.038, recess*.21))


def _teeth(n):
    if type(n) is not int or not 8 <= n <= 512:
        raise ValueError('use an integer tooth count between 8 and 512')


def _gear_contour(teeth, module, detail):
    """The shared unmodified tooth outline in local XY, counter-clockwise."""
    _teeth(teeth)
    _, _, steps = _lod(detail)
    pitch = module*teeth/2
    root, tip = pitch-1.25*module, pitch+module
    angle = radians(20)
    base = pitch*cos(angle)
    period = tau/teeth
    # Involute parameter t. Mirror the first flank and bridge over the tip.
    def param(radius):
        return sqrt(max((radius/base)**2-1, 0))
    def half(t):
        return period/4 + tan(angle)-angle - (t-atan(t))
    first = max(root+.12*module, base)
    low, high = param(first), param(tip)
    flank = []
    for i in range(steps+1):
        t = low + (high-low)*i/steps
        flank.append((-half(t),base*sqrt(1+t*t)))
    start = flank[0][0]
    fillet = min(.13*module/root, (start+period/2)*.74)
    side = [(-period/2,root)]
    for j in range(steps//2):
        a = pi*j/(2*(steps//2))
        side.append((start-fillet*(1-sin(a)),root+(first-root)*(1-cos(a))))
    side += flank
    count = max(2, steps//2)
    section = side + [(half(high)*(2*j/count-1),tip) for j in range(1,count)]
    section += [(-a,r) for a,r in reversed(side[1:])]
    contour = [(r*cos(a+i*period),r*sin(a+i*period))
               for i in range(teeth) for a,r in section]
    return contour, tip*half(high)


def gear(name, teeth, module, bore, depth, mat, *, collection=None, detail='hero', bevel=None):
    """20° spur gear for illustration. Bore is radius. First tooth points +X.

    For two gears of equal module m, center spacing is m*(z1+z2)/2. Place the
    second to the right, rotate it by pi-pi/z2, then counterrotate by z1/z2.
    The root transition is illustrative, not a cutter-generated trochoid.
    """
    _positive(module,bore,depth)
    contour, half_tip = _gear_contour(teeth, module, detail)
    quality = _lod(detail)[0]
    period = tau/teeth
    pitch = module*teeth/2
    root = pitch-1.25*module
    if bore >= root:
        raise ValueError('bore radius must be less than the root radius')
    n = len(contour)
    flank_span = n//teeth
    segments = max(2, (quality+teeth-1)//teeth)
    k = segments*teeth
    hole = [(bore*cos(tau*i/k-period/2),bore*sin(tau*i/k-period/2)) for i in range(k)]
    verts = [(x,y,z) for loop in (contour,hole) for z in (-depth/2,depth/2) for x,y in loop]
    faces = _band(0,n,n) + _band(2*n+k,2*n,k)
    for i in range(teeth):
        arc = [j%n for j in range(i*flank_span, (i+1)*flank_span+1)]
        inside = [j%k for j in range((i+1)*segments, i*segments-1, -1)]
        faces.append(tuple([j+n for j in arc]+[2*n+k+j for j in inside]))
        faces.append(tuple(reversed(arc+[2*n+j for j in inside])))
    width = _edge(bevel, min(.042*module,.075*depth),
                  min(.08*module,.26*depth,.2*(root-bore),.27*half_tip))
    # Keep root fillets intact. A corner bevel through the tiny flank samples
    # can clamp to a zero-area strip. Only dress the two axial rims.
    o = _build(name, verts, faces, mat, collection, detail, width, threshold=80)
    o['teeth'], o['module'], o['pitch_radius'], o['bore_radius'] = teeth,module,pitch,bore
    return o


def gear_angles(theta, a, b):
    """Right gear rotation in radians. A is left, B is right on the +X axis."""
    _teeth(a)
    _teeth(b)
    if not isfinite(theta):
        raise ValueError('theta must be finite')
    return pi-pi/b-theta*a/b


def validate_mesh_pair(teeth_a, teeth_b, module, *, detail='standard', phases=24):
    """Sample one tooth pitch using gear()'s raw outer side faces, before bevel.

    Assumes coplanar spur gears. No scene data is created. Ignores end caps
    and bores. Sample indices are zero-based. Tangency may count as a hit
    at BVH precision, and unsampled collisions can still occur.
    """
    from mathutils.bvhtree import BVHTree
    _positive(module)
    if type(phases) is not int or phases < 1:
        raise ValueError('phases must be a positive integer')
    a, _ = _gear_contour(teeth_a, module, detail)
    b, _ = _gear_contour(teeth_b, module, detail)
    distance = (teeth_a+teeth_b)*module/2
    # Freeze A and counter-rotate the frame. Only the B tree changes.
    def tree(profile, angle=0., x=0., y=0.):
        c, s = cos(angle), sin(angle)
        vertices = [(x+c*u-s*v, y+s*u+c*v, z)
                    for z in (-module, module) for u,v in profile]
        n = len(profile)
        return BVHTree.FromPolygons(vertices, _band(0, n, n))
    fixed = tree(a)
    hits = []
    for i in range(phases):
        theta = tau*i/(phases*teeth_a)
        phi = gear_angles(theta, teeth_a, teeth_b)
        moving = tree(b, phi-theta, distance*cos(theta), -distance*sin(theta))
        if fixed.overlap(moving):
            hits.append(i)
    return {'intersections': hits, 'phases': phases, 'distance': distance}
