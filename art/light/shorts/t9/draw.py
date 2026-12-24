"""Flat-vector drawing kit (cairo) in the style of the reference: thick dark outlines,
flat fills, big round eyes, rosy cheeks."""
import math, random
import cairo

W, H = 1080, 1920
PI = math.pi


def hx(s, a=1.0):
    s = s.lstrip('#')
    return (int(s[0:2], 16) / 255, int(s[2:4], 16) / 255, int(s[4:6], 16) / 255, a)


OUT = hx('2A2A33')
LW = 6
C = dict(
    cream=hx('F3E9D2'), wall=hx('F1E4C8'), wall2=hx('E6D3B0'), floor=hx('D9A066'), floor2=hx('C68A4E'),
    teal=hx('3FB7A5'), teal2=hx('2E9A8A'), purple=hx('9B7BD6'), orange=hx('F39A3D'), yellow=hx('FFD13B'),
    blue=hx('4A8FD8'), pink=hx('F28DB2'), red=hx('E5484D'), green=hx('4CC38A'), board=hx('2F6B4F'),
    navy=hx('1F2B4D'), navy2=hx('2A3A63'), white=hx('FFFFFF'), sky=hx('9FD3F0'), grey=hx('B9BEC7'),
    dgrey=hx('6E7480'), skin1=hx('F2C9A0'), skin2=hx('D9A27A'), skin3=hx('A86E4A'), brown=hx('6B3E26'),
    blonde=hx('F2C14E'), black=hx('2B2B33'), auburn=hx('A0522D'), mouth=hx('7A2E2E'), tongue=hx('F07C8C'),
    tear=hx('7EC8F2'), blush=hx('F49A9A', 0.55), gown=hx('A9D4F0'), coat=hx('F5F7FA'),
)


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lin(t, t0, t1):
    if t1 == t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    return 3 * x * x - 2 * x * x * x


def back(x):
    c1, c3 = 1.9, 2.9
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def pop(t, t0, dur=0.32):
    """0 before t0, overshoot to 1."""
    if t < t0:
        return 0.0
    return back(lin(t, t0, t0 + dur))


# ---------------------------------------------------------------- primitives
def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -PI / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, PI / 2)
    ctx.arc(x + r, y + h - r, r, PI / 2, PI)
    ctx.arc(x + r, y + r, r, PI, 1.5 * PI)
    ctx.close_path()


def fs(ctx, col, lw=LW, out=OUT):
    ctx.set_source_rgba(*col)
    if lw:
        ctx.fill_preserve()
        ctx.set_source_rgba(*out)
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    else:
        ctx.fill()


def circle(ctx, x, y, r, col, lw=LW):
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * PI)
    fs(ctx, col, lw)


def ellipse(ctx, x, y, rx, ry, col, lw=LW):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(rx, ry)
    ctx.new_path()
    ctx.arc(0, 0, 1, 0, 2 * PI)
    ctx.restore()
    fs(ctx, col, lw)


def box(ctx, x, y, w, h, col, r=0, lw=LW):
    ctx.new_path()
    if r:
        rrect(ctx, x, y, w, h, r)
    else:
        ctx.rectangle(x, y, w, h)
    fs(ctx, col, lw)


def poly(ctx, pts, col, lw=LW):
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    fs(ctx, col, lw)


def line(ctx, x1, y1, x2, y2, col=OUT, lw=LW):
    ctx.new_path()
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    ctx.set_source_rgba(*col)
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def arcline(ctx, x, y, r, a1, a2, col=OUT, lw=LW):
    ctx.new_path()
    ctx.arc(x, y, r, a1, a2)
    ctx.set_source_rgba(*col)
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


class tf:
    """with tf(ctx, x, y, s): draw in local coords."""

    def __init__(self, ctx, x=0, y=0, s=1.0, rot=0.0, sy=None):
        self.ctx, self.a = ctx, (x, y, s, rot, sy)

    def __enter__(self):
        x, y, s, rot, sy = self.a
        self.ctx.save()
        self.ctx.translate(x, y)
        if rot:
            self.ctx.rotate(rot)
        s = s if abs(s) > 1e-3 else 1e-3
        sy = s if sy is None else (sy if abs(sy) > 1e-3 else 1e-3)
        self.ctx.scale(s, sy)
        return self.ctx

    def __exit__(self, *e):
        self.ctx.restore()


