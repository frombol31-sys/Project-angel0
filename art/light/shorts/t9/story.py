"""Script + per-scene drawing for «Что если Т9 срабатывал всегда»."""
import math, random
from draw import *

# ------------------------------------------------------------------ helpers
SPACE_K = 0.32


def words_w(ctx, tokens, size, font=FONT_B, extra=0):
    sp = max(tw(ctx, ' ', size, font), size * SPACE_K)
    return sum(tw(ctx, w, size, font) for w in tokens) + sp * (len(tokens) - 1) + extra


def cur_tokens(tokens, corr, t):
    if corr and t >= corr[2]:
        tk = list(tokens); tk[corr[0]] = corr[1]
        return tk, 36
    return list(tokens), 0


def chat_msg(ctx, side, y, tokens, t, t_in, corr=None, size=50, scr=None, col=None, tcol=None,
             typing=None):
    """A chat bubble inside the phone screen rect `scr`. typing=(t0,t1) types chars."""
    if t < t_in:
        return
    sx, sy, sw, sh = scr
    k = pop(t, t_in, 0.3)
    shown = tokens
    if typing and t < typing[1]:
        full = ' '.join(tokens)
        n = int(len(full) * lin(t, typing[0], typing[1]))
        shown = [full[:max(1, n)] + '|']
        corr = None
    tk, extra = cur_tokens(shown, corr, t)
    w = words_w(ctx, tk, size, extra=extra) + 70
    h = size * 1.9
    x = sx + sw - w - 40 if side == 'right' else sx + 40
    col = col or (C['blue'] if side == 'right' else hx('E4E8EF'))
    tcol = tcol or (C['white'] if side == 'right' else OUT)
    with tf(ctx, x + (w if side == 'right' else 0), y + h, k):
        bubble(ctx, -w if side == 'right' else 0, -h, w, h, col, side, lw=0)
        t9_line(ctx, shown, (-w / 2 if side == 'right' else w / 2), -h / 2, size, t, corr=corr, col=tcol,
                newcol=OUT)


def screen_header(ctx, scr, name, avatar):
    sx, sy, sw, sh = scr
    box(ctx, sx, sy + 70, sw, 120, C['white'], lw=0)
    line(ctx, sx, sy + 190, sx + sw, sy + 190, hx('DDE2EA'), 4)
    avatar(ctx, sx + 90, sy + 130)
    text(ctx, name, sx + 150, sy + 130, 44, OUT, align='l')


def grid_bg(ctx, col=None, step=72):
    ctx.set_source_rgba(*(col or C['navy'])); ctx.paint()
    for i in range(0, W, step):
        line(ctx, i, 0, i, H, hx('FFFFFF', 0.06), 2)
    for j in range(0, H, step):
        line(ctx, 0, j, W, j, hx('FFFFFF', 0.06), 2)


def ha(ctx, x, y, size, t, t0, col=None):
    if t < t0:
        return
    k = lin(t, t0, t0 + 1.4)
    a = 1 - k
    with tf(ctx, x, y - k * 220, 0.6 + 0.6 * pop(t, t0, 0.25)):
        text(ctx, 'ХА', 0, 0, size, (col or C['yellow'])[:3] + (a,), stroke=10, scol=OUT[:3] + (a,))


def poof(ctx, x, y, t, t0, r=90):
    if t < t0 or t > t0 + 0.5:
        return
    k = lin(t, t0, t0 + 0.5)
    for i in range(7):
        a = i * 2 * PI / 7
        circle(ctx, x + math.cos(a) * r * k, y + math.sin(a) * r * k, 26 * (1 - k) + 4, hx('FFFFFF', 1 - k), 0)


def cloud(ctx, x, y, w, h, col=None):
    col = col or C['white']
    ctx.new_path()
    n = 9
    for i in range(n):
        a = 2 * PI * i / n
        cx, cy = x + w / 2 + math.cos(a) * w * 0.42, y + h / 2 + math.sin(a) * h * 0.36
        ctx.new_sub_path(); ctx.arc(cx, cy, min(w, h) * 0.26, 0, 2 * PI)
    fs(ctx, col, 6)
    box(ctx, x + w * 0.12, y + h * 0.18, w * 0.76, h * 0.64, col, r=40, lw=0)


# ------------------------------------------------------------------ scenes
SCENES = []


def scene(name, lines, chip=None, zoom=(1.0, 1.05), focus=(540, 960), cuts=None, sfx=None):
    def deco(fn):
        SCENES.append(dict(name=name, lines=lines, chip=chip, draw=fn, zoom=zoom, focus=focus,
                           cuts=cuts or (lambda S: []), sfx=sfx or (lambda S: [])))
        return fn
    return deco


HERO = dict(skin=C['skin1'], hair=C['brown'], shirt=C['teal'], style='short', hood=True)


def hero(ctx, x, y, s, t, expr='neutral', **kw):
    d = dict(HERO); d.update(kw)
    person(ctx, x, y, s, expr=expr, t=t, **d)


