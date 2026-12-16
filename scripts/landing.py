"""Landing pages for SEO: section, agency, state and qualification pages plus a browse hub.
Used by build_seo.py - groups posts, then renders crawlable static pages (<path>/index.html)."""
import html, json, re
from datetime import datetime, timezone
from pathlib import Path

e = lambda s: html.escape(str(s or ''), quote=True)
ROOT = Path(__file__).resolve().parent.parent

# ---- agency detection: parsed from js/app.js so the site and the pages always agree
_js = (ROOT / 'js/app.js').read_text()
_blk = _js[_js.index('const AG_SRC'):_js.index('const AG =')]
AG = [(l, re.compile(r'\b(?:' + r + r')\b', re.I)) for l, r in re.findall(r"\['([^']+)','([^']+)'\]", _blk)]
STOP = {'UP', 'MP', 'HP', 'UK', 'CM', 'JOIN', 'NEW', 'LATEST', 'THE', 'ONLINE', 'BIHAR', 'DELHI', 'INDIAN'}

def agency_of(p):
    for h in (p['title'], p.get('org') or ''):
        for l, rx in AG:
            if rx.search(h): return l
    w = re.sub(r'[^A-Za-z]', '', re.split(r'[\s|/\-]+', p['title'])[0] or '')
    return w if len(w) >= 3 and w == w.upper() and w not in STOP else 'Others'

STATES = {
 'Andhra Pradesh': r'Andhra', 'Arunachal Pradesh': r'Arunachal', 'Assam': r'Assam', 'Bihar': r'Bihar', 'Chhattisgarh': r'Chhattisgarh|CG\b',
 'Delhi': r'Delhi|DSSSB', 'Goa': r'\bGoa\b', 'Gujarat': r'Gujarat|GSSSB|GPSC', 'Haryana': r'Haryana|HSSC|HPSC', 'Himachal Pradesh': r'Himachal|\bHP\b|HPSSC',
 'Jammu & Kashmir': r'Jammu|Kashmir|JKSSB', 'Jharkhand': r'Jharkhand|JSSC|JPSC', 'Karnataka': r'Karnataka|KPSC|KEA', 'Kerala': r'Kerala', 'Madhya Pradesh': r'Madhya Pradesh|\bMP\b|MPESB|MPPSC',
 'Maharashtra': r'Maharashtra|MPSC|Mumbai', 'Manipur': r'Manipur', 'Meghalaya': r'Meghalaya', 'Mizoram': r'Mizoram', 'Nagaland': r'Nagaland', 'Odisha': r'Odisha|Orissa|OSSC|OPSC',
 'Punjab': r'Punjab|PSSSB|PPSC', 'Rajasthan': r'Rajasthan|RSSB|RPSC|RSMSSB', 'Sikkim': r'Sikkim', 'Tamil Nadu': r'Tamil|TNPSC|\bTN\b', 'Telangana': r'Telangana|TSPSC|TGPSC',
 'Tripura': r'Tripura', 'Uttar Pradesh': r'Uttar Pradesh|\bUP\b|UPSSSC|UPPSC|UPESSC|UPPRPB|Lucknow', 'Uttarakhand': r'Uttarakhand|UKSSSC|UKPSC', 'West Bengal': r'West Bengal|\bWB\b|WBPSC|Kolkata',
}
STATE_RX = [(n, re.compile(r, re.I if not r.endswith(r'\bUP\b') else 0)) for n, r in STATES.items()]
# short abbreviations are case-sensitive, everything else is not
def _state_rx(r):
    abbr = re.findall(r'\\b([A-Z]{2})\\b', r)
    if not abbr: return re.compile(r, re.I)
    names = '|'.join(x for x in r.split('|') if not re.fullmatch(r'\\b[A-Z]{2}\\b', x))
    return (re.compile(names, re.I) if names else None, re.compile('|'.join(r'\b%s\b' % a for a in abbr)))
STATE_RX = [(n, _state_rx(r)) for n, r in STATES.items()]

def state_of(p):
    texts = [p['title'], p.get('org') or '', p.get('location') or '']
    for t in texts:
        for n, rx in STATE_RX:
            if isinstance(rx, tuple):
                if any(r and r.search(t) for r in rx): return n
            elif rx.search(t): return n
    return None

