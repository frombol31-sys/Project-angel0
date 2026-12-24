"""Персонажи «2.5D Ремастер»: пряди волос с бликом и тенью у корней, брови по эмоции, уши (раковина + мочка),
веки, нос с ноздрями, губы (верхняя темнее), шея, румянец. Зрачок всегда внутри белка (clipPath + ограничение)."""
import math

# 22.12.2026, решение автора: «Классика Ремастер» и «2.5D Ремастер» — НЕ такими реалистичными.
# SIMPLE=True (по умолчанию): мультяшное лицо — круглые глаза-точки с бликом, бровь одной линией, нос-крючок,
# рот одной тёмной формой, уши-овалы, волосы цельной формой с 3–4 прядями-волнами и одним бликом, без мелких морщинок/теней.
# SIMPLE=False — прежняя реалистичная версия (для уже вышедших роликов, если понадобится пересобрать).
SIMPLE = True

_uid = [0]


def uid():
    _uid[0] += 1
    return f'k{_uid[0]}'


def shade(c, f):
    c = c.lstrip('#')
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    if f <= 1:
        r, g, b = (int(v * f) for v in (r, g, b))
    else:
        r, g, b = (int(v + (255 - v) * (f - 1)) for v in (r, g, b))
    return '#%02x%02x%02x' % tuple(max(0, min(255, v)) for v in (r, g, b))


def clamp(v, a, b):
    return max(a, min(b, v))


# ---------------------------------------------------------------- лицо

BROWS = {'calm': (0, 0, 0), 'worried': (-6, -3, 2), 'scared': (-8, -6, 0), 'oh': (-5, -5, -3), 'angry': (5, 0, -3),
         'tired': (1, 1, 2), 'tense': (2, -1, 0)}


def eye(cx, cy, mood, look, blink, skin, iris='#5a3b26'):
    w = 14
    h = {'scared': 9.5, 'oh': 8.5, 'tired': 4.5}.get(mood, 6.5)
    lid = '#24160f'
    if blink:
        return (f'<path d="M{cx - w},{cy} Q{cx},{cy + 4} {cx + w},{cy}" stroke="{lid}" stroke-width="3" fill="none" stroke-linecap="round"/>'
                f'<path d="M{cx - w + 3},{cy - 6} Q{cx},{cy - 10} {cx + w - 2},{cy - 6}" stroke="{shade(skin, .7)}" stroke-width="1.6" fill="none" opacity=".6"/>')
    i = uid()
    almond = f'M{cx - w},{cy} Q{cx},{cy - 2 * h} {cx + w},{cy} Q{cx},{cy + 1.5 * h} {cx - w},{cy}Z'
    dx, dy = clamp(look[0], -6, 6), clamp(look[1], -2, 2)
    ir = 4.6 if mood == 'scared' else 6
    s = [f'<clipPath id="{i}"><path d="{almond}"/></clipPath><path d="{almond}" fill="#f6f1ea"/>',
         f'<g clip-path="url(#{i})"><circle cx="{cx + dx}" cy="{cy - 1 + dy}" r="{ir}" fill="{iris}"/>'
         f'<circle cx="{cx + dx}" cy="{cy - 1 + dy}" r="{ir * .48:.1f}" fill="#100a07"/>'
         f'<circle cx="{cx + dx + 1.8}" cy="{cy - 3 + dy}" r="1.5" fill="#fff"/>'
         f'<path d="M{cx - w},{cy - h * .9} Q{cx},{cy - 2 * h} {cx + w},{cy - h * .9}" stroke="#000" stroke-opacity=".18" stroke-width="5" fill="none"/></g>',
         f'<path d="M{cx - w - 1},{cy + .5} Q{cx},{cy - 2 * h - .5} {cx + w + 1},{cy - .5}" stroke="{lid}" stroke-width="3" fill="none" stroke-linecap="round"/>',
         f'<path d="M{cx - w + 3},{cy - h - 4} Q{cx},{cy - 2 * h - 5} {cx + w - 2},{cy - h - 5}" stroke="{shade(skin, .68)}" stroke-width="1.6" fill="none" opacity=".7"/>',
         f'<path d="M{cx - w + 4},{cy + h * .55 + 1.5} Q{cx},{cy + 1.5 * h * .55 + 3} {cx + w - 4},{cy + h * .55 + 1}" stroke="{shade(skin, .78)}" stroke-width="1.3" fill="none" opacity=".6"/>']
    if mood == 'tired':
        s.append(f'<path d="M{cx - w},{cy - 2} Q{cx},{cy - 9} {cx + w},{cy - 2} L{cx + w},{cy - 14} L{cx - w},{cy - 14}Z" fill="{skin}"/>'
                 f'<path d="M{cx - w},{cy - 2} Q{cx},{cy - 9} {cx + w},{cy - 2}" stroke="{lid}" stroke-width="3" fill="none"/>')
    return ''.join(s)


