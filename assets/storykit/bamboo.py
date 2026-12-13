"""Blank bound bamboo slips, dimensions in local BU. X along the spread, +Z up."""
from math import sin, cos, pi, tau
from random import Random

import bpy
from mathutils import Matrix, Vector


def bamboo(collection, materials, detail="hero"):
    """Build a stylized writing prop. Each slip's X axis follows the grain.

    'bamboo', 'cord', 'silk' are optional aliases for walnut, paper, enamel.
    All meshes, including the wefts and decorative piping, are closed.
    """
    resolution = {"hero": 12, "standard": 8, "draft": 5}[detail]
    rng = Random(319)
    mats = dict(materials)
    for key, fallback in [("bamboo", "walnut"), ("silk", "enamel"), ("cord", "paper")]:
        if key not in mats:
            mats[key] = mats[fallback]
    root = bpy.data.objects.new("Bamboo · bound manuscript", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = .12
    collection.objects.link(root)

    def mesh(name, points, faces, keys, parent=root, indices=None, smooth=False):
        data = bpy.data.meshes.new(name)
        data.from_pydata(points, [], faces)
        for key in keys:
            data.materials.append(mats[key])
        if indices is not None:
            data.polygons.foreach_set("material_index", indices)
        if smooth:
            for poly in data.polygons:
                poly.use_smooth = True
        data.update()
        ob = bpy.data.objects.new(name, data)
        collection.objects.link(ob)
        ob.parent = parent
        return ob

    # Form the flat deck and a five-sixths turn at the right. The exposed
    # underside still carries both the end stripes and a return thread.
    pitch, radius = .0935, .163
    deck, curl = 19, 8
    h = .016
    ox = -.90
    # The lower weft sets the contact plane, including its radius.
    z0 = .029 if detail == 'draft' else .034
    slips = []
    for i in range(deck + curl):
        j = max(0, i-deck+1)
        theta = j * tau/10
        x = ox + pitch*min(i, deck-1) + radius*sin(theta)
        z = z0 + radius*(1-cos(theta)) + rng.uniform(0, .0018)
        angle = theta + rng.uniform(-.012, .012)
        edge = i in (0, deck+curl-1)
        half = .559 + (.013 if edge else rng.uniform(-.003, .003))
        w = .041 + (.001 if edge else rng.uniform(-.0007, .0007))
        # Octagonal cross section with shallow cambers on both broad faces.
        a = .0046
        profile = [(-w+a, -h+.001), (0, -h), (w-a,-h+.001), (w, -h+a),
                   (w, h-a), (w-a, h-.001), (0, h), (-w+a,h-.001),
                   (-w, h-a), (-w, -h+a)]
        bands = [(-half, .917, 2 if edge else 1), (-half+.004, 1, 0)]
        if detail != "draft":
            bands += [(-half+.019,1,2 if edge else 1), (-half+.025,1,0),
                      (-half+.032,1,2), (-half+.034,1,0)]
        bands += [(-x0,k, bands[i-1][2]) for i,(x0,k,_) in
                  reversed(list(enumerate(bands))) if i]
        bands.append((half, .917, 0))
        n = len(profile)
        # Shift the sampling origin so adjacent slips do not repeat wood knots.
        phase = ((i*.371) % .94)-.47
        verts = [(u+phase,v*k,z1*k) for u,k,_ in bands for v,z1 in profile]
        faces = [tuple(reversed(range(n))), tuple(range(len(verts)-n,len(verts)))]
        indices = [2 if edge else 1]*2
        for row,(_,_,idx) in enumerate(bands[:-1]):
            for k in range(n):
                a1, b1 = row*n+k, row*n+(k+1)%n
                faces.append((a1,b1,b1+n,a1+n))
                indices.append(idx)
        ob = mesh("Binding · end rail" if edge else f"Bamboo · slip {i+1:02}",
                  verts, faces, ["silk" if edge else "bamboo", "walnut", "brass"],
                  indices=indices)
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Matrix(((0,-cos(angle),-sin(angle)),(1,0,0),
                                          (0,-sin(angle),cos(angle)))).to_quaternion()
        ob.location = x, rng.uniform(-.002, .002)-phase, z
        ob["grain_phase"] = phase
        ob["slip_index"] = i+1
        slips.append((Vector((x,0,z)),Vector((cos(angle),0,sin(angle))),
                      Vector((-sin(angle),0,cos(angle)))))
    # Parallel-transported tube sections. Batch strands per finish to keep
    # Outliner and draw-call counts independent of the number of stitches.
    groups = {}
    def thread(tag, points, r, sides=resolution, close=False):
        verts, faces = groups.setdefault(tag, ([],[]))
        start = len(verts)
        path = [Vector(p) for p in points]
        prev = None
        for i,p in enumerate(path):
            left = path[i-1] if i or close else p
            right = path[(i+1)%len(path)] if close or i+1<len(path) else p
            axis = (right-left).normalized()
            if prev is None:
                prev = Vector((0,1,0)) if abs(axis.y)<.9 else Vector((0,0,1))
            b = axis.cross(prev).normalized()
            prev = b.cross(axis).normalized()
            for k in range(sides):
                phi = tau*k/sides
                verts.append(p + (r*cos(phi))*prev + (r*sin(phi))*b)
            if i or close:
                base = start + ((i-1)%len(path))*sides
                curr = start + i*sides
                for k in range(sides):
                    nxt = (k+1)%sides
                    faces.append((base+k,base+nxt,curr+nxt,curr+k))
        if not close:
            faces += [tuple(reversed(range(start,start+sides))),
                      tuple(range(len(verts)-sides,len(verts)))]

    def lace(y, offset, r, key):
        # One continuous loop around both end rails, clear of their edges.
        path = []
        for loc,t,n in slips:
            for q in (-.031,0,.031):
                path.append(loc+t*q+n*(.023-.001*(q!=0)))
        loc,t,n = slips[-1]
        for k in range(resolution+1):
            angle = pi*k/resolution
            path.append(loc+t*(.041+.022*sin(angle))+n*(.022*cos(angle)))
        for loc,t,n in reversed(slips):
            for q in (.031,0,-.031):
                path.append(loc+t*q-n*(.023-.001*(q!=0)))
        loc,t,n = slips[0]
        for k in range(resolution+1):
            angle = pi*k/resolution
            path.append(loc-t*(.041+.022*sin(angle))-n*(.022*cos(angle)))
        thread(key,[(p.x,y+offset,p.z) for p in path],r,close=True)

    for y in (-.427, 0, .427):
        lace(y,0,.006,"silk")
        for s in (-1,1):
            lace(y,.010*s,.0043,"silk")
            if detail != "draft":
                lace(y,.016*s,.00165,"cord")
        if detail != "draft":
            # A contrasting overcast stitch changes direction at every joint.
            for i,((p,t,n),(q,u,v)) in enumerate(zip(slips,slips[1:])):
                c = (p+q)*.5
                across = (t+u).normalized()
                up = (n+v).normalized()
                pts = []
                for k in range(resolution):
                    phi = tau*k/resolution
                    pts.append(c + up*(.032*cos(phi)) + across*(.003*sin(phi)) +
                               Vector((0, y+.020*sin(phi)*(-1)**i,0)))
                thread("cord",pts,.002, max(5,resolution-4),True)

    # Cords and a small tied loop at the left rail, with a loose silk fringe.
    for s in (-1,1):
        thread("silk",[(ox-.020-.044*sin(pi*j/48),s*(.004+.054*j/24),.056-.034*j/24)
                       for j in range(25)],.004)
    for j in range(5):
        phi = tau*j/5
        thread("cord", [(ox-.062+.006*cos(phi),-.057-.008*k,.022+.006*sin(phi))
                        for k in range(7)],.0026)
    for j in range(4):
        thread("brass" if j in (0,3) else "silk",
               [(ox-.062+.008*cos(tau*k/resolution),-.055-.004*j,
                 .022+.008*sin(tau*k/resolution)) for k in range(resolution)],
               .0022,close=True)
    for j in range(15 if detail=="hero" else 9):
        spread = rng.uniform(-.021,.021)
        length = rng.uniform(.125,.153)
        pts = []
        for k in range(10):
            u = k/9
            pts.append((ox-.062+spread*(.27+.73*u)+.017*u*u,
                        -.073-length*u,.019-.013*sin(pi*u/2)+.0015*sin(j+u)))
        thread("silk" if j%4 else "cord",pts,.0022,6)
    for key,(v,f) in groups.items():
        mesh("Binding · "+key,v,f,[key],smooth=True)
    # Small diamond-shaped bronze caps and dark inner lozenges secure the knot.
    def medallion(parent, y, label, key, radius, height, z):
        y += parent["grain_phase"]
        pts = [(y+radius*cos(tau*i/4),radius*.73*sin(tau*i/4),a)
               for a in (z,z+height) for i in range(4)]
        faces = [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
        obj = mesh(label,pts,faces,[key],parent)
        bevel = obj.modifiers.new("Rounded rim", "BEVEL")
        bevel.width = min(height*.32,.0017)
        bevel.segments = 3 if detail=="hero" else 2
    rails = [o for o in root.children if o.get("slip_index") in (1,deck+curl)]
    for rail in rails:
        for y in (-.427,0,.427):
            medallion(rail,y,"Binding · bronze clasp","brass",.037,.017,.0155)
            medallion(rail,y,"Binding · inset","enamel",.021,.002,.0324)
    return root