# 1 — hook ------------------------------------------------------------
@scene('hook', [
    ("Что если *Т9* срабатывал *всегда?*", {}),
    ("Даже там, где *совсем* не надо.", {}),
], zoom=(1.0, 1.06), focus=(540, 800),
    sfx=lambda S: [(0.0, 'pop'), (S.w(1, 'совсем'), 'ding'), (S.w(1, 'совсем') + 0.35, 'boing')])
def d_hook(ctx, t, S):
    grid_bg(ctx)
    tc = S.w(1, 'совсем')
    k = pop(t, 0.0, 0.45)
    with tf(ctx, 540, 1000, max(k, 0.01)):
        with tf(ctx, -540, -1000):
            scr = phone(ctx, 540, 380, 640, 1120)
            screen_header(ctx, scr, 'Друг', lambda c, x, y: circle(c, x, y, 40, C['orange'], 5))
            chat_msg(ctx, 'left', 640, ['Идёшь', 'гулять?'], t, 0.2, scr=scr)
            chat_msg(ctx, 'right', 820, ['Ок'], t, 0.9, corr=(0, 'Окунь', tc), scr=scr, size=64)
    if t >= tc + 0.3:
        kk = pop(t, tc + 0.3, 0.5)
        fish(ctx, 700 + 80 * kk, 1200 - 120 * kk, 1.1 * kk, t)
    if t >= tc:
        mascot(ctx, 230, 1300, 1.25 * pop(t, tc, 0.35), t)
        for i, (sx, sy) in enumerate(((150, 1150), (330, 1180), (900, 900))):
            sparkle(ctx, sx, sy, 26 * pop(t, tc + 0.1 * i), C['yellow'], t)


# 2 — message to mom --------------------------------------------------
@scene('msg', [
    ("Утром ты пишешь *маме:*", {}),
    ("«Мам, я *скоро* буду».", {}),
    ("Но *Т9* исправляет на…", {}),
    ("«Мам, я *скорая* буду».", {'pause': 0.35}),
], chip='ДЕНЬ 1', zoom=(1.0, 1.08), focus=(540, 900),
    sfx=lambda S: [(S.L[1], 'type'), (S.L[3] + 0.1, 'ding'), (S.end[3] + 0.05, 'pop')])
def d_msg(ctx, t, S):
    room(ctx, wall=hx('F4D9C6'), window=(60, 260, 260, 340))
    scr = phone(ctx, 560, 300, 820, 1320)
    screen_header(ctx, scr, 'Мама', lambda c, x, y: (circle(c, x, y, 40, C['pink'], 5),
                                                     text(c, 'М', x, y, 40, C['white'])))
    chat_msg(ctx, 'left', 560, ['Ты', 'где?'], t, 0.1, scr=scr)
    chat_msg(ctx, 'right', 760, ['Мам,', 'я', 'скоро', 'буду'], t, S.L[1], scr=scr,
             corr=(2, 'скорая', S.L[3] + 0.1), typing=(S.L[1], S.L[1] + 1.1))
    if t > S.L[1] + 1.3:
        text(ctx, 'Доставлено', scr[0] + scr[2] - 50, 900, 28, C['dgrey'], FONT_M, align='r')
    chat_msg(ctx, 'left', 960, ['ЧТО?!'], t, S.end[3] + 0.05, scr=scr, size=60)
    if t > S.L[3]:
        mascot(ctx, 930, 1500, 1.1 * pop(t, S.L[3] + 0.1), t, wink=True)


# 3 — ambulance -------------------------------------------------------
@scene('amb', [
    ("Через пять минут у подъезда уже стоит *скорая.*", {}),
    ("А мама *плачет* и *гордится.*", {'pause': 0.3}),
], zoom=(1.0, 1.05), focus=(540, 1200),
    sfx=lambda S: [(0.1, 'siren'), (S.L[1], 'pop')])
def d_amb(ctx, t, S):
    street(ctx, t)
    ta = S.w(0, 'скорая')
    k = ease_out(lin(t, 0.1, max(0.6, ta)))
    ambulance(ctx, 1500 - 950 * k, 1400, 1.0, t)
    hero(ctx, 260, 1830, 1.25, t, 'shock')
    if t >= S.L[1]:
        kk = pop(t, S.L[1])
        person(ctx, 810, 1830 + (1 - kk) * 300, 1.25, expr='cryhappy', style='bun', hair=C['auburn'],
               shirt=C['purple'], t=t, phase=1)
        for i in range(3):
            sparkle(ctx, 700 + i * 120, 1450 - (i % 2) * 60, 22 * pop(t, S.L[1] + 0.2 + i * .1), C['yellow'], t)


