import random, os
random.seed(7)
OUT = "/home/user/Project-angel0/art"
W, H = 1920, 1080
FONT = "font-family=\"Montserrat, 'Arial Black', Arial, sans-serif\" font-weight=\"900\""

def defs(extra=""):
    return f'''<defs>
<radialGradient id="vig" cx="50%" cy="50%" r="75%">
 <stop offset="45%" stop-color="#000" stop-opacity="0"/>
 <stop offset="100%" stop-color="#000" stop-opacity="0.78"/>
</radialGradient>
<linearGradient id="night" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#0b1630"/><stop offset="1" stop-color="#1d2f52"/>
</linearGradient>
<radialGradient id="lampglow" cx="50%" cy="50%" r="50%">
 <stop offset="0" stop-color="#ffd27a" stop-opacity="0.55"/>
 <stop offset="1" stop-color="#ffd27a" stop-opacity="0"/>
</radialGradient>
<filter id="blur"><feGaussianBlur stdDeviation="18"/></filter>
<filter id="shadow" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="6" flood-opacity="0.35"/></filter>
{extra}
</defs>'''

def hud(time="НОЧЬ, 02:15", place="ДАЧА ДЕДА ГОШИ"):
    return f'''<g {FONT} text-anchor="end">
<text x="1840" y="80" font-size="40" fill="#fff">{time}</text>
<text x="1840" y="122" font-size="28" fill="#e9a23b">{place}</text></g>'''

def badge(n, small=True):
    if small:
        return f'''<g transform="translate(110 150) rotate(-3)" filter="url(#shadow)">
<rect x="0" y="-52" width="400" height="76" rx="10" fill="#e8463c"/>
<text x="200" y="0" {FONT} font-size="40" fill="#fff" text-anchor="middle">ПРАВИЛО №{n}</text></g>
<text x="540" y="148" {FONT} font-size="30" fill="#fff">{n}/5</text>'''
    return f'''<g transform="translate(960 760) rotate(-3)" filter="url(#shadow)">
<rect x="-330" y="-70" width="660" height="120" rx="14" fill="#e8463c"/>
<text x="0" y="14" {FONT} font-size="68" fill="#fff" text-anchor="middle">ПРАВИЛО №{n}</text></g>'''

