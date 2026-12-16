"""Сущности ночного поезда в обычном плоском стиле. python3 art/train/entities.py -> entities_sheet.svg"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'blind'))
import gen  # noqa: E402
from gen import FONT, FAM, W, H, rect, svg, person, hero  # noqa: E402

PLASTIC = '#e9e6df'


def head_at(x, y, s):
    return x, y - 535 * s


def conductor(x, y, s=1.0, smile=False):
    """Проводник: тёмно-синяя форма, фуражка, гладкое «пластиковое» лицо без черт."""
    g = person(x, y, s, top='#22314f', pants='#1a2236', skin=PLASTIC, hair='cap', hair_c='#1a2236', eyes='none', mouth='none',
               arms=(6, -6), extras=('buttons',))
    hx, hy = head_at(x, y, s)
    g += (f'<ellipse cx="{hx}" cy="{hy}" rx="{62 * s}" ry="{70 * s}" fill="{PLASTIC}"/>'
          f'<ellipse cx="{hx - 20 * s}" cy="{hy - 22 * s}" rx="{18 * s}" ry="{26 * s}" fill="#fff" opacity="0.55"/>'
          f'<path d="M{hx - 40 * s},{hy - 70 * s} Q{hx},{hy - 120 * s} {hx + 40 * s},{hy - 70 * s} L{hx + 62 * s},{hy - 62 * s} L{hx - 62 * s},{hy - 62 * s} Z" fill="#1a2236"/>'
          f'<ellipse cx="{hx}" cy="{hy - 62 * s}" rx="{78 * s}" ry="{12 * s}" fill="#0f1524"/>'
          f'<circle cx="{hx}" cy="{hy - 88 * s}" r="{9 * s}" fill="#c9a43a"/>')
    if smile:
        g += (f'<path d="M{hx - 50 * s},{hy + 10 * s} Q{hx},{hy + 70 * s} {hx + 50 * s},{hy + 10 * s} Q{hx},{hy + 40 * s} {hx - 50 * s},{hy + 10 * s} Z" fill="#2a0a0a"/>')
    g += rect(x - 30 * s, y - 470 * s, 60 * s, 20 * s, '#c9a43a', rx=4)  # жетон
    return g


def real_conductor(x, y, s=1.0, smile=False):
    """Настоящий проводник: пожилой, седые усы, добрые усталые глаза, синяя форма и фуражка."""
    g = person(x, y, s, top='#22314f', pants='#1a2236', skin='#e3b393', hair='bald', hair_c='#d5d5d0', eyes='see', look=(0, 2),
               mouth='smile' if smile else 'line', brows=None, arms=(6, -6), extras=('buttons', 'mustache'), role='real')
    hx, hy = head_at(x, y, s)
    g += (f'<path d="M{hx - 40 * s},{hy - 70 * s} Q{hx},{hy - 120 * s} {hx + 40 * s},{hy - 70 * s} L{hx + 62 * s},{hy - 52 * s} L{hx - 62 * s},{hy - 52 * s} Z" fill="#1a2236"/>'
          f'<ellipse cx="{hx}" cy="{hy - 52 * s}" rx="{78 * s}" ry="{12 * s}" fill="#0f1524"/>'
          f'<circle cx="{hx}" cy="{hy - 80 * s}" r="{9 * s}" fill="#c9a43a"/>'
          f'<path d="M{hx - 34 * s},{hy + 14 * s} q6,4 12,0 M{hx + 22 * s},{hy + 14 * s} q6,4 12,0" stroke="#b07a5a" stroke-width="{3 * s}" fill="none"/>')
    g += rect(x - 30 * s, y - 470 * s, 60 * s, 20 * s, '#c9a43a', rx=4)
    return g


def watcher(x, y, s=1.0, eyes=True):
    """Наблюдатель: полностью чёрный силуэт в длинном пальто и шляпе. Только едва заметные бледные глаза."""
    k = '#050507'
    g = person(x, y, s, top=k, pants=k, skin=k, hair='short', hair_c=k, eyes='none', mouth='none', arms=(4, -4), shoes=k)
    g += rect(x - 84 * s, y - 230 * s, 168 * s, 170 * s, k, rx=12)
    hx, hy = head_at(x, y, s)
    g += (f'<ellipse cx="{hx}" cy="{hy}" rx="{63 * s}" ry="{71 * s}" fill="{k}"/>'
          f'<path d="M{hx - 58 * s},{hy - 46 * s} Q{hx},{hy - 130 * s} {hx + 58 * s},{hy - 46 * s} Z" fill="{k}"/>'
          f'<ellipse cx="{hx}" cy="{hy - 46 * s}" rx="{92 * s}" ry="{14 * s}" fill="{k}"/>')
    if eyes:
        g += (f'<circle cx="{hx - 20 * s}" cy="{hy + 4 * s}" r="{5 * s}" fill="#d8dde6" opacity="0.8"/>'
              f'<circle cx="{hx + 20 * s}" cy="{hy + 4 * s}" r="{5 * s}" fill="#d8dde6" opacity="0.8"/>')
    return g


def passenger13(x, y, s=1.0):
    """Пассажир с места 13: сидит спиной, в шляпе. Видим затылок."""
    g = [rect(x - 120 * s, y - 520 * s, 240 * s, 520 * s, '#7a2e2e', rx=30 * s),  # кресло
         rect(x - 80 * s, y - 470 * s, 160 * s, 200 * s, '#3a3330', rx=30 * s)]  # плечи в пальто
    hx, hy = x, y - 560 * s
    g.append(f'<ellipse cx="{hx}" cy="{hy}" rx="{56 * s}" ry="{64 * s}" fill="#2b2420"/>'
             f'<path d="M{hx - 52 * s},{hy - 36 * s} Q{hx},{hy - 120 * s} {hx + 52 * s},{hy - 36 * s} Z" fill="#1c1a18"/>'
             f'<ellipse cx="{hx}" cy="{hy - 36 * s}" rx="{86 * s}" ry="{14 * s}" fill="#141210"/>'
             + rect(x - 52 * s, y - 610 * s, 104 * s, 10 * s, '#5a2020'))
    g.append(rect(x - 60 * s, y - 110 * s, 120 * s, 60 * s, '#f2ead8', rx=8)
             + f'<text x="{x}" y="{y - 66 * s}" {FONT} font-size="{40 * s:.0f}" fill="#7a2e2e" text-anchor="middle">13</text>')
    return ''.join(g)


def mimic(x, y, s=1.0, reveal=1.0):
    """Мимик в облике сестры: слишком широкая улыбка, крошечные зрачки."""
    g = person(x, y, s, top='#d98aa0', pants='#2f3b52', skin='#efc7a4', hair='pony', hair_c='#6b4a2b', eyes='see', mouth='none',
               brows='up', arms=(8, -8))
    hx, hy = head_at(x, y, s)
    w = 30 + 34 * reveal
    g += (f'<circle cx="{hx - 24 * s}" cy="{hy + 5 * s}" r="15" fill="#fff" transform="scale(1)"/>'
          f'<circle cx="{hx + 24 * s}" cy="{hy + 5 * s}" r="{15 * s}" fill="#fff"/><circle cx="{hx - 24 * s}" cy="{hy + 5 * s}" r="{15 * s}" fill="#fff"/>'
          f'<circle cx="{hx - 24 * s}" cy="{hy + 5 * s}" r="{3 * s}" fill="#111"/><circle cx="{hx + 24 * s}" cy="{hy + 5 * s}" r="{3 * s}" fill="#111"/>'
          f'<path d="M{hx - w * s},{hy + 28 * s} Q{hx},{hy + (60 + 30 * reveal) * s} {hx + w * s},{hy + 28 * s} Q{hx},{hy + 46 * s} {hx - w * s},{hy + 28 * s} Z" fill="#3a0a10"/>'
          + ''.join(f'<rect x="{hx + (-w + 8 + i * (2 * w - 16) / 7) * s:.1f}" y="{hy + 34 * s:.1f}" width="{5 * s:.1f}" height="{9 * s:.1f}" fill="#f2ead8"/>'
                    for i in range(8)))
    return g


def train_window(x, y, w, h, show_ghost=False):
    g = [rect(x - 14, y - 14, w + 28, h + 28, '#8a8f96', rx=24), rect(x, y, w, h, '#0b0f1c', rx=16),
         rect(x + 20, y + 20, w * 0.35, h - 40, '#1d2438', rx=10, extra='opacity="0.6"')]
    if show_ghost:
        g.append(f'<g opacity="0.35">{rect(x + w * 0.55, y + h * 0.3, w * 0.3, h * 0.6, "#7a2e2e", rx=12)}</g>')
    return ''.join(g)


def seeker_hand(x, y, s=1.0):
    """Тот, кто ищет в темноте: виден только край силуэта и рука со слишком многими пальцами на поручне."""
    g = [rect(x - 300 * s, y - 20 * s, 600 * s, 24 * s, '#a9b0b8', rx=12)]  # поручень
    g.append(f'<ellipse cx="{x}" cy="{y + 30 * s}" rx="{70 * s}" ry="{40 * s}" fill="#0a0a0c"/>')
    for i in range(7):
        ang = -60 + i * 20
        import math
        fx = x + math.sin(math.radians(ang)) * 90 * s
        fy = y + 30 * s - math.cos(math.radians(ang)) * 70 * s
        g.append(f'<path d="M{x},{y + 30 * s} L{fx:.0f},{fy:.0f} Q{fx + 10 * s:.0f},{fy - 30 * s:.0f} {fx + 4 * s:.0f},{y - 14 * s:.0f}" '
                 f'stroke="#0a0a0c" stroke-width="{14 * s}" fill="none" stroke-linecap="round"/>')
    g.append(f'<path d="M{x},{y + 60 * s} Q{x - 40 * s},{y + 260 * s} {x - 20 * s},{y + 420 * s}" stroke="#0a0a0c" stroke-width="{60 * s}" fill="none"/>')
    return ''.join(g)


def clown(x, y, s=1.0, peek=False):
    """Клоун-проверяющий: белый грим, красный нос, рыжие кудри, нарисованная улыбка, полосатый костюм, клаксон."""
    hx, hy = head_at(x, y, s)
    g = []
    if not peek:
        g.append(person(x, y, s, top='#e8463c', pants='#2f6db0', skin='#f6f3ee', hair='none', hair_c='#ff7a1a', eyes='none', mouth='none',
                        arms=(8, -14), shoes='#c0392b'))
        # полоски и помпоны
        g.append(''.join(rect(x - 80 * s, y - (420 - k * 46) * s, 160 * s, 20 * s, '#f2c94c', extra='opacity="0.85"') for k in range(5)))
        g.append(''.join(f'<circle cx="{x}" cy="{y - (390 - k * 70) * s}" r="{12 * s}" fill="#fff"/>' for k in range(3)))
        # огромные ботинки
        g.append(f'<ellipse cx="{x - 50 * s}" cy="{y - 8 * s}" rx="{60 * s}" ry="{22 * s}" fill="#c0392b"/>'
                 f'<ellipse cx="{x + 50 * s}" cy="{y - 8 * s}" rx="{60 * s}" ry="{22 * s}" fill="#c0392b"/>')
        # клаксон в правой руке
        g.append(f'<g transform="translate({x + 110 * s} {y - 230 * s}) scale({s})">'
                 '<circle cx="0" cy="0" r="26" fill="#2b2b2b"/><polygon points="20,-10 90,-40 90,40 20,10" fill="#f2c94c"/></g>')
        # воротник-жабо
        g.append(''.join(f'<circle cx="{x + (k - 3) * 26 * s}" cy="{y - 440 * s}" r="{20 * s}" fill="#fff"/>' for k in range(7)))
    else:
        g.append(rect(hx - 90 * s, hy + 60 * s, 180 * s, 200 * s, '#e8463c', rx=30))
    # голова: белый грим
    g.append(f'<circle cx="{hx - 70 * s}" cy="{hy - 10 * s}" r="{38 * s}" fill="#ff7a1a"/><circle cx="{hx + 70 * s}" cy="{hy - 10 * s}" r="{38 * s}" fill="#ff7a1a"/>'
             f'<circle cx="{hx - 50 * s}" cy="{hy - 55 * s}" r="{30 * s}" fill="#ff7a1a"/><circle cx="{hx + 50 * s}" cy="{hy - 55 * s}" r="{30 * s}" fill="#ff7a1a"/>'
             f'<ellipse cx="{hx}" cy="{hy}" rx="{62 * s}" ry="{70 * s}" fill="#f6f3ee"/>'
             f'<path d="M{hx - 40 * s},{hy - 70 * s} Q{hx},{hy - 120 * s} {hx + 40 * s},{hy - 70 * s} L{hx + 30 * s},{hy - 60 * s} L{hx - 30 * s},{hy - 60 * s} Z" fill="#f6f3ee"/>')
    # глаза с ромбами-гримом
    for sx in (-24, 24):
        cx = hx + sx * s
        g.append(f'<polygon points="{cx},{hy - 26 * s} {cx + 12 * s},{hy + 5 * s} {cx},{hy + 36 * s} {cx - 12 * s},{hy + 5 * s}" fill="#2f6db0" opacity="0.8"/>'
                 f'<circle cx="{cx}" cy="{hy + 5 * s}" r="{11 * s}" fill="#fff"/><circle cx="{cx + 3 * s}" cy="{hy + 6 * s}" r="{5 * s}" fill="#111"/>')
    # нарисованная улыбка до ушей (под ней настоящий рот — тонкая линия)
    g.append(f'<path d="M{hx - 56 * s},{hy + 26 * s} Q{hx},{hy + 80 * s} {hx + 56 * s},{hy + 26 * s} Q{hx},{hy + 58 * s} {hx - 56 * s},{hy + 26 * s} Z" fill="#d42a2a"/>'
             f'<path d="M{hx - 14 * s},{hy + 44 * s} L{hx + 14 * s},{hy + 44 * s}" stroke="#3a0a0a" stroke-width="{4 * s}" stroke-linecap="round"/>'
             f'<circle cx="{hx}" cy="{hy + 22 * s}" r="{14 * s}" fill="#e8191a"/><circle cx="{hx - 4 * s}" cy="{hy + 18 * s}" r="{4 * s}" fill="#fff" opacity="0.7"/>')
    return ''.join(g)


def sheet():
    g = [rect(0, 0, W, H, '#1b1c24'), rect(0, 700, W, 380, '#24252e'),
         ''.join(rect(x, 140, 200, 220, '#2b3552', rx=24) for x in range(80, W, 300))]
    slots = [(140, 'ПРОВОДНИК', 'настоящий'), (410, 'ЛОЖНЫЙ ПРОВОДНИК', 'просит отдать билет'),
             (680, 'НАБЛЮДАТЕЛИ', 'не смотри в окно'), (950, 'МЕСТО 13', 'не садись туда'),
             (1220, 'МИМИК', 'проверяй отражение'), (1490, 'КЛОУН', 'спрячься и не смейся'), (1770, 'ТОТ, КТО ИЩЕТ', 'в темноте молчи')]
    g.append(real_conductor(140, 840, 0.75, smile=True))
    g.append(conductor(410, 840, 0.75, smile=True))
    g.append(watcher(620, 840, 0.6) + watcher(740, 860, 0.68))
    g.append(passenger13(950, 860, 0.72))
    g.append(mimic(1220, 840, 0.75))
    g.append(clown(1490, 840, 0.75))
    g.append(rect(1645, 420, 250, 420, '#050507', rx=20) + seeker_hand(1770, 600, 0.75))
    for x, name, rule in slots:
        g.append(f'<text x="{x}" y="930" {FONT} font-size="23" fill="#fff" text-anchor="middle">{name}</text>'
                 f'<text x="{x}" y="966" {FAM} font-weight="700" font-size="20" fill="#e9a23b" text-anchor="middle">{rule}</text>')
    g.append(f'<text x="70" y="100" {FONT} font-size="54" fill="#fff">СУЩНОСТИ НОЧНОГО ПОЕЗДА</text>')
    g.append(rect(0, 0, W, H, 'url(#vig)', extra='opacity="0.5"'))
    return ''.join(g)


if __name__ == '__main__':
    open(os.path.join(HERE, 'entities_sheet.svg'), 'w').write(svg(sheet()))
    print('ok')
