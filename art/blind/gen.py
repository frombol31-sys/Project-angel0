"""Раскадровка «10 правил, если все ослепли, а ты нет».
Плоская векторная рисовка: SVG 1920x1080 -> PNG (render.js).
Запуск: python3 art/blind/gen.py
"""
import math
import os
import random

random.seed(11)
OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080
FAM = "font-family=\"Montserrat, Inter, 'Arial Black', Arial, sans-serif\""
FONT = FAM + ' font-weight="900"'


# ---------------------------------------------------------------- utils

def shade(c, f):
    c = c.lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))


def rect(x, y, w, h, fill, rx=0, extra=''):
    return f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{rx}" fill="{fill}" {extra}/>'


DEFS = '''<defs>
<radialGradient id="vig" cx="50%" cy="50%" r="75%">
 <stop offset="45%" stop-color="#000" stop-opacity="0"/>
 <stop offset="100%" stop-color="#000" stop-opacity="0.8"/></radialGradient>
<radialGradient id="glow" cx="50%" cy="50%" r="50%">
 <stop offset="0" stop-color="#ffd27a" stop-opacity="0.55"/>
 <stop offset="1" stop-color="#ffd27a" stop-opacity="0"/></radialGradient>
<radialGradient id="greenglow" cx="50%" cy="50%" r="50%">
 <stop offset="0" stop-color="#7dffb0" stop-opacity="0.75"/>
 <stop offset="1" stop-color="#7dffb0" stop-opacity="0"/></radialGradient>
<linearGradient id="greensky" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#062014"/><stop offset="0.6" stop-color="#1f7a4a"/><stop offset="1" stop-color="#9dffc6"/></linearGradient>
<linearGradient id="night" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#0b1630"/><stop offset="1" stop-color="#1d2f52"/></linearGradient>
<linearGradient id="grey" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#8f979c"/><stop offset="1" stop-color="#c7c3b6"/></linearGradient>
<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#1c2340"/><stop offset="1" stop-color="#b0604a"/></linearGradient>
<linearGradient id="dawn" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#2b3a66"/><stop offset="0.55" stop-color="#c97a6a"/><stop offset="1" stop-color="#f2c27e"/></linearGradient>
<filter id="blur"><feGaussianBlur stdDeviation="16"/></filter>
<filter id="blur2"><feGaussianBlur stdDeviation="5"/></filter>
<filter id="shadow" x="-20%" y="-20%" width="140%" height="170%"><feDropShadow dx="0" dy="6" stdDeviation="6" flood-opacity="0.4"/></filter>
</defs>'''


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}\n{body}\n</svg>'


def finish(dim=0.22, tint='#140c1c'):
    return rect(0, 0, W, H, tint, extra=f'opacity="{dim}"') + rect(0, 0, W, H, 'url(#vig)')


SHOW = {'hud': True, 'badge': True, 'sub': True}  # для видео-кадров часть подписей отключается


def hud(day, place):
    if not SHOW['hud']:
        return ''
    return (f'<g {FONT} text-anchor="end"><text x="1840" y="80" font-size="40" fill="#fff">{day}</text>'
            f'<text x="1840" y="122" font-size="28" fill="#e9a23b">{place}</text></g>')


def badge(n):
    if not SHOW['badge']:
        return ''
    return (f'<g transform="translate(100 150) rotate(-3)" filter="url(#shadow)">'
            f'<rect x="0" y="-52" width="420" height="76" rx="10" fill="#e8463c"/>'
            f'<text x="210" y="0" {FONT} font-size="40" fill="#fff" text-anchor="middle">ПРАВИЛО №{n}</text></g>'
            f'<text x="550" y="148" {FONT} font-size="30" fill="#fff">{n}/10</text>')


def sub(text):
    if not SHOW['sub']:
        return ''
    return (f'<rect x="0" y="930" width="1920" height="110" fill="#000" opacity="0.45"/>'
            f'<text x="960" y="1000" {FAM} font-weight="700" font-size="44" fill="#fff" text-anchor="middle">{text}</text>')


# ---------------------------------------------------------------- characters

SH_L, SH_R = (-68, -415), (68, -415)

# ---- анимация (для видео): время кадра внутри шота, флаги шота, кто говорит
ANIM = False
NOW = 0.0
FLAGS = {}
TALK = set()
HIDE_PEOPLE = False


def arm(p, spec, color, skin):
    px, py = p
    if isinstance(spec, (int, float)):
        ang, L = spec, 200
    else:
        dx, dy = spec[0] - px, spec[1] - py
        L = max(50, math.hypot(dx, dy))
        ang = math.degrees(math.atan2(-dx, dy))
    return (f'<g transform="translate({px} {py}) rotate({ang:.1f})">'
            f'<rect x="-19" y="-14" width="38" height="{L + 14:.0f}" rx="19" fill="{color}"/>'
            f'<circle cx="0" cy="{L:.0f}" r="19" fill="{skin}"/></g>'), (
        px - math.sin(math.radians(ang)) * L, py + math.cos(math.radians(ang)) * L)


