#!/usr/bin/env python3
"""SEO build step: run after the site is assembled.  Usage: python scripts/build_seo.py _site

Creates a static, crawlable page for every post (p/<id>.html), sitemap.xml, robots.txt and
(ads.txt when AdSense is configured), and fills the __SITE__ / Search Console / <noscript> placeholders."""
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

def describe(p, label):
    bits = [p['title'] + '.']
    if p.get('org'): bits.append(p['org'] + '.')
    if p.get('last_date'): bits.append(f"Last date: {p['last_date']}.")
    if p.get('vacancy'): bits.append(f"Vacancy: {p['vacancy']}.")
    bits.append(f'{label}: dates, fee, age limit, eligibility and official links.')
    t = ' '.join(bits)
    return t if len(t) <= 300 else t[:297] + '…'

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
    url = f'{SITE}/p/{pid}.html'; desc = describe(p, label)
    links = [(l, u) for l, u in (d.get('links') or []) if src_ok(u)]
    lk = ''.join(f'<a class="lnk" href="{e(u)}" target="_blank" rel="noopener nofollow">{e(l)} ↗</a>' for l, u in links[:40])
    docs = d.get('docs') or []
    related = [q for q in posts.values() if q['id'] != p['id'] and prim(q) == k][:6]
    rel = ''.join(f'<li><a href="p/{q["id"]}.html">{e(q["title"])}</a></li>' for q in related)
    ld = json.dumps({'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', 'headline': p['title'][:110], 'description': desc, 'url': url, 'mainEntityOfPage': url,
         'datePublished': p['date'], 'dateModified': p.get('modified') or p['date'], 'inLanguage': 'en-IN',
         'image': SITE + '/og.png', 'author': {'@type': 'Organization', 'name': 'Sarkari Success'},
         'publisher': {'@type': 'Organization', 'name': 'Sarkari Success', 'logo': {'@type': 'ImageObject', 'url': SITE + '/icon-512.png'}}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': label, 'item': (SITE + '/' + landing.SLUG[k] + '/') if (landing.SLUG[k] + '/') in reg.pages else f'{SITE}/#cat-{k}'},
            {'@type': 'ListItem', 'position': 3, 'name': p['title'][:110], 'item': url}]}]}, ensure_ascii=False)
    body = f'''<main class="page">
<span class="eyebrow">{e(label)}</span>
<h1>{e(p['title'])}</h1>
<p class="updated">{('By ' + e(p['org']) + ' · ') if p.get('org') else ''}Updated {e((p.get('modified') or p['date'])[:10])}{(' · Last date ' + e(p['last_date'])) if p.get('last_date') else ''}</p>
<div class="ad-slot" data-slot="post"></div>
{('<div class="callout"><p><b>Archived notice.</b> ' + ('The last date to apply has passed.' if p.get('_st') == 'closed' else 'This notice is no longer current.') + ' Check the official website for any newer notification.</p></div>') if p.get('_st') in ('closed', 'old') else ''}
<p><a class="lnk" href="index.html#post-{pid}">Open in the live dashboard →</a> {''.join('<a class="lnk" href="%s">%s</a>' % (pth, e(('More ' + nm) if t == 'section' else nm + (' jobs' if t in ('state', 'qualification') else ' updates'))) for t, nm, pth in reg.by_post.get(pid, []))}</p>
{('<h2>Important links</h2><div class="lnks">' + lk + '</div>') if lk else ''}
{table('Important dates', d.get('dates'))}{table('Application fee', d.get('fees'))}{table('Age limit', d.get('age'))}{table('Eligibility', d.get('elig'))}{table('Vacancy details', d.get('vac'))}
{('<h2>Documents required</h2><ul>' + ''.join('<li>' + e(x) + '</li>' for x in docs) + '</ul>') if docs else ''}
{table('Key details', d.get('info'))}
<div class="callout"><p>Sarkari Success is an independent information site, not a government body. Always confirm every detail on the official notification before applying. <a href="disclaimer.html">Read the disclaimer</a>.</p></div>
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
    page = head.replace('{T}', e(p['title'][:90]) + ' · Sarkari Success').replace('{D}', e(desc)).replace('{U}', url) \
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
for f in out.glob('*.html'):
    s = f.read_text().replace('__SITE__', SITE).replace('<!--GSC-->', gsc).replace('<!--SEO_NOSCRIPT-->', noscript if f.name == 'index.html' else '')
    f.write_text(s)

sm = ''.join(f'<url><loc>{e(u)}</loc>{("<lastmod>" + m + "</lastmod>") if m else ""}</url>' for u, m in urls)
(out / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
(out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
if cfg.get('adsenseClient'):
    (out / 'ads.txt').write_text('google.com, %s, DIRECT, f08c47fec0942fa0\n' % cfg['adsenseClient'].replace('ca-', ''))
print(f'SEO build: {len(posts)} post pages, {len(urls)} sitemap URLs')