# ---------------------------------------------------------------- text
FONT_B = 'Montserrat Black'
FONT_M = 'Montserrat ExtraBold'
FONT_H = 'CaveatHand'


def setfont(ctx, size, font=FONT_B):
    ctx.select_font_face(font)
    ctx.set_font_size(size)


def tw(ctx, s, size, font=FONT_B):
    setfont(ctx, size, font)
    return ctx.text_extents(s).x_advance


def text(ctx, s, x, y, size, col=OUT, font=FONT_B, align='c', stroke=0, scol=OUT):
    """y is the vertical centre of caps."""
    setfont(ctx, size, font)
    w = ctx.text_extents(s).x_advance
    if align == 'c':
        x -= w / 2
    elif align == 'r':
        x -= w
    ctx.new_path()
    ctx.move_to(x, y + size * 0.36)
    ctx.text_path(s)
    if stroke:
        ctx.set_source_rgba(*scol)
        ctx.set_line_width(stroke)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*col)
    ctx.fill()
    return w


def t9_line(ctx, tokens, x, y, size, t, corr=None, col=OUT, font=FONT_B, align='c',
            hl=C['yellow'], newcol=None, strike_dur=0.35):
    """Draw a line of words. corr = (index, new_word, t_corr): the word gets struck
    out, then replaced by the T9 suggestion with a yellow marker pop.
    Returns (x_of_corrected_word_centre, y)."""
    words = list(tokens)
    state = None
    if corr:
        ci, new, tc = corr
        if t >= tc:
            words[ci] = new
            state = ('new', pop(t, tc, 0.35))
        elif t >= tc - strike_dur:
            state = ('strike', lin(t, tc - strike_dur, tc))
    space = max(tw(ctx, ' ', size, font), size * 0.32)
    widths = [tw(ctx, w, size, font) for w in words]
    if state and state[0] == 'new':
        widths[corr[0]] += 36
    total = sum(widths) + space * (len(words) - 1)
    cx = x - total / 2 if align == 'c' else (x - total if align == 'r' else x)
    anchor = None
    for i, w in enumerate(words):
        ww = widths[i]
        if corr and i == corr[0]:
            anchor = (cx + ww / 2, y)
            if state and state[0] == 'new':
                k = state[1]
                with tf(ctx, cx + ww / 2, y, max(0.01, k)):
                    box(ctx, -ww / 2 + 4, -size * 0.62, ww - 8, size * 1.24, hl, r=12, lw=0)
                    text(ctx, w, 0, 0, size, newcol or col, font, align='c')
            else:
                text(ctx, w, cx, y, size, col, font, align='l')
                if state and state[0] == 'strike':
                    line(ctx, cx - 6, y, cx - 6 + (ww + 12) * state[1], y, C['red'], max(5, size * 0.12))
        else:
            text(ctx, w, cx, y, size, col, font, align='l')
        cx += ww + space
    return anchor


# ---------------------------------------------------------------- characters
def _eye(ctx, x, y, r, pr, look, closed=False, kind='open'):
    if closed or kind == 'blink':
        line(ctx, x - r * 0.9, y + 2, x + r * 0.9, y + 2, OUT, 6)
        return
    if kind == 'happy':  # ^ ^
        arcline(ctx, x, y + 10, r * 0.85, PI * 1.15, PI * 1.85, OUT, 7)
        return
    if kind == 'shut':  # u u
        arcline(ctx, x, y - 6, r * 0.8, PI * 0.15, PI * 0.85, OUT, 7)
        return
    circle(ctx, x, y, r, C['white'], 5)
    circle(ctx, x + look[0] * r * 0.35, y + look[1] * r * 0.35, pr, OUT, 0)
    circle(ctx, x + look[0] * r * 0.35 - pr * 0.35, y + look[1] * r * 0.35 - pr * 0.4, pr * 0.3, C['white'], 0)