def head(skin, hair, hair_c, eyes, look, mouth, brows, extras, top):
    g = []
    if hair == 'hood':
        g.append(rect(-84, -98, 168, 170, top, rx=74))
    if hair == 'pony':
        g.append(f'<ellipse cx="-70" cy="30" rx="20" ry="52" fill="{hair_c}"/>')
    if hair in ('bob', 'long'):
        g.append(rect(-74, -40, 148, 120 if hair == 'bob' else 170, hair_c, rx=30))
    g.append(f'<circle cx="-62" cy="5" r="12" fill="{shade(skin, .9)}"/><circle cx="62" cy="5" r="12" fill="{shade(skin, .9)}"/>')
    g.append(f'<ellipse cx="0" cy="0" rx="62" ry="70" fill="{skin}"/>')
    if hair in ('short', 'bob', 'long'):
        g.append(f'<path d="M-66,5 Q-74,-83 0,-83 Q74,-83 66,5 L62,-13 Q50,-43 0,-40 Q-50,-43 -62,-13 Z" fill="{hair_c}"/>')
    elif hair == 'side':
        g.append(f'<path d="M-66,5 Q-74,-86 0,-87 Q74,-86 66,5 L62,-22 Q35,-52 -22,-40 Q-50,-32 -62,-10 Z" fill="{hair_c}"/>'
                 f'<path d="M-22,-40 Q-14,-62 -6,-84" stroke="{shade(hair_c, 1.8)}" stroke-width="3" fill="none"/>')
    elif hair == 'pony':
        g.append(f'<path d="M-66,5 Q-74,-83 0,-83 Q74,-83 66,5 L62,-13 Q50,-43 0,-40 Q-50,-43 -62,-13 Z" fill="{hair_c}"/>'
                 f'<circle cx="-58" cy="-30" r="10" fill="#e8463c"/>')
    elif hair == 'bun':
        g.append(f'<circle cx="0" cy="-92" r="28" fill="{hair_c}"/>'
                 f'<path d="M-66,0 Q-74,-82 0,-82 Q74,-82 66,0 L60,-20 Q40,-52 0,-50 Q-40,-52 -60,-20 Z" fill="{hair_c}"/>')
    elif hair == 'cap':
        g.append(f'<path d="M-68,-14 Q-70,-98 0,-98 Q70,-98 70,-14 Z" fill="{hair_c}"/>'
                 f'<ellipse cx="0" cy="-16" rx="84" ry="14" fill="{shade(hair_c, .75)}"/>')
    elif hair == 'bald':
        g.append(rect(-71, -28, 20, 40, hair_c, rx=9) + rect(51, -28, 20, 40, hair_c, rx=9))
        g.append(f'<path d="M-18,-48 Q0,-52 18,-48 M-14,-38 Q0,-41 14,-38" stroke="{shade(skin, .82)}" stroke-width="3" fill="none"/>')
    elif hair == 'beanie':
        g.append(f'<path d="M-68,-6 Q-72,-96 0,-96 Q72,-96 68,-6 Z" fill="{hair_c}"/>'
                 + rect(-70, -28, 140, 24, shade(hair_c, .8), rx=8) + f'<circle cx="0" cy="-98" r="14" fill="#f2ead8"/>')
    elif hair == 'hood':
        g.append(f'<path d="M-66,5 Q-74,-83 0,-83 Q74,-83 66,5 L62,-13 Q50,-43 0,-40 Q-50,-43 -62,-13 Z" fill="{hair_c}"/>')
    # eyes
    if eyes == 'shadow':
        g.append(f'<ellipse cx="0" cy="-5" rx="62" ry="45" fill="#000" opacity="0.55"/>')
    elif eyes != 'none':
        lx, ly = look
        # зрачок не выходит за белок глаза (белок r=15, зрачок r=6..8): смещение не больше 7
        _d = (lx * lx + ly * ly) ** 0.5
        if _d > 7:
            lx, ly = lx * 7 / _d, ly * 7 / _d
        for sx in (-24, 24):
            g.append(f'<circle cx="{sx}" cy="5" r="15" fill="#fff"/>')
            if eyes == 'see':
                g.append(f'<circle cx="{sx + lx}" cy="{5 + ly}" r="6" fill="#1a1412"/>')
            elif eyes == 'blind':
                g.append(f'<circle cx="{sx + lx * .5}" cy="{5 + ly * .5}" r="8" fill="#bfd3c8"/>')
            elif eyes == 'closed':
                g.append(f'<rect x="{sx - 15}" y="-10" width="30" height="16" fill="{skin}"/><path d="M{sx - 12},6 Q{sx},12 {sx + 12},6" stroke="#1a1412" stroke-width="3" fill="none"/>')
    bc = shade(hair_c if hair not in ('bald',) else '#7a6a60', .7)
    if brows == 'worried':
        g.append(f'<path d="M-44,-14 L-12,-26 M44,-14 L12,-26" stroke="{bc}" stroke-width="7" stroke-linecap="round"/>')
    elif brows == 'angry':
        g.append(f'<path d="M-44,-26 L-12,-16 M44,-26 L12,-16" stroke="{bc}" stroke-width="7" stroke-linecap="round"/>')
    elif brows == 'up':
        g.append(f'<path d="M-42,-30 L-12,-30 M42,-30 L12,-30" stroke="{bc}" stroke-width="6" stroke-linecap="round"/>')
    elif brows == 'sly':
        g.append(f'<path d="M-44,-20 L-12,-24 M44,-30 L12,-22" stroke="{bc}" stroke-width="7" stroke-linecap="round"/>')
    g.append(f'<circle cx="-42" cy="30" r="9" fill="#e58e7a" opacity="0.45"/><circle cx="42" cy="30" r="9" fill="#e58e7a" opacity="0.45"/>')
    if 'mustache' in extras:
        g.append('<path d="M-24,30 Q0,18 24,30 Q12,38 0,31 Q-12,38 -24,30 Z" fill="#d7d4cc"/>')
    m = {'line': '<path d="M-10,44 L10,44" stroke="#3a1714" stroke-width="6" stroke-linecap="round"/>',
         'o': '<ellipse cx="0" cy="44" rx="8" ry="11" fill="#3a1714"/>',
         'open': '<ellipse cx="0" cy="46" rx="14" ry="18" fill="#3a1714"/>',
         'smile': '<path d="M-16,40 Q0,54 16,40" stroke="#3a1714" stroke-width="6" fill="none" stroke-linecap="round"/>',
         'smirk': '<path d="M-12,44 Q4,50 18,36" stroke="#3a1714" stroke-width="6" fill="none" stroke-linecap="round"/>',
         'sad': '<path d="M-14,48 Q0,38 14,48" stroke="#3a1714" stroke-width="6" fill="none" stroke-linecap="round"/>',
         'none': ''}
    g.append(m[mouth])
    if 'tears' in extras:
        g.append('<path d="M-30,24 q8,18 0,28 q-8,-10 0,-28z M30,24 q8,18 0,28 q-8,-10 0,-28z" fill="#9fd3ff"/>')
    if 'maskup' in extras:
        g.append(rect(-70, -66, 140, 30, '#2b2d4a', rx=14))
    if 'sleepmask' in extras:
        g.append(rect(-70, -14, 140, 38, '#2b2d4a', rx=16))
    if 'darkglasses' in extras:
        g.append('<circle cx="-24" cy="5" r="20" fill="#111"/><circle cx="24" cy="5" r="20" fill="#111"/><rect x="-6" y="0" width="12" height="5" fill="#111"/>'
                 '<path d="M-30,-4 L-22,-8" stroke="#555" stroke-width="3"/>')
    if 'glasses' in extras:
        g.append('<g fill="none" stroke="#1a1412" stroke-width="5"><circle cx="-24" cy="5" r="20"/><circle cx="24" cy="5" r="20"/><path d="M-4,4 L4,4 M-44,2 L-60,-2 M44,2 L60,-2"/></g>')
    if 'binoculars' in extras:
        g.append(rect(-46, -18, 40, 44, '#1d1d1d', rx=8) + rect(6, -18, 40, 44, '#1d1d1d', rx=8) + rect(-8, -6, 16, 14, '#1d1d1d')
                 + '<circle cx="-26" cy="6" r="9" fill="#cfe3f2" opacity="0.5"/><circle cx="26" cy="6" r="9" fill="#cfe3f2" opacity="0.5"/>')
    if 'sweat' in extras:
        g.append('<path d="M58,-40 q12,24 0,36 q-12,-12 0,-36z" fill="#bfe3ff"/>')
    return '<g transform="translate(0 -535)">' + ''.join(g) + '</g>'


