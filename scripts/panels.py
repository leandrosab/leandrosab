"""Draws the static panels on my profile: experience, skills, after hours, buttons.

Change the lists below, then run:  python scripts/panels.py
"""
from stats import Svg, INK, MUTE, SIG, BOARD, BASE, UPM, GL

CELL, CELL2, SOFT = '#101a55', '#162268', '#8fa0ee'
ROLE = 'Apprentice application developer'
WHERE = 'Boss Info, Sursee'
WHEN = 'August 2025 to today'
SCHOOL = [('Laravel', 'backends'), ('C#', 'object-oriented'), ('Go', 'small web APIs'), ('PowerShell', 'automation')]
OWN = [('Full web apps', 'from database to screen'), ('Live multiplayer', 'with user accounts'), ('3D graphics', 'in the browser')]
SKILLS = ['TypeScript', 'JavaScript', 'React', 'Next.js', 'Node.js', 'Supabase', 'Firebase', 'Laravel', 'C#', 'Go', 'PowerShell']
HOBBIES = ['Flight sim', 'Music', 'Gaming']


def line(s, d, color, secs):
    s.b.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>')
    s.trains = getattr(s, 'trains', []) + [(d, secs)]


def trains(s):
    s.b.append('<style>.t{opacity:0;animation:t linear infinite}@keyframes t{0%{offset-distance:0%;opacity:0}4%{opacity:1}92%{opacity:1}to{offset-distance:100%;opacity:0}}@media(prefers-reduced-motion:reduce){.t{animation:none}}</style>')
    for d, secs in s.trains:
        s.b.append(f'<rect class="t" x="-15" y="-6" width="30" height="12" rx="6" fill="{CELL}" stroke="{INK}" stroke-width="2.5" style="offset-path:path(\'{d}\');animation-duration:{secs}s"/>')


def stop(s, x, y, r=10):
    s.b.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{BOARD}" stroke="{INK}" stroke-width="{r * .45:.1f}"/>')


def tile(s, x, y, w, h):
    s.b.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="5" fill="{CELL}"/><path d="M{x:.1f} {y + h / 2}h{w:.1f}v{h / 2 - 5}q0 5 -5 5h{-(w - 10):.1f}q-5 0 -5 -5z" fill="{CELL2}"/>')


def split(s, x, y, w, h):
    s.b.append(f'<path d="M{x:.1f} {y + h / 2}h{w:.1f}" stroke="{BOARD}" stroke-width="1.5"/>')


def experience():
    label = f'{ROLE} at {WHERE}, {WHEN}. School modules: ' + ', '.join(' '.join(x) for x in SCHOOL) + '. In my own time: ' + ', '.join(' '.join(x) for x in OWN) + '.'
    s = Svg()
    s.text(28, 60, ROLE, 36)
    s.text(28, 94, WHERE, 22, SIG); s.text(852, 94, WHEN, 22, MUTE, 'end')
    y1, y2 = 184, 316
    line(s, f'M52 {y1}H842', SIG, 11)
    line(s, f'M52 {y1}V{y2 - 40}Q52 {y2} 92 {y2}H842', SOFT, 14)
    trains(s)
    s.text(76, y1 - 20, 'At school', 19, SIG); s.text(92, y2 - 20, 'In my own time', 19, SOFT)
    for i, (a, b) in enumerate(SCHOOL):
        x = 250 + i * 180
        stop(s, x, y1); s.text(x, y1 + 40, a, 23, INK, 'middle'); s.text(x, y1 + 63, b, 18, MUTE, 'middle')
    for i, (a, b) in enumerate(OWN):
        x = 290 + i * 230
        stop(s, x, y2); s.text(x, y2 + 40, a, 23, INK, 'middle'); s.text(x, y2 + 63, b, 18, MUTE, 'middle')
    stop(s, 52, y1, 17)
    s.save('experience.svg', 880, 408, label)

    s = Svg()
    s.text(16, 44, ROLE, 27)
    s.text(16, 72, WHERE, 19, SIG); s.text(424, 72, WHEN, 19, MUTE, 'end')
    y = 116
    ys = [y + 60 + i * 58 for i in range(4)]
    zs = [ys[-1] + 104 + i * 58 for i in range(3)]
    line(s, f'M40 {y}V{ys[-1]}', SIG, 9)
    line(s, f'M40 {ys[-1]}V{zs[-1]}', SOFT, 9)
    trains(s)
    s.text(72, y + 7, 'At school', 19, SIG); s.text(72, zs[0] - 44, 'In my own time', 19, SOFT)
    for yy, (a, b) in zip(ys + zs, SCHOOL + OWN):
        stop(s, 40, yy); s.text(72, yy + 1, a, 22); s.text(72, yy + 22, b, 17, MUTE)
    stop(s, 40, y, 15)
    s.save('experience-narrow.svg', 440, zs[-1] + 46, label)