# 4 — speech ----------------------------------------------------------
@scene('speech', [
    ("Но хуже всего, что Т9 живёт *не только* в телефоне.", {}),
    ("Теперь он исправляет *всё,* что ты *говоришь.*", {}),
    ("Ты говоришь другу: «*Привет!*»", {}),
    ("А звучит: «*Привидение!*»", {'pause': 0.3}),
], zoom=(1.0, 1.06), focus=(540, 1100),
    sfx=lambda S: [(S.L[0] + 0.6, 'pop'), (S.L[2] + 0.6, 'pop'), (S.w(3, 'Привидение'), 'ding'),
                   (S.w(3, 'Привидение') + 0.3, 'boo')])
def d_speech(ctx, t, S):
    room(ctx, wall=hx('EFE6CF'), window=None)
    box(ctx, 120, 280, 840, 420, C['board'], r=10, lw=10)
    box(ctx, 100, 690, 880, 26, hx('B98A55'), lw=5)
    tc = S.w(3, 'Привидение')
    hero(ctx, 290, 1800, 1.3, t, 'happy' if t < tc else 'shock')
    person(ctx, 800, 1800, 1.25, skin=C['skin2'], hair=C['black'], shirt=C['orange'], style='cap',
           expr='neutral' if t < tc + 0.2 else 'shock', t=t, phase=2, look=(-0.6, 0))
    if t >= S.L[0] + 0.6:
        mascot(ctx, 530, 1150, 0.75 * pop(t, S.L[0] + 0.6), t)
    if t >= S.L[2] + 0.6:
        k = pop(t, S.L[2] + 0.6)
        with tf(ctx, 300, 1180, k):
            tk, ex = cur_tokens(['Привет!'], (0, 'Привидение!', tc), t)
            w = words_w(ctx, tk, 78, extra=ex) + 90
            speech(ctx, -w / 2 + 120, -300, w, 170, 0, 20)
            t9_line(ctx, ['Привет!'], 120, -215, 78, t, corr=(0, 'Привидение!', tc))
    if t >= tc + 0.3:
        ghost(ctx, 820, 900, 1.2 * pop(t, tc + 0.3, 0.4), t)


# 5 — shop ------------------------------------------------------------
@scene('shop', [
    ("В магазине ты просишь: «Хлеб и *молоко*».", {}),
    ("А вслух выходит: «Хлеб и *молоток*».", {}),
    ("Кассир *молча* пробивает молоток.", {'pause': 0.3}),
], chip='ДЕНЬ 2', zoom=(1.0, 1.06), focus=(540, 1200),
    sfx=lambda S: [(S.w(1, 'молоток'), 'ding'), (S.w(2, 'молча') + 0.35, 'thud'), (S.end[2] - 0.2, 'beep')])
def d_shop(ctx, t, S):
    ctx.set_source_rgba(*hx('DDEFE6')); ctx.paint()
    ceiling(ctx)
    rnd = random.Random(4)
    for sy in (520, 760, 1000):
        x = 30
        while x < W - 80:
            w = rnd.randint(50, 100); h = rnd.randint(90, 170)
            box(ctx, x, sy - h, w, h, rnd.choice([C['red'], C['yellow'], C['blue'], C['green'], C['orange'],
                                                 C['pink'], C['purple']]), r=8, lw=5)
            x += w + 14
        box(ctx, 0, sy, W, 30, hx('B98A55'), lw=5)
    tc = S.w(1, 'молоток')
    person(ctx, 720, 1440, 1.0, skin=C['skin1'], hair=C['blonde'], shirt=C['orange'], style='long',
           expr='blank', t=t, phase=1.5)
    table(ctx, 1400, hx('D7DCE3'))
    bread(ctx, 430, 1360, 0.9)
    th = S.w(2, 'молча')
    if t >= th:
        k = lin(t, th, th + 0.35)
        yy = -300 + (1335 - -300) * (k * k)
        if k >= 1:
            yy = 1335 - 30 * abs(math.sin((t - th - 0.35) * 14)) * math.exp(-(t - th - 0.35) * 6)
        hammer(ctx, 790, yy, 0.8, rot=1.57)
        if t > th + 0.5:
            with tf(ctx, 800, 1200, pop(t, th + 0.5), rot=-0.08):
                box(ctx, -110, -50, 220, 100, C['yellow'], r=14)
                text(ctx, '349 ₽', 0, 0, 52, OUT)
    hero(ctx, 230, 1880, 1.3, t, 'happy' if t < tc else 'shock')
    if t >= 0.2:
        k = pop(t, 0.2)
        with tf(ctx, 540, 400, k):
            tk, ex = cur_tokens(['Хлеб', 'и', 'молоко'], (2, 'молоток', tc), t)
            w = words_w(ctx, tk, 72, extra=ex) + 100
            speech(ctx, -w / 2, -110, w, 180, -200, 150)
            t9_line(ctx, ['Хлеб', 'и', 'молоко'], 0, -20, 72, t, corr=(2, 'молоток', tc))


