"""Обложки 1280×720 в стиле «ночные правила» (референс автора: заголовок 2 строки белый/красный, плашка-время,
испуганный герой с листком «N ПРАВИЛ», монстр со светящимися глазами, жёлтая плашка «ПРАВИЛО №1»).
Герой — bust() из kompyuter/video/serial.py (наш стиль), монстры свои.
Запуск: python3 thumb.py  → ../../../videos/oblozhki/prevyu/*.png"""
import importlib.util, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KV = os.path.abspath(os.path.join(HERE, '..', 'kompyuter', 'video'))
OUTD = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'videos', 'oblozhki', 'prevyu'))
os.chdir(KV)
spec = importlib.util.spec_from_file_location('serial', os.path.join(KV, 'serial.py'))
S = importlib.util.module_from_spec(spec); sys.argv = ['x']; spec.loader.exec_module(S)
FONT, HAND, MONO, rect, poly = S.FONT, S.HAND, S.MONO, S.rect, S.poly

W, H = 1280, 720
DEFS = S.DEFS.replace('</defs>', '<radialGradient id="redwall" cx=".55" cy=".45" r=".75"><stop offset="0" stop-color="#d8442a"/>'
                      '<stop offset=".6" stop-color="#8a1c12"/><stop offset="1" stop-color="#2a0806"/></radialGradient>'
                      '<radialGradient id="eyeglow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ff2a1a" stop-opacity=".9"/><stop offset="1" stop-color="#ff2a1a" stop-opacity="0"/></radialGradient>'
                      '<linearGradient id="dark" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16131c"/><stop offset="1" stop-color="#050408"/></linearGradient></defs>')
OLT = 'stroke="#0b0b10" stroke-width="14" paint-order="stroke" stroke-linejoin="round"'


def title(a, b, size=92):
    return (f'<g transform="translate(40 120) rotate(-2)"><text x="0" y="0" {FONT} font-size="{size}" fill="#fff" {OLT}>{a}</text>'
            f'<text x="0" y="{size * 1.02:.0f}" {FONT} font-size="{size}" fill="#e8262a" {OLT}>{b}</text></g>')


def clock(t):
    return (f'<g transform="translate(1080 40)"><rect x="0" y="0" width="170" height="64" rx="10" fill="#e8262a" stroke="#0b0b10" stroke-width="5"/>'
            f'<text x="85" y="47" {MONO} font-size="44" fill="#fff" text-anchor="middle">{t}</text></g>')


def rule_tag(t='ПРАВИЛО №1'):
    return (f'<g transform="translate(940 650)"><rect x="0" y="0" width="300" height="48" fill="#ffd21f" stroke="#0b0b10" stroke-width="5"/>'
            f'<text x="150" y="35" {FONT} font-size="30" fill="#0b0b10" text-anchor="middle">{t}</text></g>')


def paper(n, x=250, y=520, rot=-8):
    return (f'<g transform="translate({x} {y}) rotate({rot})" filter="url(#sh)"><rect x="-130" y="-80" width="260" height="170" fill="#f6f2e6" stroke="#0b0b10" stroke-width="5"/>'
            f'<text x="0" y="-22" {FONT} font-size="{min(40, int(380 / len(n)))}" fill="#c0262a" text-anchor="middle">{n}</text>'
            + ''.join(f'<path d="M-100,{12 + i * 22} H{90 - (i % 2) * 40}" stroke="#555" stroke-width="5"/>' for i in range(3)) + '</g>')


def hero(x, y, s, mood='oh', glow=None):
    return f'<g transform="translate({x} {y}) scale({s}) translate(-540 -1100)">{S.bust(0.5, mood, (6, -2), glow=glow, sway=False, blink_ok=False)}</g>'


def city():
    g = []
    for i, (x, w, h) in enumerate([(-20, 200, 380), (190, 160, 300), (360, 220, 420), (600, 180, 330)]):
        g.append(rect(x, H - h, w, h, '#3a1410', extra='opacity=".75"'))
        for r in range(int(h / 50)):
            for c in range(int(w / 45)):
                if (r * 7 + c * 3 + i) % 5 == 0:
                    g.append(rect(x + 14 + c * 45, H - h + 20 + r * 50, 22, 28, '#ffcf6a', extra='opacity=".75"'))
    return ''.join(g)


