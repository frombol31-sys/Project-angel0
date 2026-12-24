"""Shared mesh-kit helpers: every vehicle/prop is flattened to one vertex-coloured mesh with
per-vertex (roughness, metalness, kind, ambient occlusion) and written to a compact binary."""
import bpy, bmesh, math, json, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

KIND = dict(fixed=0, paint=1, head=2, tail=3, blink=4, red=5, blue=6, glass=7, sign=8, lampglow=9, leaf=10)
MATS = {}
def mat(name, rgb, rough=.6, metal=0., kind='fixed'):
    MATS[name] = (tuple(rgb), rough, metal, KIND[kind]); return name
mat('paint', (1,1,1), .32, .35, 'paint'); mat('black', (.018,.018,.02), .62); mat('gloss', (.012,.012,.014), .12)
mat('seam', (.012,.012,.013), .8); mat('glass', (.02,.026,.03), .05, .0, 'glass'); mat('chrome', (.75,.76,.78), .14, 1)
mat('rim', (.72,.73,.75), .34, .7); mat('rimdark', (.06,.06,.065), .35, .8); mat('tyre', (.022,.022,.023), .9)
mat('head', (.85,.88,.9), .1, .2, 'head'); mat('tail', (.42,.01,.012), .15, 0, 'tail'); mat('blink', (.7,.28,.02), .2, 0, 'blink')
mat('red', (.7,.02,.02), .2, 0, 'red'); mat('blue', (.02,.08,.8), .2, 0, 'blue'); mat('sign', (.95,.75,.1), .4, 0, 'sign')
mat('white', (.82,.83,.84), .35, .1); mat('plate', (.75,.77,.72), .5); mat('disc', (.4,.4,.42), .35, .9)

def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)

class Part:
    """bag of (mesh vertices, faces, per-face material, smooth)"""
    def __init__(s): s.v = []; s.f = []; s.m = []; s.sm = []
    def add(s, vs, fs, m, smooth=True):
        o = len(s.v); s.v += [tuple(v) for v in vs]
        for f in fs: s.f.append([i + o for i in f]); s.m.append(m); s.sm.append(smooth)
    def add_mesh(s, me, m, mw=Matrix(), smooth=True):
        s.add([mw @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons], m, smooth)
    def box(s, c, d, m, bevel=0., rot=None):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=d, verts=bm.verts)
        if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES')
        M = Matrix.Translation(c) @ (rot or Matrix()); s._bm(bm, m, M, smooth=False)
    def cyl(s, c, r, h, m, seg=16, axis='z', r2=None, smooth=True):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
        R = {'z': Matrix(), 'x': Matrix.Rotation(math.pi/2, 4, 'Y'), 'y': Matrix.Rotation(-math.pi/2, 4, 'X')}[axis]
        s._bm(bm, m, Matrix.Translation(c) @ R, smooth)
    def ball(s, c, r, m, seg=12, scale=(1,1,1)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg//2+1, radius=r)
        s._bm(bm, m, Matrix.Translation(c) @ Matrix.Diagonal((*scale, 1)), True)
    def tube(s, pts, r, m, seg=8):
        pts = [Vector(p) for p in pts]; vs = []; fs = []
        for i, p in enumerate(pts):
            t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
            a = t.orthogonal().normalized() if i == 0 else (a - t * a.dot(t)).normalized()
            b = t.cross(a); rr = r[i] if isinstance(r, (list, tuple)) else r
            vs += [p + (a * math.cos(k*2*math.pi/seg) + b * math.sin(k*2*math.pi/seg)) * rr for k in range(seg)]
        for i in range(len(pts)-1):
            for k in range(seg): fs.append([i*seg+k, i*seg+(k+1)%seg, (i+1)*seg+(k+1)%seg, (i+1)*seg+k])
        s.add(vs, fs, m)
    def _bm(s, bm, m, M, smooth):
        bm.verts.index_update(); s.add([M @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], m, smooth); bm.free()
    def mirror(s, o):
        """append copy of o mirrored in x"""
        k = len(s.v); s.v += [(-x, y, z) for x, y, z in o.v]
        for f, m, sm in zip(o.f, o.m, o.sm): s.f.append([i + k for i in reversed(f)]); s.m.append(m); s.sm.append(sm)
    def join(s, o, M=Matrix()):
        k = len(s.v); s.v += [tuple(M @ Vector(v)) for v in o.v]
        s.f += [[i + k for i in f] for f in o.f]; s.m += o.m; s.sm += o.sm

def tomesh(vs, fs, smooth=True):
    me = bpy.data.meshes.new('t'); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); return me

def obj(vs, fs):
    o = bpy.data.objects.new('o', tomesh(vs, fs)); bpy.context.collection.objects.link(o); return o

def apply(o):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); return me