def person(ctx, x, y, s=1.0, skin=None, hair=None, shirt=None, style='short', expr='neutral', t=0.0,
           look=(0, 0), mustache=False, glasses=False, tie=None, coat=False, bob=True, phase=0.0,
           arms='down', hood=False, hand_prop=None, flip=False):
    """Bust character. (x, y) = bottom centre of torso. Head centre is ~330*s above."""
    skin = skin or C['skin1']
    hair = hair or C['brown']
    shirt = shirt or C['teal']
    dy = math.sin(t * 2.2 + phase) * 4 if bob else 0
    ctx.save()
    ctx.translate(x, y + dy)
    ctx.scale(-s if flip else s, s)
    hr, hy = 95, -330
    darker = tuple(max(0, c * 0.85) for c in shirt[:3]) + (1,)

    if style == 'long':
        box(ctx, -112, hy - 40, 224, 210, hair, r=70)
    if style == 'bun':
        circle(ctx, 0, hy - hr - 18, 42, hair)

    # neck + torso
    box(ctx, -28, -262, 56, 60, skin, r=12)
    torso = coat and C['coat'] or shirt
    ctx.new_path()
    rrect(ctx, -135, -225, 270, 300, 80)
    fs(ctx, torso)
    if coat:
        poly(ctx, [(-40, -222), (40, -222), (0, -150)], shirt, 5)
        line(ctx, -40, -222, -10, -60, OUT, 5)
        line(ctx, 40, -222, 10, -60, OUT, 5)
    if hood:
        ctx.new_path()
        ctx.move_to(-70, -222)
        ctx.curve_to(-60, -180, 60, -180, 70, -222)
        ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
        line(ctx, -22, -195, -26, -140, C['white'], 6)
        line(ctx, 22, -195, 26, -140, C['white'], 6)
    if tie:
        ctx.new_path()
        ctx.move_to(-30, -222); ctx.line_to(0, -190); ctx.line_to(30, -222)
        ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
        poly(ctx, [(0, -195), (-16, -175), (0, -90), (16, -175)], tie, 4)

    # arms
    if arms == 'down':
        for sx in (-1, 1):
            box(ctx, sx * 150 - 28, -195, 56, 190, darker if not coat else C['coat'], r=28)
            circle(ctx, sx * 150, -5, 28, skin, 5)
    elif arms == 'up':
        for sx in (-1, 1):
            with tf(ctx, sx * 128, -190, 1, rot=sx * 2.6):
                box(ctx, -28, -10, 56, 170, darker if not coat else C['coat'], r=28)
                circle(ctx, 0, 165, 28, skin, 5)
    elif arms == 'hold':  # hands in front of chest
        for sx in (-1, 1):
            box(ctx, sx * 150 - 28, -195, 56, 130, darker if not coat else C['coat'], r=28)
            with tf(ctx, sx * 120, -80, 1, rot=-sx * 1.2):
                box(ctx, -26, -20, 52, 110, darker if not coat else C['coat'], r=26)
            circle(ctx, sx * 50, -100, 28, skin, 5)
        if hand_prop:
            hand_prop(ctx)

    # head
    circle(ctx, -hr + 2, hy + 12, 20, skin, 5)
    circle(ctx, hr - 2, hy + 12, 20, skin, 5)
    circle(ctx, 0, hy, hr, skin, LW)

    # hair front
    if style in ('short', 'long', 'bun', 'cap'):
        ctx.new_path()
        ctx.move_to(-hr - 6, hy + 10)
        ctx.arc(0, hy, hr + 7, PI * 1.02, PI * 1.98)
        if style == 'long':
            ctx.line_to(hr + 14, hy + 120)
            ctx.line_to(hr - 22, hy + 120)
            ctx.line_to(hr - 26, hy - 20)
        else:
            ctx.line_to(hr - 4, hy - 2)
        ctx.curve_to(60, hy - 70, 30, hy - 25, 5, hy - 52)
        ctx.curve_to(-25, hy - 28, -60, hy - 70, -hr + 22 if style == 'long' else -hr + 4,
                     hy - 20 if style == 'long' else hy - 2)
        if style == 'long':
            ctx.line_to(-hr + 26, hy + 120)
            ctx.line_to(-hr - 14, hy + 120)
        ctx.close_path()
        fs(ctx, hair)
    elif style == 'spiky':
        pts = [(-hr - 6, hy + 5)]
        for i in range(9):
            a = PI * (1.0 + i / 8)
            rr = hr + (34 if i % 2 else 6)
            pts.append((math.cos(a) * rr, hy + math.sin(a) * rr))
        pts += [(hr + 6, hy + 5), (50, hy - 40), (0, hy - 55), (-50, hy - 40)]
        poly(ctx, pts, hair)
    elif style == 'bald':
        ellipse(ctx, -hr + 8, hy - 10, 18, 30, hair, 5)
        ellipse(ctx, hr - 8, hy - 10, 18, 30, hair, 5)
    if style == 'cap':
        ctx.new_path()
        ctx.arc(0, hy - 10, hr + 10, PI, 2 * PI)
        ctx.close_path()
        fs(ctx, C['blue'])
        box(ctx, 20, hy - 22, 120, 22, C['blue'], r=10)

    # face
    blink = ((t + phase * 1.7 + 1.3) % 3.9) < 0.11
    ex, ey = 36, hy - 2
    eye_kind = 'blink' if blink else 'open'
    r, pr = 25, 10
    if expr in ('shock', 'sweat'):
        r, pr = 30, 8
    if expr in ('laugh', 'happyclosed'):
        eye_kind = 'happy'
    if expr in ('sing', 'relief'):
        eye_kind = 'shut'
    for sx in (-1, 1):
        _eye(ctx, sx * ex, ey, r, pr, look, kind=eye_kind)
    # brows
    if expr in ('shock', 'sweat'):
        for sx in (-1, 1):
            arcline(ctx, sx * ex, ey - 22, 26, PI * 1.25, PI * 1.75, OUT, 6)
    elif expr in ('sad', 'cry', 'cryhappy'):
        for sx in (-1, 1):
            line(ctx, sx * (ex - 18), ey - 40, sx * (ex + 18), ey - 48 + 18 * 0.4, OUT, 6)
    elif expr == 'angry':
        for sx in (-1, 1):
            line(ctx, sx * (ex - 20), ey - 30, sx * (ex + 20), ey - 44, OUT, 7)
    # blush
    for sx in (-1, 1):
        ellipse(ctx, sx * 58, hy + 32, 18, 11, C['blush'], 0)
    # nose
    arcline(ctx, 0, hy + 22, 9, PI * 0.1, PI * 0.9, OUT, 5)
    if glasses:
        for sx in (-1, 1):
            ctx.new_path(); ctx.arc(sx * ex, ey, 33, 0, 2 * PI)
            ctx.set_source_rgba(*OUT); ctx.set_line_width(5); ctx.stroke()
        line(ctx, -ex + 33, ey, ex - 33, ey, OUT, 5)
    if mustache:
        for sx in (-1, 1):
            ellipse(ctx, sx * 20, hy + 42, 26, 11, C['brown'], 4)
    # mouth
    my = hy + 52
    if expr in ('shock', 'sweat'):
        ellipse(ctx, 0, my + 4, 14, 20, C['mouth'], 5)
    elif expr in ('happy', 'happyclosed'):
        arcline(ctx, 0, my - 14, 24, PI * 0.15, PI * 0.85, OUT, 6)
    elif expr in ('laugh', 'cryhappy'):
        k = 1 + 0.25 * math.sin(t * 22 + phase)
        ctx.new_path()
        ctx.move_to(-30, my - 6)
        ctx.curve_to(-28, my + 34 * k, 28, my + 34 * k, 30, my - 6)
        ctx.close_path()
        fs(ctx, C['mouth'], 5)
        ellipse(ctx, 0, my + 16 * k, 13, 6, C['tongue'], 0)
    elif expr == 'sing':
        k = 1 + 0.35 * math.sin(t * 9 + phase)
        ellipse(ctx, 0, my + 6, 15, 18 * k, C['mouth'], 5)
    elif expr in ('sad', 'cry'):
        arcline(ctx, 0, my + 18, 20, PI * 1.2, PI * 1.8, OUT, 6)
    elif expr == 'blank':
        line(ctx, -16, my + 2, 16, my + 2, OUT, 6)
    elif expr == 'relief':
        ellipse(ctx, 0, my + 4, 10, 8, C['mouth'], 4)
    else:
        arcline(ctx, 0, my - 8, 16, PI * 0.2, PI * 0.8, OUT, 6)
    if expr in ('cry', 'cryhappy'):
        for sx in (-1, 1):
            L = 40 + 60 * ((t * 0.9 + (sx + 1) * 0.3) % 1.0)
            box(ctx, sx * ex - 7, ey + 18, 14, L, C['tear'], r=7, lw=0)
    if expr == 'sweat':
        k = (t * 0.8) % 1.0
        with tf(ctx, 72, hy - 40 + k * 40):
            ctx.new_path(); ctx.move_to(0, -18); ctx.curve_to(14, 0, 12, 14, 0, 14)
            ctx.curve_to(-12, 14, -14, 0, 0, -18); fs(ctx, C['tear'], 4)
    ctx.restore()


