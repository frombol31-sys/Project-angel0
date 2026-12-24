"""Original tileable PBR surfaces. Each layer -> <name>_c.webp (rgb albedo) and <name>_n.webp (normal xy, roughness in b).
usage: build_textures.py <out dir>"""
import sys, numpy as np
from PIL import Image
out = sys.argv[1]; N = 512; rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:N, 0:N]
fx = np.fft.fftfreq(N)[:, None]; fy = np.fft.fftfreq(N)[None, :]; F = np.sqrt(fx**2 + fy**2); F[0, 0] = 1
def noise(beta=1.6, lo=0, hi=1, seed=None):
    r = np.random.default_rng(seed) if seed else rng; f = np.where((F*N >= lo) & (F <= hi), F**-beta, 0); f[0, 0] = 0
    n = np.real(np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N)))*f)); n -= n.mean(); return n/(np.abs(n).max()+1e-9)
def blur(a, s): return np.real(np.fft.ifft2(np.fft.fft2(a)*np.exp(-2*(np.pi*F*s)**2*(F != 1))))
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def save(name, col, h, rough, strength):
    col = np.clip(col, 0, 1); dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*strength; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*strength; l = np.sqrt(dx**2+dy**2+1)
    n = np.stack([-dx/l*.5+.5, dy/l*.5+.5, np.clip(rough, 0, 1)*np.ones_like(h)], -1)
    Image.fromarray((col*255).astype('u1')).save(f'{out}/{name}_c.webp', quality=88, method=6); Image.fromarray((n*255).astype('u1')).save(f'{out}/{name}_n.webp', quality=90, method=6)