def mannequin(cx, cy, s=1.0, arm=True):
    """Свой манекен: гладкая бежевая голова без волос, шов по лбу, красные глаза-угли, нарисованная улыбка со стежками."""
    sk = '#e9dcc8'
    g = [f'<g transform="translate({cx} {cy}) scale({s})">']
    g.append(f'<circle cx="0" cy="-10" r="170" fill="url(#eyeglow)" opacity=".35"/>')
    g.append(f'<path d="M-150,420 Q-160,170 -60,140 L60,140 Q160,170 150,420Z" fill="#2a2a30" stroke="#0b0b10" stroke-width="8"/>')
    g.append(f'<rect x="-28" y="80" width="56" height="80" fill="{sk}" stroke="#0b0b10" stroke-width="8"/><path d="M-28,120 h56" stroke="#a89a86" stroke-width="5"/>')
    if arm:
        g.append(f'<path d="M120,190 Q210,120 230,-10" stroke="#2a2a30" stroke-width="50" fill="none" stroke-linecap="round"/>'
                 f'<path d="M120,190 Q210,120 230,-10" stroke="#0b0b10" stroke-width="62" fill="none" stroke-linecap="round" opacity="0"/>'
                 f'<ellipse cx="232" cy="-40" rx="34" ry="44" fill="{sk}" stroke="#0b0b10" stroke-width="7"/>'
                 + ''.join(f'<path d="M{214 + i * 12},-78 v-30" stroke="{sk}" stroke-width="14" stroke-linecap="round"/>' for i in range(4)))
    g.append(f'<ellipse cx="0" cy="-20" rx="110" ry="135" fill="{sk}" stroke="#0b0b10" stroke-width="9"/>')
    g.append('<path d="M-104,-60 Q0,-80 104,-60" stroke="#a89a86" stroke-width="5" fill="none"/>'
             + ''.join(f'<path d="M{x},-72 v18" stroke="#a89a86" stroke-width="4"/>' for x in range(-80, 90, 26)))
    for x in (-44, 44):
        g.append(f'<ellipse cx="{x}" cy="-20" rx="30" ry="22" fill="#1a0604" stroke="#0b0b10" stroke-width="5"/>'
                 f'<circle cx="{x}" cy="-20" r="13" fill="#ff2a1a"/><circle cx="{x}" cy="-20" r="6" fill="#ffd8a0"/>'
                 f'<circle cx="{x}" cy="-20" r="40" fill="url(#eyeglow)"/>')
    g.append('<path d="M-60,50 Q0,92 60,50" stroke="#7a1a1a" stroke-width="8" fill="none" stroke-linecap="round"/>'
             + ''.join(f'<path d="M{x},{56 + 0.006 * x * x * -1 + 20:.0f} l0,-16" stroke="#3a0a0a" stroke-width="4"/>' for x in range(-48, 56, 16)))
    g.append('<path d="M60,-110 l18,40 l-10,30" stroke="#a89a86" stroke-width="4" fill="none"/>')
    g.append('</g>')
    return ''.join(g)


def doorway(x, y, w, h, label=None):
    g = [rect(x - 16, y - 16, w + 32, h + 16, '#4a2a1a', extra='stroke="#0b0b10" stroke-width="8"'), rect(x, y, w, h, 'url(#dark)')]
    if label:
        g.append(f'<g transform="translate({x + w / 2} {y - 40})"><rect x="-70" y="-26" width="140" height="44" rx="6" fill="#dfe6ea" stroke="#0b0b10" stroke-width="4"/>'
                 f'<text x="0" y="8" {FONT} font-size="28" fill="#1a2a3a" text-anchor="middle">{label}</text></g>')
    return ''.join(g)


def monitor_face(x, y, w):
    h = w * .625
    return (rect(x - 16, y - 16, w + 32, h + 32, '#16171c', rx=14, extra='stroke="#0b0b10" stroke-width="8"')
            + f'<svg x="{x}" y="{y}" width="{w}" height="{h:.0f}" viewBox="0 0 800 500">{S.scr_face(0.5, 1.35)}</svg>'
            + f'<circle cx="{x + w / 2}" cy="{y + h / 2}" r="{w * .7:.0f}" fill="url(#eyeglow)" opacity=".35"/>'
            + rect(x + w / 2 - 30, y + h + 16, 60, 60, '#16171c') + rect(x + w / 2 - 110, y + h + 70, 220, 18, '#16171c', rx=6))


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}{body}</svg>'


def vign():
    return '<rect width="1280" height="720" fill="url(#vig)" opacity=".7"/>'


THUMBS = {
    'manekeny_A': svg(rect(0, 0, W, H, 'url(#redwall)') + city() + doorway(820, 150, 380, 570, 'WC')
                      + mannequin(1010, 380, .95) + hero(470, 540, .46) + paper('10 ПРАВИЛ', 190, 600, -8) + vign()
                      + title('ИХ ВСЕГДА', 'ШЕСТЬ…') + clock('03:00') + rule_tag()),
    'manekeny_B': svg(rect(0, 0, W, H, 'url(#redwall)') + city()
                      + mannequin(760, 400, .7, arm=False) + mannequin(1100, 390, .9)
                      + f'<g opacity=".55">{mannequin(930, 360, .55, arm=False)}</g>'
                      + hero(440, 540, .46) + paper('6 МАНЕКЕНОВ', 190, 600, -6) + vign()
                      + title('НЕ ПЕРЕСЧИТЫВАЙ', 'МАНЕКЕНОВ', 78) + clock('03:33') + rule_tag()),
    'kompyuter_A': svg(rect(0, 0, W, H, 'url(#redwall)') + city() + monitor_face(760, 190, 460)
                       + hero(450, 540, .46, glow='#ff4a4a') + paper('ПРОЧТИ МЕНЯ', 190, 600, -7) + vign()
                       + title('НЕ ОТВЕЧАЙ', 'КОМПЬЮТЕРУ') + clock('03:00') + rule_tag()),
}

RJS = r"""
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => { const d = path.resolve(process.argv[2]); const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
  for (const f of fs.readdirSync(d).filter(f => f.endsWith('.svg'))) {
    await p.goto('file://' + path.join(d, f)); await p.evaluate(() => document.fonts.ready.then(() => 1));
    await p.screenshot({ path: path.join(d, f.replace('.svg', '.png')) }); fs.unlinkSync(path.join(d, f)); }
  await b.close(); })();
"""

if __name__ == '__main__':
    os.makedirs(OUTD, exist_ok=True)
    for k, v in THUMBS.items():
        open(os.path.join(OUTD, f'{k}.svg'), 'w').write(v)
    open(os.path.join(KV, 'out_thumb.cjs'), 'w').write(RJS)
    subprocess.run(['node', os.path.join(KV, 'out_thumb.cjs'), OUTD], check=True, cwd=KV)
    os.remove(os.path.join(KV, 'out_thumb.cjs'))
    print('ok →', OUTD)
