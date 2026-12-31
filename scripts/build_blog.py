#!/usr/bin/env python3
"""Blog build step.  Usage: python scripts/build_blog.py _site        (run after build_seo.py)
        python scripts/build_blog.py --dump-meta                     (prints article metadata as JSON, used by blog_images.js)

Reads blog/src/*.md, writes blog/index.html and blog/<slug>.html, copies blog/img, appends the pages to sitemap.xml."""
import html, json, re, shutil, sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_rules as R
SRC = root / 'blog' / 'src'
e = lambda s: html.escape(str(s or ''), quote=True)

def parse(path):
    raw = path.read_text()
    m = re.match(r'---\n(.*?)\n---\n(.*)', raw, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        if ':' in line:
            k, v = line.split(':', 1); meta[k.strip()] = v.strip()
    meta['slug'] = path.stem
    meta['body'] = m.group(2).strip()
    meta['words'] = len(re.findall(r'\w+', meta['body']))
    meta['mins'] = max(3, round(meta['words'] / 200))
    meta['fig_items'] = [x.strip() for x in meta.get('fig_items', '').split('|') if x.strip()]
    return meta

def load():
    posts = [parse(p) for p in sorted(SRC.glob('*.md'))]
    return sorted(posts, key=lambda p: p['date'], reverse=True)

if '--dump-meta' in sys.argv:
    print(json.dumps([{k: p[k] for k in ('slug', 'title', 'category', 'emoji', 'accent', 'fig_title', 'fig_items')} for p in load()], ensure_ascii=False))
    sys.exit(0)

def inline(s):
    s = e(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)', r'<em>\1</em>', s)
    s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: '<a href="%s"%s>%s</a>' % (m.group(2), ' target="_blank" rel="noopener nofollow"' if m.group(2).startswith('http') else '', m.group(1)), s)
    return s

def render(p):
    """Small markdown subset: ##/### headings, paragraphs, - lists, 1. lists, > callouts, pipe tables, {{fig}} figure."""
    out, toc, blocks = [], [], re.split(r'\n\s*\n', p['body'])
    for b in blocks:
        b = b.strip()
        if not b: continue
        lines = b.splitlines()
        if b == '{{fig}}':
            out.append('<figure class="bfig"><img src="blog/img/%s-fig.jpg" alt="%s" width="1200" height="900" loading="lazy"><figcaption>%s</figcaption></figure>' % (p['slug'], e(p['fig_title']), e(p['fig_title'])))
        elif b.startswith('## '):
            t = b[3:].strip(); sid = re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')
            toc.append((sid, t)); out.append('<h2 id="%s">%s</h2>' % (sid, inline(t)))
        elif b.startswith('### '):
            out.append('<h3>%s</h3>' % inline(b[4:].strip()))
        elif all(l.startswith('> ') or l == '>' for l in lines):
            out.append('<div class="callout"><p>%s</p></div>' % inline(' '.join(l[2:] for l in lines)))
        elif all(l.lstrip().startswith('- ') for l in lines):
            out.append('<ul>' + ''.join('<li>%s</li>' % inline(l.lstrip()[2:]) for l in lines) + '</ul>')
        elif all(re.match(r'\d+\. ', l) for l in lines):
            out.append('<ol>' + ''.join('<li>%s</li>' % inline(re.sub(r'^\d+\. ', '', l)) for l in lines) + '</ol>')
        elif lines[0].startswith('|'):
            rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in lines if not re.match(r'^\|[\s:|-]+\|$', l)]
            out.append('<div class="dtw"><table class="dt"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
                ''.join('<th>%s</th>' % inline(c) for c in rows[0]),
                ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % inline(c) for c in r) for r in rows[1:])))
        else:
            out.append('<p>%s</p>' % inline(' '.join(lines)))
    return '\n'.join(out), toc

def nice(d):
    y, m, dd = map(int, d.split('-')); return '%d %s %d' % (dd, 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[m - 1], y)

