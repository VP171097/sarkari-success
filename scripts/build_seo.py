#!/usr/bin/env python3
"""SEO build step: run after the site is assembled.  Usage: python scripts/build_seo.py _site

Creates a static, crawlable page for every post (p/<id>.html), sitemap.xml, robots.txt and
(ads.txt when AdSense is configured), and fills the __SITE__ / Search Console / <noscript> placeholders."""
import guides
import html, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

out = Path(sys.argv[1] if len(sys.argv) > 1 else '_site')
root = Path(__file__).resolve().parent.parent
cfg = json.loads(re.search(r'=\s*(\{.*\})\s*;', (root / 'js/config.js').read_text(), re.S).group(1))
SITE = cfg['siteUrl'].rstrip('/')
BASE = (urlparse(SITE).path.rstrip('/') + '/')
data = json.loads((out / 'data/index.json').read_text())
secs = {s['key']: s['label'] for s in data['sections']}
posts = dict(data['posts'])
_af = out / 'data/archive.json'
if _af.exists():                      # older posts kept by scripts/archive.py: their pages must stay alive
    posts = {**json.loads(_af.read_text())['posts'], **posts}
PRIO = ['syllabus', 'answer', 'admit', 'results', 'yojna', 'admission', 'jobs', 'upcoming']
YOJNA = re.compile(r'\b(yojana|yojna|scheme|bhatta|ladli|subsidy)\b', re.I)
NOTYOJNA = re.compile(r'result|admit|answer key|syllabus', re.I)
e = lambda s: html.escape(str(s or ''), quote=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import landing
import seo_rules as R

def prim(p):
    ks = p.get('sections') or []
    if YOJNA.search(p['title']) and not NOTYOJNA.search(p['title']): return 'yojna'
    return next((k for k in PRIO if k in ks), ks[0] if ks else 'jobs')

def src_ok(u):
    return bool(re.match(r'https?://', u or '')) and (not re.search(r'rojgarresult', u, re.I) or '/wp-content/uploads/' in u)

def table(title, rows):
    if not isinstance(rows, list) or not rows: return ''
    body = ''.join(f'<tr><th>{e(a)}</th><td>{e(b)}</td></tr>' for a, b in rows)
    return f'<h2>{e(title)}</h2><table>{body}</table>'

def data_tables(ts):
    if not isinstance(ts, list): return ''
    out = ''
    for t in ts:
        head = ''.join(f'<th>{e(h)}</th>' for h in t['h'])
        body = ''.join('<tr>' + ''.join(('<td class="tx">' if len(c) > 40 else '<td>') + e(c) + '</td>' for c in r) + '</tr>' for r in t['r'])
        out += f'<h2>{e(t.get("t") or t["h"][0])}</h2><div class="dtw"><table class="dt"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    return out

def steps_html(ss):
    if not isinstance(ss, list): return ''
    return ''.join(f'<h2>{e(t["t"])}</h2><ol>' + ''.join('<li>' + e(x) + '</li>' for x in t['i']) + '</ol>' for t in ss)

def notes_html(ns):
    if not isinstance(ns, list): return ''
    return ''.join(f'<h2>{e(t["t"])}</h2>' + (('<ul>' + ''.join('<li>' + e(x) + '</li>' for x in t['i']) + '</ul>') if len(t['i']) > 1 else f'<p>{e(t["i"][0])}</p>') for t in ns)

DEADLINE = ('jobs', 'admission', 'yojna', 'upcoming')
SUFFIX = {'results': 'Check Result', 'admit': 'Download Admit Card', 'answer': 'Check Answer Key',
          'syllabus': 'Syllabus & Exam Pattern', 'yojna': 'Eligibility & How to Apply'}

def short_date(s):
    m = re.search(r'(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})', s or '')
    if not m: return None
    mon = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    try: return f'{int(m[1])} {mon[int(m[2]) - 1]} {m[3]}'
    except IndexError: return None

def post_title(p, k):
    """Search title: the post title plus the one fact people search for (last date / what it is)."""
    t = p['title']; suf = ''
    if k in ('jobs', 'admission') and short_date(p.get('last_date')): suf = 'Last Date ' + short_date(p['last_date'])
    elif k in ('jobs', 'admission'): suf = 'Apply Online'
    elif k in SUFFIX and not re.search(SUFFIX[k].split()[-1] if k != 'syllabus' else 'syllabus', t, re.I): suf = SUFFIX[k]
    return R.fit_title(t, suf)

def pairs(rows, n=3):
    return '; '.join(f'{a}: {b}' for a, b in (rows or [])[:n] if a and b)

def post_desc(p, k, label):
    d = p.get('d') or {}; f = []
    if p.get('last_date') and k in DEADLINE: f.append('last date ' + p['last_date'])
    if p.get('vacancy'): f.append('vacancy ' + p['vacancy'])
    if d.get('fees'): f.append('fee ' + d['fees'][0][1])
    lead = p['title'] + (' by ' + p['org'] if p.get('org') and p['org'].lower() not in p['title'].lower() else '')
    txt = f"{lead}: " + ((lambda x: x[0].upper() + x[1:])(', '.join(f)) + '. ' if f else '') + 'Dates, fee, age limit, eligibility and official links in one place.'
    return R.trim(txt, R.DESC_MAX)

def post_faq(p, k):
    """Questions answered straight from the post's own data; nothing is invented. Needs R.MIN_FAQ answers to be used."""
    d = p.get('d') or {}; t = p['title']; qa = []
    if p.get('last_date') and k in DEADLINE:
        qa.append((f'What is the last date for {t}?', f"The last date listed is {p['last_date']}."))
    if p.get('vacancy'):
        qa.append((f'How many vacancies are there in {t}?', f"The notification lists {p['vacancy']}."))
    if d.get('fees'):
        qa.append((f'What is the application fee for {t}?', pairs(d['fees'], 4) + '.'))
    if d.get('age'):
        qa.append((f'What is the age limit for {t}?', pairs(d['age'], 4) + '.'))
    if d.get('elig') or d.get('qual'):
        names = {s: n for s, n, _ in landing.QUALS}
        ans = pairs(d.get('elig'), 3) or ('Education requirement mentioned: ' + ', '.join(names[x] for x in d['qual'] if x in names) + '. See the official notification for post-wise details')
        qa.append((f'What is the eligibility for {t}?', ans + '.'))
    links = [l for l, u in (d.get('links') or []) if src_ok(u)]
    if k in ('jobs', 'admission') and any(re.search(r'apply', l, re.I) for l in links):
        qa.append((f'How do I apply for {t}?', 'Use the Apply Online link in the Important links section above, and apply only through the official website.'))
    qa = [(q, a if len(a) <= 400 else R.trim(a, 400)) for q, a in qa]
    return qa if len(qa) >= R.MIN_FAQ else []

head = (out / 'privacy.html').read_text().split('<main')[0]            # reuse the shared page <head>/header
head = re.sub(r'<title>.*?</title>', '<title>{T}</title>', head, flags=re.S)
head = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="{D}">', head)
head = re.sub(r'<link rel="canonical"[^>]*>', '<link rel="canonical" href="{U}">', head)
head = re.sub(r'<meta property="og:url"[^>]*>', '<meta property="og:url" content="{U}"><meta property="og:title" content="{OT}"><meta property="og:description" content="{D}"><meta name="twitter:card" content="summary_large_image">', head)
head = head.replace('<meta property="og:type" content="website">', '<meta property="og:type" content="article">')
head = head.replace('<head>', '<head>\n<base href="%s">' % BASE, 1)
head = head.replace('</head>', '{LD}\n</head>')
# the shared <head> was already written with __SITE__ replaced? (not yet: this runs first)  -> handled below
(out / 'p').mkdir(exist_ok=True)
reg = landing.classify(posts, secs, prim, data)
urls = [(SITE + '/', data.get('updated', '')[:10])] + [(f'{SITE}/{f}.html', '') for f in ('about', 'contact', 'privacy', 'terms', 'disclaimer')]

for pid, p in posts.items():
    k = prim(p); label = secs.get(k, 'Update'); d = p.get('d') or {}
    url = f'{SITE}/p/{pid}.html'; desc = post_desc(p, k, label); faq = post_faq(p, k)
    links = [(l, u) for l, u in (d.get('links') or []) if src_ok(u)]
    lk = ''.join(f'<a class="lnk" href="{e(u)}" target="_blank" rel="noopener nofollow">{e(l)} ↗</a>' for l, u in links[:40])
    docs = d.get('docs') or []
    related = [q for q in posts.values() if q['id'] != p['id'] and prim(q) == k][:6]
    rel = ''.join(f'<li><a href="p/{q["id"]}.html">{e(q["title"])}</a></li>' for q in related)
    ld = json.dumps({'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', 'headline': p['title'][:110], 'description': desc, 'url': url, 'mainEntityOfPage': url,
         'datePublished': p['date'], 'dateModified': p.get('modified') or p['date'], 'inLanguage': 'en-IN',
         'image': SITE + '/og.png', 'author': {'@type': 'Organization', 'name': 'Rozgaar Khabar'},
         'publisher': {'@type': 'Organization', 'name': 'Rozgaar Khabar', 'logo': {'@type': 'ImageObject', 'url': SITE + '/icon-512.png'}}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': label, 'item': (SITE + '/' + landing.SLUG[k] + '/') if (landing.SLUG[k] + '/') in reg.pages else f'{SITE}/#cat-{k}'},
            {'@type': 'ListItem', 'position': 3, 'name': p['title'][:110], 'item': url}]}]
        + ([{'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}] if faq else [])}, ensure_ascii=False)
    body = f'''<main class="page">
<span class="eyebrow">{e(label)}</span>
<h1>{e(p['title'])}</h1>
<p class="updated">{('By ' + e(p['org']) + ' · ') if p.get('org') else ''}Updated {e((p.get('modified') or p['date'])[:10])}{(' · Last date ' + e(p['last_date'])) if p.get('last_date') else ''}</p>
{guides.at_a_glance(p, k, label, d)}
<div class="ad-slot" data-slot="post"></div>
{('<div class="callout"><p><b>Archived notice.</b> ' + ('The last date to apply has passed.' if p.get('_st') == 'closed' else 'This notice is no longer current.') + ' Check the official website for any newer notification.</p></div>') if p.get('_st') in ('closed', 'old') else ''}
<p><a class="lnk" href="index.html#post-{pid}">Open in the live dashboard →</a> {''.join('<a class="lnk" href="%s">%s</a>' % (pth, e(('More ' + nm) if t == 'section' else nm + (' jobs' if t in ('state', 'qualification') else ' updates'))) for t, nm, pth in reg.by_post.get(pid, []))}</p>
{('<h2>Important links</h2><div class="lnks">' + lk + '</div>') if lk else ''}
{table('Important dates', d.get('dates'))}{table('Application fee', d.get('fees'))}{table('Age limit', d.get('age'))}{table('Eligibility', d.get('elig'))}{data_tables(d.get('tables')) if d.get('tables') else table('Vacancy details', d.get('vac'))}
{notes_html(d.get('notes'))}{steps_html(d.get('steps'))}
{('<h2>Documents required</h2><ul>' + ''.join('<li>' + e(x) + '</li>' for x in docs) + '</ul>') if docs else ''}
{table('Key details', d.get('info'))}
{('<h2>Frequently asked questions</h2>' + ''.join('<h3>' + e(q) + '</h3><p>' + e(a) + '</p>' for q, a in faq)) if faq else ''}
{guides.post_next_steps(k)}
<div class="callout"><p>Rozgaar Khabar is an independent information site, not a government body. Always confirm every detail on the official notification before applying. <a href="disclaimer.html">Read the disclaimer</a>.</p></div>
<div class="ad-slot" data-slot="post"></div>
{('<h2>More in ' + e(label) + '</h2><ul>' + rel + '</ul>') if rel else ''}
</main>
<footer id="site-footer"></footer>
<script src="js/config.js"></script>
<script src="js/chrome.js"></script>
<script src="js/ads.js"></script>
</body>
</html>
'''
    page = head.replace('{T}', e(post_title(p, k))).replace('{D}', e(desc)).replace('{U}', url) \
               .replace('{OT}', e(p['title'])).replace('{LD}', '<script type="application/ld+json">' + ld.replace('</', '<\\/') + '</script>')
    page = page.replace('__SITE__', SITE)
    (out / 'p' / f'{pid}.html').write_text(page + body)
    urls.append((url, (p.get('modified') or p['date'])[:10]))

# landing pages (section / agency / state / qualification) + browse hub
lhead = head.replace('content="article"', 'content="website"').replace('__SITE__', SITE)
order = [x for x in PRIO if x in secs] + [x for x in secs if x not in PRIO]
for pth, pg in reg.pages.items():
    (out / pth).mkdir(parents=True, exist_ok=True)
    (out / pth / 'index.html').write_text(landing.render(pg, reg, lhead, SITE, order))
    urls.append((SITE + '/' + pth, data.get('updated', '')[:10]))
(out / 'browse').mkdir(exist_ok=True)
(out / 'browse/index.html').write_text(landing.render_hub(reg, lhead, SITE)); urls.append((SITE + '/browse/', data.get('updated', '')[:10]))
print('landing pages:', {t: sum(1 for q in reg.pages.values() if q['type'] == t) for t in ('section', 'agency', 'state', 'qualification')})

# placeholders in the other pages
latest = sorted(posts.values(), key=lambda q: q.get('modified') or q['date'], reverse=True)[:60]
noscript = '<noscript><div class="wrap"><h2>Browse</h2><ul>' + ''.join(f'<li><a href="{q["path"]}">{e(q["h1"])}</a></li>' for q in reg.pages.values() if q['type'] == 'section') + '<li><a href="browse/">Browse by agency, state and qualification</a></li></ul><h2>Latest government job, result and admit card updates</h2><ul>' + ''.join(
    f'<li><a href="p/{q["id"]}.html">{e(q["title"])}</a></li>' for q in latest) + '</ul></div></noscript>'
gsc = f'<meta name="google-site-verification" content="{e(cfg["searchConsole"])}">' if cfg.get('searchConsole') else ''
if cfg.get('adsenseClient'):    # AdSense ownership check by meta tag: nothing loads, so it stays consent-safe
    gsc += f'<meta name="google-adsense-account" content="{e(cfg["adsenseClient"])}">'
for f in out.glob('*.html'):
    s = f.read_text().replace('__SITE__', SITE).replace('<!--GSC-->', gsc).replace('<!--SEO_NOSCRIPT-->', noscript if f.name == 'index.html' else '')
    f.write_text(s)

sm = ''.join(f'<url><loc>{e(u)}</loc>{("<lastmod>" + m + "</lastmod>") if m else ""}</url>' for u, m in urls)
(out / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
(out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
if cfg.get('adsenseClient'):
    (out / 'ads.txt').write_text('google.com, %s, DIRECT, f08c47fec0942fa0\n' % cfg['adsenseClient'].replace('ca-', ''))
print(f'SEO build: {len(posts)} post pages, {len(urls)} sitemap URLs')