QUALS = [
 ('8th-pass', '8th Pass', r'\b8th\b|class 8\b'),
 ('10th-pass', '10th Pass', r'\b10th\b|\bmatric|\bSSLC\b|class 10\b|\bhigh school\b'),
 ('12th-pass', '12th Pass', r'\b12th\b|\bintermediate\b|10\s?\+\s?2|class 12\b|higher secondary|\bHSC\b'),
 ('graduate', 'Graduate', r'(?<!post )(?<!post-)\bgraduat|\bdegree\b|\bbachelor|\bB\.?\s?A\b|\bB\.?\s?Sc\b|\bB\.?\s?Com\b|\bBBA\b|\bBCA\b'),
 ('post-graduate', 'Post Graduate', r'post[\s-]?graduat|\bmaster|\bM\.?\s?Sc\b|\bMBA\b|\bMCA\b|\bM\.?\s?Tech\b|\bPG\b'),
 ('iti', 'ITI', r'\bITI\b'),
 ('diploma', 'Diploma', r'diploma|polytechnic'),
 ('engineering', 'Engineering (B.E / B.Tech)', r'\bB\.?\s?E\b|\bB\.?\s?Tech\b|engineer'),
]
QUAL_RX = [(s, n, re.compile(r, re.I)) for s, n, r in QUALS]

def quals_of(p):
    d = p.get('d') or {}
    txt = ' '.join([p['title'], p.get('qualification') or ''] + [str(v) for k in ('elig', 'info') for _, v in (d.get(k) or [])
                                                                       if k == 'elig' or re.search(r'qualif|eligib|education', str(_), re.I)])
    return [(s, n) for s, n, rx in QUAL_RX if rx.search(txt)]

# ---- freshness (mirrors js/app.js)
MAX_AGE = {'jobs': 60, 'admission': 60, 'yojna': 90, 'upcoming': 14, 'results': 60, 'admit': 30, 'answer': 30, 'syllabus': 180}
DATED = ('jobs', 'admission', 'yojna')
def _dmy(s):
    m = re.search(r'(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})', s or '')
    try: return datetime(int(m[3]), int(m[2]), int(m[1])).date() if m else None
    except ValueError: return None
def status(p, k, today):
    """'open' | 'closed' | 'recent' (no deadline, still fresh) | 'old'"""
    dl = _dmy(p.get('last_date'))
    has_dl = k in DATED or (k == 'upcoming' and re.search(r'online form|registration|apply', p['title'], re.I))
    if has_dl and dl: return 'open' if dl >= today else 'closed'
    age = (today - datetime.fromisoformat((p.get('modified') or p['date'])[:19]).date()).days
    return 'recent' if age <= MAX_AGE.get(k, 90) else 'old'

SLUG = {'jobs': 'govt-jobs', 'results': 'sarkari-result', 'admit': 'admit-card', 'answer': 'answer-key', 'admission': 'admission',
        'syllabus': 'syllabus', 'yojna': 'sarkari-yojana', 'upcoming': 'upcoming'}
SEC_H1 = {'jobs': 'Latest Government Jobs {y} – Sarkari Naukri', 'results': 'Sarkari Result {y} – Latest Exam Results',
          'admit': 'Admit Card {y} – Latest Hall Tickets & Exam City Slips', 'answer': 'Answer Key {y} – Latest Official Answer Keys',
          'admission': 'Admission {y} – Latest University & College Admission Forms', 'syllabus': 'Exam Syllabus & Pattern {y}',
          'yojna': 'Sarkari Yojana {y} – Government Schemes & Benefits', 'upcoming': 'Upcoming Government Job Notices {y}'}
slug = lambda s: re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', s.lower())).strip('-')

class Reg:
    def __init__(self): self.pages = {}; self.by_post = {}
    def add(self, path, typ, name, h1, plist, **kw):
        self.pages[path] = dict(path=path, type=typ, name=name, h1=h1, posts=plist, **kw)