def planks(x0, y0, x1, y1, step=58, base="#8c7756", dark="#7a6547"):
    s = [f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="{base}"/>']
    y = y0; i = 0
    while y < y1:
        shade = ["#8c7756", "#887352", "#8f7a59"][i % 3] if base == "#8c7756" else base
        s.append(f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="{step}" fill="{shade}"/>')
        s.append(f'<rect x="{x0}" y="{y+step-4}" width="{x1-x0}" height="4" fill="{dark}"/>')
        # board seams
        for _ in range(2):
            sx = random.randint(x0, x1)
            s.append(f'<rect x="{sx}" y="{y}" width="3" height="{step-4}" fill="{dark}" opacity="0.6"/>')
        y += step; i += 1
    return "\n".join(s)

def window(x, y, w, h):
    s = [f'<rect x="{x-18}" y="{y-18}" width="{w+36}" height="{h+36}" fill="#e9e3d3"/>',
         f'<clipPath id="wclip"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#wclip)">',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#night)"/>',
         f'<circle cx="{x+w*0.72}" cy="{y+h*0.22}" r="34" fill="#f3ecd0"/>',
         f'<circle cx="{x+w*0.72+12}" cy="{y+h*0.22-8}" r="30" fill="#152445"/>']
    # pines
    for i, px in enumerate(range(x+10, x+w, 70)):
        ph = 120 + (i*37) % 80
        base = y+h-60
        s.append(f'<polygon points="{px},{base-ph} {px-40},{base} {px+40},{base}" fill="#0a1222"/>')
    s.append(f'<rect x="{x}" y="{y+h-70}" width="{w}" height="70" fill="#c9d3e3"/>')
    for _ in range(40):
        sx, sy = random.uniform(x, x+w), random.uniform(y, y+h-70)
        s.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{random.choice([2,3,3,4])}" fill="#fff" opacity="0.8"/>')
    s.append('</g>')
    s += [f'<rect x="{x+w/2-8}" y="{y}" width="16" height="{h}" fill="#e9e3d3"/>',
          f'<rect x="{x}" y="{y+h*0.4-8}" width="{w}" height="16" fill="#e9e3d3"/>',
          f'<rect x="{x-40}" y="{y+h+18}" width="{w+80}" height="22" fill="#d8d1bf"/>']
    return "\n".join(s)

def carpet(x, y, w, h):
    s = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#8f2d2b"/>',
         f'<rect x="{x+22}" y="{y+22}" width="{w-44}" height="{h-44}" fill="#6e1f24"/>',
         f'<rect x="{x+44}" y="{y+44}" width="{w-88}" height="{h-88}" fill="#a3382f"/>']
    cx, cy = x+w/2, y+h/2
    s.append(f'<polygon points="{cx},{cy-120} {cx+150},{cy} {cx},{cy+120} {cx-150},{cy}" fill="#e3b448"/>')
    s.append(f'<polygon points="{cx},{cy-75} {cx+95},{cy} {cx},{cy+75} {cx-95},{cy}" fill="#2a3a64"/>')
    s.append(f'<polygon points="{cx},{cy-30} {cx+38},{cy} {cx},{cy+30} {cx-38},{cy}" fill="#e3b448"/>')
    for dx in (-1, 1):
        for dy in (-1, 1):
            px, py = cx + dx*(w/2-100), cy + dy*(h/2-95)
            s.append(f'<polygon points="{px},{py-34} {px+34},{py} {px},{py+34} {px-34},{py}" fill="#e3b448"/>')
    for i in range(int(x+10), int(x+w), 22):
        s.append(f'<rect x="{i}" y="{y+h}" width="6" height="18" fill="#6e1f24"/>')
    return "\n".join(s)

def sofa(x, y):
    return f'''<rect x="{x}" y="{y}" width="560" height="150" rx="18" fill="#3f5b4c"/>
<rect x="{x-30}" y="{y+80}" width="90" height="170" rx="22" fill="#35503f"/>
<rect x="{x+500}" y="{y+80}" width="90" height="170" rx="22" fill="#35503f"/>
<rect x="{x+40}" y="{y+130}" width="480" height="90" rx="12" fill="#4a6a58"/>
<rect x="{x+60}" y="{y+40}" width="120" height="90" rx="20" fill="#d9c9a0"/>
<rect x="{x-10}" y="{y+250}" width="20" height="30" fill="#2a1f17"/><rect x="{x+550}" y="{y+250}" width="20" height="30" fill="#2a1f17"/>'''

def tv(x, y):
    return f'''<rect x="{x}" y="{y+230}" width="340" height="240" fill="#5a3c26"/>
<rect x="{x+20}" y="{y+260}" width="140" height="190" fill="#4c321f"/><rect x="{x+180}" y="{y+260}" width="140" height="190" fill="#4c321f"/>
<rect x="{x+140}" y="{y+340}" width="8" height="40" fill="#c9b48a"/><rect x="{x+192}" y="{y+340}" width="8" height="40" fill="#c9b48a"/>
<rect x="{x+40}" y="{y}" width="260" height="230" rx="16" fill="#6b5a4a"/>
<rect x="{x+62}" y="{y+24}" width="170" height="160" rx="22" fill="#9fb4c4"/>
<rect x="{x+62}" y="{y+24}" width="170" height="160" rx="22" fill="#cfe3f2" opacity="0.35"/>
<circle cx="{x+265}" cy="{y+70}" r="13" fill="#3a2e25"/><circle cx="{x+265}" cy="{y+115}" r="13" fill="#3a2e25"/>
<rect x="{x+250}" y="{y+150}" width="30" height="8" fill="#3a2e25"/>
<line x1="{x+150}" y1="{y}" x2="{x+90}" y2="{y-110}" stroke="#2b2b2b" stroke-width="6"/>
<line x1="{x+150}" y1="{y}" x2="{x+220}" y2="{y-120}" stroke="#2b2b2b" stroke-width="6"/>'''

def table_lamp(x, y):
    return f'''<circle cx="{x+130}" cy="{y-130}" r="260" fill="url(#lampglow)"/>
<rect x="{x}" y="{y}" width="260" height="26" fill="#6a4a30"/>
<rect x="{x+20}" y="{y+26}" width="20" height="200" fill="#5a3c26"/><rect x="{x+220}" y="{y+26}" width="20" height="200" fill="#5a3c26"/>
<ellipse cx="{x+130}" cy="{y-8}" rx="48" ry="12" fill="#8a6a3a"/>
<rect x="{x+112}" y="{y-60}" width="36" height="52" rx="8" fill="#b88a3e"/>
<path d="M{x+100},{y-60} Q{x+130},{y-170} {x+160},{y-60} Z" fill="#f6e2a6" opacity="0.9"/>
<ellipse cx="{x+130}" cy="{y-95}" rx="9" ry="16" fill="#ffb341"/>'''

def kid(cx, cy, scale=1.0, mouth="o", look=(0,0)):
    # cx, cy = head centre
    lx, ly = look
    return f'''<g transform="translate({cx} {cy}) scale({scale})">
<rect x="-210" y="170" width="420" height="520" rx="60" fill="#2f7d74"/>
<rect x="-210" y="170" width="120" height="520" rx="60" fill="#2a7068"/>
<rect x="90" y="170" width="120" height="520" rx="60" fill="#2a7068"/>
<rect x="-140" y="250" width="280" height="40" fill="#f2ead8"/>
{''.join(f'<polygon points="{-140+i*35},290 {-122+i*35},258 {-105+i*35},290" fill="#2f7d74"/>' for i in range(8))}
<g transform="translate(0 390)" stroke="#f2ead8" stroke-width="10" stroke-linecap="round">
<line x1="-40" y1="0" x2="40" y2="0"/><line x1="0" y1="-40" x2="0" y2="40"/>
<line x1="-28" y1="-28" x2="28" y2="28"/><line x1="-28" y1="28" x2="28" y2="-28"/></g>
<rect x="-36" y="80" width="72" height="110" fill="#d9a882"/>
<rect x="-36" y="80" width="72" height="28" fill="#c4936f"/>
<ellipse cx="0" cy="0" rx="112" ry="128" fill="#e8b991"/>
<path d="M-128,30 Q-140,-150 0,-150 Q140,-150 128,30 L118,40 L110,-30 Q60,-70 -20,-60 Q-90,-50 -110,-20 L-118,40 Z" fill="#c2552a"/>
<rect x="-132" y="-10" width="40" height="120" rx="18" fill="#c2552a"/>
<rect x="92" y="-10" width="40" height="120" rx="18" fill="#c2552a"/>
<circle cx="-42" cy="10" r="30" fill="#fff"/><circle cx="42" cy="10" r="30" fill="#fff"/>
<circle cx="{-42+lx}" cy="{10+ly}" r="11" fill="#1a1412"/><circle cx="{42+lx}" cy="{10+ly}" r="11" fill="#1a1412"/>
<path d="M-70,-24 L-20,-38" stroke="#7a3318" stroke-width="9" stroke-linecap="round"/>
<path d="M70,-24 L20,-38" stroke="#7a3318" stroke-width="9" stroke-linecap="round"/>
<circle cx="-72" cy="58" r="14" fill="#e58e7a" opacity="0.6"/><circle cx="72" cy="58" r="14" fill="#e58e7a" opacity="0.6"/>
{'<ellipse cx="0" cy="72" rx="13" ry="18" fill="#3a1714"/>' if mouth=="o" else '<path d="M-18,72 Q0,62 18,72" stroke="#3a1714" stroke-width="7" fill="none" stroke-linecap="round"/>'}
</g>'''

def svg(body, extra_defs=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{defs(extra_defs)}\n{body}\n</svg>'

# Scene 1 — wide room
s1 = "\n".join([
    planks(0, 0, W, 960),
    '<rect x="0" y="940" width="1920" height="20" fill="#4a3826"/>',
    '<rect x="0" y="960" width="1920" height="120" fill="#3e2f22"/>',
    *[f'<rect x="{x}" y="960" width="4" height="120" fill="#33261b"/>' for x in range(0, W, 160)],
    window(130, 170, 400, 460),
    carpet(800, 150, 470, 380),
    sofa(755, 640),
    tv(1480, 420),
    table_lamp(250, 780),
    '<rect x="420" y="1010" width="1060" height="50" rx="8" fill="#6b3a33"/>',
    '<rect x="440" y="1020" width="1020" height="30" rx="6" fill="#8a4d3f"/>',
    '<line x1="1030" y1="0" x2="1030" y2="80" stroke="#222" stroke-width="4"/><circle cx="1030" cy="92" r="16" fill="#5b5040"/>',
    '<rect width="1920" height="1080" fill="#1a1020" opacity="0.28"/>',
    '<rect width="1920" height="1080" fill="url(#vig)"/>',
    hud(),
])
# Scene 2 — medium shot, blurred bg
s2 = "\n".join([
    '<g filter="url(#blur)">',
    '<rect width="1920" height="1080" fill="#4d4234"/>',
    '<rect x="0" y="0" width="520" height="900" fill="#b9ae98"/>',
    '<rect x="1240" y="190" width="400" height="380" fill="#0d1835"/>',
    '<rect x="1240" y="370" width="400" height="14" fill="#5d5548"/>',
    '<rect x="0" y="880" width="1920" height="200" fill="#2e251c"/>',
    '<circle cx="380" cy="700" r="200" fill="#ffd27a" opacity="0.25"/>',
    '</g>',
    kid(960, 470),
    '<rect width="1920" height="1080" fill="#1a1020" opacity="0.2"/>',
    '<rect width="1920" height="1080" fill="url(#vig)"/>',
    hud(), badge(2, small=False),
])
# Scene 2b — same with corner badge
s2b = s2.replace(badge(2, small=False), badge(2))
# Scene 3 — close-up eyes
s3 = "\n".join([
    '<rect width="1920" height="1080" fill="#14121a"/>',
    '<g filter="url(#blur)"><rect x="1300" y="150" width="500" height="420" fill="#0d1835"/></g>',
    kid(960, 560, scale=3.6, mouth="o", look=(18, -4)),
    '<path d="M1320,330 q22,44 0,66 q-22,-22 0,-66z" fill="#bfe3ff" opacity="0.9"/>',
    '<rect width="1920" height="1080" fill="url(#vig)"/>',
    '<rect x="0" y="0" width="1920" height="90" fill="#000"/><rect x="0" y="990" width="1920" height="90" fill="#000"/>',
    hud(), badge(2),
])
for name, body in [("scene1_room", s1), ("scene2_hero", s2), ("scene2b_hero_badge", s2b), ("scene3_closeup", s3)]:
    open(f"{OUT}/{name}.svg", "w").write(svg(body))
print("ok")