def person(x, y, s=1.0, top='#4f6b45', pants='#2e3440', skin='#e8b991', hair='short', hair_c='#4a3022',
           eyes='see', look=(0, 0), arms=(10, -10), mouth='line', brows=None, extras=(), shoes='#1e1e22',
           head_only=False, opacity=1, role=None):
    if HIDE_PEOPLE:
        return ''
    g = []
    lower = []
    bob = 0.0
    hrot = 0.0
    if ANIM:
        t = NOW
        ph = (x * 7.31 + y * 3.17 + s * 97.0) % 6.283
        bob = 4 * math.sin(2 * math.pi * t / 3.3 + ph)
        hrot = 2.2 * math.sin(1.1 * t + ph)
        if eyes in ('see', 'blind') and ((t + ph * 0.6) % 3.9) < 0.13:
            eyes = 'closed'
        if eyes == 'blind':
            look = (look[0] + 6 * math.sin(0.8 * t + ph), look[1] + 2 * math.sin(0.5 * t + ph))
            arms = tuple(a + 10 * math.sin(1.7 * t + ph + k) if isinstance(a, (int, float)) and abs(a) > 40 else a
                         for k, a in enumerate(arms))
        elif eyes == 'see':
            look = (look[0] + 3 * math.sin(0.45 * t + ph), look[1])
        if role and role in TALK:
            mouth = 'line' if math.sin(1.4 * t + ph) > 0.55 else ['open', 'o', 'line', 'o', 'open'][int(t * 9 + ph) % 5]
    if not head_only:
        if 'backpack' in extras:
            g.append(rect(-96, -425, 192, 190, '#7a5230', rx=34))
        lower.append(rect(-50, -232, 42, 220, pants, rx=10) + rect(8, -232, 42, 220, pants, rx=10))
        lower.append(rect(-56, -22, 54, 22, shoes, rx=8) + rect(2, -22, 54, 22, shoes, rx=8))
        g.append(rect(-18, -478, 36, 60, shade(skin, .9)))
        g.append(rect(-80, -432, 160, 230, top, rx=34))
        if 'zip' in extras:
            g.append(rect(-3, -425, 6, 215, shade(top, .7)) + rect(-62, -300, 40, 8, shade(top, .75), rx=3) + rect(22, -300, 40, 8, shade(top, .75), rx=3))
        if 'buttons' in extras:
            g.append(''.join(f'<circle cx="0" cy="{yy}" r="6" fill="{shade(top, .6)}"/>' for yy in (-400, -360, -320, -280)))
            g.append(f'<path d="M-40,-432 L0,-330 L40,-432" stroke="{shade(top, .75)}" stroke-width="6" fill="none"/>')
        if 'turtleneck' in extras:
            g.append(rect(-30, -458, 60, 34, shade(top, 1.15), rx=10))
        if 'suit' in extras:
            g.append('<polygon points="-38,-432 38,-432 0,-330" fill="#f2f2ee"/>'
                     '<polygon points="-9,-430 9,-430 12,-350 0,-330 -12,-350" fill="#c0392b"/>')
        if 'apron' in extras:
            g.append(rect(-55, -400, 110, 190, '#e9e3d3', rx=10))
        if 'backpack' in extras:
            g.append(f'<path d="M-46,-430 L-50,-300 M46,-430 L50,-300" stroke="#5a3a20" stroke-width="12" stroke-linecap="round"/>')
        if 'headphones' in extras:
            g.append('<path d="M-42,-452 Q0,-405 42,-452" stroke="#222" stroke-width="9" fill="none"/>'
                     '<ellipse cx="-44" cy="-452" rx="14" ry="18" fill="#222"/><ellipse cx="44" cy="-452" rx="14" ry="18" fill="#222"/>')
        sleeve = shade(top, .88)
        a1, hl = arm(SH_L, arms[0], sleeve, skin)
        a2, hr = arm(SH_R, arms[1], sleeve, skin)
        g.append(a1 + a2)
        if 'cane' in extras:
            g.append(f'<path d="M{hr[0]:.0f},{hr[1]:.0f} L{hr[0] + 40:.0f},0" stroke="#f2f2ee" stroke-width="10" stroke-linecap="round"/>'
                     f'<path d="M{hr[0] + 32:.0f},-50 L{hr[0] + 40:.0f},0" stroke="#d23a33" stroke-width="10" stroke-linecap="round"/>')
        if 'radio' in extras:
            g.append(rect(-70, -365, 140, 90, '#7a4b2a', rx=12) + '<circle cx="-28" cy="-320" r="26" fill="#3b2a20"/>'
                     + rect(14, -345, 40, 12, '#e9c46a', rx=4) + '<path d="M50,-365 L90,-470" stroke="#2b2b2b" stroke-width="5"/>')
        if 'can' in extras:
            g.append(rect(hl[0] - 26, hl[1] - 46, 52, 56, '#a9b0b8', rx=6) + rect(hl[0] - 26, hl[1] - 30, 52, 24, '#c0392b'))
        if 'goods' in extras:
            g.append(rect(-90, -370, 180, 70, '#3d7cc0', rx=8) + rect(-70, -410, 60, 44, '#a9b0b8', rx=6)
                     + rect(0, -414, 64, 48, '#e2c35c', rx=6) + rect(-80, -340, 160, 8, '#2c5f99'))
        if 'bread' in extras:
            g.append(f'<ellipse cx="{hl[0]:.0f}" cy="{hl[1] - 20:.0f}" rx="70" ry="32" fill="#c8893f"/>'
                     f'<path d="M{hl[0] - 40:.0f},{hl[1] - 34:.0f} l14,22 M{hl[0] - 10:.0f},{hl[1] - 40:.0f} l14,24 M{hl[0] + 20:.0f},{hl[1] - 38:.0f} l14,22" stroke="#9c6428" stroke-width="5"/>')
        if 'darkglasses_hand' in extras:
            g.append(f'<g transform="translate({hr[0]:.0f} {hr[1] - 10:.0f})"><circle cx="-14" cy="0" r="14" fill="#111"/><circle cx="14" cy="0" r="14" fill="#111"/></g>')
    hd = head(skin, hair, hair_c, eyes, look, mouth, brows, extras, top)
    if hrot:
        hd = f'<g transform="rotate({hrot:.2f} 0 -470)">{hd}</g>'
    g.append(hd)
    op = f' opacity="{opacity}"' if opacity != 1 else ''
    up = ''.join(g)
    if bob:
        up = f'<g transform="translate(0 {bob:.2f})">{up}</g>'
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({s})"{op}>' + ''.join(lower) + up + '</g>'


# Персонажи
def hero(x, y, s=1, **kw):
    base = dict(top='#4f6b45', pants='#2e3440', hair='short', hair_c='#4a3022', eyes='see', extras=('zip', 'backpack'), role='hero')
    base.update(kw)
    return person(x, y, s, **base)


def petr(x, y, s=1, **kw):
    base = dict(top='#7a5a3c', pants='#3d3a36', skin='#e3b393', hair='bald', hair_c='#d5d5d0', eyes='blind',
                mouth='smile', extras=('buttons', 'mustache', 'cane'), arms=(8, -28), role='petr')
    base.update(kw)
    return person(x, y, s, **base)


def artem(x, y, s=1, **kw):
    base = dict(top='#3b3f48', pants='#22252b', skin='#e6b48c', hair='side', hair_c='#16161a', eyes='see',
                mouth='smirk', brows='sly', extras=('turtleneck', 'headphones', 'darkglasses'), role='artem')
    base.update(kw)
    return person(x, y, s, **base)