# 6 — metro -----------------------------------------------------------
@scene('metro', [
    ("В метро объявляют:", {}),
    ("«Осторожно, *двери* закрываются».", {}),
    ("Но Т9 решает *иначе:*", {}),
    ("«Осторожно, *звери* закрываются».", {}),
    ("И вагон заполняют *медведи.*", {'pause': 0.4}),
], zoom=(1.0, 1.05), focus=(540, 1000),
    sfx=lambda S: [(S.L[1] - 0.2, 'chime'), (S.w(3, 'звери'), 'ding')] +
    [(S.w(4, 'медведи') + i * 0.22, 'boing') for i in range(4)])
def d_metro(ctx, t, S):
    ctx.set_source_rgba(*hx('DCE3EA')); ctx.paint()
    box(ctx, -10, -10, W + 20, 170, hx('C4CDD8'), lw=6)
    for wx in (40, 390, 740):
        box(ctx, wx, 470, 300, 380, C['navy2'], r=30, lw=8)
        ctx.save(); rrect(ctx, wx, 470, 300, 380, 30); ctx.clip()
        for i in range(5):
            xx = wx + 300 - ((t * 1400 + i * 170) % 520)
            line(ctx, xx, 520 + i * 70, xx + 120, 520 + i * 70, hx('FFFFFF', 0.35), 6)
        ctx.restore()
    line(ctx, 0, 410, W, 410, C['grey'], 14)
    for hx_ in (150, 420, 690, 960):
        line(ctx, hx_, 410, hx_, 470, C['dgrey'], 6)
        ctx.new_path(); ctx.arc(hx_, 490, 24, 0, 2 * PI); ctx.set_source_rgba(*OUT); ctx.set_line_width(6); ctx.stroke()
    box(ctx, -10, 1180, W + 20, 70, C['blue'], r=20, lw=6)
    box(ctx, -10, 1250, W + 20, 140, hx('3A72B8'), lw=6)
    box(ctx, -10, 1390, W + 20, 600, hx('A3AAB5'), lw=6)
    # LED panel
    box(ctx, 290, 190, 750, 210, hx('15151C'), r=20, lw=8)
    led = hx('FF9F1C')
    if t >= S.L[1] - 0.2:
        text(ctx, 'ОСТОРОЖНО,', 665, 255, 54, led)
        t9_line(ctx, ['ДВЕРИ', 'ЗАКРЫВАЮТСЯ'], 665, 335, 54, t, corr=(0, 'ЗВЕРИ', S.w(3, 'звери')), col=led,
                newcol=OUT)
    tb = S.w(4, 'медведи')
    for i, (bx, by) in enumerate(((150, 1530), (930, 1530), (380, 1560), (720, 1560))):
        if t >= tb + i * 0.22:
            k = pop(t, tb + i * 0.22)
            bear(ctx, bx, by + (1 - k) * 200, 0.78 * max(k, 0.01), t, phase=i)
    hero(ctx, 540, 1820, 1.3, t, 'neutral' if t < tb else 'shock', arms='up' if t >= tb else 'down',
         look=(0, -0.5) if t < S.L[3] else (0, 0))


# 7 — weather ---------------------------------------------------------
def snowflake(ctx, x, y, r):
    for i in range(3):
        a = i * PI / 3
        line(ctx, x - math.cos(a) * r, y - math.sin(a) * r, x + math.cos(a) * r, y + math.sin(a) * r, C['white'], 10)


@scene('weather', [
    ("Синоптик объявляет: «Завтра *снег*».", {}),
    ("Но в эфир выходит: «Завтра *смех*».", {}),
    ("И весь город *хохочет* без остановки.", {'pause': 0.4}),
], chip='ДЕНЬ 3', zoom=(1.0, 1.05), focus=(540, 1000),
    cuts=lambda S: [S.L[2]],
    sfx=lambda S: [(S.w(1, 'смех'), 'ding'), (S.L[2], 'whoosh')])