# ---------------------------------------------------------------- mascot
def mascot(ctx, x, y, s=1.0, t=0.0, expr='smug', wink=False):
    """T9 — a yellow keypad key with a face."""
    with tf(ctx, x, y + math.sin(t * 4) * 6 * s, s):
        box(ctx, -70, -70, 140, 140, C['yellow'], r=34)
        box(ctx, -58, 40, 116, 18, hx('E8B92A'), r=8, lw=0)
        text(ctx, 'Т9', 0, 22, 46, OUT)
        for sx in (-1, 1):
            if wink and sx == 1:
                arcline(ctx, sx * 26, -26, 12, PI * 1.15, PI * 1.85, OUT, 6)
            else:
                circle(ctx, sx * 26, -30, 13, C['white'], 4)
                circle(ctx, sx * 26 + 3, -29, 6, OUT, 0)
        if expr == 'smug':
            arcline(ctx, 8, -18, 13, PI * 0.1, PI * 0.8, OUT, 5)


def sparkle(ctx, x, y, r, col=None, rot=0.0):
    col = col or C['white']
    with tf(ctx, x, y, 1, rot=rot):
        ctx.new_path()
        for i in range(8):
            a = i * PI / 4
            rr = r if i % 2 == 0 else r * 0.35
            ctx.line_to(math.cos(a) * rr, math.sin(a) * rr)
        ctx.close_path()
        fs(ctx, col, 4)