def decimate(p, target):
    me = tomesh(p.v, p.f); names = sorted(set(p.m)); mi = {n: i for i, n in enumerate(names)}
    for n in names: me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
    for poly, m in zip(me.polygons, p.m): poly.material_index = mi[m]
    o = bpy.data.objects.new('dec', me); bpy.context.collection.objects.link(o)
    t = sum(len(q.vertices)-2 for q in me.polygons); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, target/t)
    r = apply(o); q = Part(); q.v = [tuple(v.co) for v in r.vertices]
    for f in r.polygons: q.f.append(list(f.vertices)); q.m.append(names[f.material_index]); q.sm.append(True)
    return q

def flatten(p, ao=True, ao_scale=1.2, angle=38):
    """Part -> arrays (pos, nrm, rgb, mat, idx)"""
    me = tomesh(p.v, p.f); names = sorted(set(p.m)); mi = {n: i for i, n in enumerate(names)}
    for n in names: me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
    for poly, m, sm in zip(me.polygons, p.m, p.sm): poly.material_index = mi[m]; poly.use_smooth = sm
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a, b = e.link_faces
            if a.material_index != b.material_index and False: e.smooth = False
            elif e.calc_face_angle(0) > math.radians(angle): e.smooth = False
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); tree = BVHTree.FromBMesh(bm); bm.free()
    me.update()
    cn = np.zeros(len(me.loops)*3, 'f4'); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    vi = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi)
    co = np.zeros(len(me.vertices)*3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    fm = np.zeros(len(me.polygons), 'i4'); me.polygons.foreach_get('material_index', fm); lm = np.repeat(fm, 3)
    key = np.concatenate([vi[:, None], lm[:, None], np.round(cn*40).astype('i4')], 1)
    uq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    pos = co[vi[first]]; nrm = cn[first]; m = lm[first]
    rgb = np.array([MATS[n][0] for n in names])[m]; mt = np.array([[MATS[n][1], MATS[n][2], MATS[n][3]] for n in names])[m]
    aov = np.ones(len(pos))
    if ao:
        rnd = random.Random(1); dirs = []
        while len(dirs) < 28:
            d = Vector((rnd.uniform(-1,1), rnd.uniform(-1,1), rnd.uniform(-1,1)))
            if .1 < d.length < 1: dirs.append(d.normalized())
        cache = {}
        for i in range(len(pos)):
            k = (int(vi[first[i]]), tuple(np.round(nrm[i]*3)))
            if k not in cache:
                n = Vector(nrm[i]); o = Vector(pos[i]) + n*.012; h = t = 0
                for d in dirs:
                    c = d.dot(n)
                    if c < .05: continue
                    t += c; r = tree.ray_cast(o, d, ao_scale)
                    if r[0] is not None: h += c * (1 - r[3]/ao_scale)
                    elif d.z < -.1 and o.z/-d.z < ao_scale: h += c*.75
                cache[k] = 1 - h/max(t, .01)
            aov[i] = cache[k]
    # Blender z-up -> three y-up
    pos = np.stack([pos[:,0], pos[:,2], -pos[:,1]], 1); nrm = np.stack([nrm[:,0], nrm[:,2], -nrm[:,1]], 1)
    return dict(pos=pos, nrm=nrm, rgb=rgb, mat=np.concatenate([mt, aov[:, None]], 1), idx=inv.reshape(-1, 3))

class Pack:
    def __init__(s): s.buf = bytearray(); s.man = {}
    def put(s, name, d, **meta):
        p = d['pos']; lo, hi = p.min(0), p.max(0); sc = float(max(np.abs(lo).max(), np.abs(hi).max())) or 1
        def w(a):
            while len(s.buf) % 4: s.buf.append(0)
            o = len(s.buf); s.buf.extend(a.tobytes()); return o
        n = len(p)
        q = np.zeros((n, 4), 'i2'); q[:, :3] = np.round(p/sc*32767)
        nn = np.zeros((n, 4), 'i1'); nn[:, :3] = np.round(d['nrm']*127)
        c = np.zeros((n, 4), 'u1'); c[:, :3] = np.round(np.clip(d['rgb'], 0, 1)**(1/2.2)*255)
        m = np.zeros((n, 4), 'u1'); m[:, 0] = d['mat'][:,0]*255; m[:, 1] = d['mat'][:,1]*255; m[:, 2] = d['mat'][:,2]; m[:, 3] = np.clip(d['mat'][:,3],0,1)*255
        e = dict(n=n, s=sc, p=w(q), nr=w(nn), c=w(c), m=w(m), i=w(d['idx'].astype('u4').reshape(-1)), ni=int(d['idx'].size), lo=lo.round(3).tolist(), hi=hi.round(3).tolist())
        if 'uv' in d: e['uv'] = w(d['uv'].astype('f4'))
        e.update(meta); s.man[name] = e; print('KIT', name, n, 'verts', d['idx'].shape[0], 'tris')
    def save(s, base):
        open(base + '.bin', 'wb').write(s.buf); json.dump(s.man, open(base + '.json', 'w'))
