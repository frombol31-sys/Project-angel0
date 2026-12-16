"""Обложки для «Что если бы ты прожил по одному дню в каждой эпохе?». python3 art/eras/thumbs/thumbs.py"""
import importlib.util
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location('eras_build', os.path.join(os.path.dirname(HERE), 'video', 'build.py'))
B = importlib.util.module_from_spec(_s)
_s.loader.exec_module(B)
gen = B.gen
FONT, W, H, rect, svg = B.FONT, B.W, B.H, B.rect, B.svg
STROKE = 'stroke="#1b1a22" stroke-width="16" paint-order="stroke" stroke-linejoin="round"'


def badge(x, y, text, size, rot=-3, fill='#ffd633', col='#1b1a22'):
    w = int(len(text) * size * 0.68 + 80)
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#shadow)"><rect x="{-w / 2:.0f}" y="{-size * 0.95:.0f}" width="{w}" height="{size * 1.4:.0f}" rx="18" fill="{fill}" stroke="#1b1a22" stroke-width="7"/>'
            f'<text x="0" y="{size * 0.28:.0f}" {FONT} font-size="{size}" fill="{col}" text-anchor="middle">{text}</text></g>')


def logo(x, y, s=150):
    return f'<image x="{x}" y="{y}" width="{s}" height="{s}" href="data:image/png;base64,{B.ICON}"/>'


def thumb_a():  # половина пещера, половина будущее, герой посередине со светящимися часами
    gen.ANIM, gen.NOW = False, 1.0
    left = f'<clipPath id="cl"><polygon points="0,0 1010,0 910,1080 0,1080"/></clipPath><clipPath id="cr"><polygon points="1010,0 1920,0 1920,1080 910,1080"/></clipPath>'
    g = [f'<defs>{left}</defs>',
         '<g clip-path="url(#cl)"><g transform="translate(-380 0)">' + B.s_campfire(1.0) + '</g></g>',
         '<g clip-path="url(#cr)"><g transform="translate(380 0)">' + B.s_future_room(4.0).replace(B.bubble(1180, 420, 'ДОБРОЕ УТРО!', 44, 2.5, fill='#eaffff'), '') + '</g></g>',
         '<line x1="1010" y1="0" x2="910" y2="1080" stroke="#fff" stroke-width="14"/>',
         rect(0, 0, W, H, 'url(#vig)'),
         '<circle cx="960" cy="760" r="300" fill="url(#glow)" opacity="0.9"/>',
         B.me(960, 1480, 1.75, mouth='open', brows='up', look=(0, -4), arms=((-170, -560), (170, -560))),
         f'<text x="960" y="200" {FONT} {STROKE} font-size="140" fill="#fff" text-anchor="middle">10 ДНЕЙ</text>',
         badge(960, 360, '10 ЭПОХ', 120, rot=-3), logo(1740, 900)]
    return ''.join(g)


def thumb_b():  # часы в центре, вокруг иконки эпох
    gen.ANIM, gen.NOW = False, 1.0
    g = [rect(0, 0, W, H, 'url(#sky_sunset)'), '<circle cx="1350" cy="560" r="760" fill="url(#glow)" opacity="0.7"/>']
    for k, e in enumerate(B.ERAS):
        import math
        a = math.radians(k * 36 - 90)
        g.append(f'<g transform="translate({1350 + 470 * math.cos(a):.0f} {560 + 430 * math.sin(a):.0f})"><circle r="92" fill="#fff" stroke="#1b1a22" stroke-width="7"/>{B.icon(e[0], 0, 0, 0.75)}</g>')
    g.append('<g transform="translate(1350 560) scale(1.05) translate(-960 -700)">'
             '<circle cx="960" cy="700" r="250" fill="#c9a43a"/><circle cx="960" cy="700" r="228" fill="#8a6a2a"/><circle cx="960" cy="700" r="214" fill="#f6f0dc"/>'
             + ''.join(f'<line x1="{960 + 180 * __import__("math").sin(__import__("math").radians(k * 30)):.0f}" y1="{700 - 180 * __import__("math").cos(__import__("math").radians(k * 30)):.0f}" '
                       f'x2="{960 + 200 * __import__("math").sin(__import__("math").radians(k * 30)):.0f}" y2="{700 - 200 * __import__("math").cos(__import__("math").radians(k * 30)):.0f}" stroke="#3a2a1a" stroke-width="8"/>' for k in range(12))
             + '<line x1="960" y1="700" x2="1060" y2="640" stroke="#1b1a22" stroke-width="12" stroke-linecap="round"/><line x1="960" y1="700" x2="960" y2="530" stroke="#1b1a22" stroke-width="8" stroke-linecap="round"/>'
             '<circle cx="960" cy="700" r="16" fill="#1b1a22"/></g>')
    g.append(B.me(330, 1520, 1.5, mouth='open', brows='up', look=(7, -3), arms=(10, (220, -600))))
    g.append(f'<g {FONT} {STROKE} fill="#fff" text-anchor="middle"><text x="470" y="200" font-size="110">1 ДЕНЬ</text><text x="470" y="330" font-size="110">В КАЖДОЙ</text></g>')
    g.append(badge(470, 480, 'ЭПОХЕ', 120, rot=-4))
    g.append(logo(40, 900, 140))
    return ''.join(g)


if __name__ == '__main__':
    d = os.path.join(HERE, 'svg')
    os.makedirs(d, exist_ok=True)
    for name, fn in (('A', thumb_a), ('B', thumb_b)):
        open(os.path.join(d, f'{name}.svg'), 'w').write(svg(B.EXTRA + fn()))
    subprocess.run(f'node "{B.RENDER}" --jpg "{d}"', shell=True, check=True)
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'videos', 'oblozhki', 'prevyu')
    for name in ('A', 'B'):
        subprocess.run(f'ffmpeg -v error -y -i "{d}/{name}.jpg" -vf scale=1280:720 -q:v 2 "{HERE}/thumb_{name}.jpg"', shell=True, check=True)
        subprocess.run(f'cp "{HERE}/thumb_{name}.jpg" "{out}/6_Epohi_{name}.jpg"', shell=True, check=True)
    print('ok')