out = Path(sys.argv[1] if len(sys.argv) > 1 else '_site')
cfg = json.loads(re.search(r'=\s*(\{.*\})\s*;', (root / 'js/config.js').read_text(), re.S).group(1))
SITE = cfg['siteUrl'].rstrip('/'); BASE = urlparse(SITE).path.rstrip('/') + '/'
posts = load()
head = (out / 'privacy.html').read_text().split('<main')[0]
head = re.sub(r'<title>.*?</title>', '<title>{T}</title>', head, flags=re.S)
head = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="{D}">', head)
head = re.sub(r'<link rel="canonical"[^>]*>', '<link rel="canonical" href="{U}">', head)
head = re.sub(r'<meta property="og:title"[^>]*>.*?<meta property="og:image"[^>]*>', '<meta property="og:title" content="{OT}"><meta property="og:description" content="{D}"><meta property="og:type" content="{TY}"><meta property="og:site_name" content="Rozgaar Khabar"><meta property="og:url" content="{U}"><meta property="og:image" content="{IMG}"><meta name="twitter:card" content="summary_large_image">', head, flags=re.S)
head = head.replace('<head>', '<head>\n<base href="%s">' % BASE, 1).replace('</head>', '{LD}\n</head>')
head = head.replace('<body data-page="info">', '<body data-page="blog">')
tail = '''<footer id="site-footer"></footer>
<script src="js/config.js"></script>
<script src="js/chrome.js"></script>
<script src="js/ads.js"></script>
</body>
</html>
'''
ld = lambda o: '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False).replace('</', '<\\/') + '</script>'

def page(title, desc, url, og_title, typ, img, jsonld, body):
    h = head.replace('{T}', e(title)).replace('{D}', e(desc)).replace('{U}', url).replace('{OT}', e(og_title)).replace('{TY}', typ).replace('{IMG}', img).replace('{LD}', ld(jsonld))
    return h + body + tail

(out / 'blog').mkdir(exist_ok=True)
shutil.copytree(root / 'blog' / 'img', out / 'blog' / 'img', dirs_exist_ok=True)
urls = []

def card(p):
    return ('<a class="bcard" href="blog/%s.html"><span class="bimg"><img src="blog/img/%s.jpg" alt="%s" width="1200" height="630" loading="lazy"></span>'
            '<span class="bmeta"><span class="btag">%s</span><span>%d min read</span></span><b>%s</b><span class="bex">%s</span></a>') % (
            p['slug'], p['slug'], e(p['title']), e(p['category']), p['mins'], e(p['title']), e(p['excerpt']))

for i, p in enumerate(posts):
    url = f"{SITE}/blog/{p['slug']}.html"; img = f"{SITE}/blog/img/{p['slug']}.jpg"
    body, toc = render(p)
    related = [q for q in posts if q['slug'] != p['slug'] and q['category'] == p['category']][:2]
    related += [q for q in posts[i + 1:] + posts[:i] if q not in related][:3 - len(related)]
    tocs = '<nav class="toc" aria-label="In this article"><b>In this article</b><ol>' + ''.join('<li><a href="blog/%s.html#%s">%s</a></li>' % (p['slug'], s, e(t)) for s, t in toc) + '</ol></nav>' if len(toc) >= 3 else ''
    ldj = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'BlogPosting', 'headline': p['title'][:110], 'description': p['excerpt'], 'url': url, 'mainEntityOfPage': url,
         'datePublished': p['date'], 'dateModified': p['date'], 'inLanguage': 'en-IN', 'image': img, 'articleSection': p['category'],
         'wordCount': p['words'], 'author': {'@type': 'Organization', 'name': 'Rozgaar Khabar'},
         'publisher': {'@type': 'Organization', 'name': 'Rozgaar Khabar', 'logo': {'@type': 'ImageObject', 'url': SITE + '/icon-512.png'}}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': SITE + '/blog/'},
            {'@type': 'ListItem', 'position': 3, 'name': p['title'][:110], 'item': url}]}]}
    main = f'''<main class="page blogpost">
<p class="crumbs"><a href="index.html">Home</a> › <a href="blog/">Blog</a> › {e(p['category'])}</p>
<span class="eyebrow">{e(p['category'])}</span>
<h1>{e(p['title'])}</h1>
<p class="updated">By Rozgaar Khabar Team · {nice(p['date'])} · {p['mins']} min read</p>
<img class="bcover" src="blog/img/{p['slug']}.jpg" alt="{e(p['title'])}" width="1200" height="630">
<p class="lead">{inline(p['excerpt'])}</p>
{tocs}
<div class="ad-slot" data-slot="post"></div>
<article class="bbody">
{body}
</article>
<div class="callout"><p><b>Looking for live notifications?</b> See today's <a href="index.html#cat-jobs">latest jobs</a>, <a href="index.html#cat-results">results</a>, <a href="index.html#cat-admit">admit cards</a> and <a href="index.html#cat-answer">answer keys</a>, updated every 30 minutes.</p></div>
<p class="small bnote">This article is general guidance written to help you understand the process. Rules differ from one recruitment to another, so always follow the official notification of the exam you are applying for. Rozgaar Khabar is an independent information site, not a government body. <a href="disclaimer.html">Read the disclaimer</a>.</p>
<h2>Keep reading</h2>
<div class="bgrid">{''.join(card(q) for q in related)}</div>
<div class="ad-slot" data-slot="post"></div>
</main>
'''
    (out / 'blog' / f"{p['slug']}.html").write_text(page(R.fit_title(p.get('seo_title') or p['title']), p['excerpt'], url, p['title'], 'article', img, ldj, main))
    urls.append((url, p['date']))

