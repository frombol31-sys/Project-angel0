"""Логотип AI Light Protocol: знак AI Protocol в жёлто-зелёно-белой гамме.
python3 art/light/logo.py  ->  logo_green.png, logo_white.png, avatar.png, icon_color.png
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.expanduser('~/.fonts/Montserrat-ExtraBold.ttf')

YELLOW = (255, 214, 51)
WHITE = (255, 255, 255)
GREEN = (38, 176, 88)
DARKGREEN = (16, 92, 52)

src = np.array(Image.open(os.path.join(HERE, 'src_logo.png')).convert('L')).astype(float)
Y0, Y1, X0, X1 = 166, 674, 258, 766          # знак + поля
icon = src[Y0:Y1, X0:X1]
lab, _ = ndimage.label(icon > 128)
# роли частей по положению: центр / лучи креста / углы
roles = {}
for i, sl in enumerate(ndimage.find_objects(lab), 1):
    cy = (sl[0].start + sl[0].stop) / 2 / icon.shape[0] - 0.5
    cx = (sl[1].start + sl[1].stop) / 2 / icon.shape[1] - 0.5
    if abs(cx) < 0.1 and abs(cy) < 0.1:
        roles[i] = 'center'
    elif abs(cx) < 0.1 or abs(cy) < 0.1:
        roles[i] = 'arm'
    else:
        roles[i] = 'corner'


def colored_icon(size, colors):
    """RGBA знака заданного размера; colors = {'arm':..., 'corner':..., 'center':...}."""
    a = np.array(Image.fromarray(icon.astype('uint8')).resize((size, size), Image.LANCZOS)).astype(float)
    alpha = np.clip((a - 128) * 3 + 128, 0, 255)
    big = np.array(Image.fromarray(lab.astype('uint8')).resize((size, size), Image.NEAREST))
    _, idx = ndimage.distance_transform_edt(big == 0, return_indices=True)
    near = big[idx[0], idx[1]]
    rgb = np.zeros((size, size, 3))
    for i, role in roles.items():
        rgb[near == i] = colors[role]
    return Image.fromarray(np.dstack([rgb, alpha]).astype('uint8'), 'RGBA')


def gradient(w, h, c1, c2):
    yy, xx = np.mgrid[0:h, 0:w]
    t = ((xx / w) + (yy / h)) / 2
    arr = np.array(c1)[None, None] * (1 - t[..., None]) + np.array(c2)[None, None] * t[..., None]
    # мягкое свечение в центре
    r = np.hypot(xx / w - 0.5, yy / h - 0.42)
    arr += (np.clip(0.45 - r, 0, None) / 0.45)[..., None] * 40
    return Image.fromarray(np.clip(arr, 0, 255).astype('uint8'))


def text_line(draw, cx, y, parts, size, track):
    font = ImageFont.truetype(FONT, size)
    chars = [(ch, col) for text, col in parts for ch in text]
    widths = [draw.textlength(ch, font=font) for ch, _ in chars]
    x = cx - (sum(widths) + track * (len(chars) - 1)) / 2
    for (ch, col), w in zip(chars, widths):
        draw.text((x, y), ch, font=font, fill=col, anchor='ls')
        x += w + track


def lockup(bg, icon_colors, text_parts, path, S=2000):
    im = bg.convert('RGBA')
    ic = colored_icon(int(S * 0.5), icon_colors)
    im.alpha_composite(ic, (int(S * 0.25), int(S * 0.17)))
    d = ImageDraw.Draw(im)
    text_line(d, S / 2, S * 0.83, text_parts, int(S * 0.064), int(S * 0.003))
    im.convert('RGB').save(path)


S = 2000
# 1) основной: зелёный фон, жёлто-белый знак, белый текст с жёлтым LIGHT
lockup(gradient(S, S, (20, 120, 60), (70, 200, 100)),
       {'arm': WHITE, 'corner': YELLOW, 'center': YELLOW},
       [('AI ', WHITE), ('LIGHT ', YELLOW), ('PROTOCOL', WHITE)], os.path.join(HERE, 'logo_green.png'))
# 2) светлый: белый фон, зелёно-жёлтый знак, зелёный текст
lockup(Image.new('RGB', (S, S), WHITE),
       {'arm': GREEN, 'corner': YELLOW, 'center': GREEN},
       [('AI ', DARKGREEN), ('LIGHT ', (240, 180, 0)), ('PROTOCOL', DARKGREEN)], os.path.join(HERE, 'logo_white.png'))
# 3) аватарка 800x800: только знак, вписан в круг
A = 800
av = gradient(A, A, (20, 120, 60), (70, 200, 100)).convert('RGBA')
ic = colored_icon(int(A * 0.6), {'arm': WHITE, 'corner': YELLOW, 'center': YELLOW})
av.alpha_composite(ic, (int(A * 0.2), int(A * 0.2)))
av.convert('RGB').save(os.path.join(HERE, 'avatar.png'))
# 4) знак на прозрачном фоне (для видео и шапки)
colored_icon(1000, {'arm': WHITE, 'corner': YELLOW, 'center': YELLOW}).save(os.path.join(HERE, 'icon_color.png'))
print('ok', roles)