mix = lambda a, b, t: np.array(a)*(1-t[..., None]) + np.array(b)*t[..., None]
def bricks(rows, cols, mortar, offset=.5, jitter=1., bev=1.5):
    rh, cw = N/rows, N/cols; r = (yy//rh).astype(int); sh = (r % 2)*offset*cw; x = (xx+sh) % N; c = (x//cw).astype(int); ly = yy % rh; lx = x % cw
    d = np.minimum(np.minimum(lx, cw-lx), np.minimum(ly, rh-ly)); ids = np.random.default_rng(rows*31+cols).random((rows, cols, 3))[r, c]; return ss(mortar, mortar+bev, d), ids
def brick(name, a, b, mort, seed):
    m, i = bricks(32, 11, .9); g = noise(.8, 4, .5, seed); g2 = noise(1.9, 1, .1, seed+1); t = np.clip(i[..., 0]*.9+g*.35, 0, 1); c = mix(a, b, t)*(0.82+.3*i[..., 1:2]) * (1+.18*g[..., None]) * (1+.16*g2[..., None]); dark = (i[..., 2] > .9)*m; c = c*(1-.45*dark[..., None])
    mc = np.array(mort)*(1+.15*g[..., None]); c = mc*(1-m[..., None]) + c*m[..., None]; save(name, c, m*1.0+g*.25+i[..., 1]*.3*m, .82+.1*g, 1.6)
brick('brick', (.40, .16, .10), (.56, .27, .17), (.42, .39, .35), 11); brick('brick2', (.23, .10, .085), (.36, .17, .13), (.26, .25, .24), 21)
# limestone ashlar
m, i = bricks(6, 4, 1.2, .5, bev=2.5); g = noise(1.2, 3, .5, 31); g2 = noise(2, 1, .08, 32); c = mix((.56, .51, .43), (.68, .63, .54), i[..., 0])*(1+.13*g[..., None]+.12*g2[..., None]); c *= (.62+.38*m)[..., None]; save('stone', c, m*1.6+g*.5, .78+.1*g, 1.3)
# concrete panels with form-tie holes, streaks
g = noise(1.5, 2, .5, 41); g2 = noise(2.2, 1, .06, 42); st = noise(1.4, 3, .5, 43); st = blur(np.repeat(st[:1], N, 0), 2); c = np.array((.50, .49, .47))*(1+.10*g[..., None]+.13*g2[..., None]+.07*st[..., None]); seam = np.minimum(np.minimum(xx % 256, 256-xx % 256), np.minimum(yy % 256, 256-yy % 256)); sm = ss(.8, 2.4, seam); hx, hy = (xx % 128)-64, (yy % 256)-64; hole = ss(4, 6, np.hypot(hx, hy)); pores = ss(.55, .75, noise(.3, 20, .5, 44)); c *= (.55+.45*sm*hole)[..., None]*(1-.25*pores)[..., None]; save('concrete', c, sm*hole*1.4+g*.4-pores*.5, .8+.08*g, 1.4)
g = noise(.9, 8, .5, 51); g2 = noise(2.1, 1, .05, 52); c = np.array((.80, .78, .74))*(1+.05*g[..., None]+.07*g2[..., None]); save('stucco', c, g*1.1, .9, 1.6)
rib = np.abs(((xx/N*20) % 1)-.5)*2; prof = ss(.3, .55, rib); g = noise(1.8, 2, .5, 61); rust = ss(.35, .8, noise(1.7, 2, .2, 62)); jo = ss(1, 3, np.minimum(yy % 256, 256-yy % 256)); c = mix((.52, .54, .55), (.33, .20, .12), rust*.55)*(1+.1*g[..., None])*(.72+.28*prof[..., None])*(.8+.2*jo[..., None]); save('metal', c, prof*5+jo, .5+.35*rust, 1.1)
# asphalt: aggregate, patches, cracks
g = noise(.15, 40, .5, 71); g1 = noise(1.0, 6, .3, 72); g2 = noise(2.1, 1, .05, 73); cr = np.abs(noise(1.75, 2, .5, 74)); crack = 1-ss(.004, .013, cr); crack *= ss(-.1, .35, noise(2.2, 1, .03, 75)); ag = ss(.25, .7, g); c = np.array((.118, .118, .122))*(1+.45*g[..., None]+.12*g1[..., None]+.22*g2[..., None])+ag[..., None]*.075; c *= (1-.6*crack)[..., None]; save('asphalt', c, g*1.1-crack*2, .86-.12*ag, 1.0)
# sidewalk pavers 4x4 large slabs, gum stains
m, i = bricks(4, 4, 1.4, 0, bev=2.2); g = noise(.8, 8, .5, 81); g2 = noise(2, 1, .07, 82); c = mix((.40, .39, .37), (.48, .47, .44), i[..., 0])*(1+.13*g[..., None]+.15*g2[..., None])*(.5+.5*m)[..., None]; r = np.random.default_rng(8)
for _ in range(34): x, y, q = r.random(3); d = np.hypot((xx-x*N+N/2) % N-N/2, (yy-y*N+N/2) % N-N/2); c *= (1-.3*(1-ss(2, 5+q*4, d)))[..., None]
save('pavers', c, m*1.6+g*.3, .82+.08*g, 1.3)
g = noise(.35, 20, .5, 91); g2 = noise(1.9, 2, .1, 92); g3 = noise(.9, 10, .5, 93); c = mix((.085, .135, .04), (.20, .25, .085), np.clip(.5+g*.6+g2*.4, 0, 1))*(1+.25*g3[..., None]); save('grass', c, g*2, .95, 1.5)
g = noise(.2, 40, .5, 101); g2 = noise(1.8, 3, .1, 102); rip = np.sin((yy+18*g2)*2*np.pi/32)*.5; c = np.array((.62, .53, .39))*(1+.10*g[..., None]+.10*g2[..., None]+.03*rip[..., None]); save('sand', c, g*.5+rip*.7+g2, .95, 1.2)
g = noise(.1, 60, .5, 111); g2 = noise(2, 1, .06, 112); c = np.array((.30, .29, .28))*(1+.5*g[..., None]+.2*g2[..., None]); save('gravel', c, g*1.5, .95, 1.4)
pl = 8; ph = N/pl; ly = yy % ph; m = ss(1, 2.5, np.minimum(ly, ph-ly)); idx = (yy//ph).astype(int); pid = np.random.default_rng(3).random((pl, 2))[idx]; grain = noise(1.1, 2, .5, 121); gr = blur(np.roll(grain, 0, 1), .5); st = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N)))*np.exp(-(fy*N/3)**2)*np.where(F > .01, F**-.6, 0))); st /= np.abs(st).max(); c = mix((.27, .20, .14), (.40, .32, .24), pid[..., 0])*(1+.35*st[..., None]+.08*gr[..., None])*(.35+.65*m)[..., None]; save('planks', c, m*2+st, .82, 1.4)
m, i = bricks(8, 8, .9, 0, bev=1.6); g = noise(1.4, 4, .5, 131); chk = ((xx//64+yy//64) % 2); c = mix((.52, .48, .43), (.36, .33, .31), chk*1.)*(1+.12*g[..., None])*(.88+.2*i[..., :1])*(.6+.4*m)[..., None]; save('plaza', c, m+g*.2, .42+.1*g, .9)
