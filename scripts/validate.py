#!/usr/bin/env python3
"""Sanity-check data/index.json before it is committed or deployed. Exit 1 on any problem."""
import json, re, sys, pathlib, datetime as dt

f = pathlib.Path(__file__).resolve().parent.parent / "data" / "index.json"
errs = []
try:
    d = json.loads(f.read_text("utf-8"))
except Exception as e:
    sys.exit(f"cannot read {f}: {e}")

MIN_SECTION = 10   # every section must keep at least this many posts (same figure as MIN_KEEP in archive.py)
KEYS = {"jobs", "results", "admit", "answer", "admission", "syllabus", "yojna", "upcoming"}
secs, posts = d.get("sections", []), d.get("posts", {})
if {s.get("key") for s in secs} != KEYS:
    errs.append(f"sections differ: {sorted(s.get('key') for s in secs)}")
if len(posts) < 100:
    errs.append(f"too few posts: {len(posts)}")
try:
    dt.datetime.fromisoformat(d.get("updated", ""))
except Exception:
    errs.append("bad 'updated' timestamp")
for s in secs:
    if not s.get("ids"):
        errs.append(f"section {s.get('key')} is empty")
    elif len(s["ids"]) < min(MIN_SECTION, s.get("total") or MIN_SECTION):
        errs.append(f"section {s.get('key')} has only {len(s['ids'])} posts (minimum {MIN_SECTION})")
    for i in s.get("ids", []):
        if str(i) not in posts:
            errs.append(f"section {s['key']} references missing post {i}")
for pid, p in posts.items():
    for k in ("id", "title", "link", "date", "modified", "sections"):
        if not p.get(k):
            errs.append(f"post {pid} missing {k}")
    if not str(p.get("link", "")).startswith("https://"):
        errs.append(f"post {pid} bad link")
    if re.search(r"rojgar\s*result", p.get("title", ""), re.I):
        errs.append(f"post {pid} title still carries source branding")
    for k in p.get("sections", []):
        if k not in KEYS:
            errs.append(f"post {pid} unknown section {k}")
    for lab, url in (p.get("d") or {}).get("links", []):
        if not re.match(r"^https?://[^/\s]+\.[^/\s]+", url) or (re.search(r"rojgarresult", url, re.I) and "/wp-content/uploads/" not in url) or re.search(r"\s", url) or url.endswith("."):
            if url.startswith("http"):
                errs.append(f"post {pid} suspicious link {url[:60]}")
    for k, v in (p.get("d") or {}).items():
        if not isinstance(v, list) or any(not isinstance(x, (list, str)) for x in v):
            errs.append(f"post {pid} bad detail block {k}")
if errs:
    print("VALIDATION FAILED:\n - " + "\n - ".join(errs[:30]))
    sys.exit(1)
print(f"OK: {len(posts)} posts, {len(secs)} sections, updated {d['updated']}")