def skills():
    label = 'What I work with: ' + ', '.join(SKILLS) + '.'
    for name, W, M, size, h, gap, pad, head in (('skills.svg', 880, 28, 27, 58, 8, 20, 26), ('skills-narrow.svg', 440, 16, 21, 46, 6, 13, 22)):
        s = Svg()
        s.text(M, M + head * .8, 'What I work with', head)
        rows, cur, used = [], [], 0
        for k in SKILLS:
            w = s.width(k, size) + 2 * pad
            if cur and used + w + gap * len(cur) > W - 2 * M:
                rows.append((cur, used)); cur, used = [], 0
            cur.append((k, w)); used += w
        rows.append((cur, used))
        y = M + head + 14
        for r, used in rows:
            extra = (W - 2 * M - gap * (len(r) - 1) - used) / len(r)     # fill the row edge to edge
            x = M
            for k, w in r:
                w += extra
                tile(s, x, y, w, h); split(s, x, y, w, h); s.text(x + w / 2, y + h / 2 + size * .35, k, size, INK, 'middle')
                x += w + gap
            y += h + gap
        s.save(name, W, round(y - gap + M), label)


PLANE = 'M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z'


def icon(s, i, cx, cy, k):
    t = f'transform="translate({cx:.1f} {cy:.1f}) scale({k})"'
    if i == 0:
        s.b.append(f'<g {t}><path d="{PLANE}" fill="{SIG}" transform="rotate(55) translate(-11.5 -12.5)"/></g>')
    elif i == 1:
        s.b.append(f'<g {t} fill="{SIG}"><ellipse cx="-6.5" cy="7.5" rx="3.6" ry="2.8" transform="rotate(-18 -6.5 7.5)"/><ellipse cx="6" cy="5.5" rx="3.6" ry="2.8" transform="rotate(-18 6 5.5)"/><path d="M-5 7V-7.500L9.400 -10V5H7.400V-5.200L-3 -3.400V7z"/></g>')
    else:
        s.b.append(f'<g {t}><path d="M-6 -6.500H6C10 -6.500 11.500 0 11.500 4C11.500 8 8 8.500 6 6L4 3.500H-4L-6 6C-8 8.500 -11.500 8 -11.500 4C-11.500 0 -10 -6.500 -6 -6.500z" fill="{SIG}"/>'
                   f'<path d="M-6.300 -3.800v5M-8.800 -1.300h5" stroke="{CELL}" stroke-width="1.7"/><circle cx="4.800" cy="0" r="1.200" fill="{CELL}"/><circle cx="7.200" cy="-2.600" r="1.200" fill="{CELL}"/></g>')


def hobbies():
    label = 'After hours: ' + ', '.join(HOBBIES) + '.'
    for name, W, M, h, gap, size, k, head in (('hobbies.svg', 880, 28, 170, 10, 27, 4.1, 26), ('hobbies-narrow.svg', 440, 16, 112, 6, 20, 2.6, 22)):
        s = Svg()
        s.text(M, M + head * .8, 'After hours', head)
        y, w = M + head + 14, (W - 2 * M - 2 * gap) / 3
        for i, n in enumerate(HOBBIES):
            x = M + i * (w + gap)
            tile(s, x, y, w, h); split(s, x, y, w, h)
            icon(s, i, x + w / 2, y + h * .39, k)
            s.text(x + w / 2, y + h - size * .75, n, size, INK, 'middle')
        s.save(name, W, y + h + M, label)


def button(name, text):
    s = Svg()
    s.text(215, 47, text, 28, BOARD, 'middle')
    s.save(name, 430, 74, text)
    import os
    from stats import ROOT
    p = os.path.join(ROOT, 'assets', name)
    t = open(p, encoding='utf8').read().replace(f'rx="14" fill="{BOARD}"', f'rx="14" fill="{SIG}"')
    open(p, 'w', encoding='utf8').write(t)


if __name__ == '__main__':
    experience(); skills(); hobbies()
    button('button-flights.svg', 'Try my flight tracker')
    button('button-linkedin.svg', 'Find me on LinkedIn')