def d_weather(ctx, t, S):
    tc = S.w(1, 'смех')
    if t < S.L[2]:
        grid_bg(ctx, C['navy2'])
        tv(ctx, 540, 860, 960, 760, screen=hx('7FC4EE'))
        ctx.save(); rrect(ctx, 78, 498, 924, 724, 12); ctx.clip()
        box(ctx, 78, 1060, 924, 200, hx('5FA86A'), lw=0)
        person(ctx, 330, 1320, 0.95, style='bald', hair=C['dgrey'], mustache=True, shirt=C['dgrey'],
               tie=C['red'], expr='happy' if t < tc else 'shock', t=t, look=(0.6, 0))
        with tf(ctx, 760, 760, 1.0):
            box(ctx, -170, -190, 340, 380, C['white'], r=30)
            if t < tc:
                with tf(ctx, 0, -30, 1):
                    ellipse(ctx, 0, 0, 110, 110, C['blue'], 0)
                    snowflake(ctx, 0, 0, 70)
            else:
                k = pop(t, tc)
                with tf(ctx, 0, -30, k):
                    circle(ctx, 0, 0, 110, C['yellow'])
                    for sx in (-1, 1):
                        arcline(ctx, sx * 38, -20, 18, PI * 1.15, PI * 1.85, OUT, 8)
                    ctx.new_path(); ctx.move_to(-55, 20); ctx.curve_to(-50, 85, 50, 85, 55, 20); ctx.close_path()
                    fs(ctx, C['mouth'], 6)
            text(ctx, '−5°' if t < tc else 'ХА°', 0, 130, 60, OUT)
        ctx.restore()
        box(ctx, 80, 1250, 920, 150, C['white'], r=16, lw=8)
        box(ctx, 80, 1250, 230, 150, C['red'], r=16, lw=8)
        text(ctx, 'ЭФИР', 195, 1325, 46, C['white'])
        t9_line(ctx, ['ЗАВТРА', 'СНЕГ'], 650, 1325, 66, t, corr=(1, 'СМЕХ', tc))
    else:
        tt = t - S.L[2]
        street(ctx, t)
        crowd = [(160, 1560, 0.8, C['purple'], 'long', C['black']), (920, 1560, 0.8, C['yellow'], 'bun', C['auburn']),
                 (540, 1500, 0.75, C['pink'], 'cap', C['brown']), (330, 1830, 1.1, C['blue'], 'short', C['blonde']),
                 (760, 1830, 1.1, C['green'], 'bald', C['dgrey'])]
        for i, (x, y, s, sh, st, hr) in enumerate(crowd):
            person(ctx, x, y + math.sin(tt * 14 + i) * 10, s, shirt=sh, style=st, hair=hr,
                   skin=[C['skin1'], C['skin2'], C['skin3']][i % 3], expr='laugh', t=t, phase=i, bob=False,
                   mustache=(st == 'bald'))
        for i in range(10):
            ha(ctx, 120 + (i * 233) % 860, 1150 + (i * 97) % 300, 70 + (i % 3) * 20, t, S.L[2] + 0.15 + i * 0.22,
               [C['yellow'], C['white'], C['pink']][i % 3])


# 8 — hospital --------------------------------------------------------
@scene('hospital', [
    ("Врач пишет рецепт: «*Пить* по две таблетки».", {}),
    ("Т9 меняет всего *одну букву.*", {}),
    ("И теперь пациенты *поют.*", {'pause': 0.5}),
], zoom=(1.0, 1.05), focus=(540, 900),
    cuts=lambda S: [S.L[2]],
    sfx=lambda S: [(S.w(1, 'букву'), 'ding'), (S.L[2], 'whoosh'), (S.L[2] + 0.1, 'sing')])
def d_hospital(ctx, t, S):
    tc = S.w(1, 'букву')
    if t < S.L[2]:
        ctx.set_source_rgba(*hx('2B3140')); ctx.paint()
        with tf(ctx, 540, 900, 1, rot=-0.035):
            box(ctx, -400, -560, 800, 1120, hx('FBF8F0'), r=10, lw=6)
            text(ctx, 'РЕЦЕПТ', -330, -470, 56, OUT, align='l')
            line(ctx, -330, -420, 330, -420, OUT, 5)
            text(ctx, 'Пациент: Иванов И.', -330, -340, 64, hx('2B4A8A'), FONT_H, align='l')
            t9_line(ctx, ['Пить', 'по', '2', 'таблетки'], -330, -200, 92, t, corr=(0, 'Петь', tc),
                    col=hx('2B4A8A'), font=FONT_H, align='l')
            text(ctx, '3 раза в день', -330, -70, 92, hx('2B4A8A'), FONT_H, align='l')
            for i in range(5):
                box(ctx, -330, 40 + i * 70, 560 - (i % 3) * 120, 26, hx('2B2B33'), lw=0)
            ctx.new_path(); ctx.arc(200, 400, 95, 0, 2 * PI)
            ctx.set_source_rgba(*hx('4A6FD8', 0.8)); ctx.set_line_width(10); ctx.stroke()
            text(ctx, 'ВРАЧ', 200, 400, 40, hx('4A6FD8', 0.8))
        if t >= tc:
            mascot(ctx, 880, 1500, 1.1 * pop(t, tc + 0.1), t, wink=True)
    else:
        ctx.set_source_rgba(*hx('D8EEE4')); ctx.paint()
        ceiling(ctx)
        box(ctx, -10, 1300, W + 20, 700, hx('BFD9CC'), lw=6)
        box(ctx, 80, 380, 260, 330, C['sky'], r=8, lw=8)
        box(ctx, 740, 420, 240, 120, C['white'], r=10, lw=6)
        text(ctx, '+', 860, 480, 90, C['red'])
        tt = t - S.L[2]
        for i, (x, y, s) in enumerate(((200, 1620, 0.95), (880, 1620, 0.95), (540, 1830, 1.2))):
            person(ctx, x, y, s, shirt=C['gown'], style=['bald', 'long', 'short'][i],
                   hair=[C['dgrey'], C['blonde'], C['black']][i], skin=[C['skin2'], C['skin1'], C['skin3']][i],
                   expr='sing', arms='up' if int(tt * 2.2 + i) % 2 else 'down', t=t, phase=i)
        for i in range(8):
            t0 = S.L[2] + 0.1 + i * 0.25
            if t >= t0:
                k = lin(t, t0, t0 + 1.6)
                note(ctx, 120 + (i * 271) % 840 + math.sin(t * 5 + i) * 20, 1400 - k * 700, 1.3,
                     OUT[:3] + (1 - k,))