# ---------------------------------------------------------------- props / scenery
def phone(ctx, x, y, w, h):
    """Smartphone centred at x, top y. Returns screen rect."""
    box(ctx, x - w / 2, y, w, h, C['black'], r=70, lw=8)
    sx, sy, sw, sh = x - w / 2 + 24, y + 24, w - 48, h - 48
    box(ctx, sx, sy, sw, sh, hx('F4F6FA'), r=50, lw=0)
    box(ctx, x - 70, y + 30, 140, 30, C['black'], r=15, lw=0)
    return sx, sy, sw, sh


def bubble(ctx, x, y, w, h, col, side='right', lw=5):
    ctx.new_path()
    rrect(ctx, x, y, w, h, min(40, h / 2))
    if side == 'right':
        ctx.move_to(x + w - 40, y + h - 4); ctx.line_to(x + w + 18, y + h + 14); ctx.line_to(x + w - 8, y + h - 30)
    elif side == 'left':
        ctx.move_to(x + 40, y + h - 4); ctx.line_to(x - 18, y + h + 14); ctx.line_to(x + 8, y + h - 30)
    elif side == 'down':
        ctx.move_to(x + w * 0.3, y + h - 4); ctx.line_to(x + w * 0.22, y + h + 50); ctx.line_to(x + w * 0.45, y + h - 4)
    fs(ctx, col, lw)


def speech(ctx, x, y, w, h, tail_x, tail_y, col=None):
    col = col or C['white']
    ctx.new_path()
    rrect(ctx, x, y, w, h, 50)
    fs(ctx, col, 6)
    cx = clamp(tail_x, x + 60, x + w - 60)
    poly(ctx, [(cx - 30, y + h - 6), (tail_x, tail_y), (cx + 30, y + h - 6)], col, 6)
    # hide seam
    box(ctx, cx - 26, y + h - 12, 52, 10, col, lw=0)


def ceiling(ctx, col=None, lamps=True):
    col = col or hx('F7F1E3')
    poly(ctx, [(0, 0), (W, 0), (W, 160), (0, 160)], col, 0)
    line(ctx, 0, 160, W, 160, hx('D9CCB0'), 6)
    if lamps:
        for lx in (180, 620):
            poly(ctx, [(lx, 40), (lx + 260, 25), (lx + 230, 75), (lx - 20, 92)], C['white'], 4)


