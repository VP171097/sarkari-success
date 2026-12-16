#!/usr/bin/env python3
"""Keeps a growing archive of older posts so landing pages and post pages never disappear when the
live window (data/index.json) moves on.

  python scripts/archive.py [--prev-index FILE] [--deep PAGES]

Reads  : data/index.json (fresh), data/archive.json (previous run, if present), --prev-index (previously published index)
Writes : data/archive.json  -> every post seen in the last RETAIN_DAYS days that is NOT in the live index
--deep : first run only - also back-fill older posts straight from the source API (PAGES x 100 per section)."""
import argparse, datetime as dt, json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fetch_data as F

DATA = F.DATA
RETAIN_DAYS = 365
MAX_POSTS = 6000        # safety ceiling only; the 12-month rule is what normally bounds the size
MIN_KEEP = 10           # never let a section go (almost) empty, which would break the app

ap = argparse.ArgumentParser()
ap.add_argument('--prev-index'); ap.add_argument('--deep', type=int, default=0)
a = ap.parse_args()
now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
fresh = lambda p: (now - dt.datetime.fromisoformat((p.get('modified') or p['date'])[:19])).days <= RETAIN_DAYS

idx_path = DATA / 'index.json'
index = json.loads(idx_path.read_text('utf-8'))
# 12-month rule for the live window too: posts older than RETAIN_DAYS are removed from every section
keep_ids, dropped = set(), 0
for sec in index['sections']:
    ids = [str(i) for i in sec['ids']]
    newest = sorted(ids, key=lambda i: index['posts'][i].get('modified') or index['posts'][i]['date'], reverse=True)[:MIN_KEEP]
    kept = [i for i in ids if fresh(index['posts'][i]) or i in newest]
    dropped += len(ids) - len(kept)
    ks = set(kept)
    sec['ids'] = [i for i in sec['ids'] if str(i) in ks]
    keep_ids |= set(kept)
index['posts'] = {i: p for i, p in index['posts'].items() if i in keep_ids}
if dropped:
    idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=1), 'utf-8')
    print(f'live index: removed {dropped} post(s) older than {RETAIN_DAYS} days')
cur = index['posts']
pool = {}
def take(posts):
    for pid, p in (posts or {}).items():
        pid = str(pid)
        if pid in cur or not fresh(p): continue
        old = pool.get(pid)
        if old:
            p = {**old, **p}; p['sections'] = sorted(set(old.get('sections', [])) | set(p.get('sections', [])))
        pool[pid] = p

af = DATA / 'archive.json'
had = af.exists()
if had: take(json.loads(af.read_text('utf-8')).get('posts'))
if a.prev_index and pathlib.Path(a.prev_index).exists():
    take(json.loads(pathlib.Path(a.prev_index).read_text('utf-8')).get('posts'))

if a.deep:
    cats = {c['slug']: c for c in F.get(f'{F.API}/categories', per_page=100, _fields='id,name,slug,count').json()}
    got = {}
    for key, label, slug, icon in F.SECTIONS:
        c = cats.get(slug)
        if not c: continue
        for page in range(1, a.deep + 1):
            r = F.get(f'{F.API}/posts', categories=c['id'], per_page=100, page=page, orderby='date', order='desc',
                      _fields='id,date,modified,link,title,content')
            rows = r.json()
            if not isinstance(rows, list) or not rows: break
            for p in rows:
                body = F.clean_html(p['content']['rendered'])
                item = got.get(str(p['id'])) or {'id': p['id'], 'title': F.strip_brand(F.text(p['title']['rendered'])), 'link': p['link'],
                                                 'date': p['date'], 'modified': p['modified'], 'sections': []}
                item['sections'] = sorted(set(item['sections']) | {key})
                item.update(F.facts(body))
                dd = F.details(body)
                if dd: item['d'] = dd
                got[str(p['id'])] = item
            if len(rows) < 100 or not fresh(rows[-1]): break
        print(f'deep {label}: scanned')
    take(got)

keep = sorted(pool.values(), key=lambda p: p.get('modified') or p['date'], reverse=True)[:MAX_POSTS]
out = {'updated': now.replace(microsecond=0).isoformat() + 'Z', 'posts': {str(p['id']): p for p in keep}}
af.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), 'utf-8')
print(f'archive: {len(keep)} older posts kept ({"updated" if had else "created"})')