def boy(x, y, s=0.72, **kw):
    base = dict(top='#d9822b', pants='#2f3b52', hair='beanie', hair_c='#2f6db0', eyes='blind', mouth='o',
                extras=('zip',), role='boy')
    base.update(kw)
    return person(x, y, s, **base)


TOPS = ['#8a4f4f', '#4f6a8a', '#6d6a5a', '#8a7a4f', '#5a4f8a', '#3f6b6b', '#9a6b3a', '#5b5b63', '#7c3f5e']
HAIRS = [('short', '#3b2a20'), ('bob', '#6b4a2b'), ('bald', '#bdbdb5'), ('short', '#1c1c1c'), ('long', '#c79a52'),
         ('hood', '#2a2a2a'), ('bob', '#1c1c1c')]
SKINS = ['#e8b991', '#d9a07a', '#c98d64', '#efc7a4', '#b9805a']


def blind_person(x, y, s, arms=None, **kw):
    hair, hc = random.choice(HAIRS)
    a = arms or random.choice([(80, -80), (70, -95), (12, -12), (95, -60), (60, -60)])
    base = dict(top=random.choice(TOPS), pants=random.choice(['#2e3440', '#3d3a36', '#4a3f35', '#2b3a4a']),
                skin=random.choice(SKINS), hair=hair, hair_c=hc, eyes='blind',
                look=(random.randint(-8, 8), random.randint(-6, 4)), arms=a,
                mouth=random.choice(['o', 'line', 'sad', 'open']), brows='worried')
    base.update(kw)
    return person(x, y, s, **base)


# ---------------------------------------------------------------- props / backgrounds