def room(ctx, wall=None, floor=None, floor_y=1230, window=(700, 330, 300, 360), sky=None, ceil=True):
    wall = wall or C['wall']
    floor = floor or C['floor']
    ctx.set_source_rgba(*wall); ctx.paint()
    box(ctx, 0, floor_y - 260, W, 260, tuple(c * 0.93 for c in wall[:3]) + (1,), lw=0)
    line(ctx, 0, floor_y - 260, W, floor_y - 260, hx('D9CCB0'), 5)
    if ceil:
        ceiling(ctx)
    if window:
        wx, wy, ww, wh = window
        box(ctx, wx, wy, ww, wh, sky or C['sky'], r=6, lw=8)
        circle(ctx, wx + ww * 0.3, wy + wh * 0.35, 30, C['white'], 0)
        circle(ctx, wx + ww * 0.42, wy + wh * 0.33, 38, C['white'], 0)
        line(ctx, wx + ww / 2, wy, wx + ww / 2, wy + wh, OUT, 8)
        line(ctx, wx, wy + wh / 2, wx + ww, wy + wh / 2, OUT, 8)
    box(ctx, -10, floor_y, W + 20, H - floor_y + 10, floor, lw=6)
    for i in range(1, 6):
        yy = floor_y + i * (H - floor_y) / 6 * (1 + i * 0.1)
        line(ctx, 0, yy, W, yy, C['floor2'], 4)


def street(ctx, t=0.0, ground_y=1260):
    ctx.set_source_rgba(*C['sky']); ctx.paint()
    for (cx, cy, s) in ((200, 260, 1.0), (760, 200, 1.3), (520, 380, 0.8)):
        cx2 = (cx + t * 15) % (W + 300) - 150
        for dx, dy, r in ((0, 0, 50), (55, -20, 62), (115, 0, 48)):
            circle(ctx, cx2 + dx * s, cy + dy * s, r * s, C['white'], 0)
    bcols = [hx('E9A46A'), hx('C8D3E6'), hx('E88E7C'), hx('9EC9A8'), hx('E9CF7A')]
    xs = [-20, 200, 420, 640, 860]
    hs = [560, 700, 480, 650, 540]
    for i, bx in enumerate(xs):
        bh = hs[i]
        box(ctx, bx, ground_y - bh, 230, bh + 20, bcols[i], lw=6)
        for r_ in range(int(bh / 110)):
            for c_ in range(3):
                box(ctx, bx + 25 + c_ * 68, ground_y - bh + 40 + r_ * 110, 44, 64, hx('FFF4D6'), r=4, lw=4)
    box(ctx, -10, ground_y, W + 20, 90, hx('C9C2B8'), lw=6)
    box(ctx, -10, ground_y + 90, W + 20, H, hx('5D6470'), lw=6)
    for i in range(6):
        box(ctx, i * 220 - 40, ground_y + 260, 130, 18, C['white'], lw=0)


def table(ctx, y, col=None, h=40):
    col = col or hx('E3B878')
    box(ctx, -20, y, W + 40, h, col, lw=6)
    box(ctx, -20, y + h, W + 40, H, tuple(c * 0.85 for c in col[:3]) + (1,), lw=6)


def bear(ctx, x, y, s=1.0, t=0.0, phase=0.0):
    b, b2 = hx('8B5A3C'), hx('C99A72')
    with tf(ctx, x, y + math.sin(t * 2.5 + phase) * 5, s):
        box(ctx, -120, -210, 240, 300, b, r=90)
        ellipse(ctx, 0, -100, 70, 80, b2, 0)
        hy = -320
        circle(ctx, -72, hy - 70, 34, b)
        circle(ctx, 72, hy - 70, 34, b)
        circle(ctx, -72, hy - 70, 16, b2, 0)
        circle(ctx, 72, hy - 70, 16, b2, 0)
        circle(ctx, 0, hy, 100, b)
        ellipse(ctx, 0, hy + 40, 48, 36, b2, 5)
        ellipse(ctx, 0, hy + 22, 18, 12, OUT, 0)
        arcline(ctx, -10, hy + 44, 10, PI * 0.1, PI * 0.9, OUT, 5)
        arcline(ctx, 10, hy + 44, 10, PI * 0.1, PI * 0.9, OUT, 5)
        blink = ((t + phase) % 3.3) < 0.1
        for sx in (-1, 1):
            if blink:
                line(ctx, sx * 38 - 10, hy - 20, sx * 38 + 10, hy - 20, OUT, 6)
            else:
                circle(ctx, sx * 38, hy - 20, 11, OUT, 0)
                circle(ctx, sx * 38 - 3, hy - 24, 4, C['white'], 0)