def classify(posts, secs, prim, data):
    today = datetime.fromisoformat(data['updated'][:19]).date()
    y = today.year
    reg = Reg(); reg.today = today; reg.year = y; reg.secs = secs
    for p in posts.values():
        p['_k'] = prim(p); p['_st'] = status(p, p['_k'], today)
    srt = lambda L: sorted(L, key=lambda q: q.get('modified') or q['date'], reverse=True)
    for k, label in secs.items():
        L = [p for p in posts.values() if p['_k'] == k]
        if L: reg.add(f'{SLUG[k]}/', 'section', label, SEC_H1[k].format(y=y), srt(L), key=k)
    for typ, fn, base, fmt in (('agency', lambda p: [agency_of(p)], 'agency', '{n} Recruitment, Result, Admit Card & Answer Key {y}'),
                               ('state', lambda p: [state_of(p)], 'state', '{n} Government Jobs & Updates {y} – Latest Sarkari Naukri'),
                               ('qualification', lambda p: [s for s, _ in quals_of(p)] if p['_k'] == 'jobs' else [], 'qualification', '{n} Government Jobs {y} – Latest Sarkari Naukri')):
        groups = {}
        for p in posts.values():
            for g in fn(p):
                if g and g != 'Others': groups.setdefault(g, []).append(p)
        for g, L in groups.items():
            if len(L) < 3: continue
            name = dict((s, n) for s, n, _ in QUALS).get(g, g) if typ == 'qualification' else g
            reg.add(f'{base}/{slug(g)}/', typ, name, fmt.format(n=name, y=y), srt(L))
    for path, pg in reg.pages.items():
        for p in pg['posts']: reg.by_post.setdefault(str(p['id']), []).append((pg['type'], pg['name'], path))
    return reg

def _item(p, reg):
    k = p['_k']; st = p['_st']
    pill = {'open': '<b class="pill ok">Open</b>', 'closed': '<b class="pill no">Closed</b>'}.get(st, '')
    meta = ' · '.join(x for x in [p.get('org'), p.get('vacancy'), ('Last date ' + p['last_date']) if p.get('last_date') and k in DATED else None,
                                  (p.get('modified') or p['date'])[:10]] if x)
    return f'<li><a href="p/{p["id"]}.html">{e(p["title"])}</a>{pill}<span class="pm">{e(meta)}</span></li>'

def _intro(pg, reg):
    L = pg['posts']; n = len(L); op = sum(1 for p in L if p['_st'] == 'open'); d = reg.today.strftime('%d %B %Y')
    t, name = pg['type'], pg['name']
    what = {'section': f'the latest {name.lower()} in India', 'agency': f'the latest {name} recruitment, result, admit card and answer key updates',
            'state': f'the latest government job, result and admit card updates for {name}', 'qualification': f'government jobs for {name} candidates'}[t]
    s = f'Find {what} in one place. {n} update{"s are" if n != 1 else " is"} listed'
    s += f', {op} with applications still open' if op else ''
    s += f'. Every post links to the official notification, important dates, application fee, age limit and eligibility. Last updated {d} and refreshed automatically every 30 minutes.'
    return s

def _faq(pg, reg):
    L = pg['posts']; n = len(L); name = pg['name']; d = reg.today.strftime('%d %B %Y')
    op = [p for p in L if p['_st'] == 'open']
    qa = [(f'How many {name} updates are listed right now?', f'{n} update{"s are" if n != 1 else " is"} listed as of {d}' + (f', and {len(op)} of them are still accepting applications.' if op else '.'))]
    dated = sorted(((_dmy(p['last_date']), p) for p in op if _dmy(p.get('last_date'))), key=lambda x: x[0])
    if dated:
        dt, p = dated[0]
        qa.append(('What is the nearest last date to apply?', f'The nearest closing date listed is {dt.strftime("%d %B %Y")} for “{p["title"]}”. Open each post for its exact dates.'))
    qa.append(('Is Sarkari Success an official website?', 'No. Sarkari Success is an independent information website. Always confirm details on the official notification and apply only through the official website.'))
    return qa

CSS_NOTE = ''