# 9 — rocket ----------------------------------------------------------
@scene('rocket', [
    ("А на космодроме начинается *запуск.*", {}),
    ("Пять.", {'pause': 0.12}), ("Четыре.", {'pause': 0.12}), ("Три.", {'pause': 0.12}),
    ("Два.", {'pause': 0.12}), ("Один.", {'pause': 0.12}),
    ("*Пуск!*", {'pause': 0.3}),
    ("Т9: «*Пусть*».", {'pause': 0.3, 'tts': 'Т-девять: пусть.'}),
    ("И ракета просто… *остаётся стоять.*", {'pause': 0.5}),
], chip='ДЕНЬ 7', zoom=(1.0, 1.08), focus=(560, 1000),
    sfx=lambda S: [(S.L[i], 'tick') for i in range(1, 6)] + [(S.L[6], 'rumble'), (S.L[7], 'ding'),
                                                            (S.L[8] + 0.3, 'fail')])
def d_rocket(ctx, t, S):
    g = cairo.LinearGradient(0, 0, 0, 1500)
    g.add_color_stop_rgb(0, *hx('5B8FD6')[:3]); g.add_color_stop_rgb(1, *hx('BFE3F7')[:3])
    ctx.set_source(g); ctx.paint()
    box(ctx, -10, 1560, W + 20, 500, hx('8CBF6E'), lw=6)
    box(ctx, 260, 1520, 720, 60, C['dgrey'], lw=6)
    # tower
    for i in range(9):
        y = 700 + i * 95
        box(ctx, 230, y, 110, 95, hx('000000', 0), lw=7)
        line(ctx, 230, y, 340, y + 95, OUT, 5)
    box(ctx, 225, 640, 120, 30, C['red'], lw=5)
    shaking = S.L[6] <= t < S.L[8]
    sh = math.sin(t * 70) * 8 if shaking else 0
    # smoke
    if t >= S.L[6]:
        tt = t - S.L[6]
        fade = 1 - lin(t, S.L[8], S.L[8] + 1.2)
        for i in range(12):
            a = (i / 12) * PI
            r = min(1, tt * 1.5) * (160 + (i % 3) * 50)
            smoke(ctx, 620 + math.cos(a) * r * 1.4 * (1 if i % 2 else -1), 1520 - abs(math.sin(a)) * r * 0.4,
                  60 + (i % 4) * 18, fade * 0.95)
    rocket(ctx, 620, 1210, 0.95, shake=sh)
    # countdown
    for i in range(1, 6):
        if S.L[i] <= t < (S.L[i + 1] if i < 5 else S.L[6]):
            k = pop(t, S.L[i], 0.25)
            with tf(ctx, 540, 400, k):
                circle(ctx, 0, 0, 140, C['white'], 8)
                text(ctx, str(6 - i), 0, 4, 170, OUT)
    if t >= S.L[6]:
        k = pop(t, S.L[6], 0.3)
        with tf(ctx, 540, 400, k):
            box(ctx, -330, -110, 660, 220, C['white'], r=40, lw=8)
            t9_line(ctx, ['ПУСК!'], 0, 0, 140, t, corr=(0, 'ПУСТЬ.', S.L[7]), col=C['red'], newcol=OUT)
    if t >= S.L[7]:
        mascot(ctx, 870, 640, 1.0 * pop(t, S.L[7] + 0.1), t, wink=True)
    if t >= S.L[8] + 0.3:
        k = lin(t, S.L[8] + 0.3, S.L[8] + 1.5)
        smoke(ctx, 640 + k * 40, 690 - k * 120, 30 + k * 30, 1 - k)


# 10 — lab ------------------------------------------------------------
@scene('lab', [
    ("Учёные решают *отключить* Т9 навсегда.", {}),
    ("Главный инженер вводит команду:", {}),
    ("«Удалить *Т9*».", {}),
    ("Т9 исправляет на «Удалить *ТВ*».", {'tts': 'Т-девять исправляет на: удалить тэ-вэ.'}),
    ("И все *телевизоры* на планете *исчезают.*", {'pause': 0.6}),
], zoom=(1.0, 1.05), focus=(540, 900),
    cuts=lambda S: [S.L[4]],
    sfx=lambda S: [(S.L[1] + 0.8, 'type'), (S.w(3, 'ТВ'), 'ding'), (S.L[4], 'whoosh')] +
    [(S.L[4] + 0.5 + i * 0.17, 'pop') for i in range(9)])
