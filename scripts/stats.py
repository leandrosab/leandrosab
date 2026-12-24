"""Draws the stats panel on my profile (assets/stats.svg and stats-narrow.svg).

Runs once a day from .github/workflows/stats.yml. Uses only public data and the
token GitHub gives every workflow, so there is no secret to manage.
Test it offline with:  python scripts/stats.py data.json
"""
import json, os, sys, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

USER = 'leandrosab'
TZ = ZoneInfo('Europe/Zurich')
# HTML and CSS are left out because exported study notes would drown out the real code.
SKIP_LANGS = {'HTML', 'CSS', 'Dockerfile', 'Batchfile'}
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


# ---------- data ----------
def api(path, body=None):
    req = urllib.request.Request(
        'https://api.github.com' + path,
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    q = '''query($u:String!){user(login:$u){
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{name
        languages(first:20){edges{size node{name}}}
        defaultBranchRef{target{... on Commit{history(first:100){nodes{authoredDate author{name user{login}}}}}}}}}}}'''
    res = api('/graphql', {'query': q, 'variables': {'u': USER}})
    if res.get('errors'):
        raise SystemExit(res['errors'])
    u = res['data']['user']
    cal = u['contributionsCollection']['contributionCalendar']
    lv = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
    days = [[d['date'], d['contributionCount'], lv[d['contributionLevel']]] for w in cal['weeks'] for d in w['contributionDays']]
    langs, commits = Counter(), []
    for r in u['repositories']['nodes']:
        if r['name'] == USER:
            continue
        for e in r['languages']['edges']:
            langs[e['node']['name']] += e['size']
        if r['defaultBranchRef']:
            for c in r['defaultBranchRef']['target']['history']['nodes']:
                login = (c['author']['user'] or {}).get('login')
                if login == USER or c['author']['name'] in ('Leandro Sabotic', USER):
                    commits.append(c['authoredDate'])
    return {'days': days, 'langs': dict(langs), 'commits': commits, 'repos': u['repositories']['totalCount']}


# ---------- drawing ----------
G = json.load(open(os.path.join(ROOT, 'scripts', 'glyphs.json')))
UPM, GL = G['upm'], G['glyphs']
BOARD, PANEL, INK, MUTE, SIG, BASE = '#1b2a7a', '#162268', '#ffffff', '#b4bef2', '#ffd52e', '#3a4aa6'
LEVEL = ['#2f42a6', '#6f83e0', '#8fa0ee', '#c0caf9', '#ffffff']


def shade(h, f):
    # mixes towards the board colour, so the sides stay blue
    return '#' + ''.join('%02x' % int(int(h[i:i + 2], 16) * f + int(BOARD[i:i + 2], 16) * (1 - f)) for i in (1, 3, 5))


class Svg:
    def __init__(s): s.b, s.used = [], set()

    def width(s, t, size): return sum(GL[c][0] for c in t) * size / 1000

    def text(s, x, y, t, size, fill=INK, anchor='start'):
        t = ''.join(c if c in GL else ' ' for c in t)
        w = s.width(t, size)
        x -= {'start': 0, 'middle': w / 2, 'end': w}[anchor]
        k = size / UPM
        s.b.append(f'<g fill="{fill}">')
        for c in t:
            if c != ' ':
                s.used.add(c)
                s.b.append(f'<use href="#g{ord(c)}" transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})"/>')
            x += GL[c][0] * size / 1000
        s.b.append('</g>')

    def poly(s, pts, fill): s.b.append('<path d="M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + f'z" fill="{fill}"/>')

    def column(s, x, y, w, h, fill):
        r = min(4, w / 2, h)
        s.b.append(f'<path d="M{x:.1f} {y:.1f}v{-(h - r):.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{w - 2 * r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{h - r:.1f}z" fill="{fill}"/>')

    def save(s, name, w, h, label):
        defs = ''.join(f'<path id="g{ord(c)}" d="{GL[c][1]}"/>' for c in sorted(s.used))
        with open(os.path.join(ROOT, 'assets', name), 'w', encoding='utf8') as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
                    f'<title>{label}</title><defs>{defs}</defs><rect width="{w}" height="{h}" rx="14" fill="{BOARD}"/>{"".join(s.b)}</svg>')


def calendar(s, days, ox, oy, wk, dy, unit):
    """Isometric calendar. wk and dy are the screen vectors for one week and one weekday."""
    first = date.fromisoformat(days[0][0])
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    top = max(n for _, n, _ in days) or 1
    peak = max(days, key=lambda d: d[1])
    P = lambda a, b, z=0: (ox + a * wk[0] + b * dy[0], oy + a * wk[1] + b * dy[1] - z)
    cells = []
    for d, n, l in days:
        i = (date.fromisoformat(d) - start).days
        cells.append((i // 7, i % 7, n, l))
    m = .08
    for a, b, n, l in sorted(cells):                      # back to front
        z = 3 + (n / top) * unit if n else 2
        c = LEVEL[l]
        A, B, C, D = (a + m, b + m), (a + 1 - m, b + m), (a + 1 - m, b + 1 - m), (a + m, b + 1 - m)
        s.poly([P(*D, z), P(*C, z), P(*C), P(*D)], shade(c, .62))
        s.poly([P(*B, z), P(*C, z), P(*C), P(*B)], shade(c, .36))
        s.poly([P(*A, z), P(*B, z), P(*C, z), P(*D, z)], c)
    return peak


def bars(s, vals, labels, x, y, w, h, size):
    step, top = w / len(vals), max(vals) or 1
    s.b.append(f'<path d="M{x:.1f} {y + .5:.1f}h{w:.1f}" stroke="{BASE}"/>')
    hot = vals.index(max(vals))
    for i, v in enumerate(vals):
        cx = x + step * (i + .5)
        bw = min(24, step - 3)
        if v:
            bh = max(3, v / top * h)
            s.column(cx - bw / 2, y, bw, bh, SIG if i == hot else '#8fa0ee')
            if i == hot:
                s.text(cx, y - bh - 6, str(v), size, INK, 'middle')
        if labels[i]:
            s.text(cx, y + size + 6, labels[i], size, MUTE, 'middle')


def streak(days):
    best = run = 0
    for _, n, _ in days:
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def draw(d):
    days = d['days']
    total, active = sum(n for _, n, _ in days), sum(1 for _, n, _ in days if n)
    times = [datetime.fromisoformat(c.replace('Z', '+00:00')).astimezone(TZ) for c in d['commits']]
    hours, wdays = [0] * 24, [0] * 7
    for t in times:
        hours[t.hour] += 1
        wdays[t.weekday()] += 1
    langs = Counter({k: v for k, v in d['langs'].items() if k not in SKIP_LANGS})
    lsum = sum(langs.values()) or 1
    ltop = [(n.replace('PLpgSQL', 'SQL'), v) for n, v in langs.most_common(5)]
    facts = [(active, 'active days'), (streak(days), 'day best streak'), (d['repos'], 'public repos')]
    nice = lambda x: date.fromisoformat(x).strftime('%d %B').lstrip('0')
    hl = [str(h) if h % 6 == 0 else '' for h in range(24)]
    wl = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    label = f'{total} contributions in the last year, {active} active days. Most used language: {ltop[0][0] if ltop else "none"}.'

    def languages(s, x, y, w, size, row):
        nw = max([s.width(n, size) for n, _ in ltop] + [0]) + 12
        track = w - nw - 48
        for i, (n, v) in enumerate(ltop):
            p, yy = v / lsum, y + i * row
            s.text(x, yy + size * .35, n, size, INK)
            bw = max(3, track * v / ltop[0][1])
            r = min(4, bw / 2)
            s.b.append(f'<path d="M{x + nw:.1f} {yy - 6}h{bw - r:.1f}q{r} 0 {r} {r}v{12 - 2 * r}q0 {r} {-r} {r}h{-(bw - r):.1f}z" fill="#8fa0ee"/>')
            s.text(x + nw + bw + 8, yy + size * .35, f'{p * 100:.0f}%' if p >= .01 else 'under 1%', size, MUTE)

    # wide
    s = Svg()
    s.text(28, 74, str(total), 58)
    s.text(28 + s.width(str(total), 58) + 12, 74, 'contributions in the last year', 22, MUTE)
    peak = calendar(s, days, 92, 122, (13.6, 3.9), (-9, 5.6), 58)
    s.text(28, 322, f'Busiest day: {nice(peak[0])}, with {peak[1]}', 19, MUTE)
    for i, (n, t) in enumerate(facts):
        y = 48 + i * 30
        s.text(700, y, str(n), 24, INK, 'end')
        s.text(710, y, t, 19, MUTE)
    y = 408
    s.text(28, y, 'Commits by hour', 20); s.text(362, y, 'By weekday', 20); s.text(604, y, 'Code by language', 20)
    bars(s, hours, hl, 28, y + 142, 300, 92, 16)
    bars(s, wdays, wl, 362, y + 142, 212, 92, 15)
    languages(s, 604, y + 28, 248, 17, 25)
    s.text(604, y + 164, 'HTML and CSS not counted', 15, MUTE)
    s.save('stats.svg', 880, 596, label)

    # narrow
    s = Svg()
    s.text(16, 50, str(total), 44)
    s.text(16 + s.width(str(total), 44) + 8, 50, 'contributions in the last year', 18, MUTE)
    x = 16
    for n, t in ((facts[0][0], 'active days'), (facts[1][0], 'day streak'), (facts[2][0], 'public repos')):
        s.text(x, 82, str(n), 20); x += s.width(str(n), 20) + 6
        s.text(x, 82, t, 16, MUTE); x += s.width(t, 16) + 16
    calendar(s, days, 52, 116, (6.95, 2.3), (-5, 3.6), 36)
    s.text(16, 266, f'Busiest day: {nice(peak[0])}, with {peak[1]}', 16, MUTE)
    s.text(16, 306, 'Commits by hour', 18); bars(s, hours, hl, 16, 406, 408, 66, 15)
    s.text(16, 464, 'By weekday', 18); bars(s, wdays, wl, 16, 564, 408, 66, 15)
    s.text(16, 622, 'Code by language', 18); languages(s, 16, 650, 408, 16, 26)
    s.text(16, 656 + 26 * len(ltop), 'HTML and CSS not counted', 15, MUTE)
    s.save('stats-narrow.svg', 440, 676 + 26 * len(ltop), label)


if __name__ == '__main__':
    draw(json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch())
