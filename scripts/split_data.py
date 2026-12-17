#!/usr/bin/env python3
"""Split the published data so the home page stays light.

  <site>/data/index.json   full data (kept as is: the pipeline and the SEO build read it)
  <site>/data/home.json    same posts, but each `d` keeps only what filters/cards need (fees, qual)
  <site>/data/details.json {post id: full `d`} fetched only when a post is opened

Usage: python scripts/split_data.py <site_dir>
"""
import json, pathlib, sys

site = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '_site')
src = site / 'data' / 'index.json'
data = json.loads(src.read_text())
KEEP = ('fees', 'qual')
details = {}
for pid, p in data['posts'].items():
    d = p.get('d') or {}
    if d:
        details[pid] = d
    p['d'] = {k: d[k] for k in KEEP if k in d}
out = site / 'data'
(out / 'home.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
(out / 'details.json').write_text(json.dumps(details, ensure_ascii=False, separators=(',', ':')))
print('home.json %d KB, details.json %d KB' % ((out / 'home.json').stat().st_size // 1024, (out / 'details.json').stat().st_size // 1024))