def brow(sx, mood, col):
    di, dm, do = BROWS.get(mood, (0, 0, 0))
    p = f'M{sx * 7},{-18 + di} Q{sx * 19},{-26 + dm} {sx * 33},{-19 + do}'
    return (f'<path d="{p}" stroke="{col}" stroke-width="5.5" fill="none" stroke-linecap="round"/>'
            f'<path d="M{sx * 9},{-18 + di} Q{sx * 14},{-21 + di} {sx * 19},{-22 + dm}" stroke="{col}" stroke-width="7" fill="none" stroke-linecap="round"/>')


def mouth(mood, skin, talk=0.0):
    up, lo, ins = '#a5524b', '#c9776c', '#3a1512'
    if mood in ('oh',) or talk > .5:
        ry = 9 if mood == 'oh' else 4 + 6 * (talk - .5)
        return (f'<ellipse cx="0" cy="48" rx="8" ry="{ry:.1f}" fill="{ins}"/>'
                f'<path d="M-9,{48 - ry} Q0,{44 - ry} 9,{48 - ry}" stroke="{up}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
                f'<path d="M-8,{48 + ry} Q0,{52 + ry} 8,{48 + ry}" stroke="{lo}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    if mood == 'scared':
        return (f'<path d="M-14,47 Q0,40 14,47 Q0,62 -14,47Z" fill="{ins}"/><path d="M-11,46 Q0,42 11,46 L10,49 Q0,46 -10,49Z" fill="#f2eee6"/>'
                f'<path d="M-15,47 Q-7,40 0,43 Q7,40 15,47" stroke="{up}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
                f'<path d="M-13,49 Q0,63 13,49" stroke="{lo}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    if mood == 'smile':
        return (f'<path d="M-15,44 Q0,56 15,44 Q0,50 -15,44Z" fill="{up}"/><path d="M-12,48 Q0,58 12,48 Q0,53 -12,48Z" fill="{lo}"/>'
                f'<path d="M-16,44 Q0,53 16,44" stroke="#5a2420" stroke-width="2" fill="none" stroke-linecap="round"/>')
    tight = mood in ('tense', 'worried', 'angry')
    dip = 1 if tight else 0
    return (f'<path d="M-14,{46 + dip} Q-7,41 0,{44 + dip} Q7,41 14,{46 + dip} Q0,{47 + dip} -14,{46 + dip}Z" fill="{up}"/>'
            f'<path d="M-12,{46.5 + dip} Q0,{54 - 2 * dip} 12,{46.5 + dip} Q0,{49 + dip} -12,{46.5 + dip}Z" fill="{lo}"/>'
            f'<path d="M-14,{46 + dip} Q0,{48 + dip} 14,{46 + dip}" stroke="#5a2420" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
            f'<path d="M-6,{57} Q0,{59} 6,{57}" stroke="{shade(skin, .8)}" stroke-width="2" fill="none" opacity=".6"/>')


def hair_strands(col, style):
    """Чёлка и виски прядями: каждая прядь — вытянутый лист, блик сверху, тень у корней."""
    hl, dk = shade(col, 1.45), shade(col, .72)
    g = [f'<path d="M-57,-28 C-62,-92 -22,-106 0,-106 C26,-106 64,-92 57,-28 C44,-52 -42,-54 -57,-28Z" fill="{col}"/>']
    if style == 'long':  # длинные волосы: косой пробор, пряди обрамляют лицо до скул
        g.append(f'<path d="M-57,-28 C-60,-90 -10,-108 10,-104 C-10,-88 -36,-62 -50,-30Z" fill="{dk}" opacity=".5"/>')
        for sx in (-1, 1):
            g.append(f'<path d="M{sx * 52},-40 C{sx * 64},-6 {sx * 62},40 {sx * 56},70 C{sx * 50},40 {sx * 48},0 {sx * 44},-30Z" fill="{col}"/>'
                     f'<path d="M{sx * 54},-30 C{sx * 60},0 {sx * 58},36 {sx * 55},60" stroke="{dk}" stroke-width="2" fill="none" opacity=".7"/>')
        for k in range(7):
            a = -40 + k * 13
            g.append(f'<path d="M{10 + k * 3},-104 C{a * .5 + 8},-92 {a * .9},-70 {a * 1.1 - 6},-40" stroke="{dk if k % 2 else hl}" '
                     f'stroke-width="{2.5 if k % 2 else 2.2}" fill="none" opacity="{.8 if k % 2 else .6}" stroke-linecap="round"/>')
        g.append(f'<path d="M-30,-92 C-10,-102 20,-100 36,-90" stroke="{hl}" stroke-width="4" fill="none" stroke-linecap="round" opacity=".45"/>')
        return ''.join(g)
    if style == 'neat':  # учитель: зачёс с пробором, короткие виски
        g.append(f'<path d="M-57,-30 C-58,-80 -30,-100 -12,-102 C-30,-80 -40,-60 -44,-40Z" fill="{dk}"/>')
        for k in range(7):
            a = -12 + k * 10
            g.append(f'<path d="M{-14 + k * 2},-100 C{a * .6 + 4},-94 {a * .8 + 14},-74 {a * .9 + 18},-52" stroke="{dk if k % 2 else hl}" '
                     f'stroke-width="{2.5 if k % 2 else 2}" fill="none" opacity="{.8 if k % 2 else .55}" stroke-linecap="round"/>')
        g.append(f'<path d="M-56,-30 L-55,-6 C-52,-4 -50,-10 -50,-28Z" fill="{col}"/><path d="M56,-30 L55,-6 C52,-4 50,-10 50,-28Z" fill="{col}"/>')
        return ''.join(g)
    tips = [(-56, -6, 9), (-46, -30, 12), (-32, -38, 13), (-16, -34, 13), (-2, -40, 13), (14, -36, 13), (28, -40, 12), (42, -32, 12), (55, -8, 9)]
    for i, (x1, y1, w) in enumerate(tips):
        x0 = x1 * .35 + 4
        cx = (x0 + x1) / 2 - 10
        g.append(f'<path d="M{x0 - w},-104 C{cx - w},-80 {x1 - 4},{y1 - 20} {x1},{y1} C{x1 + 6},{y1 - 22} {cx + w},-80 {x0 + w},-104Z" fill="{col}"/>')
        g.append(f'<path d="M{x0},-100 C{cx},-80 {x1 + 1},{y1 - 18} {x1 + 1},{y1 - 3}" stroke="{dk}" stroke-width="1.8" fill="none" opacity=".75"/>')
        if i in (2, 4, 6):
            g.append(f'<path d="M{x0 - 4},-98 C{cx - 3},-84 {x1 - 6},{y1 - 30} {x1 - 4},{y1 - 16}" stroke="{hl}" stroke-width="3" fill="none" '
                     f'stroke-linecap="round" opacity=".7"/>')
    g.append(f'<path d="M-34,-90 C-16,-100 16,-100 32,-90" stroke="{hl}" stroke-width="4" fill="none" stroke-linecap="round" opacity=".45"/>')
    return ''.join(g)


# ---------------------------------------------------------------- упрощённое (мультяшное) лицо
def eye_s(cx, cy, mood, look, blink, skin):
    if blink:
        return f'<path d="M{cx - 11},{cy} Q{cx},{cy + 5} {cx + 11},{cy}" stroke="#24160f" stroke-width="4" fill="none" stroke-linecap="round"/>'
    rx, ry = {'scared': (12, 13), 'oh': (11, 12), 'tired': (11, 6)}.get(mood, (11, 10))
    i = uid()
    dx, dy = clamp(look[0], -4, 4), clamp(look[1], -2, 2)
    pr = 5 if mood == 'scared' else 6.5
    return (f'<clipPath id="{i}"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"/></clipPath><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fbf8f2"/>'
            f'<g clip-path="url(#{i})"><circle cx="{cx + dx}" cy="{cy + dy}" r="{pr}" fill="#1c120c"/>'
            f'<circle cx="{cx + dx + 2}" cy="{cy + dy - 2}" r="2" fill="#fff"/></g>')


def brow_s(sx, mood, col):
    di, dm, do = BROWS.get(mood, (0, 0, 0))
    return f'<path d="M{sx * 9},{-17 + di} Q{sx * 20},{-24 + dm} {sx * 31},{-18 + do}" stroke="{col}" stroke-width="6" fill="none" stroke-linecap="round"/>'


def mouth_s(mood, skin, talk=0.0):
    ins = '#4a1c18'
    if mood == 'oh' or talk > .5:
        ry = 9 if mood == 'oh' else 4 + 6 * (talk - .5)
        return f'<ellipse cx="0" cy="48" rx="8" ry="{ry:.1f}" fill="{ins}"/>'
    if mood == 'scared':
        return f'<path d="M-13,46 Q0,40 13,46 Q0,62 -13,46Z" fill="{ins}"/>'
    if mood == 'smile':
        return f'<path d="M-15,44 Q0,58 15,44 Q0,50 -15,44Z" fill="{ins}"/>'
    dip = 3 if mood in ('tense', 'worried', 'angry', 'tired') else -3
    return f'<path d="M-12,48 Q0,{48 + dip} 12,48" stroke="{ins}" stroke-width="4" fill="none" stroke-linecap="round"/>'


def hair_s(col, style):
    hl = shade(col, 1.35)
    if style == 'long':
        return (f'<path d="M-57,-28 C-62,-92 -22,-108 0,-108 C26,-108 64,-92 57,-28 C40,-60 0,-66 -20,-46 C-34,-58 -50,-50 -57,-28Z" fill="{col}"/>'
                f'<path d="M-52,-40 C-66,0 -62,40 -56,70 L-44,-30Z M52,-40 C66,0 62,40 56,70 L44,-30Z" fill="{col}"/>'
                f'<path d="M-28,-92 C-10,-100 16,-100 30,-92" stroke="{hl}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".5"/>')
    if style == 'neat':
        return (f'<path d="M-57,-28 C-62,-92 -22,-106 0,-106 C26,-106 64,-92 57,-28 C40,-58 -10,-62 -30,-48 C-44,-50 -52,-42 -57,-28Z" fill="{col}"/>'
                f'<path d="M-24,-94 C-6,-102 18,-100 32,-90" stroke="{hl}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".5"/>')
    return (f'<path d="M-57,-24 C-62,-92 -22,-106 0,-106 C26,-106 64,-92 57,-24 C52,-40 42,-46 32,-38 C24,-50 10,-52 0,-40 '
            f'C-10,-52 -26,-50 -32,-38 C-42,-46 -52,-40 -57,-24Z" fill="{col}"/>'
            f'<path d="M-30,-90 C-12,-100 14,-100 30,-90" stroke="{hl}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".5"/>')


def head_front(skin='#eab894', hair='#5a3420', style='boy', mood='calm', look=(0, 0), blink=False, faceless=False, talk=0.0,
               stubble=False, glasses=False):
    sd, sk2 = shade(skin, .85), shade(skin, .7)
    g = [f'<path d="M-60,-24 C-66,-90 -26,-108 0,-108 C28,-108 66,-90 60,-24 L58,{20 if style == "boy" else 0} L-58,{20 if style == "boy" else 0}Z" fill="{shade(hair, .7)}"/>']
    if style == 'long':
        g = [f'<path d="M-64,-24 C-72,-98 -26,-112 0,-112 C28,-112 72,-98 64,-24 L74,96 C40,108 -40,108 -74,96Z" fill="{shade(hair, .72)}"/>']
    if SIMPLE and style != 'long':
        g += [f'<ellipse cx="-56" cy="8" rx="11" ry="17" fill="{sd}"/>', f'<ellipse cx="56" cy="8" rx="11" ry="17" fill="{sd}"/>']
    for sx in (-1, 1) if (style != 'long' and not SIMPLE) else ():
        g.append(f'<g transform="scale({sx},1)"><path d="M49,-14 C63,-24 75,-8 71,10 C69,25 61,34 51,30Z" fill="{sd}"/>'
                 f'<path d="M55,-9 C66,-12 67,6 61,18 C59,22 56,22 55,20" stroke="{sk2}" stroke-width="2.4" fill="none"/>'
                 f'<path d="M57,0 C61,2 61,8 57,10" stroke="{sk2}" stroke-width="1.8" fill="none"/>'
                 f'<ellipse cx="56" cy="27" rx="6.5" ry="5.5" fill="{shade(skin, .9)}"/></g>')
    g.append(f'<path d="M-52,-24 C-54,-84 54,-84 52,-24 L51,14 C48,46 24,70 0,72 C-24,70 -48,46 -51,14Z" fill="{skin}"/>')
    if not SIMPLE:
        g.append(f'<path d="M30,-28 C52,-14 52,30 22,64 C42,40 46,8 30,-28Z" fill="{sd}" opacity=".55"/>')
        g.append(f'<path d="M-30,64 C-10,74 10,74 30,64 C14,70 -14,70 -30,64Z" fill="{sd}" opacity=".6"/>')
    if faceless:
        g.append(f'<ellipse cx="-21" cy="0" rx="13" ry="7" fill="#000" opacity=".1"/><ellipse cx="21" cy="0" rx="13" ry="7" fill="#000" opacity=".1"/>'
                 f'<path d="M0,6 C-3,18 -6,26 -4,30" stroke="#000" stroke-opacity=".08" stroke-width="5" fill="none"/>')
        g.append(hair_s(hair, style) if SIMPLE else hair_strands(hair, style))
        return ''.join(g)
    g.append(f'<ellipse cx="-31" cy="26" rx="11" ry="6" fill="#e2736a" opacity=".22"/><ellipse cx="31" cy="26" rx="11" ry="6" fill="#e2736a" opacity=".22"/>')
    if SIMPLE:
        g.append(eye_s(-21, 2, mood, look, blink, skin) + eye_s(21, 2, mood, look, blink, skin))
        g.append(f'<path d="M1,10 Q-8,26 4,28" stroke="{sk2}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    else:
        g.append(eye(-21, 2, mood, look, blink, skin) + eye(21, 2, mood, look, blink, skin))
        g.append(f'<path d="M-2,6 C-3,16 -9,24 -9,30 C-5,34 5,34 9,30" stroke="{sk2}" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
                 f'<path d="M3,6 C6,16 10,22 10,28" stroke="#000" stroke-opacity=".12" stroke-width="4" fill="none"/>'
                 f'<ellipse cx="-4.5" cy="31" rx="2.6" ry="1.5" fill="{shade(skin, .5)}"/><ellipse cx="4.5" cy="31" rx="2.6" ry="1.5" fill="{shade(skin, .5)}"/>'
                 f'<circle cx="-1" cy="25" r="2.2" fill="#fff" opacity=".35"/>')
    if stubble:
        g.append(f'<path d="M-50,10 C-48,46 -24,70 0,72 C24,70 48,46 50,10 C40,30 30,36 16,38 Q0,34 -16,38 C-30,36 -40,30 -50,10Z" fill="{shade(hair, .9)}" opacity=".38"/>'
                 f'<path d="M-18,40 Q0,34 18,40" stroke="{shade(hair, .8)}" stroke-width="5" fill="none" opacity=".5"/>')
    g.append(mouth_s(mood, skin, talk) if SIMPLE else mouth(mood, skin, talk))
    if glasses:
        g.append('<rect x="-37" y="-11" width="32" height="24" rx="8" fill="#cfe6ff" fill-opacity=".18" stroke="#2a2a2a" stroke-width="3"/>'
                 '<rect x="5" y="-11" width="32" height="24" rx="8" fill="#cfe6ff" fill-opacity=".18" stroke="#2a2a2a" stroke-width="3"/>'
                 '<path d="M-5,-2 Q0,-6 5,-2 M-37,-4 L-50,-8 M37,-4 L50,-8" stroke="#2a2a2a" stroke-width="3" fill="none"/>')
    if SIMPLE:
        g.append(hair_s(hair, style) + brow_s(-1, mood, shade(hair, .7)) + brow_s(1, mood, shade(hair, .7)))
        return ''.join(g)
    g.append(hair_strands(hair, style))
    g.append(f'<path d="M-44,-34 C-20,-44 20,-46 44,-34" stroke="#000" stroke-opacity=".12" stroke-width="6" fill="none"/>')  # тень у корней
    g.append(brow(-1, mood, shade(hair, .8)) + brow(1, mood, shade(hair, .8)))
    return ''.join(g)


def head_back(skin='#eab894', hair='#5a3420', style='boy', turn=0.0):
    sd = shade(skin, .85)
    g = []
    for sx in (-1, 1):
        g.append(f'<g transform="scale({sx},1)"><path d="M49,-14 C63,-24 75,-8 71,10 C69,25 61,34 51,30Z" fill="{sd}"/>'
                 f'<path d="M66,-6 C70,6 66,18 60,24" stroke="{shade(skin, .7)}" stroke-width="2.2" fill="none"/></g>')
    g.append(f'<path d="M-52,-24 C-54,-84 54,-84 52,-24 L50,20 C44,50 24,66 0,68 C-24,66 -44,50 -50,20Z" fill="{skin}"/>')
    low = 34 if style == 'boy' else 38
    hl, dk = shade(hair, 1.45), shade(hair, .7)
    g.append(f'<path d="M-57,-28 C-62,-98 62,-98 57,-28 L54,{low} C40,{low + 14} -40,{low + 14} -54,{low}Z" fill="{hair}"/>')
    for k in range(0 if SIMPLE else 9):
        a = -50 + k * 12.5
        g.append(f'<path d="M6,-64 C{a * .4 + 6},-50 {a},-10 {a * .95},{low + 4}" stroke="{dk}" stroke-width="2" fill="none" opacity=".7"/>')
    g.append(f'<path d="M-36,-70 C-20,-86 20,-86 36,-70" stroke="{hl}" stroke-width="6" fill="none" stroke-linecap="round" opacity=".45"/>')
    g.append(f'<circle cx="6" cy="-64" r="4" fill="{dk}"/>')
    if style == 'boy':
        g.append(''.join(f'<path d="M{x},{low - 4} l{4 if x < 0 else -4},16 l6,-14Z" fill="{hair}"/>' for x in (-30, -12, 8, 26)))
    return ''.join(g)


# ---------------------------------------------------------------- тело

def arm(x, y, a1, a2, sleeve, skin, sx):
    """Плечо → локоть → кисть. Углы в градусах от вертикали вниз, sx — сторона (−1 левая)."""
    r1, r2 = math.radians(a1), math.radians(a1 + a2)
    ex, ey = x + sx * 92 * math.sin(r1), y + 92 * math.cos(r1)
    hx, hy = ex + sx * 86 * math.sin(r2), ey + 86 * math.cos(r2)
    return (f'<path d="M{x},{y} L{ex:.1f},{ey:.1f}" stroke="{sleeve}" stroke-width="38" stroke-linecap="round"/>'
            f'<path d="M{ex:.1f},{ey:.1f} L{hx:.1f},{hy:.1f}" stroke="{sleeve}" stroke-width="32" stroke-linecap="round"/>'
            f'<path d="M{x - sx * 10},{y + 8} L{ex - sx * 10:.1f},{ey:.1f}" stroke="#000" stroke-opacity=".12" stroke-width="10" stroke-linecap="round"/>'
            f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="17" fill="{skin}"/>'
            f'<path d="M{hx - 9:.1f},{hy + 8:.1f} q9,8 18,0" stroke="{shade(skin, .75)}" stroke-width="2" fill="none"/>'), (hx, hy)


def person(x, y, s=1.0, view='front', skin='#eab894', hair='#5a3420', style='boy', top='#3d5a80', pants='#2b2f36',
           mood='calm', look=(0, 0), blink=False, faceless=False, arms=((8, 6), (8, 6)), talk=0.0, legs=True, head_tilt=0.0,
           collar='hood', outline=True, extra='', head_dy=0.0, stubble=False, glasses=False):
    sd = shade(top, .78)
    g = []
    if legs:
        g.append(f'<rect x="-56" y="-236" width="50" height="220" rx="12" fill="{pants}"/><rect x="6" y="-236" width="50" height="220" rx="12" fill="{pants}"/>'
                 f'<rect x="-6" y="-236" width="12" height="70" fill="{shade(pants, .8)}"/>'
                 f'<rect x="-64" y="-24" width="60" height="24" rx="9" fill="#1c1c20"/><rect x="4" y="-24" width="60" height="24" rx="9" fill="#1c1c20"/>')
    g.append(f'<rect x="-21" y="-418" width="42" height="50" fill="{shade(skin, .86)}"/>'
             f'<path d="M-21,-402 Q0,-392 21,-402 L21,-396 Q0,-386 -21,-396Z" fill="#000" opacity=".12"/>')
    la, _ = arm(-74, -372, arms[0][0], arms[0][1], top, skin, -1)
    ra, rh = arm(74, -372, arms[1][0], arms[1][1], top, skin, 1)
    g.append(la)
    g.append(f'<path d="M-74,-388 Q-90,-386 -88,-360 L-80,-226 L80,-226 L88,-360 Q90,-386 74,-388 Q40,-400 0,-398 Q-40,-400 -74,-388Z" fill="{top}"/>'
             f'<path d="M46,-390 Q70,-380 74,-300 L80,-226 L56,-226 Q60,-320 46,-390Z" fill="{sd}" opacity=".6"/>'
             f'<rect x="-80" y="-246" width="160" height="22" rx="8" fill="{sd}"/>')
    if view == 'front':
        if collar == 'hood':
            g.append(f'<path d="M-46,-394 Q0,-350 46,-394 Q30,-376 0,-370 Q-30,-376 -46,-394Z" fill="{sd}"/>'
                     f'<path d="M-12,-366 l-4,60 M12,-366 l4,60" stroke="#e8e2d6" stroke-width="4" stroke-linecap="round"/>'
                     f'<rect x="-50" y="-300" width="100" height="56" rx="12" fill="{sd}" opacity=".5"/>')
        else:  # пиджак с рубашкой
            g.append(f'<path d="M-22,-398 L0,-350 L22,-398Z" fill="#e9e6e0"/><path d="M-4,-372 L0,-300 L4,-372Z" fill="#40302a"/>'
                     f'<path d="M-46,-394 L-6,-320 L-14,-240 M46,-394 L6,-320 L14,-240" stroke="{sd}" stroke-width="7" fill="none"/>')
    else:
        g.append(f'<path d="M-40,-392 Q0,-376 40,-392" stroke="{sd}" stroke-width="8" fill="none"/>'
                 f'<path d="M0,-380 L0,-240" stroke="{sd}" stroke-width="3" opacity=".6"/>')
    g.append(ra)
    hd = head_front(skin, hair, style, mood, look, blink, faceless, talk, stubble, glasses) if view == 'front' else head_back(skin, hair, style)
    g.append(f'<g transform="translate(0 {-476 + head_dy:.1f}) rotate({head_tilt:.2f})">{hd}</g>')
    g.append(extra)
    body = ''.join(g)
    if outline:
        body = f'<g filter="url(#ol)">{body}</g>'
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">{body}</g>', (x + rh[0] * s, y + rh[1] * s)
