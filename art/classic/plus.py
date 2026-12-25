"""«Классика Ремастер» — та же классика (`art/blind/gen.py`), но аккуратнее и богаче (25.12.2026, «не прям меняй, а получше»).
Персонажи, палитра, плашка «ПРАВИЛО №N», HUD и композиция — как в старых роликах. Добавлено поверх:
- фон: швы плитки, блики, панели и ручки шкафов с тенью, столешница с кромкой и предметами, плинтус, доски пола, розетка, полотенце;
- свет: холодный свет сверху + луч от источника (холодильник/окно/свеча) на пол, мягкие тени под ногами и предметами, лёгкий контровой блик;
- холодильник: полки на двери с бутылками, этикетки, лампочка.
python3 plus.py → art/classic/plus_sravnenie.jpg (было / стало)"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'blackout', 'video'))
import scenes as S  # noqa: E402
import gen  # noqa: E402
from gen import rect, W, H, FONT  # noqa: E402

K = '#3a3128'


def clock(x, y, r=70):
    return (f'<circle cx="{x}" cy="{y + 6}" r="{r}" fill="#000" opacity=".18" filter="url(#blur2)"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#efebe2" stroke="#9a948a" stroke-width="8"/>'
            + ''.join(f'<rect x="{x - 3}" y="{y - r + 10}" width="6" height="{14 if k % 3 == 0 else 8}" fill="#6a645c" transform="rotate({k * 30} {x} {y})"/>' for k in range(12))
            + f'<path d="M{x},{y} V{y - 40} M{x},{y} L{x + 30},{y + 14}" stroke="#2a2622" stroke-width="7" stroke-linecap="round"/><circle cx="{x}" cy="{y}" r="6" fill="#c0392b"/>')


def kitchen_plus():
    g = [rect(0, 0, W, H, '#b8b29e')]
    g += [rect(x, 0, 40, 300, '#b2ac98') for x in range(0, W, 120)]  # обои полосой
    g.append(rect(0, 290, W, 12, '#a39c88'))
    for y in range(300, 640, 60):  # плитка со швами и бликом
        for x in range(0, W, 80):
            g.append(rect(x, y, 78, 58, '#cdc7b4', 3, 'stroke="#c0baa6" stroke-width="2"') + rect(x + 6, y + 6, 26, 6, '#e2ddcc', 3))
    g.append(rect(0, 610, W, 14, '#e0d9c6') + rect(0, 620, W, 30, '#8a7a66') + rect(0, 646, W, 10, '#5e5040'))  # кромка столешницы
    # предметы на столешнице
    g.append(rect(150, 540, 120, 80, '#c9a46a', 10) + rect(160, 550, 100, 60, '#d8b77d', 8)  # доска
             + rect(330, 520, 90, 100, '#5a7fa0', 18) + rect(415, 545, 30, 12, '#5a7fa0', 6) + rect(355, 505, 40, 18, '#3e5a75', 6)  # чайник
             + rect(480, 560, 60, 60, '#f0e8d8', 8, 'opacity=".9"') + rect(480, 552, 60, 14, '#c0392b', 4))  # банка
    g.append(rect(1560, 450, 70, 50, '#f2efe6', 8, 'stroke="#9a948a" stroke-width="3"') + '<circle cx="1582" cy="475" r="6" fill="#55504a"/><circle cx="1608" cy="475" r="6" fill="#55504a"/>')  # розетка
    g.append(rect(0, 650, W, 250, '#6b5a48'))
    for i in range(6):  # шкафы: филёнка, ручка с тенью, щель между дверцами
        x = 60 + i * 330
        g.append(rect(x, 660, 300, 220, '#7a6a58', 8) + rect(x + 18, 676, 264, 188, '#84735f', 6) + rect(x + 26, 684, 248, 10, '#8f7e69', 4)
                 + rect(x + 132, 712, 40, 10, '#000', 4, 'opacity=".2"') + rect(x + 130, 700, 40, 10, '#d9c49a', 4))
    g.append(rect(1080, 700, 70, 120, '#e8e0cc', 6, 'transform="rotate(4 1115 700)"') + rect(1080, 740, 70, 10, '#c0392b', 0, 'transform="rotate(4 1115 700)"'))  # полотенце
    g.append(rect(0, 880, W, 22, '#3e342b'))  # плинтус
    g.append(rect(0, 900, W, 180, '#4a3f35') + ''.join(f'<path d="M{x},900 l-40,180" stroke="#40362d" stroke-width="5"/>' for x in range(60, W + 80, 150))
             + ''.join(f'<path d="M0,{y} H{W}" stroke="#40362d" stroke-width="3"/>' for y in (960, 1030)))
    return ''.join(g)


def fridge_plus(x, y):
    g = [S.fridge(x, y, open_=True, light=True)]
    # дверь: полки с бутылками
    for k in range(3):
        yy = y + 170 + k * 150
        g.append(f'<polygon points="{x + 308},{yy} {x + 420},{yy + 14} {x + 420},{yy + 44} {x + 308},{yy + 34}" fill="#c3bfb5"/>')
        for b in range(3):
            bx = x + 318 + b * 32
            g.append(rect(bx, yy - 60 + b * 3, 22, 66, ['#6aa86a', '#e8e4da', '#d96a4a'][(b + k) % 3], 6))
    # этикетки, лампочка
    g.append(rect(x + 36, y + 196, 40, 14, '#fff', 3, 'opacity=".8"') + rect(x + 120, y + 165, 30, 12, '#fff', 3, 'opacity=".8"')
             + f'<circle cx="{x + 150}" cy="{y + 40}" r="16" fill="#fffbe0"/><circle cx="{x + 150}" cy="{y + 40}" r="60" fill="#fffbe0" opacity=".35"/>'
             )
    # луч света из холодильника на пол + тень под ним
    g.append(f'<ellipse cx="{x + 150}" cy="{y + 628}" rx="230" ry="26" fill="#000" opacity=".3" filter="url(#blur2)"/>'
             f'<polygon points="{x + 10},{y + 620} {x + 290},{y + 620} {x + 120},{H} {x - 340},{H}" fill="#fff6c8" opacity=".16" filter="url(#blur2)"/>')
    return ''.join(g)


def old():
    g = [S.kitchen_bg(.25), S.fridge(1050, 280, open_=True, light=True), clock(250, 200), S.hero2(700, 1000, .85, mouth='line', brows='worried', look=(14, 0)),
         gen.finish(.1), gen.badge(2), gen.hud('ДЕНЬ 1', 'КУХНЯ')]
    return ''.join(g)


def new():
    g = ['<defs><linearGradient id="cold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3a66" stop-opacity=".35"/>'
         '<stop offset="1" stop-color="#2a3a66" stop-opacity="0"/></linearGradient>'
         '<radialGradient id="rim"><stop offset="0" stop-color="#fff2b8" stop-opacity=".45"/><stop offset="1" stop-color="#fff2b8" stop-opacity="0"/></radialGradient></defs>',
         kitchen_plus(), rect(0, 0, W, H, '#05060a', extra='opacity=".2"'), rect(0, 0, W, 700, 'url(#cold)'),
         fridge_plus(1050, 280), clock(250, 200),
         '<ellipse cx="700" cy="1004" rx="120" ry="18" fill="#000" opacity=".38" filter="url(#blur2)"/>',
         S.hero2(700, 1000, .85, mouth='line', brows='worried', look=(14, 0)),
         '<ellipse cx="860" cy="620" rx="200" ry="380" fill="url(#rim)"/>',  # контровой свет от холодильника на героя
         gen.finish(.08), gen.badge(2), gen.hud('ДЕНЬ 1', 'КУХНЯ · 22:40')]
    return ''.join(g)


if __name__ == '__main__':
    out = os.path.join(HERE, 'out'); os.makedirs(out, exist_ok=True)
    for k, f in (('plus_old', old), ('plus_new', new)):
        open(os.path.join(out, k + '.svg'), 'w').write(gen.svg(f()))
    subprocess.run(['node', os.path.join(out, 'r.cjs'), out], check=True, cwd=HERE)
    from PIL import Image, ImageDraw, ImageFont
    fn = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', 40)
    o = Image.new('RGB', (1940, 640), '#141418'); d = ImageDraw.Draw(o)
    for i, k in enumerate(('plus_old', 'plus_new')):
        o.paste(Image.open(os.path.join(out, k + '.png')).convert('RGB').resize((960, 540)), (10 + i * 960, 80))
    d.text((20, 42), 'БЫЛО', font=fn, fill='#fff', anchor='lm'); d.text((980, 42), 'СТАЛО — та же классика, но аккуратнее', font=fn, fill='#ffd23c', anchor='lm')
    o.save(os.path.join(HERE, 'plus_sravnenie.jpg'), quality=90)
    print('ok')