def render(pg, reg, head, SITE, secs_order):
    url = f'{SITE}/{pg["path"]}'; L = pg['posts']; y = reg.year
    desc = _intro(pg, reg)[:158].rsplit(' ', 1)[0] + '…' if len(_intro(pg, reg)) > 160 else _intro(pg, reg)
    faq = _faq(pg, reg)
    by_sec = {}
    for p in L: by_sec.setdefault(p['_k'], []).append(p)
    blocks = ''
    for k in secs_order:
        if k in by_sec:
            blocks += f'<h2>{e(reg.secs[k])} <small>({len(by_sec[k])})</small></h2><ul class="plist">' + ''.join(_item(p, reg) for p in by_sec[k][:60]) + '</ul>'
    def chips(typ, cur, lim):
        items = sorted((q for q in reg.pages.values() if q['type'] == typ and q['path'] != cur), key=lambda q: -len(q['posts']))[:lim]
        return ''.join(f'<a class="lnk" href="{q["path"]}">{e(q["name"])}</a>' for q in items)
    more = ''
    for typ, title, lim in (('section', 'Browse by category', 9), ('agency', 'Popular recruiting bodies', 14), ('state', 'Jobs by state', 14), ('qualification', 'Jobs by qualification', 8)):
        c = chips(typ, pg['path'], lim)
        if c: more += f'<h2>{title}</h2><div class="lnks">{c}</div>'
    ld = json.dumps({'@context': 'https://schema.org', '@graph': [
        {'@type': 'CollectionPage', 'name': pg['h1'], 'url': url, 'description': desc, 'inLanguage': 'en-IN', 'dateModified': reg.today.isoformat(),
         'isPartOf': {'@type': 'WebSite', 'name': 'Sarkari Success', 'url': SITE + '/'}},
        {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'url': f'{SITE}/p/{p["id"]}.html', 'name': p['title']} for i, p in enumerate(L[:20])]},
        {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
                                                       {'@type': 'ListItem', 'position': 2, 'name': pg['h1'], 'item': url}]},
        {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}]}, ensure_ascii=False)
    eyebrow = {'section': 'Category', 'agency': 'Recruiting body', 'state': 'State', 'qualification': 'By qualification'}[pg['type']]
    page = head.replace('{T}', e(pg['h1'][:95]) + ' · Sarkari Success').replace('{D}', e(desc)).replace('{U}', url).replace('{OT}', e(pg['h1'])) \
               .replace('{LD}', '<script type="application/ld+json">' + ld.replace('</', '<\\/') + '</script>')
    body = f'''<main class="page wide">
<span class="eyebrow">{eyebrow}</span>
<h1>{e(pg["h1"])}</h1>
<p class="updated">Updated {reg.today.strftime("%d %b %Y")} · {len(L)} updates</p>
<p class="lead">{e(_intro(pg, reg))}</p>
<div class="ad-slot" data-slot="top"></div>
{blocks}
<div class="ad-slot" data-slot="post"></div>
<h2>Frequently asked questions</h2>
{''.join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq)}
{more}
<p class="callout" style="margin-top:22px">Sarkari Success is an independent information site, not a government body. Confirm every detail on the official notification before applying. <a href="disclaimer.html">Read the disclaimer</a>.</p>
</main>
<footer id="site-footer"></footer>
<script src="js/config.js"></script>
<script src="js/chrome.js"></script>
<script src="js/ads.js"></script>
</body>
</html>
'''
    return page + body

def render_hub(reg, head, SITE):
    url = f'{SITE}/browse/'
    parts = ''
    for typ, title in (('section', 'Categories'), ('agency', 'Recruiting bodies'), ('state', 'States'), ('qualification', 'Qualification')):
        items = sorted((q for q in reg.pages.values() if q['type'] == typ), key=lambda q: (-len(q['posts']), q['name']))
        if items: parts += f'<h2>{title}</h2><div class="lnks">' + ''.join(f'<a class="lnk" href="{q["path"]}">{e(q["name"])} <small>{len(q["posts"])}</small></a>' for q in items) + '</div>'
    desc = 'Browse government jobs, results, admit cards and answer keys by category, recruiting body, state and qualification.'
    page = head.replace('{T}', 'Browse All Government Job Updates · Sarkari Success').replace('{D}', desc).replace('{U}', url) \
               .replace('{OT}', 'Browse all government job updates').replace('{LD}', '')
    return page + f'''<main class="page wide"><span class="eyebrow">Browse</span><h1>Browse all updates</h1><p class="lead">{desc}</p>{parts}</main>
<footer id="site-footer"></footer><script src="js/config.js"></script><script src="js/chrome.js"></script><script src="js/ads.js"></script></body></html>
'''
