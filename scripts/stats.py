"""Draws the terminal card and the activity graph on my profile.

Runs once a day from .github/workflows/stats.yml. Uses only public data and the
token GitHub gives every workflow, so there is no secret to manage.
Edit ABOUT and CONTACT below to change the card.
Test it offline with:  python scripts/stats.py data.json
"""
import json, os, sys, urllib.request
from collections import Counter
from datetime import date, datetime
from html import escape
from zoneinfo import ZoneInfo

USER = 'leandrosab'
JOB_START = date(2025, 8, 1)
ABOUT = [
    ('Role', 'Apprentice ERP developer'),
    ('Host', 'Boss Info, Sursee'),
    ('Location', 'Luzern, Switzerland'),
    ('Uptime.Job', None),                      # filled in every day
    None,
    ('Work.ERP', 'Dynamics 365 Business Central'),
    ('Work.Languages', 'AL, C/AL'),
    None,
    ('Languages.Code', 'TypeScript, C#, Go, PowerShell'),
    ('Languages.Web', 'JavaScript, HTML, CSS'),
    ('Frameworks', 'React, Next.js, Laravel, Node.js'),
    ('Databases', 'Supabase, Firebase'),
    None,
    ('Hobbies', 'Cars, Music, Gaming, Flight sim'),
]
CONTACT = [('LinkedIn', 'Leandro Šabotić'), ('Instagram', 'leandrosab_'), ('TikTok', '@leandro_sab'),
           ('Spotify', 'leandro.sab'), ('Discord', 'leandro.sab')]

TZ = ZoneInfo('Europe/Zurich')
# HTML and CSS are left out because exported study notes would drown out the real code.
SKIP_LANGS = {'HTML', 'CSS', 'Dockerfile', 'Batchfile'}
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')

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
CARD, INK, KEY, VAL, DIM = '#161b22', '#c9d1d9', '#ffa657', '#a5d6ff', '#545d68'
FONT = json.load(open(os.path.join(HERE, 'font.json')))
STYLE = ('<style>'
         f'@font-face{{font-family:M;src:url(data:font/woff2;base64,{FONT["latin"]})}}'
         f'@font-face{{font-family:M;src:url(data:font/woff2;base64,{FONT["ext"]});unicode-range:U+160-161,U+106-107}}'
         'text{font-family:M,Consolas,monospace;white-space:pre;font-variant-ligatures:none}</style>')
CW = .6                                        # character width of the font, in em


def months(today):
    n = (today.year - JOB_START.year) * 12 + today.month - JOB_START.month - (today.day < JOB_START.day)
    y, m = divmod(n, 12)
    part = lambda v, w: f'{v} {w}' + ('' if v == 1 else 's')
    return ', '.join(p for p in (part(y, 'year') if y else '', part(m, 'month') if m else '') if p)


def span(t, c): return f'<tspan fill="{c}">{escape(t)}</tspan>'


def row(k, v, n):
    return span('. ', DIM) + span(k, KEY) + span(':', INK) + span(' ' + '.' * (n - len(k) - len(v) - 5) + ' ', DIM) + span(v, VAL)


def head(t, n): return span(f'{t} ' + '—' * (n - len(t) - 1), INK)


def save(name, w, h, label, body):
    label = escape(label, quote=True)
    with open(os.path.join(ASSETS, name), 'w', encoding='utf8') as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
                f'<title>{label}</title>{STYLE}<rect width="{w}" height="{h}" rx="12" fill="{CARD}"/>{body}</svg>')


def portrait(x, y, size, step):
    out = [f'<g font-size="{size}" fill="{INK}">']
    for i, l in enumerate(open(os.path.join(HERE, 'portrait.txt')).read().split('\n')):
        if l.strip():
            pad = len(l) - len(l.lstrip())
            out.append(f'<text x="{x + pad * size * CW:.1f}" y="{y + i * step:.1f}">{escape(l.strip())}</text>')
    return ''.join(out) + '</g>', step * (i + 1)