def building(x, base, w, h, col, win='#2b3440', lit=0.15, litc='#f2c46d', cols=None):
    g = [rect(x, base - h, w, h, col)]
    cols = cols or max(2, int(w // 70))
    rows = int((h - 40) // 80)
    cw = w / cols
    for r in range(rows):
        for c in range(cols):
            wx, wy = x + c * cw + cw / 2 - 20, base - h + 30 + r * 80
            g.append(rect(wx, wy, 40, 48, litc if random.random() < lit else win))
    return ''.join(g)


def car(x, y, col, rot=0, s=1, smoke=False):
    g = [f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">',
         f'<path d="M70,-110 L110,-165 L220,-165 L260,-110 Z" fill="{shade(col, .85)}"/>',
         '<path d="M88,-112 L118,-152 L160,-152 L160,-112 Z M170,-112 L170,-152 L212,-152 L242,-112 Z" fill="#9fb4c4"/>',
         rect(0, -115, 320, 75, col, rx=22), rect(8, -98, 22, 14, '#f5e3a1', rx=4), rect(290, -98, 22, 14, '#c0392b', rx=4),
         '<circle cx="70" cy="-40" r="30" fill="#1e1e22"/><circle cx="250" cy="-40" r="30" fill="#1e1e22"/>',
         '<circle cx="70" cy="-40" r="12" fill="#777"/><circle cx="250" cy="-40" r="12" fill="#777"/></g>']
    if smoke:
        sm = []
        for i in range(6):
            d = (i * 55 + NOW * 55) % 330
            sm.append(f'<circle cx="{x + 40 + d * 0.3 + 10 * math.sin(NOW + i):.0f}" cy="{y - 140 - d:.0f}" r="{35 + d * 0.22:.0f}" '
                      f'fill="#8b8b8b" opacity="{max(0, 1 - d / 330):.2f}"/>')
        g.append('<g filter="url(#blur2)" opacity="0.6">' + ''.join(sm) + '</g>')
    return ''.join(g)


def bus(x, y, s=1):
    g = [f'<g transform="translate({x} {y}) scale({s})">', rect(0, -300, 760, 260, '#e2c35c', rx=26),
         rect(0, -110, 760, 40, '#b8952e'),
         ''.join(rect(40 + i * 120, -270, 100, 110, '#3a4a5c', rx=10) for i in range(6)),
         rect(690, -270, 60, 160, '#3a4a5c', rx=8),
         '<circle cx="150" cy="-40" r="40" fill="#1e1e22"/><circle cx="620" cy="-40" r="40" fill="#1e1e22"/>',
         '<circle cx="745" cy="-80" r="70" fill="url(#glow)"/>', rect(735, -95, 22, 22, '#fff7c9', rx=6), '</g>']
    return ''.join(g)


def street_bg(sky='url(#grey)', ground_y=760):
    g = [rect(0, 0, W, H, sky)]
    x = -40
    palette = ['#b8b2a2', '#a7a597', '#c2b9a6', '#9aa0a0']
    while x < W:
        w = random.randint(260, 420)
        h = random.randint(380, 620)
        g.append(building(x, ground_y, w, h, random.choice(palette), lit=0))
        x += w + random.randint(10, 60)
    g.append(rect(0, ground_y, W, 40, '#8d8a80'))
    g.append(rect(0, ground_y + 40, W, H - ground_y - 40, '#4a4a4e'))
    g.append(''.join(rect(i, ground_y + 170, 110, 14, '#d9d6c8') for i in range(40, W, 220)))
    return ''.join(g)


def planks(x0, y0, x1, y1, base='#8c7756', dark='#7a6547', step=58):
    g = []
    y, i = y0, 0
    while y < y1:
        g.append(rect(x0, y, x1 - x0, step, shade(base, [1, .97, 1.03][i % 3])) + rect(x0, y + step - 4, x1 - x0, 4, dark))
        y += step
        i += 1
    return ''.join(g)


def stairwell_bg():
    g = [rect(0, 0, W, H, '#cfc8b5'), rect(0, 520, W, 560, '#3f6e6a'), rect(0, 516, W, 8, '#2e524f'),
         # окно
         rect(820, 120, 280, 300, '#e9e3d3'), rect(836, 136, 248, 268, '#a9b7c4'), rect(954, 136, 12, 268, '#e9e3d3'),
         # почтовые ящики
         rect(1450, 420, 300, 200, '#5d6b78', rx=6),
         ''.join(rect(1462 + c * 72, 432 + r * 62, 64, 52, '#6f7e8c', rx=4) for r in range(3) for c in range(4)),
         # лестница
         '<polygon points="0,880 0,560 120,560 120,600 200,600 200,640 280,640 280,680 360,680 360,720 440,720 440,760 520,760 520,880" fill="#8b8579"/>',
         '<path d="M20,470 L540,700" stroke="#3a2e25" stroke-width="12"/>',
         ''.join(f'<rect x="{40 + i * 80}" y="{480 + i * 35}" width="6" height="{90}" fill="#3a2e25"/>' for i in range(7)),
         rect(0, 880, W, 200, '#6e6a60'), '<line x1="960" y1="0" x2="960" y2="60" stroke="#222" stroke-width="4"/>',
         '<circle cx="960" cy="72" r="16" fill="#efe6b8"/>' + f'<circle cx="960" cy="72" r="160" fill="url(#glow)" opacity="{0.85 + 0.15 * math.sin(NOW * 29) * math.sin(NOW * 7):.2f}"/>']
    return ''.join(g)


# ---------------------------------------------------------------- scenes

def s00_title():
    g = [rect(0, 0, W, H, 'url(#greensky)'), '<ellipse cx="960" cy="760" rx="1100" ry="260" fill="url(#greenglow)"/>']
    x = -30
    while x < W:
        w = random.randint(140, 320)
        h = random.randint(260, 560)
        g.append(building(x, 1080, w, h, '#0c1a13', win='#10241a', lit=0.12, litc='#cdf7c0'))
        x += w + random.randint(0, 30)
    g.append(rect(0, 0, W, H, '#000', extra='opacity="0.15"'))
    g.append(rect(0, 0, W, H, 'url(#vig)'))
    g.append(f'<g {FONT} text-anchor="middle" filter="url(#shadow)">'
             f'<text x="960" y="330" font-size="120" fill="#fff">10 ПРАВИЛ,</text>'
             f'<text x="960" y="460" font-size="92" fill="#fff">ЕСЛИ ВСЕ ОСЛЕПЛИ,</text></g>'
             f'<g transform="translate(960 560) rotate(-3)" filter="url(#shadow)"><rect x="-300" y="-72" width="600" height="116" rx="14" fill="#e8463c"/>'
             f'<text x="0" y="16" {FONT} font-size="84" fill="#fff" text-anchor="middle">А ТЫ НЕТ</text></g>')
    g.append('<g opacity="0.9">' + logo(960, 760, 170) + '</g>')
    g.append(hud('НОЧЬ, 03:12', 'ВСПЫШКА'))
    return ''.join(g)


def s01_bed():
    g = [rect(0, 0, W, H, '#5d5a4c'), ''.join(rect(i, 0, 26, 900, '#55523f') for i in range(0, W, 90)),
         rect(0, 900, W, 180, '#3e2f22'),
         # окно с зелёным светом
         rect(1180, 140, 420, 460, '#e9e3d3'), rect(1198, 158, 384, 424, '#7dffb0'), rect(1382, 158, 16, 424, '#e9e3d3'),
         rect(1198, 360, 384, 16, '#e9e3d3'),
         '<polygon points="1198,582 1582,582 1300,1080 520,1080" fill="#7dffb0" opacity="0.22"/>',
         '<circle cx="1390" cy="370" r="420" fill="url(#greenglow)" opacity="0.6"/>',
         # кровать
         rect(260, 520, 34, 420, '#5a3c26', rx=12), rect(1040, 600, 34, 340, '#5a3c26', rx=12),
         rect(260, 760, 814, 140, '#5a3c26'),
         rect(300, 640, 300, 130, '#efe9dc', rx=40),
         rect(520, 650, 540, 140, '#4f5f8a', rx=24), rect(520, 650, 540, 30, '#6d7fb0', rx=12),
         person(430, 1220, 0.95, hair='short', hair_c='#4a3022', head_only=True, extras=('sleepmask',), mouth='o'),
         '<text x="470" y="560" ' + FONT + ' font-size="54" fill="#fff" opacity="0.8">z z z</text>',
         # тумбочка, будильник
         rect(90, 760, 150, 180, '#6b4a30'), rect(110, 700, 90, 64, '#c0392b', rx=14),
         '<circle cx="155" cy="732" r="22" fill="#f2ead8"/><path d="M155,732 L155,716 M155,732 L166,738" stroke="#222" stroke-width="4"/>',
         finish(0.3), hud('НОЧЬ, 03:12', 'ТВОЯ КВАРТИРА')]
    return ''.join(g)


def s02_rule1():
    g = [street_bg(), car(380, 900, '#c0392b', rot=-8, smoke=True), car(640, 930, '#3d7cc0', rot=12),
         blind_person(180, 980, 0.45, arms=(85, -80)), blind_person(1040, 900, 0.38),
         blind_person(900, 1020, 0.5, arms=(12, -12), mouth='open'),
         # мужчина вцепился в женщину
         person(1320, 1010, 0.58, top='#8a7a4f', hair='short', hair_c='#2a2a2a', eyes='blind', look=(6, 0), mouth='open', role='man',
                brows='angry', arms=((140, -380), (177, -393)), skin='#d9a07a'),
         person(1460, 1010, 0.55, top='#7c3f5e', hair='bob', hair_c='#6b4a2b', eyes='blind', mouth='open', brows='worried',
                arms=(60, -100)),
         hero(1740, 1110, 0.78, arms=(8, (0, -500)), mouth='o', brows='worried', look=(-8, 0)),
         finish(0.18), badge(1), hud('ДЕНЬ 1', 'ПЕРЕКРЁСТОК'), sub('«Веди меня!»')]
    return ''.join(g)


def s03_rule2():
    g = [rect(0, 0, W, H, '#cfc6b0'), rect(0, 0, W, 90, '#b9b09a')]
    for i in range(4):
        g.append(rect(260 + i * 420, 40, 240, 22, '#fffbe6', rx=6))
    cols = ['#c0392b', '#3d7cc0', '#e2c35c', '#3f8a5a', '#e58e3a', '#8a4f9a', '#f2ead8', '#a9b0b8']
    for sx in (120, 760, 1400):
        g.append(rect(sx, 200, 440, 640, '#8b8f96'))
        for r in range(5):
            y = 240 + r * 120
            g.append(rect(sx + 10, y + 86, 420, 12, '#6a6e75'))
            if not (sx == 760 and r >= 3):  # пустые полки
                xx = sx + 20
                while xx < sx + 400:
                    w = random.randint(26, 50)
                    h = random.randint(40, 80)
                    g.append(rect(xx, y + 86 - h, w, h, random.choice(cols), rx=4))
                    xx += w + 6
    g.append(rect(0, 840, W, 240, '#9a9484'))
    g.append(''.join(rect(i, 840, 4, 240, '#8a8474') for i in range(0, W, 120)))
    g.append(hero(1030, 1010, 0.62, arms=((-50, -350), (50, -350)), extras=('zip', 'backpack', 'goods'), mouth='line', brows='worried', look=(-6, 0)))
    # кассирша под кассой
    g.append(person(330, 1100, 0.62, top='#b33a3a', hair='bob', hair_c='#8a5a2b', eyes='closed', mouth='sad', brows='worried',
                    arms=((-12, -495), (12, -495)), extras=('apron',)))
    g.append(rect(0, 900, 560, 180, '#5d6b78') + rect(0, 880, 580, 28, '#7c8a97') + rect(380, 800, 140, 84, '#3a3f48', rx=8)
             + rect(395, 812, 110, 40, '#7dd3a0', rx=4))
    g.append(finish(0.22) + badge(2) + hud('ДЕНЬ 1', 'СУПЕРМАРКЕТ'))
    return ''.join(g)


def s04_rule3():
    g = [street_bg(), car(700, 860, '#6d6a5a', rot=-14, smoke=True), car(960, 880, '#3f8a5a', rot=6), car(820, 960, '#e2c35c', rot=-4),
         car(1150, 950, '#8a4f9a', rot=170, s=1), bus(1350 + (560 * (1 - min(1, NOW / 5)) ** 2 if FLAGS.get('bus_in') else 0) - 10 * NOW, 900 + 2 * math.sin(NOW * 23), 0.85),
         '<circle cx="2000" cy="820" r="240" fill="url(#glow)"/>',
         car(60, 1040, '#3d7cc0'),
         hero(520, 1060, 0.62, arms=(10, -40), mouth='o', brows='worried', look=(10, 0)),
         finish(0.2), badge(3), hud('ДЕНЬ 2', 'ПРОСПЕКТ'), sub('«Вези в больницу!»')]
    return ''.join(g)


def s05_rule4():
    g = [stairwell_bg(),
         hero(720, 1000, 0.82, arms=(95, -10), mouth='line', brows='worried', look=(14, 0)),
         petr(1240, 1000, 0.82, look=(-10, 0)),
         finish(0.2), badge(4), hud('ДЕНЬ 4', 'ПОДЪЕЗД'), sub('«Ты шагаешь как зрячий. Слишком уверенно.»')]
    return ''.join(g)


def s06_rule5():
    g = [rect(0, 0, W, H, '#2e2822'), rect(0, 880, W, 200, '#1e1915'),
         # дерматиновая дверь
         rect(1000, 120, 520, 780, '#4a3a2e'), rect(1030, 140, 460, 760, '#6b3b2a', rx=6)]
    for i in range(-6, 12):
        g.append(f'<path d="M{1030 + i * 80},140 L{1030 + i * 80 + 760},900" stroke="#572e20" stroke-width="3"/>'
                 f'<path d="M{1490 - i * 80},140 L{1490 - i * 80 - 760},900" stroke="#572e20" stroke-width="3"/>')
    g.append(rect(1000, 120, 30, 780, '#4a3a2e') + rect(1490, 120, 30, 780, '#4a3a2e') + rect(1000, 100, 520, 40, '#4a3a2e'))
    g.append('<circle cx="1260" cy="330" r="12" fill="#c9b48a"/>')
    rattle = ANIM and FLAGS.get('rattle') and (NOW % 1.3) < 0.75
    ang = 16 * math.sin(NOW * 45) if rattle else 0
    g.append(f'<g transform="rotate({ang:.1f} 1087 531)">' + rect(1080, 520, 70, 22, '#c9b48a', rx=8) + rect(1080, 500, 14, 60, '#b3a07a', rx=4) + '</g>')
    if not ANIM or rattle:
        g.append('<g stroke="#f2ead8" stroke-width="6" stroke-linecap="round" opacity="0.9">'
             '<path d="M1060,470 L1040,450"/><path d="M1050,520 L1020,520"/><path d="M1060,570 L1040,590"/>'
             '<path d="M1170,470 L1190,450"/><path d="M1180,570 L1200,590"/></g>')
    g.append(rect(1030, 892, 460, 8, '#ffd27a', extra='opacity="0.6"'))
    # запах тушёнки
    g.append(f'<g stroke="#e9c46a" stroke-width="5" fill="none" opacity="0.55" stroke-linecap="round" stroke-dasharray="40 22" stroke-dashoffset="{-NOW * 70:.0f}">'
             '<path d="M520,560 C600,500 650,620 740,560 S880,620 1000,880"/>'
             '<path d="M540,600 C620,540 690,660 780,600 S900,680 1010,890"/></g>')
    g.append(hero(480, 1040, 0.82, arms=((-30, -330), -6), extras=('zip', 'can', 'sweat'), mouth='line', brows='worried', look=(14, 0)))
    g.append(finish(0.35) + badge(5) + hud('ДЕНЬ 7, НОЧЬ', 'ТВОЯ КВАРТИРА'))
    return ''.join(g)


def s07_rule6():
    g = [rect(0, 0, W, H, 'url(#grey)'), rect(380, 200, 1300, 560, '#dcd8cc'),
         ''.join(rect(430 + c * 120, 250 + r * 110, 70, 70, '#7d8b98') for r in range(4) for c in range(10)),
         rect(930, 120, 200, 110, '#fff', rx=10), rect(1005, 135, 50, 80, '#d23a33'), rect(990, 150, 80, 50, '#d23a33'),
         rect(940, 600, 180, 160, '#5d6b78'), rect(0, 760, W, 320, '#6e6a60')]
    people = []
    for i in range(46):
        x = random.randint(600, 1700)
        y = random.randint(800, 1040)
        people.append((y, x))
    surge = 170 * min(1, NOW / 1.0) ** 0.5 if (ANIM and FLAGS.get('surge')) else 0
    for i, (y, x) in enumerate(sorted(people)):
        jx = 7 * math.sin(NOW * (3 if surge else 1.2) + i) + surge * (0.6 + 0.4 * math.sin(i))
        g.append(blind_person(x + jx, y + (3 * math.sin(NOW * 6 + i) if surge else 0), 0.22 + (y - 800) / 240 * 0.14))
    g.append(f'<g {FONT} font-size="60" fill="#fff" text-anchor="middle" filter="url(#shadow)"><text x="1480" y="700">«ЗДЕСЬ!»</text></g>')
    g.append(rect(0, 200, 300, 880, '#8e5a46') + ''.join(rect(0, 220 + r * 46, 300, 6, '#7a4a39') for r in range(19)))
    g.append(hero(360, 1160, 0.85, arms=((-150, -560), -8), mouth='line', brows='worried', look=(14, 0)))
    g.append(rect(0, 200, 250, 880, '#8e5a46') + ''.join(rect(0, 220 + r * 46, 250, 6, '#7a4a39') for r in range(19)))
    g.append(finish(0.2) + badge(6) + hud('ДЕНЬ 10', 'ГОРОДСКАЯ БОЛЬНИЦА'))
    return ''.join(g)


def s08_rule7():
    inner = [rect(0, 0, W, H, 'url(#dusk)'),
             '<path d="M260,760 Q960,420 1660,760 Z" fill="#3b3f48"/>',
             rect(260, 560, 1400, 300, '#4a4f5a'),
             ''.join(rect(320 + i * 130, 620, 70, 120, '#2b2f37', rx=35) for i in range(11)),
             ''.join(f'<path d="M{x},560 L{x},300" stroke="#2b2f37" stroke-width="10"/>' + rect(x - 40, 270, 80, 40, '#fff7c9', rx=6)
                     + f'<circle cx="{x}" cy="290" r="140" fill="url(#glow)"/>' for x in (380, 1540)),
             rect(860, 640, 200, 220, '#14161a'), rect(860, 640, 100, 220, '#3a3f48', extra='opacity="0.9"'),
             rect(0, 860, W, 220, '#55524a'),
             artem(820, 980, 0.45, top='#1f2228', extras=('turtleneck', 'darkglasses'), mouth='line', brows=None, hair='short', hair_c='#111'),
             artem(1110, 980, 0.45, top='#1f2228', extras=('turtleneck', 'darkglasses'), mouth='line', brows=None, hair='short', hair_c='#111'),
             person(960, 960, 0.42, top='#d9a6b0', hair='long', hair_c='#c79a52', eyes='see', look=(0, -4), arms=(10, -10), mouth='o'),
             blind_person(420, 1040, 0.4, arms=(80, -80)), blind_person(560, 1060, 0.42, arms=(95, -60)),
             blind_person(1400, 1050, 0.42), blind_person(1550, 1060, 0.4, arms=(60, -60))]
    g = ['<clipPath id="bino"><circle cx="720" cy="540" r="400"/><circle cx="1200" cy="540" r="400"/></clipPath>',
         rect(0, 0, W, H, '#050505'), '<g clip-path="url(#bino)">',
         f'<g transform="translate({6 * math.sin(NOW * 1.3):.1f} {4 * math.sin(NOW * 1.9):.1f})">', *inner, '</g></g>',
         '<circle cx="720" cy="540" r="400" fill="none" stroke="#000" stroke-width="40" opacity="0.6"/>',
         '<circle cx="1200" cy="540" r="400" fill="none" stroke="#000" stroke-width="40" opacity="0.6"/>',
         rect(0, 0, W, H, 'url(#vig)'),
         badge(7), hud('ДЕНЬ 12', 'СТАДИОН, ВИД С КРЫШИ'),
         sub('📻 «Если вы сохранили зрение — приходите на стадион»')]
    return ''.join(g)


def s09_rule8():
    g = [rect(0, 0, W, 700, '#d8cfb8'), ''.join(rect(0, y, W, 3, '#c2b9a2') for y in range(40, 700, 40)),
         ''.join(rect(x, 0, 3, 700, '#c2b9a2') for x in range(0, W, 80)),
         rect(0, 260, W, 60, '#2f6db0'), f'<text x="560" y="304" {FONT} font-size="38" fill="#fff">СТАНЦИЯ «СЕВЕРНАЯ»</text>',
         rect(0, 700, W, 160, '#8f8c84'), rect(0, 850, W, 22, '#e2c35c'),
         rect(0, 872, W, 208, '#1a1815'), rect(0, 960, W, 12, '#6e6a60'), rect(0, 1030, W, 12, '#6e6a60'),
         '<path d="M1500,700 L1500,330 Q1720,180 1940,330 L1940,700 Z" fill="#14120f"/>',
         boy(1080 + (min(220, 22 * NOW) if ANIM and not FLAGS.get('boy_stop') else 0), 862 - 5 * abs(math.sin(NOW * 4)), 0.6, arms=(85, -85), look=(10, 2)),
         hero(470, 1010, 0.72, arms=(10, (0, -495)), mouth='open', brows='worried', look=(14, 0)),
         person(1640, 900, 0.7, top='#22252b', hair='hood', hair_c='#22252b', eyes='shadow', mouth='none', arms=(4, -4), skin='#b98a6a'),
         f'<g transform="translate(760 520) rotate(-4)" {FONT}><text x="0" y="0" font-size="110" fill="#fff" text-anchor="middle" filter="url(#shadow)">СТОЙ!</text></g>',
         '<g stroke="#fff" stroke-width="6" fill="none" opacity="0.7"><path d="M1560,330 Q1540,370 1560,410"/><path d="M1530,310 Q1500,370 1530,430"/></g>',
         finish(0.24), badge(8), hud('ДЕНЬ 15', 'МЕТРО')]
    return ''.join(g)


def s10_rule9():
    g = [rect(0, 0, W, H, '#0b1226'), building(240, 1080, 1440, 980, '#1a2440', win='#121a30', lit=0.0)]
    # окно Артёма
    g.append(rect(1120, 380, 260, 300, '#e9b55a') + '<circle cx="1250" cy="520" r="260" fill="url(#glow)" opacity="0.6"/>')
    g.append('<clipPath id="aw"><rect x="1120" y="380" width="260" height="300"/></clipPath><g clip-path="url(#aw)">'
             + person(1250, 1080, 0.95, top='#14161a', skin='#14161a', hair='side', hair_c='#14161a', eyes='none', mouth='none',
                      arms=((-30, -520), (30, -520)), extras=('binoculars',)) + '</g>')
    gl = 0.5 + 0.5 * math.sin(NOW * 2.2)
    g.append(f'<g opacity="{gl:.2f}"><circle cx="1228" cy="577" r="9" fill="#e6f4ff"/><circle cx="1278" cy="577" r="9" fill="#e6f4ff"/></g>')
    # своё окно (вид изнутри)
    g.append('<path d="M0,0 H1920 V1080 H0 Z M200,120 V980 H1720 V120 Z" fill="#1c1712" fill-rule="evenodd"/>'
             + rect(200, 120, 1520, 24, '#e9e3d3') + rect(200, 956, 1520, 24, '#e9e3d3') + rect(200, 120, 24, 860, '#e9e3d3')
             + rect(1696, 120, 24, 860, '#e9e3d3') + rect(948, 120, 24, 860, '#e9e3d3')
             + '<path d="M140,90 Q260,500 160,1000 L60,1000 L60,90 Z" fill="#6b3a33"/>'
             + '<path d="M1780,90 Q1660,500 1760,1000 L1860,1000 L1860,90 Z" fill="#6b3a33"/>')
    g.append(finish(0.25) + badge(9) + hud('ДЕНЬ 17, НОЧЬ', 'ОКНО НАПРОТИВ'))
    return ''.join(g)


def s11_rule10():
    g = ['<g filter="url(#blur)">', stairwell_bg(), '</g>',
         hero(560, 1180, 1.25, arms=(70, -8), mouth='line', brows=None, look=(-14, -2)),
         artem(1330, 1180, 1.3, extras=('turtleneck', 'headphones', 'darkglasses_hand'), arms=(8, (60, -440)), look=(-12, 0)),
         finish(0.32), badge(10), hud('ДЕНЬ 18', 'ПОДЪЕЗД'), sub('«Ты ведь видишь, да? Я тоже.»')]
    return ''.join(g)


def s12_final():
    g = [rect(0, 0, W, H, 'url(#dawn)'), '<circle cx="1500" cy="640" r="90" fill="#ffe2a3"/>',
         '<circle cx="1500" cy="640" r="380" fill="url(#glow)"/>']
    x = -50
    while x < 900:  # город позади
        w = random.randint(80, 180)
        h = random.randint(120, 300)
        g.append(rect(x, 640 - h, w, h, '#3a3550', extra='opacity="0.7"'))
        x += w + 10
    g.append(rect(0, 640, W, 440, '#4f5a3a') + '<polygon points="0,1080 700,640 900,640 1920,1080" fill="#7a6f5c"/>')
    # колонна: впереди (справа, крупно) -> назад (слева, мелко)
    chain = [(1500, 1060, 0.62, 'hero'), (1270, 1000, 0.54, 'petr'), (1080, 950, 0.46, 'boy')]
    x, y, s = 1080, 950, 0.46
    for i in range(9):
        x -= 150 - i * 8
        y -= 32 - i * 1.5
        s *= 0.9
        chain.append((x, y, s, 'blind'))
    if ANIM:  # колонна идёт: шаг и медленное движение вперёд
        chain = [(cx + 9 * min(NOW, 10), cy - 7 * cs * abs(math.sin(3.2 * NOW + i * 1.3)), cs, who) for i, (cx, cy, cs, who) in enumerate(chain)]
    parts = []
    for i, (cx, cy, cs, who) in enumerate(chain):
        if i == 0:
            parts.append(hero(cx, cy, cs, extras=('zip', 'backpack', 'radio'), arms=((-50, -330), (50, -330)), mouth='line', brows='up', look=(10, -2)))
            continue
        px, py, ps, _ = chain[i - 1]
        shoulder = ((px - 68 * ps - cx) / cs, (py - 415 * ps - cy) / cs)
        if who == 'petr':
            parts.append(petr(cx, cy, cs, arms=(8, shoulder), extras=('buttons', 'mustache'), look=(8, 0)))
        elif who == 'boy':
            parts.append(boy(cx, cy, cs / 0.72 * 0.72, arms=(10, shoulder)))
        else:
            parts.append(blind_person(cx, cy, cs, arms=(10, shoulder), mouth='line', brows=None))
    g.extend(reversed(parts))
    g.append(finish(0.12, '#1c1030'))
    g.append(hud('ДЕНЬ 19, РАССВЕТ', 'ДОРОГА НА СЕВЕР'))
    g.append(sub('📻 «Нас больше, чем вы думаете»'))
    return ''.join(g)


def s_chars():
    g = [rect(0, 0, W, H, '#3a332c'), planks(0, 0, W, 820, base='#4a4036', dark='#3a3229'), rect(0, 820, W, 260, '#2a241e'),
         hero(260, 860, 0.95, arms=(10, -10), look=(0, 0)),
         petr(640, 860, 0.95),
         artem(1020, 860, 0.95),
         boy(1340, 860, 0.95 * 0.72),
         # Голос: силуэт у микрофона
         rect(1600, 150, 260, 64, '#3a1714', rx=10), f'<text x="1730" y="195" {FONT} font-size="36" fill="#ff5a4f" text-anchor="middle">В ЭФИРЕ</text>',
         person(1710, 860, 0.95, top='#121212', skin='#121212', hair='short', hair_c='#121212', eyes='none', mouth='none',
                arms=(10, (40, -470)), extras=('headphones',)),
         '<path d="M1760,860 L1760,520" stroke="#555" stroke-width="10"/>' + rect(1735, 440, 50, 90, '#888', rx=25)]
    labels = [(260, 'ТЫ', 'видишь. молчишь.'), (640, 'ПЁТР ИЛЬИЧ', 'слепой слесарь, союзник'),
              (1020, 'АРТЁМ', '3-й этаж, звукорежиссёр'), (1340, 'МАЛЬЧИК', 'из метро'), (1710, 'ГОЛОС', 'городское радио')]
    for x, name, d in labels:
        g.append(f'<text x="{x}" y="940" {FONT} font-size="40" fill="#fff" text-anchor="middle">{name}</text>'
                 f'<text x="{x}" y="985" {FAM} font-weight="600" font-size="26" fill="#e9a23b" text-anchor="middle">{d}</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.6"'))
    g.append(f'<text x="80" y="110" {FONT} font-size="56" fill="#fff">ПЕРСОНАЖИ</text>')
    return ''.join(g)


def logo(cx, top, h):
    """Логотип AI PROTOCOL (белый, прозрачный фон) из logo_white.png."""
    import base64
    with open(os.path.join(OUT, 'logo_white.png'), 'rb') as f:
        data = base64.b64encode(f.read()).decode()
    w = h * 666 / 647
    return f'<image x="{cx - w / 2:.0f}" y="{top}" width="{w:.0f}" height="{h}" href="data:image/png;base64,{data}"/>'


def s13_outro():
    g = [rect(0, 0, W, H, 'url(#greensky)'), '<ellipse cx="960" cy="900" rx="1200" ry="300" fill="url(#greenglow)"/>']
    x = -30
    while x < W:
        w = random.randint(140, 320)
        h = random.randint(160, 360)
        g.append(building(x, 1080, w, h, '#0c1a13', win='#10241a', lit=0.12, litc='#cdf7c0'))
        x += w + random.randint(0, 30)
    g.append(rect(0, 0, W, H, '#000', extra='opacity="0.25"') + rect(0, 0, W, H, 'url(#vig)'))
    g.append(hero(300, 1180, 0.9, arms=(10, -10), mouth='smile', look=(8, 0)))
    g.append('<g filter="url(#shadow)">' + logo(1060, 50, 300) + '</g>')
    g.append(f'<g transform="translate(1060 480) rotate(-3)" filter="url(#shadow)"><rect x="-520" y="-80" width="1040" height="130" rx="16" fill="#e8463c"/>'
             f'<text x="0" y="20" {FONT} font-size="72" fill="#fff" text-anchor="middle">ЭТО БЫЛ AI PROTOCOL!</text></g>')
    g.append(f'<g {FONT} fill="#fff" text-anchor="middle" filter="url(#shadow)">'
             f'<text x="1060" y="630" font-size="56">НАПИШИ В КОММЕНТАРИЯХ,</text>'
             f'<text x="1060" y="705" font-size="56">КАКОЕ ПРАВИЛО ТЫ БЫ</text>'
             f'<text x="1060" y="780" font-size="56" fill="#e9a23b">НАРУШИЛ ПЕРВЫМ</text></g>')
    g.append('<g transform="translate(1060 900)" filter="url(#shadow)"><rect x="-60" y="-50" width="120" height="84" rx="20" fill="#fff"/>'
             '<polygon points="-30,30 -30,62 4,34" fill="#fff"/>'
             '<circle cx="-28" cy="-8" r="9" fill="#e8463c"/><circle cx="0" cy="-8" r="9" fill="#e8463c"/><circle cx="28" cy="-8" r="9" fill="#e8463c"/></g>')
    return ''.join(g)


SCENES = [
    ('00_chars', s_chars), ('01_title', s00_title), ('02_intro_bed', s01_bed), ('03_rule01', s02_rule1),
    ('04_rule02', s03_rule2), ('05_rule03', s04_rule3), ('06_rule04', s05_rule4), ('07_rule05', s06_rule5),
    ('08_rule06', s07_rule6), ('09_rule07', s08_rule7), ('10_rule08', s09_rule8), ('11_rule09', s10_rule9),
    ('12_rule10', s11_rule10), ('13_final', s12_final), ('14_outro', s13_outro),
]

if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'svg'), exist_ok=True)
    for name, fn in SCENES:
        with open(os.path.join(OUT, 'svg', name + '.svg'), 'w') as f:
            f.write(svg(fn()))
    print('\n'.join(n for n, _ in SCENES))
