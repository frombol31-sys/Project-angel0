"""Original vehicles (lofted in code) + the CC-BY 4.0 Khronos concept car, logo-free.
usage: build_vehicles.py <CarConcept.glb> <out base>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
V = Vector

def lerp(a, b, t): return a + (b-a)*t
def curve(keys, y):
    """smooth (catmull-ish) interpolation through [(y, val)]"""
    if y <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if y <= b: t = (y-a)/(b-a); t = t*t*(3-2*t)*.5 + t*.5; return lerp(va, vb, t)
    return keys[-1][1]

def car(c):
    """c: dict of dimensions; front = -y. returns (body Part, meta)"""
    L, W, wb, wr = c['L'], c['W']/2, c['wb'], c['wr']; yf, yr = -L/2, L/2
    ax = [yf + c['fo'], yf + c['fo'] + wb]; gc = c.get('gc', .2)
    # ---- lower body: rings along y
    top = [(yf + a*L, z) for a, z in c['top']]; plan = [(yf + a*L, w) for a, w in c['plan']]; bot = [(yf + a*L, z) for a, z in c.get('bot', [(0, .3), (.06, .02), (.94, .04), (1, .32)])]
    ys = sorted({round(yf + t*L, 4) for t in [0, .012, .035, .07, .12, .18, .25, .32, .4, .5, .6, .68, .75, .82, .88, .93, .965, .988, 1]})
    vs, fs = [], []; N = 9
    for y in ys:
        zt = curve(top, y); w = W*curve(plan, y); zb = gc + curve(bot, y); h = zt - zb
        e = min((y-yf), (yr-y))/L; cr = c.get('crown', .035)
        side = c.get('side', .965)
        half = [(0, zb), (w*.8, zb), (w*.95, zb+h*.07), (w*.995, zb+h*.3), (w, zb+h*.56), (w*side, zb+h*.86), (w*side-.05, zt-.012), (w*.55, zt+cr*.7), (0, zt+cr)]
        vs += [(x, y, z) for x, z in half]
    R = len(ys)
    for i in range(R-1):
        for j in range(N-1): fs.append([i*N+j, i*N+j+1, (i+1)*N+j+1, (i+1)*N+j])
    fs.append(list(range(N))[::-1]); fs.append([(R-1)*N+j for j in range(N)])
    o = obj(vs, fs)
    md = o.modifiers.new('m', 'MIRROR'); md.use_clip = True; md.merge_threshold = .002
    sb = o.modifiers.new('s', 'SUBSURF'); sb.levels = 2
    shell = apply(o)
    tree0 = BVHTree.FromPolygons([v.co for v in shell.vertices], [list(p.vertices) for p in shell.polygons])
    # wheel arches
    ob = bpy.data.objects.new('b', shell); bpy.context.collection.objects.link(ob)
    for y in ax:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=wr*1.12, radius2=wr*1.12, depth=.62)
        me = bpy.data.meshes.new('w'); bm.to_mesh(me); bm.free()
        for sx in (-1, 1):
            k = bpy.data.objects.new('k', me); k.matrix_world = Matrix.Translation((sx*(W-.02), y, wr*1.0)) @ Matrix.Rotation(math.pi/2, 4, 'Y'); bpy.context.collection.objects.link(k)
            b = ob.modifiers.new('b', 'BOOLEAN'); b.object = k; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
    body = apply(ob); P = Part()
    # colour: cut faces and sill -> black
    vs = [v.co.copy() for v in body.vertices]
    for p in body.polygons:
        ce = p.center; inwell = any(((ce.y-y)**2 + (ce.z-wr)**2)**.5 < wr*1.125 and abs(ce.x) > W-.4 for y in ax)
        zb = gc + curve(bot, ce.y); m = 'paint'
        if inwell and (abs(p.normal.x) > .8 or True) and ((ce.y-min(ax, key=lambda a: abs(a-ce.y)))**2+(ce.z-wr)**2)**.5 < wr*1.122: m = 'black'
        elif ce.z < zb + c.get('sill', .09): m = 'black'
        P.f.append(list(p.vertices)); P.m.append(m); P.sm.append(True)
    P.v = [tuple(v) for v in vs]
    # ---- greenhouse: stacked plan loops
    g = c['cab']; loops = []; K = 40
    zb0 = g['z0']-.06; lv = [(0, 0), (.12, .015), (.45, .06), (.8, .17), (.93, .3), (1, .62), (1.02, 1.6)]
    for i, (hz, ins) in enumerate(lv):
        t = min(hz, 1); z = lerp(zb0, g['z1'], hz if hz <= 1 else 1) + (.012 if hz > 1 else 0)
        y0 = lerp(g['yf0'], g['yf1'], t); y1 = lerp(g['yr0'], g['yr1'], t); w = lerp(g['w0'], g['w1'], t)
        if i >= 4: sh = [0,0,0,0,.05,.2,.55][i]; y0 += sh*.9; y1 -= sh*.9; w -= sh*.8
        cy, hy = (y0+y1)/2, (y1-y0)/2; ring = []
        for k in range(K):
            a = 2*math.pi*k/K; ca, sa = math.cos(a), math.sin(a); n = 2/g.get('n', 5.5)
            x = math.copysign(abs(ca)**n, ca)*w; y = math.copysign(abs(sa)**n, sa)
            ring.append((x, cy + y*hy + (-1 if y < 0 else 1)*0 - (1-abs(x/w)**2)*(.10 if y < 0 else -.04)*min(1, abs(y)), z))
        loops.append(ring)
    gv = [p for r in loops for p in r]; gf = []
    for i in range(len(loops)-1):
        for k in range(K): gf.append([i*K+k, i*K+(k+1)%K, (i+1)*K+(k+1)%K, (i+1)*K+k])
    gf.append([(len(loops)-1)*K+k for k in range(K)])
    go = obj(gv, gf); s2 = go.modifiers.new('s', 'SUBSURF'); s2.levels = 1; cab = apply(go)
    P.add_mesh(cab, 'paint')
    allv = [v.co.copy() for v in shell.vertices]; allf = [list(p.vertices) for p in shell.polygons]; k0 = len(allv)
    allv += [v.co.copy() for v in cab.vertices]; allf += [[i+k0 for i in p.vertices] for p in cab.polygons]
    tree = BVHTree.FromPolygons(allv, allf)
    ctree = BVHTree.FromPolygons([v.co for v in cab.vertices], [list(p.vertices) for p in cab.polygons])
    def patch(q, view, m, off=.004, n=(10, 5), rnd=.12, only=None, target=None):
        """conformal panel. q: 4 corners (a,b) in the view plane -> projected on the bodywork"""
        d = {'side': V((-1,0,0)), 'front': V((0,1,0)), 'rear': V((0,-1,0)), 'top': V((0,0,-1))}[view]; tr = tree if only is None else only
        vs = []; nu, nv = n
        for j in range(nv+1):
            for i in range(nu+1):
                u, v = i/nu, j/nv
                eu, ev = abs(u-.5)*2, abs(v-.5)*2
                if eu > 1-rnd and ev > 1-rnd:
                    a, b = (eu-1+rnd)/rnd, (ev-1+rnd)/rnd; l = max(a, b)/max(1e-6, math.hypot(a, b)); a *= l; b *= l
                    u = .5+math.copysign((1-rnd+a*rnd)/2, u-.5); v = .5+math.copysign((1-rnd+b*rnd)/2, v-.5)
                a = lerp(lerp(q[0][0], q[1][0], u), lerp(q[3][0], q[2][0], u), v); b = lerp(lerp(q[0][1], q[1][1], u), lerp(q[3][1], q[2][1], u), v)
                o = {'side': V((3, a, b)), 'front': V((a, -6, b)), 'rear': V((a, 6, b)), 'top': V((a, b, 4))}[view]
                h = tr.ray_cast(o, d); tries = 0
                deep = lambda h: h[0] is None or (view == 'front' and h[0].y > yf+.34) or (view == 'rear' and h[0].y < yr-.30 and tr is tree and m != 'glass')
                while deep(h) and tries < 30:   # past the silhouette: pull towards the centre line
                    tries += 1
                    if view == 'side': o.y *= .98; o.z = lerp(o.z, .7, .04)
                    else: o.x *= .985; o.z -= .004
                    h = tr.ray_cast(o, d)
                if h[0] is None: return
                nr = h[1] if h[1].dot(d) < 0 else -h[1]
                vs.append(h[0] + nr*off - d*off*.5)
        fs = [[j*(nu+1)+i, j*(nu+1)+i+1, (j+1)*(nu+1)+i+1, (j+1)*(nu+1)+i] for j in range(nv) for i in range(nu)]
        f0 = [vs[i] for i in fs[len(fs)//2]]
        if (f0[1]-f0[0]).cross(f0[2]-f0[0]).dot(d) > 0: fs = [f[::-1] for f in fs]
        T = target or P
        T.add(vs, fs, m)
        return vs
    def both(q, view, m, **k):
        T = Part(); patch(q, view, m, target=T, **k); P.join(T); P.mirror(T)
    def seam(pts, view='side', w=.009, m='seam'):
        T = Part(); d = {'side': V((-1,0,0)), 'top': V((0,0,-1))}[view]; pp = []
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(a1-a0, b1-b0)/.07))
            pp += [(lerp(a0, a1, i/n), lerp(b0, b1, i/n)) for i in range(n + (1 if (a1, b1) == pts[-1] else 0))]
        vs = []
        for i, (a, b) in enumerate(pp):
            a0, b0 = pp[max(0, i-1)]; a1, b1 = pp[min(len(pp)-1, i+1)]; l = math.hypot(a1-a0, b1-b0) or 1; nx, ny = -(b1-b0)/l*w/2, (a1-a0)/l*w/2
            for s in (-1, 1):
                o = V((3, a+nx*s, b+ny*s)) if view == 'side' else V((a+nx*s, b+ny*s, 4)); h = tree.ray_cast(o, d)
                vs.append((h[0] + (h[1] if h[1].dot(d) < 0 else -h[1])*.0025) if h[0] else (vs[-2] if len(vs) > 1 else V((0,0,0))))
        fs = [[2*i, 2*i+1, 2*i+3, 2*i+2] for i in range(len(pp)-1)]
        f0 = [vs[i] for i in fs[0]]
        if (f0[1]-f0[0]).cross(f0[2]-f0[0]).dot(d) > 0: fs = [f[::-1] for f in fs]
        T.add(vs, fs, m); P.join(T); P.mirror(T)
    # ---- glass
    zlo, zhi = g['z0']+.015, g['z1']-.075; H = g['z1']-zb0
    def ey(y0, y1, z): return lerp(y0, y1, (z-zb0)/H)
    F = lambda z: ey(g['yf0'], g['yf1'], z); B = lambda z: ey(g['yr0'], g['yr1'], z)
    wl, wh = lerp(g['w0'], g['w1'], (zlo-zb0)/H), lerp(g['w0'], g['w1'], (zhi-zb0)/H)
    patch([(-wl+.09, zlo-.01), (wl-.09, zlo-.01), (wh-.1, zhi), (-wh+.1, zhi)], 'front', 'glass', n=(16, 6), only=ctree)
    if g.get('rear', True): patch([(-wl+.11, zlo+.02), (wl-.11, zlo+.02), (wh-.13, zhi), (-wh+.13, zhi)], 'rear', 'glass', n=(14, 6), only=ctree)
    marks = [F(zlo)+.16] + g['pillars'] + [B(zlo)-g.get('cpil', .22)]
    for i, (a, b) in enumerate(zip(marks, marks[1:])):
        a0 = a if i == 0 else a+.03; b0 = b if i == len(marks)-2 else b-.03
        a1 = F(zhi)+.14 if i == 0 else a0; b1 = min(b0, B(zhi)-g.get('cpil', .22)-.02) if i == len(marks)-2 else b0
        if i == 0 and a1 > b1-.1: a1 = b1-.1
        both([(a0, zlo+.01), (b0, zlo+.01), (b1, zhi), (a1, zhi)], 'side', 'glass', n=(10, 5), rnd=.16, only=ctree)
    # ---- doors
    zs = lambda y: gc + curve(bot, y); sh = lambda y: curve(top, y)-.03
    for i, (a, b) in enumerate(c['doors']):
        zl = zs((a+b)/2)+.13
        arch = lambda y: zl
        seam([(a, sh(a)), (a, zl+.05), (a+.05, zl), (b-.05, zl), (b, zl+.05), (b, sh(b))])
        both([(b-.24, sh(b)-.13), (b-.07, sh(b)-.13), (b-.07, sh(b)-.095), (b-.24, sh(b)-.095)], 'side', c.get('handle', 'chrome'), off=.018, n=(4, 2), rnd=.3)
    if c.get('hood', True): seam([(W*.80, yf+.16), (W*.78, g['yf0']-.02)], 'top')
    if c.get('trunk', True): seam([(W*.76, g['yr0']+.04), (W*.74, yr-.1)], 'top')
    if c.get('fueldoor', True): seam([(ax[1]+.05, sh(ax[1])-.10), (ax[1]+.2, sh(ax[1])-.10), (ax[1]+.2, sh(ax[1])-.23), (ax[1]+.05, sh(ax[1])-.23), (ax[1]+.05, sh(ax[1])-.10)], w=.006)
    if c.get('moulding'): both([(ax[0]+wr*1.3, .42), (ax[1]-wr*1.3, .42), (ax[1]-wr*1.3, .47), (ax[0]+wr*1.3, .47)], 'side', 'black', off=.012, n=(16, 1), rnd=.02)
    # ---- arches lips, mirrors, wipers
    for y in ax:
        T = Part(); pts = []
        for k in range(23):
            a = math.pi*(-.08 + 1.16*k/22); yy, zz = y+math.cos(a)*wr*1.14, wr+math.sin(a)*wr*1.14
            h = tree.ray_cast(V((3, yy, zz)), V((-1, 0, 0)))
            if h[0] and h[0].x > W*.7: pts.append(h[0] + V((.004, 0, 0)))
        if len(pts) > 5: T.tube(pts, c.get('lip', .014), c.get('lipmat', 'paint'), 6); P.join(T); P.mirror(T)
    T = Part(); my = F(zlo)+.24; mx = g['w0']-.02
    T.box((mx+.17, my, zlo+.07), (.2, .1, .13), 'paint', .03); T.box((mx+.17, my+.052, zlo+.07), (.16, .006, .1), 'chrome'); T.box((mx+.05, my, zlo+.02), (.12, .05, .03), 'black')
    P.join(T); P.mirror(T)
    # ---- lamps / grille / plates (corners given in car-relative coordinates)
    for q, view, m, kw in c['details']: (both if kw.pop('both', 0) else patch)(q, view, m, **kw)
    # underside
    P.box((0, 0, gc+.1), (W*1.5, L*.86, .1), 'black'); 
    for sx in (-1, 1): P.cyl((sx*W*.55, yr-.13, gc+.13), .035, .2, 'chrome', 12, 'y')
    if 'extra' in c: c['extra'](P, c, ax, tree)
    return P, dict(L=L, W=W*2, H=g['z1'], wheels=[[round(W-c.get('tw', .22)/2+.005, 3), round(wr, 3), round(-y, 3)] for y in ax], wr=wr, tw=c.get('tw', .22), rim=c.get('rim', 0))

def wheel(style, r=.33, w=.22):
    """unit wheel, outer face +x"""
    P = Part(); prof = [(-.5, .66), (-.5, .9), (-.42, .975), (-.25, 1), (.25, 1), (.42, .975), (.5, .9), (.5, .7), (.44, .66)]; seg = 36; vs = []; n = len(prof)
    for k in range(seg):
        a = 2*math.pi*k/seg; vs += [(x*w, math.cos(a)*q*r, math.sin(a)*q*r) for x, q in prof]
    P.add(vs, [[k*n+i, k*n+i+1, ((k+1)%seg)*n+i+1, ((k+1)%seg)*n+i] for k in range(seg) for i in range(n-1)], 'tyre')
    rp = [(.44, .67), (.46, .64), (.40, .60), (.1, .58), (-.4, .58)]; vs = []; n = len(rp); rm = 'rimdark' if style == 2 else 'rim'
    for k in range(seg):
        a = 2*math.pi*k/seg; vs += [(x*w, math.cos(a)*q*r, math.sin(a)*q*r) for x, q in rp]
    P.add(vs, [[k*n+i, k*n+i+1, ((k+1)%seg)*n+i+1, ((k+1)%seg)*n+i] for k in range(seg) for i in range(n-1)], rm)
    P.cyl((-.02*w, 0, 0), r*.5, .02, 'disc', 24, 'x'); P.cyl((-.42*w, 0, 0), r*.58, .01, 'black', 24, 'x'); P.box((0, r*.42, 0), (.05, .06, .12), 'red' if style == 1 else 'black')
    spokes = {0: 5, 1: 10, 2: 7, 3: 0}[style]
    for i in range(spokes):
        a = 2*math.pi*i/spokes
        for da in ((-.1, .1) if style == 1 else (0,)):
            wd = {0: .115, 1: .028, 2: .06}[style]
            M = Matrix.Rotation(a+da*.5, 4, 'X')
            vs = [(.33*w, -wd, .1*r), (.33*w, wd, .1*r), (.42*w, wd*.72, .62*r), (.42*w, -wd*.72, .62*r)]; bk = [(x-.028, y*.8, z) for x, y, z in vs]
            vv = [M @ V(p) for p in vs+bk]
            P.add(vv, [[0,3,2,1][::-1], [4,7,6,5], [0,1,5,4][::-1], [2,3,7,6][::-1], [1,2,6,5][::-1], [3,0,4,7][::-1]], rm, False)
    if style == 3:
        P.cyl((.30*w, 0, 0), r*.6, .02, 'rim', 24, 'x')
        for i in range(8): a = i*math.pi/4; P.cyl((.36*w, math.cos(a)*r*.42, math.sin(a)*r*.42), .035, .012, 'black', 8, 'x')
    P.cyl((.38*w, 0, 0), r*.15, .03, rm, 14, 'x')
    for i in range(5): a = i*2*math.pi/5+.3; P.cyl((.44*w, math.cos(a)*r*.1, math.sin(a)*r*.1), .008, .012, 'chrome', 6, 'x')
    return P

def D(*a, **k): return (a[0], a[1], a[2], k)
def face(L, W, zf, zr, style='sedan'):
    """standard front/rear jewellery. zf/zr lamp heights"""
    w = W/2; o = []
    if style in ('sedan', 'hatch'):
        o += [D([(w*.52, zf-.06), (w*.93, zf-.01), (w*.94, zf+.09), (w*.50, zf+.05)], 'front', 'gloss', both=1, off=.003), D([(w*.58, zf-.035), (w*.90, zf+.01), (w*.90, zf+.07), (w*.56, zf+.03)], 'front', 'head', both=1, off=.008),
              D([(-w*.46, zf-.07), (w*.46, zf-.07), (w*.48, zf+.045), (-w*.48, zf+.045)], 'front', 'black', off=.004)]
        o += [D([(-w*.45, zf-.055+i*.028), (w*.45, zf-.055+i*.028), (w*.45, zf-.047+i*.028), (-w*.45, zf-.047+i*.028)], 'front', 'chrome', off=.010, n=(10, 1), rnd=.01) for i in range(4)]
        o += [D([(-w*.62, zf-.30), (w*.62, zf-.30), (w*.55, zf-.16), (-w*.55, zf-.16)], 'front', 'black', off=.004), D([(w*.68, zf-.27), (w*.86, zf-.25), (w*.86, zf-.19), (w*.68, zf-.20)], 'front', 'head', both=1, off=.006)]
        o += [D([(w*.55, zr-.05), (w*.95, zr-.04), (w*.95, zr+.09), (w*.52, zr+.08)], 'rear', 'tail', both=1, off=.006), D([(w*.60, zr-.02), (w*.76, zr-.02), (w*.76, zr+.02), (w*.60, zr+.02)], 'rear', 'blink', both=1, off=.010, n=(4, 2)),
              D([(-w*.5, zr+.045), (w*.5, zr+.045), (w*.5, zr+.065), (-w*.5, zr+.065)], 'rear', 'chrome', off=.006, n=(10, 1), rnd=.01)]
    elif style == 'sport':
        o += [D([(w*.50, zf-.02), (w*.95, zf+.05), (w*.93, zf+.10), (w*.52, zf+.03)], 'front', 'gloss', both=1, off=.003), D([(w*.54, zf-.005), (w*.90, zf+.055), (w*.88, zf+.082), (w*.56, zf+.02)], 'front', 'head', both=1, off=.007),
              D([(-w*.55, zf-.27), (w*.55, zf-.27), (w*.66, zf-.08), (-w*.66, zf-.08)], 'front', 'black', off=.004), D([(w*.70, zf-.27), (w*.92, zf-.23), (w*.90, zf-.10), (w*.73, zf-.12)], 'front', 'black', both=1, off=.004)]
        o += [D([(-w*.92, zr+.0), (w*.92, zr+.0), (w*.90, zr+.05), (-w*.90, zr+.05)], 'rear', 'tail', off=.006, n=(18, 2), rnd=.1), D([(-w*.6, zr-.42), (w*.6, zr-.42), (w*.7, zr-.26), (-w*.7, zr-.26)], 'rear', 'black', off=.004)]
    elif style == 'muscle':
        o += [D([(-w*.92, zf-.08), (w*.92, zf-.08), (w*.92, zf+.06), (-w*.92, zf+.06)], 'front', 'black', off=.004, n=(18, 4), rnd=.1)]
        o += [D([(x-.075, zf-.075), (x+.075, zf-.075), (x+.075, zf+.055), (x-.075, zf+.055)], 'front', 'head', both=1, off=.012, n=(6, 6), rnd=.98) for x in (w*.80, w*.60)]
        o += [D([(-w*.9, zf-.2), (w*.9, zf-.2), (w*.9, zf-.13), (-w*.9, zf-.13)], 'front', 'chrome', off=.03, n=(16, 2), rnd=.3), D([(-w*.92, zr-.05), (w*.92, zr-.05), (w*.92, zr+.07), (-w*.92, zr+.07)], 'rear', 'black', off=.003, n=(16, 3))]
        o += [D([(x-.1, zr-.035), (x+.1, zr-.035), (x+.1, zr+.055), (x-.1, zr+.055)], 'rear', 'tail', both=1, off=.008, n=(4, 3)) for x in (w*.78, w*.5, w*.22)]
        o += [D([(-w*.9, zr-.22), (w*.9, zr-.22), (w*.9, zr-.14), (-w*.9, zr-.14)], 'rear', 'chrome', off=.03, n=(16, 2), rnd=.3)]
        o += [D([(s*.10, -L/2+.12), (s*.34, -L/2+.12), (s*.34, L/2-.05), (s*.10, L/2-.05)], 'top', 'gloss', off=.004, n=(2, 50), rnd=.01) for s in (-1, 1)]
    elif style == 'truck':
        o += [D([(-w*.62, zf-.16), (w*.62, zf-.16), (w*.62, zf+.10), (-w*.62, zf+.10)], 'front', 'black', off=.004)]
        o += [D([(-w*.6, zf-.15+i*.05), (w*.6, zf-.15+i*.05), (w*.6, zf-.128+i*.05), (-w*.6, zf-.128+i*.05)], 'front', 'chrome', off=.014, n=(10, 1), rnd=.01) for i in range(5)]
        o += [D([(w*.66, zf-.09), (w*.93, zf-.07), (w*.93, zf+.10), (w*.66, zf+.10)], 'front', 'head', both=1, off=.008), D([(w*.67, zf-.15), (w*.92, zf-.14), (w*.92, zf-.10), (w*.67, zf-.11)], 'front', 'blink', both=1, off=.008, n=(4, 2)),
              D([(-w*.93, zf-.42), (w*.93, zf-.42), (w*.93, zf-.24), (-w*.93, zf-.24)], 'front', 'black', off=.03, n=(16, 3)), D([(w*.80, zr-.12), (w*.96, zr-.12), (w*.96, zr+.18), (w*.80, zr+.18)], 'rear', 'tail', both=1, off=.008, n=(4, 6)),
              D([(-w*.93, zr-.52), (w*.93, zr-.52), (w*.93, zr-.36), (-w*.93, zr-.36)], 'rear', 'black', off=.04, n=(16, 3))]
    o += [D([(-.17, zr-.20), (.17, zr-.20), (.17, zr-.10), (-.17, zr-.10)], 'rear', 'plate', off=.012, n=(4, 2), rnd=.05)]
    if style != 'sport': o += [D([(-.17, zf-.24), (.17, zf-.24), (.17, zf-.15), (-.17, zf-.15)], 'front', 'plate', off=.034, n=(4, 2), rnd=.05)]
    return o

SEDAN = dict(L=4.72, W=1.86, wb=2.8, fo=.93, wr=.335, gc=.17, top=[(0, .52), (.02, .66), (.06, .74), (.24, .87), (.30, .92), (.70, .97), (.90, .99), (.97, .95), (.99, .78), (1, .6)], plan=[(0, .62), (.015, .80), (.06, .93), (.16, .99), (.5, 1), (.84, .98), (.95, .92), (.987, .82), (1, .68)],
    cab=dict(z0=.93, z1=1.45, yf0=-1.18, yf1=-.28, yr0=1.62, yr1=.86, w0=.80, w1=.60, pillars=[.22], cpil=.36), doors=[(-.86, .22), (.22, 1.10)], details=face(4.72, 1.86, .62, .80))
HATCH = dict(L=4.05, W=1.78, wb=2.56, fo=.82, wr=.315, gc=.17, top=[(0, .52), (.02, .68), (.07, .78), (.24, .92), (.32, .97), (.70, 1.02), (.95, 1.04), (.985, .9), (1, .6)], plan=[(0, .62), (.015, .80), (.07, .93), (.18, .99), (.5, 1), (.86, .98), (.96, .92), (.987, .82), (1, .7)], trunk=False, rim=3,
    cab=dict(z0=.98, z1=1.50, yf0=-1.02, yf1=-.22, yr0=1.90, yr1=1.42, w0=.77, w1=.62, pillars=[.25], cpil=.30), doors=[(-.70, .25), (.25, 1.02)], details=face(4.05, 1.78, .66, .84, 'hatch'), handle='paint')
SUV = dict(L=4.85, W=1.98, wb=2.9, fo=.92, wr=.385, gc=.24, top=[(0, .7), (.02, .92), (.05, 1.02), (.22, 1.10), (.28, 1.14), (.70, 1.17), (.95, 1.18), (.985, 1.05), (1, .8)], plan=[(0, .74), (.015, .88), (.06, .96), (.16, 1), (.5, 1), (.9, .985), (.975, .93), (1, .8)], trunk=False, sill=.13, lipmat='black', lip=.03, tw=.26,
    cab=dict(z0=1.14, z1=1.80, yf0=-1.22, yf1=-.52, yr0=2.32, yr1=2.02, w0=.88, w1=.72, pillars=[.12, 1.10], cpil=.20, n=7), doors=[(-.92, .12), (.12, 1.0)], details=face(4.85, 1.98, .86, .98, 'truck'), side=.975)
def bed(P, c, ax, tree):
    W = c['W']/2; y0, y1 = .62, c['L']/2-.06; z = 1.105
    P.box((0, (y0+y1)/2, z), (W*1.62, y1-y0-.05, .02), 'black')
    for s in (-1, 1): P.box((s*(W-.08), (y0+y1)/2, z+.03), (.09, y1-y0, .05), 'black', .015)
    P.box((0, y1, z+.03), (W*1.75, .06, .05), 'black', .015); P.box((0, y0+.1, z+.12), (W*1.5, .3, .22), 'rimdark', .02)
PICKUP = dict(SUV, L=5.45, W=2.0, wb=3.45, fo=.95, wr=.40, gc=.28, doors=[(-1.1, -.1), (-.1, .62)], cab=dict(z0=1.12, z1=1.84, yf0=-1.42, yf1=-.78, yr0=.80, yr1=.58, w0=.88, w1=.73, pillars=[-.1], cpil=.17, n=7), details=face(5.45, 2.0, .90, .92, 'truck'), extra=bed, rim=2)
SPORT = dict(L=4.46, W=1.94, wb=2.62, fo=.98, wr=.345, gc=.12, top=[(0, .36), (.02, .50), (.07, .60), (.22, .78), (.32, .84), (.62, .88), (.78, .94), (.93, .96), (.98, .88), (1, .6)], plan=[(0, .6), (.015, .78), (.07, .93), (.2, 1), (.34, .985), (.5, .96), (.62, .97), (.78, 1.01), (.92, .97), (.985, .87), (1, .72)], side=.94, tw=.28, rim=1,
    cab=dict(z0=.84, z1=1.24, yf0=-1.02, yf1=-.06, yr0=1.72, yr1=.62, w0=.77, w1=.54, pillars=[.55], cpil=.62, n=4.2), doors=[(-.72, .58)], details=face(4.46, 1.94, .52, .74, 'sport'), handle='black', bot=[(0, .1), (.05, .01), (.95, .05), (1, .3)],
    extra=lambda P, c, ax, t: [P.box((0, 2.08, 1.13), (1.62, .24, .025), 'black', .008), P.box((.6, 2.08, 1.03), (.03, .14, .2), 'black'), P.box((-.6, 2.08, 1.03), (.03, .14, .2), 'black')])
MUSCLE = dict(L=4.85, W=1.95, wb=2.76, fo=.98, wr=.36, gc=.15, top=[(0, .66), (.012, .82), (.04, .88), (.28, .95), (.36, .97), (.70, .98), (.93, 1.02), (.98, .98), (1, .74)], plan=[(0, .82), (.012, .92), (.05, .97), (.16, 1), (.5, .985), (.75, 1.01), (.94, .97), (.99, .9), (1, .8)], side=.95, tw=.28, rim=0,
    cab=dict(z0=.96, z1=1.37, yf0=-.72, yf1=-.10, yr0=1.86, yr1=.72, w0=.80, w1=.62, pillars=[.68], cpil=.66, n=5), doors=[(-.62, .72)], details=face(4.85, 1.95, .70, .84, 'muscle'),
    extra=lambda P, c, ax, t: P.box((0, -1.45, .985), (.5, .62, .09), 'gloss', .03))
def vanx(P, c, ax, t):
    pass
VAN = dict(L=5.3, W=2.02, wb=3.3, fo=.95, wr=.36, gc=.22, top=[(0, .72), (.02, .98), (.06, 1.08), (.14, 1.2), (.20, 1.24), (.95, 1.26), (.99, 1.24), (1, 1.0)], plan=[(0, .78), (.015, .9), (.06, .97), (.14, 1), (.5, 1), (.95, 1), (.99, .97), (1, .92)], hood=False, trunk=False, rim=3, sill=.14, handle='black', moulding=True,
    cab=dict(z0=1.22, z1=2.22, yf0=-2.02, yf1=-1.22, yr0=2.64, yr1=2.56, w0=.97, w1=.88, pillars=[-.62], cpil=3.02, n=9), doors=[(-1.55, -.62), (-.45, .75)], details=face(5.3, 2.02, .90, 1.05, 'truck'))
VAN['cab']['cpil'] = 2.9
def taxi(P, c, ax, t):
    P.box((0, .2, 1.53), (.62, .2, .13), 'sign', .03); P.box((0, .2, 1.46), (.5, .16, .03), 'black')
def police(P, c, ax, t):
    P.box((0, .18, 1.50), (1.1, .28, .035), 'black', .01)
    for s, m in ((-1, 'red'), (1, 'blue')): P.box((s*.33, .18, 1.56), (.42, .26, .1), m, .03)
    P.box((0, .18, 1.56), (.2, .24, .09), 'white', .02)
    P.tube([(-.55, -2.40, .35), (-.55, -2.46, .5), (-.5, -2.40, .78), (.5, -2.40, .78), (.55, -2.46, .5), (.55, -2.40, .35)], .028, 'black'); P.tube([(-.55, -2.45, .55), (.55, -2.45, .55)], .024, 'black')
SP = [D([(-.86, .44), (1.10, .44), (1.10, .885), (-.86, .885)], 'side', 'white', both=1, off=.0022, n=(24, 8), rnd=.02)]

def concept(glb, pk):
    reset(); bpy.ops.import_scene.gltf(filepath=glb)
    body, whl = Part(), Part(); glassp = Part(); dg = bpy.context.evaluated_depsgraph_get()
    mat('interior', (.03,.03,.032), .8); mat('leather', (.22,.05,.035), .55); mat('mech', (.12,.12,.13), .5, .7); mat('accent', (.02,.021,.024), .28, .3)
    def mm(n):
        for k, v in (('Paint 1', 'paint'), ('Paint 2', 'accent'), ('Glass', 'glass'), ('Headlight', 'head'), ('Brakelight', 'tail'), ('Signal', 'blink'), ('Mirror', 'chrome'), ('Interior 3', 'leather'), ('Interior', 'interior'), ('Mechanical', 'mech'), ('Hardware', 'chrome'), ('Tire', 'tyre'), ('Rim1', 'rim'), ('Rim2', 'rimdark'), ('Disc', 'disc'), ('Brake', 'red_c'), ('License', 'black')):
            if n.startswith(k): return v
        return 'black'
    mat('red_c', (.5,.02,.02), .4)
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        n = o.name
        if any(k in n for k in ('Emblem', 'License', 'Dash_E')): continue
        isw = n.startswith('WheelFrontL') or n == 'Mesh_89'
        if (n.startswith('Wheel') or n.startswith('Mesh_')) and not isw: continue
        tris = len(o.data.polygons); interior = n.startswith('Interior'); budget = 420 if 'BrakePad' in n else 2600 if 'Rim' in n else 100 if 'Wipers' in n else min(tris, max(60, tris*(.12 if interior else .30)))
        if tris > budget:
            m = o.modifiers.new('d', 'DECIMATE'); m.ratio = budget/tris
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ms = [mm(x.name) if x else 'black' for x in o.data.materials]; T = whl if isw else body
        M = o.matrix_world.copy()
        if isw: M = Matrix.Diagonal((1, 1, 1, 1)) @ Matrix.Translation((-.97, 1.49, -.38)) @ M
        k = len(T.v); T.v += [tuple(M @ v.co) for v in me.vertices]
        for p in me.polygons: T.f.append([i+k for i in p.vertices]); T.m.append(ms[p.material_index] if ms else 'black'); T.sm.append(True)
    pk.put('apex_lo', flatten(decimate(body, 3000)))
    pk.put('apex', flatten(body, angle=50), L=4.75, W=2.2, H=1.2, wheels=[[.97, .385, 1.49], [.97, .385, -1.31]], wr=.385, tw=.28, rim='apex')
    pk.put('wheel_apex', flatten(whl, angle=45, ao_scale=.12), r=.385)

if __name__ == '__main__':
    glb, out = sys.argv[1:3]; pk = Pack()
    specs = dict(sedan=SEDAN, hatch=HATCH, suv=SUV, pickup=PICKUP, sport=SPORT, muscle=MUSCLE, van=VAN, taxi=dict(SEDAN, extra=taxi, rim=3), police=dict(SEDAN, extra=police, rim=3, details=[tuple(d[:3])+(dict(d[3]),) for d in SP+face(4.72, 1.86, .62, .80)]))
    only = sys.argv[3:]
    for n, c in specs.items():
        if only and n not in only: continue
        reset(); P, meta = car(c); pk.put(n, flatten(P), **meta); pk.put(n+'_lo', flatten(decimate(P, 2400)))
    for s in range(4): reset(); pk.put(f'wheel{s}', flatten(wheel(s), ao_scale=.12), r=.33)
    if not only: concept(glb, pk)
    pk.save(out)