def card(d):
    days, today = d['days'], datetime.now(TZ).date()
    langs = Counter({k: v for k, v in d['langs'].items() if k not in SKIP_LANGS})
    best = run = 0
    for _, n, _ in days:
        run = run + 1 if n else 0
        best = max(best, run)
    peak = max(days, key=lambda x: x[1])
    stats = [('Repos', str(d['repos'])), ('Commits', str(len(d['commits']))),
             ('Contributions', f'{sum(x[1] for x in days)} in the last year'),
             ('Best.Streak', f'{best} day' + ('' if best == 1 else 's')),
             ('Busiest.Day', date.fromisoformat(peak[0]).strftime('%d %B').lstrip('0') + f' ({peak[1]})')]
    if langs:
        k, v = langs.most_common(1)[0]
        stats.append(('Top.Language', f'{k} ({v / sum(langs.values()) * 100:.0f}%)'))
    about = [r and (r[0], r[1] or months(today)) for r in ABOUT]

    def lines(n):
        yield head('leandro@sabotic', n)
        for r in about: yield row(*r, n) if r else ''
        yield ''
        yield head('- Contact', n)
        for r in CONTACT: yield row(*r, n)
        yield ''
        yield head('- GitHub Stats', n)
        for r in stats: yield row(*r, n)

    label = 'Leandro Šabotić. ' + ' '.join(f'{k}: {v}.' for k, v in [r for r in about if r] + CONTACT + stats)
    info = lambda x, y, size, step, n: f'<g font-size="{size}">' + ''.join(
        f'<text x="{x}" y="{y + i * step}">{t}</text>' for i, t in enumerate(lines(n)) if t) + '</g>'
    count = len(list(lines(60)))
    h = 30 + count * 21 + 18
    _, ph = portrait(0, 0, 10, 12)
    save('card.svg', 1080, h, label, portrait(16, (h - ph) / 2 + 10, 10, 12)[0] + info(482, 42, 16, 21, 59))
    p, ph = portrait(16, 30, 9.9, 11.9)
    save('card-narrow.svg', 460, round(ph + 62 + count * 20), label, p + info(16, round(ph + 62), 14, 20, 51))


def activity(d):
    days = d['days']
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    vals = [sum(x[1] for x in w) for w in weeks]
    top, hot = max(vals) or 1, vals.index(max(vals))
    label = f'Contributions per week over the last year. The best week had {vals[hot]}.'
    for name, W, H, M, size, every in (('activity.svg', 1080, 260, 30, 15, 1), ('activity-narrow.svg', 460, 220, 18, 13, 2)):
        x0, x1, y0, y1 = M, W - M, H - 44, 74
        X = lambda i: x0 + (x1 - x0) * i / (len(vals) - 1)
        Y = lambda v: y0 - (y0 - y1) * v / top
        pts = 'L'.join(f'{X(i):.1f} {Y(v):.1f}' for i, v in enumerate(vals))
        b = [f'<text x="{M}" y="34" font-size="{size}" fill="{INK}">Contributions per week</text>',
             f'<path d="M{x0} {y0 + .5}H{x1}" stroke="#30363d"/>',
             f'<path d="M{x0} {y0}L{pts}L{x1} {y0}z" fill="{VAL}" opacity=".12"/>',
             f'<path d="M{pts}" fill="none" stroke="{VAL}" stroke-width="2" stroke-linejoin="round"/>',
             f'<circle cx="{X(hot):.1f}" cy="{Y(top):.1f}" r="5" fill="{KEY}" stroke="{CARD}" stroke-width="2"/>',
             f'<text x="{X(hot):.1f}" y="{Y(top) - 12:.1f}" font-size="{size}" fill="{INK}" text-anchor="middle">{vals[hot]}</text>']
        seen, k = date.fromisoformat(weeks[0][0][0]).month, 0
        for i, w in enumerate(weeks):
            m = date.fromisoformat(w[0][0])
            if m.month != seen:
                seen, k = m.month, k + 1
                if k % every == 0 and X(i) < x1 - 24:
                    b.append(f'<text x="{X(i):.1f}" y="{y0 + 24}" font-size="{size - 1}" fill="#8b949e" text-anchor="middle">{m.strftime("%b")}</text>')
        save(name, W, H, label, ''.join(b))


if __name__ == '__main__':
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    card(data)
    activity(data)
