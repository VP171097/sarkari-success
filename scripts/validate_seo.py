#!/usr/bin/env python3
"""Validates the generated site's SEO output.  Usage: python scripts/validate_seo.py _site
Hard errors (exit 1): broken/missing title, canonical, h1, structured data, placeholders, broken internal links, FAQ not visible,
thin landing pages, bad sitemap.   Warnings only: long titles/descriptions, duplicate titles."""
import html, json, re, sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_rules as R
from bs4 import BeautifulSoup

out = Path(sys.argv[1] if len(sys.argv) > 1 else '_site')
cfg = json.loads(re.search(r'=\s*(\{.*\})\s*;', (Path(__file__).resolve().parent.parent / 'js/config.js').read_text(), re.S).group(1))
SITE = cfg['siteUrl'].rstrip('/')
errs, warns = [], []
err = lambda m: errs.append(m)
warn = lambda m: warns.append(m)
PLACEHOLDER = re.compile(r'__SITE__|\{(?:T|D|U|OT|LD|ARCH)\}|<!--GSC-->|<!--SEO_NOSCRIPT-->')

def expected_url(f):
    rel = f.relative_to(out).as_posix()
    if rel == 'index.html': return SITE + '/'
    if rel.endswith('/index.html'): return f'{SITE}/{rel[:-10]}'
    return f'{SITE}/{rel}'

files = [f for f in out.rglob('*.html') if f.name != '404.html' and not re.fullmatch(r'google[0-9a-f]+\.html', f.name)]
titles = Counter()
for f in files:
    rel = f.relative_to(out).as_posix(); raw = f.read_text()
    soup = BeautifulSoup(raw, 'lxml')
    if PLACEHOLDER.search(raw): err(f'{rel}: unreplaced placeholder')
    ts = soup.find_all('title')
    if len(ts) != 1: err(f'{rel}: needs exactly one <title> (found {len(ts)})'); continue
    t = ts[0].get_text().strip(); titles[t] += 1
    if len(t) < R.TITLE_MIN: err(f'{rel}: title too short ({len(t)})')
    if len(t) > R.TITLE_MAX: warn(f'{rel}: title is {len(t)} chars (max {R.TITLE_MAX})')
    m = soup.find('meta', attrs={'name': 'description'})
    dsc = (m.get('content') or '').strip() if m else ''
    if not dsc: err(f'{rel}: missing meta description')
    elif len(dsc) < R.DESC_MIN: warn(f'{rel}: description short ({len(dsc)})')
    elif len(dsc) > R.DESC_MAX + 20: warn(f'{rel}: description long ({len(dsc)})')
    cn = soup.find_all('link', rel='canonical')
    if len(cn) != 1: err(f'{rel}: needs exactly one canonical')
    elif cn[0].get('href') != expected_url(f): err(f'{rel}: canonical {cn[0].get("href")} != {expected_url(f)}')
    if len(soup.find_all('h1')) != 1: err(f'{rel}: needs exactly one <h1> (found {len(soup.find_all("h1"))})')
    if not (soup.find('meta', property='og:title') or rel == 'index.html'): warn(f'{rel}: no og:title')
    visible = re.sub(r'\s+', ' ', soup.get_text(' '))
    for sc in soup.find_all('script', type='application/ld+json'):
        try: ld = json.loads(sc.string or '')
        except Exception as ex: err(f'{rel}: invalid JSON-LD ({ex})'); continue
        for node in (ld.get('@graph') if isinstance(ld, dict) and '@graph' in ld else [ld]):
            if node.get('@type') == 'FAQPage':
                qs = node.get('mainEntity') or []
                if len(qs) < R.MIN_FAQ: err(f'{rel}: FAQ markup has {len(qs)} questions (min {R.MIN_FAQ})')
                for q in qs:   # markup must match what the visitor can see
                    for txt in (q.get('name', ''), q.get('acceptedAnswer', {}).get('text', '')):
                        if re.sub(r'\s+', ' ', txt) not in visible: err(f'{rel}: FAQ text not visible on page: {txt[:60]}')
    for a in soup.find_all('a', href=True):          # internal links must resolve
        h = a['href']
        if re.match(r'(https?:|mailto:|#|tel:|javascript:)', h): continue
        pth = h.split('#')[0].split('?')[0]
        if not pth or pth == 'index.html': continue
        tgt = out / pth
        if not (tgt.is_file() or (tgt / 'index.html').is_file()): err(f'{rel}: broken link {h}')
    parts = f.relative_to(out).parts
    if parts[0] in ('agency', 'state', 'qualification') and len(soup.select('ul.plist li')) < R.MIN_LANDING_POSTS:
        err(f'{rel}: landing page has fewer than {R.MIN_LANDING_POSTS} posts')

dups = [t for t, n in titles.items() if n > 1]
if dups: warn(f'{len(dups)} duplicate title(s), e.g. {dups[0][:70]!r}')

sm = out / 'sitemap.xml'
if not sm.is_file(): err('sitemap.xml missing')
else:
    locs = re.findall(r'<loc>(.*?)</loc>', sm.read_text())
    if len(locs) != len(set(locs)): err('sitemap has duplicate URLs')
    if len(locs) > R.SITEMAP_MAX: err('sitemap too large')
    for u in locs:
        u = html.unescape(u)
        if not u.startswith(SITE): err(f'sitemap URL outside site: {u}'); continue
        rel = urlparse(u).path[len(urlparse(SITE).path):].lstrip('/')
        if not (rel == '' and (out / 'index.html').is_file()) and not ((out / rel).is_file() or (out / rel / 'index.html').is_file()): err(f'sitemap URL has no page: {u}')
rb = out / 'robots.txt'
if not rb.is_file() or 'Sitemap:' not in rb.read_text(): err('robots.txt missing a Sitemap line')

for w in warns[:15]: print(f'::warning::{w}')
for x in errs[:40]: print(f'::error::{x}')
print(f'SEO validation: {len(files)} pages, {len(errs)} error(s), {len(warns)} warning(s)')
sys.exit(1 if errs else 0)