idx_url = SITE + '/blog/'
cats = sorted({p['category'] for p in posts})
main = f'''<main class="page wide blogidx">
<span class="eyebrow">Blog</span>
<h1>Guides for government job seekers</h1>
<p class="lead">Plain-language guides on notifications, applications, admit cards, results and staying safe from scams. Written to save you time, and a few mistakes.</p>
<div class="bcats" id="bcats"><button class="chip on" data-c="">All<small>{len(posts)}</small></button>{''.join('<button class="chip" data-c="%s">%s<small>%d</small></button>' % (e(c), e(c), sum(1 for p in posts if p['category'] == c)) for c in cats)}</div>
<div class="bgrid" id="bgrid">{''.join(card(p).replace('<a class="bcard"', '<a class="bcard" data-c="%s"' % e(p['category'])) for p in posts)}</div>
<script>(function(){{var b=document.getElementById('bcats');b.onclick=function(ev){{var t=ev.target.closest('.chip');if(!t)return;b.querySelectorAll('.chip').forEach(function(x){{x.classList.toggle('on',x===t)}});document.querySelectorAll('#bgrid .bcard').forEach(function(c){{c.hidden=t.dataset.c&&c.dataset.c!==t.dataset.c}})}}}})();</script>
</main>
'''
ldi = {'@context': 'https://schema.org', '@graph': [
    {'@type': 'Blog', 'name': 'Rozgaar Khabar Blog', 'url': idx_url, 'inLanguage': 'en-IN',
     'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'][:110], 'url': f"{SITE}/blog/{p['slug']}.html", 'datePublished': p['date'], 'image': f"{SITE}/blog/img/{p['slug']}.jpg"} for p in posts]},
    {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'}, {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': idx_url}]}]}
(out / 'blog' / 'index.html').write_text(page('Blog: Government Job Guides and Tips | Rozgaar Khabar',
    'Plain-language guides for government job seekers: reading notifications, applying online, admit cards, answer keys, results, scams and study plans.',
    idx_url, 'Blog: guides for government job seekers', 'website', SITE + '/og.png', ldi, main))
urls.append((idx_url, posts[0]['date']))
# the 3 newest articles, used by the "From the blog" strip on the home page
(out / 'blog' / 'latest.json').write_text(json.dumps([{'slug': p['slug'], 'title': p['title'], 'category': p['category'], 'mins': p['mins'], 'excerpt': p['excerpt']} for p in posts[:3]], ensure_ascii=False))

sm = out / 'sitemap.xml'
if sm.exists():
    add = ''.join(f'<url><loc>{e(u)}</loc><lastmod>{m}</lastmod></url>' for u, m in urls)
    sm.write_text(sm.read_text().replace('</urlset>', add + '</urlset>'))
print(f'blog: {len(posts)} articles + index, {sum(p["words"] for p in posts)} words')