def elephant(ctx, x, y, s=1.0, t=0.0):
    g, gp = hx('A7AFB8'), hx('F2A7B8')
    with tf(ctx, x, y, s):
        for sx in (-1, 1):
            with tf(ctx, sx * 130, -10, 1, rot=sx * math.sin(t * 3) * 0.08):
                ellipse(ctx, 0, 0, 95, 120, g)
                ellipse(ctx, sx * 8, 5, 60, 85, gp, 0)
        circle(ctx, 0, 0, 125, g)
        # trunk
        sw = math.sin(t * 2.5) * 25
        ctx.new_path()
        ctx.move_to(-32, 40)
        ctx.curve_to(-40, 160, 30 + sw, 180, 70 + sw, 140)
        ctx.line_to(85 + sw, 162)
        ctx.curve_to(40 + sw, 230, -90, 210, -78 + 0, 50)
        ctx.close_path()
        fs(ctx, g)
        for sx in (-1, 1):
            circle(ctx, sx * 48, -20, 18, C['white'], 5)
            circle(ctx, sx * 48 + 4, -18, 8, OUT, 0)
            ellipse(ctx, sx * 72, 25, 16, 9, C['blush'], 0)


def ghost(ctx, x, y, s=1.0, t=0.0):
    with tf(ctx, x, y + math.sin(t * 3) * 14, s):
        ctx.new_path()
        ctx.move_to(-90, 120)
        ctx.line_to(-90, -20)
        ctx.arc(0, -20, 90, PI, 2 * PI)
        ctx.line_to(90, 120)
        for i in range(4):
            x0 = 90 - i * 45
            ctx.curve_to(x0 - 10, 150, x0 - 35, 150, x0 - 45, 120)
        ctx.close_path()
        fs(ctx, hx('FAFAFF'))
        for sx in (-1, 1):
            ellipse(ctx, sx * 30, -30, 14, 20, OUT, 0)
        ellipse(ctx, 0, 20, 14, 18, OUT, 0)


def fish(ctx, x, y, s=1.0, t=0.0):
    with tf(ctx, x, y, s, rot=math.sin(t * 6) * 0.08):
        poly(ctx, [(110, 0), (190, -60), (175, 0), (190, 60)], hx('E8873A'))
        ellipse(ctx, 0, 0, 140, 80, hx('9CC15A'))
        for i in range(4):
            box(ctx, -60 + i * 42, -70, 16, 140, hx('4E7A35', 0.7), r=8, lw=0)
        ellipse(ctx, 0, 0, 140, 80, hx('000000', 0), 6)
        poly(ctx, [(-20, -70), (40, -120), (80, -60)], hx('E8873A'))
        circle(ctx, -80, -15, 18, C['white'], 5)
        circle(ctx, -84, -15, 8, OUT, 0)
        arcline(ctx, -122, 20, 14, PI * 1.6, PI * 2.3, OUT, 5)


def hammer(ctx, x, y, s=1.0, rot=0.0):
    with tf(ctx, x, y, s, rot=rot):
        box(ctx, -18, -40, 36, 260, hx('C98B4E'), r=12)
        box(ctx, -110, -110, 220, 80, hx('8A919C'), r=14)
        box(ctx, -110, -110, 40, 80, hx('6E7480'), r=10)


def bread(ctx, x, y, s=1.0):
    with tf(ctx, x, y, s):
        box(ctx, -120, -50, 240, 100, hx('D99A4E'), r=50)
        for i in range(3):
            line(ctx, -60 + i * 50, -40, -40 + i * 50, 30, hx('A86A2E'), 7)


def milk(ctx, x, y, s=1.0):
    with tf(ctx, x, y, s):
        poly(ctx, [(-55, -120), (55, -120), (55, 120), (-55, 120)], C['white'])
        poly(ctx, [(-55, -120), (0, -175), (55, -120)], C['blue'])
        box(ctx, -55, -30, 110, 60, C['blue'], lw=4)
        text(ctx, 'МОЛОКО', 0, 0, 22, C['white'])


def note(ctx, x, y, s=1.0, col=None):
    col = col or OUT
    with tf(ctx, x, y, s):
        ellipse(ctx, 0, 0, 22, 16, col, 0)
        line(ctx, 20, 0, 20, -80, col, 7)
        line(ctx, 20, -80, 46, -60, col, 7)