def d_lab(ctx, t, S):
    tc = S.w(3, 'ТВ')
    if t < S.L[4]:
        ctx.set_source_rgba(*hx('C9D6E8')); ctx.paint()
        ceiling(ctx)
        box(ctx, -10, 1450, W + 20, 600, hx('8E9AAD'), lw=6)
        box(ctx, 110, 280, 860, 640, C['black'], r=30, lw=8)
        box(ctx, 140, 310, 800, 580, hx('0F1A2E'), r=16, lw=0)
        grn = hx('4CF08A')
        text(ctx, '> СИСТЕМА Т9: АКТИВНА', 180, 380, 38, grn, FONT_M, align='l')
        text(ctx, '> ПОКРЫТИЕ: ВЕСЬ МИР', 180, 450, 38, grn, FONT_M, align='l')
        t0, t1 = S.L[1] + 0.8, S.L[2] + 0.4
        if t >= t0:
            if t < t1:
                full = 'УДАЛИТЬ Т9'
                n = int(len(full) * lin(t, t0, t1))
                text(ctx, '> ' + full[:n] + ('_' if int(t * 4) % 2 else ''), 180, 600, 64, grn, FONT_B, align='l')
            else:
                text(ctx, '>', 180, 600, 64, grn, FONT_B, align='l')
                t9_line(ctx, ['УДАЛИТЬ', 'Т9'], 250, 600, 64, t, corr=(1, 'ТВ', tc), col=grn, newcol=OUT, align='l')
        if t >= tc + 0.4:
            text(ctx, 'ВЫПОЛНЕНО!', 180, 760, 44, C['yellow'], FONT_B, align='l')
        person(ctx, 280, 1800, 1.25, hair=C['black'], coat=True, glasses=True, shirt=C['blue'],
               expr='neutral' if t < tc + 0.3 else 'shock', t=t, look=(0.3, -0.6))
        person(ctx, 800, 1800, 1.2, hair=C['auburn'], style='bun', coat=True, glasses=True, shirt=C['pink'],
               skin=C['skin2'], expr='neutral' if t < tc + 0.3 else 'sweat', t=t, phase=2, look=(-0.3, -0.6))
    else:
        grid_bg(ctx)
        text(ctx, 'ПЛАНЕТА ЗЕМЛЯ', 540, 470, 54, C['white'])
        land = hx('5FB37A')
        for (x, y, rx, ry) in ((260, 800, 170, 120), (330, 1000, 90, 170), (640, 760, 200, 110),
                               (700, 980, 120, 160), (880, 1240, 110, 70), (180, 1180, 60, 60)):
            ellipse(ctx, x, y, rx, ry, land, 6)
        tvs = [(230, 760), (330, 1050), (560, 720), (720, 800), (700, 1000), (880, 1240), (180, 1180), (420, 830),
               (800, 700)]
        for i, (x, y) in enumerate(tvs):
            td = S.L[4] + 0.5 + i * 0.17
            if t < td:
                tv(ctx, x, y, 110, 80, screen=hx('7FC4EE'))
            poof(ctx, x, y, t, td)
        if t > S.L[4] + 0.5 + 9 * 0.17 + 0.2:
            text(ctx, 'ТЕЛЕВИЗОРОВ: 0', 540, 1450, 60, C['yellow'])


# 11 — chat with T9 ---------------------------------------------------
@scene('plea', [
    ("Остаётся последний *шанс.*", {}),
    ("Ты пишешь Т9 *лично:*", {}),
    ("«Пожалуйста, *остановись*».", {}),
    ("Т9 думает *секунду* и отвечает:", {}),
    ("«Пожалуйста, *остановка*».", {'pause': 0.2}),
    ("И к тебе подъезжает *автобус.*", {'pause': 0.5}),
], zoom=(1.0, 1.06), focus=(540, 950),
    cuts=lambda S: [S.L[5]],
    sfx=lambda S: [(S.L[1] + 0.4, 'type'), (S.L[2] + 0.9, 'pop'), (S.L[4], 'ding'), (S.L[5], 'whoosh'),
                   (S.L[5] + 0.2, 'brake')])
