"""Street furniture, vegetation, harbour kit and weapons - all original, generated.
usage: build_props.py <out base> <texture out dir>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from PIL import Image, ImageDraw, ImageFilter
V = Vector; pk = Pack(); out, tex = sys.argv[1:3]; rnd = random.Random(7)
mat('steel', (.10,.115,.12), .45, .7); mat('galv', (.42,.44,.45), .5, .6); mat('green', (.035,.10,.07), .5, .2); mat('hyd', (.62,.09,.03), .45, .1); mat('wood', (.24,.13,.07), .75)
mat('woodd', (.10,.06,.035), .85); mat('conc', (.42,.41,.39), .9); mat('white2', (.72,.72,.70), .6); mat('yellow', (.75,.45,.03), .5, .1); mat('glow', (1,.9,.72), .4, 0, 'lampglow'); mat('bark', (.115,.085,.062), .95)
mat('palmbark', (.24,.19,.14), .95); mat('gun', (.028,.03,.033), .38, .8); mat('grip', (.03,.028,.026), .85); mat('skinw', (.45,.28,.14), .5); mat('red2', (.55,.03,.02), .45); mat('bluep', (.03,.12,.35), .45, .1); mat('canvas', (.5,.1,.06), .9)
mat('paper', (.6,.55,.42), .9); mat('orange', (.85,.22,.02), .55); mat('cont', (1,1,1), .62, .25, 'paint'); mat('contd', (.75,.75,.75), .75, .2, 'paint'); mat('glassp', (.07,.09,.1), .06); mat('lens', (.03,.03,.03), .3)
def put(n, P, **k): pk.put(n, flatten(P, **k.pop('fl', {})), **k); reset()
reset()
# street lamp (arm toward +x)
P = Part(); P.cyl((0,0,.25), .14, .5, 'steel', 12, r2=.11); P.tube([(0,0,.4),(0,0,6.6),(.1,0,7.2),(.5,0,7.6),(1.1,0,7.75),(2.0,0,7.8)], [.085,.065,.06,.055,.05,.045], 'steel', 8)
P.box((2.25,0,7.8), (.8,.26,.09), 'steel', .03); P.box((2.28,0,7.75), (.6,.18,.02), 'glow'); put('lamp', P)
# promenade lamp
P = Part(); P.cyl((0,0,.3), .16, .6, 'green', 12, r2=.09); P.tube([(0,0,.5),(0,0,3.2)], .055, 'green', 8); P.cyl((0,0,3.25), .16, .08, 'green', 12); P.ball((0,0,3.52), .23, 'glow', 14); P.cyl((0,0,3.78), .12, .1, 'green', 12, r2=.02); put('plamp', P)
# traffic signal: pole + mast arm to +x ; lenses are separate instanced quads
P = Part(); P.cyl((0,0,.2), .17, .4, 'steel', 12); P.tube([(0,0,.3),(0,0,5.9)], .09, 'steel', 8); P.tube([(0,0,5.6),(2.5,0,5.85),(4.6,0,5.9)], [.07,.055,.045], 'steel', 8)
for x, z in ((4.4, 5.45), (0, 3.3)):
    P.box((x, .16 if x == 0 else 0, z), (.34,.24,1.02), 'black', .04)
    for k in range(3): P.cyl((x, (.16 if x == 0 else 0)+.17, z+.31-k*.31), .125, .14, 'black', 12, 'y')
put('signal', P)
P = Part(); P.cyl((0,0,.32), .13, .64, 'hyd', 14); P.ball((0,0,.66), .135, 'hyd', 14, (1,1,.8)); P.cyl((0,0,.79), .035, .06, 'galv', 6); P.cyl((0,0,.03), .18, .06, 'hyd', 14); P.cyl((0,0,.46), .06, .38, 'galv', 10, 'x'); P.cyl((0,-.14,.46), .075, .12, 'galv', 10, 'y'); put('hydrant', P)
P = Part()
for s in (-.75, .75): P.box((s, 0, .22), (.06,.46,.44), 'steel', .01); P.box((s, .24, .62), (.05,.06,.5), 'steel', .01)
for i in range(4): P.box((0, -.18+i*.115, .46), (1.8,.09,.035), 'wood', .008)
for i in range(3): P.box((0, .25+i*.012, .58+i*.125), (1.8,.03,.09), 'wood', .008)
put('bench', P)
P = Part(); P.cyl((0,0,.45), .27, .86, 'green', 16, r2=.3); P.cyl((0,0,.9), .32, .06, 'steel', 16); P.cyl((0,0,.95), .2, .06, 'black', 14)
put('bin', P)
P = Part(); P.box((0,0,.62), (.5,.45,.95), 'bluep', .03); P.cyl((0,0,1.08), .235, .5, 'bluep', 16, 'x'); P.box((0,-.235,.98), (.34,.02,.06), 'black')
for a in (-.2,.2):
    for b in (-.17,.17): P.box((a,b,.08), (.05,.05,.16), 'steel')
put('mailbox', P)
P = Part(); P.box((0,0,.55), (.5,.42,.8), 'red2', .02); P.box((0,-.215,.68), (.38,.01,.4), 'glassp'); P.box((0,0,.08), (.44,.36,.14), 'black'); put('newsbox', P)
P = Part(); P.box((0,0,.72), (1.9,1.1,1.15), 'green', .03); P.box((0,.0,1.33), (1.94,1.16,.07), 'black', .02); [P.cyl((a,b,.08), .08,.06,'black',10,'x') for a in (-.8,.8) for b in (-.42,.42)]; [P.box((x,-.57,.7), (.06,.04,1.0), 'green') for x in (-.7,-.35,0,.35,.7)]; put('dumpster', P)
P = Part(); [P.box((s*1.6,0.7,1.25), (.07,.07,2.5), 'steel') for s in (-1,1)]; [P.box((s*1.6,-.6,1.25), (.07,.07,2.5), 'steel') for s in (-1,1)]; P.box((0,.05,2.55), (3.6,1.7,.1), 'steel', .02); P.box((0,.72,1.3), (3.1,.02,1.9), 'glassp'); P.box((-1.6,.05,1.3), (.02,1.2,1.9), 'glassp'); P.box((0,.45,.48), (2.4,.36,.05), 'wood', .01); [P.box((x,.45,.24), (.05,.3,.46), 'steel') for x in (-1,1)]; P.box((1.62,.05,1.3), (.1,1.2,1.75), 'glow'); put('busstop', P)
P = Part(); P.box((0,0,.45), (1.5,1.0,.9), 'white2', .03); P.cyl((0,0,.93), .4, .06, 'black', 18); [P.box((0,-.505,.2+i*.1), (1.3,.02,.05), 'galv') for i in range(7)]; put('ac', P)
P = Part()
for a in (-1,1):
    for b in (-1,1): P.tube([(a*1.0,b*1.0,0),(a*.85,b*.85,2.4)], .06, 'steel', 6)
P.cyl((0,0,2.45), 1.35, .1, 'woodd', 18); P.cyl((0,0,3.75), 1.25, 2.5, 'wood', 22, smooth=False); [P.cyl((0,0,2.8+i*.65), 1.27, .05, 'steel', 22) for i in range(4)]; P.cyl((0,0,5.4), 1.4, .8, 'woodd', 22, r2=.05); put('watertank', P)
P = Part(); P.tube([(0,0,0),(0,0,7)], .05, 'galv', 6); [P.tube([(-1+i*.12,0,4+i*.7),(1-i*.12,0,4+i*.7)], .02, 'galv', 5) for i in range(5)]; put('antenna', P)
# shipping container 6.06 x 2.44 x 2.59, corrugated
P = Part(); L, W, H = 6.06, 2.44, 2.59
P.box((0,0,H/2+.02), (L-.16,W-.16,H-.14), 'contd')
for i in range(20): P.box((-L/2+.12+(i+.5)*(L-.24)/20, 0, H-.045), ((L-.24)/20*.6,W-.14,.07), 'cont')
n = 24
for s in (-1,1):
    for i in range(n): P.box((-L/2+.2+(i+.5)*(L-.4)/n, s*(W/2-.05), H/2), ((L-.4)/n*.55,.07,H-.26), 'cont')
for i in range(9): P.box((-L/2+.05, -W/2+.2+(i+.5)*(W-.4)/9, H/2), (.07,(W-.4)/9*.55,H-.26), 'cont')
for a in (-1,1):
    for b in (-1,1): P.box((a*(L/2-.06),b*(W/2-.06),H/2), (.12,.12,H), 'contd'); P.box((0,b*(W/2-.05),.07 if a<0 else H-.07), (L,.1,.14), 'contd')
    P.box((a*(L/2-.05),0,H-.07), (.1,W,.14), 'contd'); P.box((a*(L/2-.05),0,.07), (.1,W,.14), 'contd')
for y in (-.75,-.3,.3,.75): P.cyl((L/2+.01,y,H/2), .02, H-.2, 'galv', 6)
put('container', P)
# ship-to-shore crane (boom along +x over the water)
P = Part()
for a in (-8,8):
    for b in (-7,7): P.box((a,b,14), (1.1,1.1,28), 'orange', .05); P.box((a,b,.6), (2.4,1.5,1.2), 'black', .1)
    P.box((a,0,9), (.9,14,1.1), 'orange'); P.box((a,0,27.5), (1,15,1.3), 'orange'); 
    for s in (-1, 1): P.tube([(a,-7*s,1),(a,7*s,9)], .22, 'orange', 6)
for b in (-3,3): P.box((13,b,29), (70,.9,1.6), 'orange'); P.tube([(-8,b,30),(0,b*.3,45),(44,b,30)], .16, 'steel', 6); P.tube([(8,b,28),(0,b*.3,45),(20,b,30)], .16, 'steel', 6)
[P.box((x,0,29), (.4,6,.5), 'orange') for x in range(-20,48,5)]
P.box((-14,0,31.4), (9,6,3.6), 'white2', .1); P.box((22,0,27.3), (3,3,2.6), 'white2', .1); P.box((22,-1.52,27.2), (2.4,.05,1.4), 'glassp'); [P.tube([(22+a,b,26),(22+a,b,12)], .04, 'black', 4) for a in (-1,1) for b in (-1,1)]; P.box((22,0,11.8), (2.5,6,.5), 'yellow')
put('crane', P, fl=dict(ao_scale=3))
P = Part(); P.cyl((0,0,.02), .3, .03, 'orange', 4); P.cyl((0,0,.36), .17, .68, 'orange', 14, r2=.03); P.cyl((0,0,.42), .125, .13, 'white2', 14, r2=.1); put('cone', P)
P = Part(); P.add([(-1.5,-.3,0),(1.5,-.3,0),(1.5,.3,0),(-1.5,.3,0),(-1.5,-.22,.2),(1.5,-.22,.2),(1.5,.22,.2),(-1.5,.22,.2),(-1.5,-.08,.82),(1.5,-.08,.82),(1.5,.08,.82),(-1.5,.08,.82)], [[0,1,5,4],[4,5,9,8],[2,3,7,6],[6,7,11,10],[8,9,10,11],[1,2,6,5],[5,6,10,9],[3,0,4,7],[7,4,8,11]], 'conc', False); put('barrier', P)
P = Part(); [P.box((x,0,.5), (.06,.5,1.0), 'steel') for x in (-1.1,1.1)]; P.box((0,0,.95), (2.5,.05,.28), 'white2'); [P.box((-1+i*.5,-.03,.95), (.25,.02,.28), 'orange') for i in range(5)]; P.box((0,0,.5), (2.5,.05,.2), 'orange'); put('roadblock', P)
P = Part(); P.cyl((0,0,.37), .03, .7, 'steel', 8); P.cyl((0,0,.73), .38, .03, 'white2', 18); P.cyl((0,0,.02), .22, .03, 'steel', 14); P.cyl((0,0,1.5), .02, 1.7, 'galv', 6); P.cyl((0,0,2.35), 1.25, .42, 'canvas', 8, r2=.04, smooth=False)
for a in (0, 2.1, 4.2): x, y = math.cos(a)*.75, math.sin(a)*.75; P.cyl((x,y,.45), .2, .04, 'wood', 12); [P.tube([(x+math.cos(k)*.15,y+math.sin(k)*.15,0),(x+math.cos(k)*.1,y+math.sin(k)*.1,.45)], .012, 'steel', 4) for k in (0,1.6,3.1,4.7)]
put('cafe', P)
P = Part(); P.tube([(0,0,0),(0,0,2.9)], .035, 'galv', 6); P.box((0,-.03,2.5), (.55,.02,.55), 'white2', .01); P.box((0,-.045,2.5), (.4,.01,.1), 'red2'); put('sign', P)
P = Part(); [P.tube([(x,0,0),(x,0,1.05)], .04, 'white2', 8) for x in (-1,1)]; [P.tube([(-2,0,z),(2,0,z)], .03, 'white2', 6) for z in (1.05,.72,.4)]; put('rail', P)
P = Part(); P.box((0,0,.03), (3.0,.35,.06), 'white2', .01); put('wheelstop', P)
# billboard frame (face is a separate textured quad)
P = Part(); [P.tube([(x,0.4,0),(x,.4,4)], .09, 'steel', 8) for x in (-3,0,3)]; [P.tube([(x,2,0),(x,.4,3.5)], .06, 'steel', 6) for x in (-3,3)]; P.box((0,.2,4), (8.4,.2,4.3), 'steel', .03); P.box((0,-.5,1.8), (8.4,.7,.06), 'galv'); [P.box((x,-.8,1.95), (.4,.2,.12), 'glow') for x in (-2.6,0,2.6)]; put('billboard', P)
# weapons: barrel along +x? no: along -y (three +z), grip down
def weapon(n, f): P = Part(); f(P); put(n, P, fl=dict(ao_scale=.1))
weapon('w_pistol', lambda P: [P.box((0,-.07,.045), (.028,.20,.034), 'gun', .004), P.box((0,-.055,.018), (.024,.15,.022), 'gun', .003), P.box((0,.0,-.045), (.026,.045,.11), 'grip', .006, Matrix.Rotation(.2,4,'X')), P.tube([(0,-.045,.008),(0,-.055,-.022),(0,-.02,-.026)], .003, 'gun', 5), P.cyl((0,-.172,.047), .006, .01, 'black', 8, 'y')])
weapon('w_smg', lambda P: [P.box((0,-.08,.05), (.04,.34,.06), 'gun', .006), P.cyl((0,-.30,.05), .012, .12, 'gun', 10, 'y'), P.box((0,.0,-.04), (.03,.05,.12), 'grip', .006, Matrix.Rotation(.2,4,'X')), P.box((0,-.13,-.06), (.024,.05,.19), 'gun', .004, Matrix.Rotation(-.12,4,'X')), P.tube([(0,.09,.06),(0,.25,.06),(0,.26,-.02)], .008, 'gun', 6), P.box((0,-.08,.09), (.012,.2,.014), 'gun')])
weapon('w_shotgun', lambda P: [P.cyl((0,-.42,.06), .014, .56, 'gun', 10, 'y'), P.cyl((0,-.36,.03), .013, .44, 'gun', 10, 'y'), P.box((0,-.05,.045), (.036,.22,.06), 'gun', .008), P.box((0,-.36,.03), (.042,.17,.042), 'woodd', .012), P.box((0,.2,.0), (.032,.3,.07), 'woodd', .012, Matrix.Rotation(-.18,4,'X')), P.box((0,.03,-.01), (.03,.06,.07), 'woodd', .008)])
weapon('w_rifle', lambda P: [P.box((0,-.08,.05), (.04,.36,.07), 'gun', .006), P.cyl((0,-.44,.055), .010, .36, 'gun', 10, 'y'), P.box((0,-.34,.05), (.042,.2,.05), 'grip', .01), P.box((0,.02,-.04), (.03,.045,.11), 'grip', .006, Matrix.Rotation(.25,4,'X')), P.box((0,-.1,-.06), (.024,.06,.17), 'gun', .004, Matrix.Rotation(-.2,4,'X')), P.box((0,.22,.03), (.03,.24,.08), 'grip', .012), P.cyl((0,-.06,.115), .018, .16, 'gun', 10, 'y')])
weapon('w_bat', lambda P: [P.tube([(0,.08,0),(0,-.15,0),(0,-.45,0),(0,-.72,0),(0,-.76,0)], [.014,.013,.022,.033,.026], 'skinw', 12), P.tube([(0,.09,0),(0,-.12,0)], .017, 'grip', 10), P.ball((0,.085,0), .022, 'skinw', 8)])
# mission/pickup props
P = Part(); P.box((0,0,.2), (.55,.18,.38), 'woodd', .02); P.box((0,-.095,.3), (.12,.01,.04), 'chrome'); P.tube([(-.1,0,.39),(-.09,0,.45),(.09,0,.45),(.1,0,.39)], .012, 'black', 6); put('case', P)
P = Part(); P.box((0,0,.25), (.7,.5,.5), 'paper', .01); P.box((0,0,.505), (.09,.5,.01), 'yellow'); put('crate', P)
P = Part(); P.box((0,0,.12), (.36,.14,.24), 'white2', .02); P.box((0,-.075,.12), (.14,.01,.045), 'red2'); P.box((0,-.075,.12), (.045,.01,.14), 'red2'); put('medkit', P)
# sailboat, beach umbrella
P = Part(); hull = [(-3.4,0,.9)]; 
secs = [(-3.2,.05,.0,1.0),(-2.2,.7,-.3,.92),(-.5,1.15,-.45,.85),(1.4,1.15,-.4,.85),(2.8,.9,-.15,.9)]
vs = []; 
for y, w, b, t in secs: vs += [(-w,y,t),(-w*.8,y,(t+b)/2),(0,y,b),(w*.8,y,(t+b)/2),(w,y,t)]
fs = [[i*5+j,(i+1)*5+j,(i+1)*5+j+1,i*5+j+1] for i in range(4) for j in range(4)] + [[20,21,22,23,24][::-1]] + [[i*5,i*5+4,(i+1)*5+4,(i+1)*5] for i in range(4)]
P.add(vs, fs, 'white2'); P.box((0,.4,1.15), (1.3,2.2,.55), 'white2', .12); P.box((0,.4,1.2), (1.34,1.7,.2), 'glassp', .03); P.tube([(0,-.8,.9),(0,-.8,9.5)], .06, 'galv', 8); P.tube([(0,-.75,1.9),(0,2.6,1.85)], .05, 'galv', 6); P.tube([(0,-.72,2.05),(0,2.5,2.0)], .13, 'bluep', 8); put('boat', P)
P = Part(); P.tube([(0,0,0),(0,.25,2.2)], .025, 'white2', 6); P.cyl((0,.25,2.2), 1.35, .5, 'canvas', 10, r2=.04, smooth=False); P.box((.9,.1,.28), (.6,1.7,.05), 'white2', .01); P.box((.9,.75,.5), (.6,.05,.5), 'white2', .01, Matrix.Rotation(-.5,4,'X')); put('umbrella', P)
# ---- vegetation. trunk kits plus leaf-card kits with uv
def cards(cs, uvq=None):
    pos, nrm, uv, idx, rgb, mt = [], [], [], [], [], []
    for c, u, v, n, sh, q in cs:
        k = len(pos)
        for a, b in ((-1,-1),(1,-1),(1,1),(-1,1)):
            p = c + u*a + v*b; pos.append((p.x, p.z, -p.y)); m = n(p) if callable(n) else n; nrm.append((m.x, m.z, -m.y)); uv.append((q[0]+(a+1)/2*q[2], q[1]+(b+1)/2*q[3])); rgb.append((sh, sh, sh)); mt.append((.8, 0, 10, 1))
        idx += [(k,k+1,k+2),(k,k+2,k+3)]
    return dict(pos=np.array(pos), nrm=np.array(nrm), uv=np.array(uv), idx=np.array(idx), rgb=np.array(rgb), mat=np.array(mt, 'f4'))
def tree(name, seed, H, spread, blobs):
    r = random.Random(seed); P = Part(); tips = []
    def branch(p, d, l, rad, lv):
        pts = [p]; n = 5
        for i in range(n): d = (d + V((r.uniform(-.2,.2), r.uniform(-.2,.2), .06))).normalized(); pts.append(pts[-1] + d*l/n)
        P.tube(pts, [rad*(1-.5*i/n) for i in range(n+1)], 'bark', 8 if lv == 0 else 5)
        if lv >= 2: tips.append(pts[-1]); tips.append(pts[3]); return
        for k in range(5 if lv == 0 else 3):
            a = k*2.4 + r.uniform(0, 1); o = V((math.cos(a), math.sin(a), r.uniform(.35, .9))).normalized(); st = pts[-1 - (k % 3 if lv else k % 2)]
            branch(st, (o*spread + d*.5).normalized(), l*r.uniform(.5, .68), rad*.5, lv+1)
    branch(V((0,0,0)), V((0,0,1)), H*.42, H*.022, 0)
    cen = sum(tips, V((0,0,0)))/len(tips); cs = []
    ext = max((t-cen).length for t in tips)
    for t in tips:
        for k in range(blobs):
            c = t + V((r.gauss(0,.45), r.gauss(0,.45), r.gauss(0,.35))); u = V((r.gauss(0,1), r.gauss(0,1), r.gauss(0,.6))).normalized(); w = u.cross(V((r.gauss(0,1), r.gauss(0,1), r.gauss(0,1)))).normalized(); s = r.uniform(.55, .95)
            sh = .45 + .55*min(1, max(0, (c-cen).length/ext*.7 + (c.z-cen.z)/ext*.4 + .2))
            cs.append((c, u*s, w*s, lambda p, cen=cen: ((p-cen)*V((1,1,1)) + V((0,0,.6))).normalized(), sh*r.uniform(.85, 1.1), (0, 0, 1, 1)))
    put(name, P); pk.put(name+'_leaves', cards(cs))
tree('tree_a', 3, 8.5, .95, 9); tree('tree_b', 11, 6.5, .75, 8)
def palm(name, seed, H):
    r = random.Random(seed); P = Part(); pts = [V((math.sin(i/9*1.2)*.9, 0, i/9*H)) for i in range(10)]; P.tube(pts, [.24-.1*i/9 for i in range(10)], 'palmbark', 9)
    [P.cyl(pts[0].lerp(pts[-1], 0)+V((0,0,0)) if i < 0 else V((math.sin(i/22*1.2)*.9, 0, i/22*H)), .235-.1*i/22, .06, 'palmbark', 9, r2=.26-.1*i/22) for i in range(1, 22)]
    top = pts[-1]; cs = []
    for k in range(22):
        a = k*2.399; el = .95 - k/22*1.5; d = V((math.cos(a), math.sin(a), 0)); p = top.copy(); side = d.cross(V((0,0,1))); L = r.uniform(2.6, 3.3); ang = el
        for s in range(5):
            dirv = d*math.cos(ang) + V((0,0,1))*math.sin(ang); q = p + dirv*L/5; up = side.cross(dirv); up = up if up.z > 0 else -up
            cs.append(((p+q)/2, side*.55, (q-p)/2, (up+V((0,0,.4))).normalized(), .6+.4*(1-k/22), (0, s/5, 1, 1/5))); p = q; ang -= .36
    put(name, P); pk.put(name+'_leaves', cards(cs))
palm('palm', 5, 8.6)
# hedge/bush
r = random.Random(4); cs = []
for i in range(70):
    c = V((r.uniform(-.9,.9), r.uniform(-.32,.32), r.uniform(.15,.85))); u = V((r.gauss(0,1), r.gauss(0,1), r.gauss(0,.5))).normalized(); w = u.cross(V((r.gauss(0,1), r.gauss(0,1), 1))).normalized(); cs.append((c, u*.32, w*.32, V((c.x*.4, c.y*2, .5+c.z)).normalized(), .45+.6*c.z, (0,0,1,1)))
pk.put('bush', cards(cs)); pk.save(out)
# ---- leaf textures
def leafcluster(path, n=95, S=512):
    r = random.Random(2); im = Image.new('RGBA', (S, S), (50, 72, 26, 0)); 
    for i in range(n):
        k = r.random(); a = r.uniform(0, 2*math.pi); rr = S*.40*math.sqrt(r.random()); x, y = S/2+math.cos(a)*rr, S/2+math.sin(a)*rr; L = r.uniform(38, 62); W = L*.38; an = r.uniform(0, 2*math.pi)
        t = Image.new('RGBA', (140, 140), (0,0,0,0)); d = ImageDraw.Draw(t); b = .45+.55*i/n; col = tuple(int(c*b) for c in (r.randint(78,120), r.randint(118,150), r.randint(38,58)))
        pts = [(70+math.cos(q)*W*(1-.35*math.cos(q)**2)*.5*(1.0), 70+math.sin(q)*L*.5) for q in [j*math.pi/14 for j in range(28)]]; d.polygon(pts, fill=col+(255,)); d.line([(70,70-L*.48),(70,70+L*.55)], fill=tuple(min(255,int(c*1.3)) for c in col)+(255,), width=2)
        t = t.rotate(math.degrees(an), Image.BICUBIC); im.alpha_composite(t, (max(0,min(S-140,int(x-70))), max(0,min(S-140,int(y-70)))))
    im.save(path, quality=88, exact=True)
leafcluster(tex + '/leaf.webp')
S = 512; im = Image.new('RGBA', (S//2, S), (58, 80, 34, 0)); d = ImageDraw.Draw(im)
for i in range(70):
    t = i/70; y = S*(1-t); w = S*.24*math.sin(math.pi*min(1, .12+t*.9))**.7
    for s in (-1, 1): c = rnd.uniform(.7, 1.1); d.polygon([(S/4, y), (S/4+s*w, y-46-rnd.uniform(0,16)), (S/4+s*2, y-9)], fill=(int(82*c), int(112*c), int(42*c), 255))
d.line([(S/4, S), (S/4, 0)], fill=(130, 128, 70, 255), width=5); im.save(tex + '/palm.webp', quality=88, exact=True)