def ambulance(ctx, x, y, s=1.0, t=0.0):
    with tf(ctx, x, y, s):
        box(ctx, -300, -260, 420, 260, C['white'], r=24)
        poly(ctx, [(120, -200), (230, -200), (300, -110), (300, 0), (120, 0)], C['white'])
        poly(ctx, [(140, -180), (220, -180), (275, -110), (140, -110)], C['sky'], 5)
        box(ctx, -300, -120, 600, 40, C['red'], lw=4)
        box(ctx, -150, -230, 110, 110, C['white'], lw=0)
        box(ctx, -125, -205, 60, 60 * 0 + 60, C['red'], lw=0)
        box(ctx, -125 - 0, -205 + 0, 60, 60, C['red'], lw=0)
        box(ctx, -145, -190, 100, 30, C['red'], lw=0)
        box(ctx, -110, -225, 30, 100, C['red'], lw=0)
        on = int(t * 6) % 2
        box(ctx, -60, -300, 90, 40, hx('4A8FD8') if on else hx('9CC3F0'), r=10)
        box(ctx, 40, -300, 70, 40, hx('E5484D') if not on else hx('F2A0A3'), r=10)
        for wx in (-180, 180):
            circle(ctx, wx, 0, 60, C['black'])
            circle(ctx, wx, 0, 26, C['grey'], 5)


def bus(ctx, x, y, s=1.0):
    with tf(ctx, x, y, s):
        box(ctx, -420, -360, 840, 360, C['yellow'], r=40)
        for i in range(5):
            box(ctx, -380 + i * 140, -320, 110, 120, C['sky'], r=12, lw=5)
        box(ctx, 330, -320, 70, 260, C['sky'], r=10, lw=5)
        box(ctx, -420, -150, 840, 30, C['orange'], lw=4)
        for wx in (-260, 250):
            circle(ctx, wx, 0, 70, C['black'])
            circle(ctx, wx, 0, 30, C['grey'], 5)


def rocket(ctx, x, y, s=1.0, shake=0.0):
    with tf(ctx, x + shake, y, s):
        for sx in (-1, 1):
            poly(ctx, [(sx * 90, 60), (sx * 190, 220), (sx * 190, 280), (sx * 90, 240)], C['red'])
        ctx.new_path()
        ctx.move_to(-100, 260)
        ctx.line_to(-100, -250)
        ctx.curve_to(-100, -400, 0, -520, 0, -520)
        ctx.curve_to(0, -520, 100, -400, 100, -250)
        ctx.line_to(100, 260)
        ctx.close_path()
        fs(ctx, C['white'])
        ctx.save()
        ctx.new_path(); ctx.move_to(-100, -250); ctx.curve_to(-100, -400, 0, -520, 0, -520)
        ctx.curve_to(0, -520, 100, -400, 100, -250); ctx.close_path(); fs(ctx, C['red'])
        ctx.restore()
        circle(ctx, 0, -130, 50, C['sky'], 8)
        box(ctx, -100, 120, 200, 30, C['blue'], lw=4)
        text(ctx, 'Т9', 0, 30, 54, C['blue'])
        box(ctx, -60, 260, 120, 50, C['dgrey'], lw=6)


def tv(ctx, x, y, w, h, on=True, screen=None):
    box(ctx, x - w / 2, y - h / 2, w, h, C['black'], r=24, lw=6)
    box(ctx, x - w / 2 + 18, y - h / 2 + 18, w - 36, h - 36, screen or (C['blue'] if on else C['dgrey']), r=12, lw=0)
    line(ctx, x - 30, y + h / 2, x - 60, y + h / 2 + 40, OUT, 8)
    line(ctx, x + 30, y + h / 2, x + 60, y + h / 2 + 40, OUT, 8)


def smoke(ctx, x, y, r, a=1.0):
    circle(ctx, x, y, r, hx('EDEDED', a), 0)


def chip(ctx, label, x=45, y=165):
    setfont(ctx, 40, FONT_B)
    w = ctx.text_extents(label).x_advance + 56
    box(ctx, x, y, w, 76, C['white'], r=16, lw=6)
    ctx.save(); rrect(ctx, x, y, w, 76, 16); ctx.clip()
    box(ctx, x, y, w, 12, C['green'], lw=0)
    ctx.restore()
    rrect(ctx, x, y, w, 76, 16); ctx.set_source_rgba(*OUT); ctx.set_line_width(6); ctx.stroke()
    text(ctx, label, x + w / 2, y + 42, 40, OUT)