def d_plea(ctx, t, S):
    if t < S.L[5]:
        grid_bg(ctx, hx('2B2140'))
        scr = phone(ctx, 540, 260, 860, 1400)
        screen_header(ctx, scr, 'Т9', lambda c, x, y: mascot(c, x, y, 0.45, 0))
        sx, sy, sw, sh = scr
        chat_msg(ctx, 'right', 560, ['Пожалуйста,', 'остановись'], t, S.L[1] + 0.4, scr=scr, size=46,
                 typing=(S.L[1] + 0.4, S.L[2] + 0.9))
        if S.L[3] <= t < S.L[4]:
            with tf(ctx, sx + 40, 760, pop(t, S.L[3])):
                bubble(ctx, 0, 0, 200, 90, hx('E4E8EF'), 'left', lw=0)
                for i in range(3):
                    circle(ctx, 55 + i * 45, 45 - 10 * max(0, math.sin(t * 9 - i)), 12, C['dgrey'], 0)
        chat_msg(ctx, 'left', 760, ['Пожалуйста,', 'остановка'], t, S.L[4], scr=scr, size=46,
                 corr=(1, 'остановка', S.L[4]))
        if t >= S.L[4]:
            mascot(ctx, 830, 1500, 1.2 * pop(t, S.L[4] + 0.1), t, wink=True)
    else:
        street(ctx, t)
        tt = t - S.L[5]
        line(ctx, 900, 900, 900, 1350, OUT, 14)
        box(ctx, 820, 760, 160, 160, C['white'], r=20)
        text(ctx, 'А', 900, 820, 80, C['blue'])
        text(ctx, 'ОСТАНОВКА', 900, 885, 22, OUT)
        k = ease_out(lin(tt, 0.0, 1.3))
        bus(ctx, -600 + 1050 * k, 1430, 0.95)
        hero(ctx, 800, 1830, 1.25, t, 'blank')


# 12 — wake up --------------------------------------------------------
@scene('wake', [
    ("Ты *просыпаешься* в холодном поту.", {}),
    ("Фух… это был всего лишь *сон.*", {}),
    ("Но Т9 тихо исправляет: «всего лишь *слон*».", {'pause': 0.2}),
    ("И из-под одеяла на тебя смотрит *слон.*", {'pause': 0.6}),
], chip='УТРО', zoom=(1.0, 1.07), focus=(540, 1200),
    sfx=lambda S: [(0.0, 'whoosh'), (S.w(2, 'слон'), 'ding'), (S.w(3, 'смотрит'), 'trumpet')])
def d_wake(ctx, t, S):
    room(ctx, wall=hx('CFC8EA'), window=(700, 300, 280, 340), floor=hx('B98A60'))
    box(ctx, 60, 1120, 960, 360, hx('8A5A3C'), r=40, lw=8)
    box(ctx, 120, 1300, 330, 160, C['white'], r=50, lw=6)
    tc = S.w(2, 'слон')
    te = S.w(3, 'смотрит')
    if t >= te:
        k = ease_out(lin(t, te, te + 0.5))
        elephant(ctx, 760, 1720 - 330 * k, 0.95, t)
    ex = 'sweat' if t < S.L[1] else ('relief' if t < te else 'shock')
    hero(ctx, 330, 1720, 1.1, t, ex)
    ctx.new_path()
    ctx.move_to(0, 1620); ctx.curve_to(300, 1560, 700, 1600, W, 1580); ctx.line_to(W, H); ctx.line_to(0, H)
    ctx.close_path(); fs(ctx, C['blue'], 8)
    for i in range(6):
        circle(ctx, 80 + i * 180, 1760 + (i % 2) * 90, 26, hx('FFFFFF', 0.5), 0)
    if t >= S.L[1]:
        k = pop(t, S.L[1])
        with tf(ctx, 540, 560, k):
            cloud(ctx, -440, -230, 880, 460)
            for i, (cx, cy, r) in enumerate(((-210, 290, 30), (-260, 360, 18))):
                circle(ctx, cx, cy, r, C['white'], 5)
            text(ctx, 'Это был', 0, -60, 70, OUT)
            t9_line(ctx, ['всего', 'лишь', 'сон'], 0, 40, 70, t, corr=(2, 'слон', tc))
    if t >= tc:
        mascot(ctx, 930, 1020, 0.9 * pop(t, tc + 0.1), t, wink=True)


# 13 — outro ----------------------------------------------------------
@scene('outro', [
    ("Подпишись, если хочешь *продолжение.*", {}),
    ("Ну или просто… *подыши.*", {'pause': 1.0}),
], zoom=(1.0, 1.04), focus=(540, 900),
    sfx=lambda S: [(0.0, 'whoosh'), (S.w(1, 'подыши'), 'ding')])
def d_outro(ctx, t, S):
    grid_bg(ctx)
    tc = S.w(1, 'подыши')
    k = pop(t, 0.1)
    with tf(ctx, 540, 700, k):
        box(ctx, -420, -110, 840, 220, C['red'], r=110, lw=8)
        t9_line(ctx, ['ПОДПИШИСЬ'], 0, 0, 96, t, corr=(0, 'ПОДЫШИ', tc), col=C['white'], newcol=OUT)
    mascot(ctx, 540, 1080, 1.7 * pop(t, 0.4), t, wink=t >= tc)
    for i, (x, y) in enumerate(((200, 950), (880, 980), (300, 1250), (800, 1280))):
        sparkle(ctx, x, y, 30 * pop(t, tc + i * 0.1), C['yellow'], t * 2)
