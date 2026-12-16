#!/usr/bin/env python3
"""Pull the latest posts from rojgarresult.com (WordPress REST API) into static JSON.

Output:
  data/index.json         -> sections + lightweight post summaries (used by the home page)
  Only headlines, links and a few key facts are stored; full articles stay on the source site.
"""
import warnings, json, re, sys, time, html, pathlib, datetime as dt
import requests
from bs4 import BeautifulSoup
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from taxonomy import qual_tags

BASE = "https://rojgarresult.com"
API = BASE + "/wp-json/wp/v2"
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PER_SECTION = 60       # summaries per section (older posts live on in data/archive.json)
JOBS_LIMIT = 100       # jobs get a deeper window so the Archive has history

# Same sections, same order, same category slugs the original homepage uses.
SECTIONS = [
    ("jobs",      "Latest Jobs", "recruitments",  "briefcase"),
    ("results",   "Result",      "results",       "trophy"),
    ("admit",     "Admit Card",  "admitcards1",   "ticket"),
    ("answer",    "Answer Key",  "answerkeys",    "key"),
    ("admission", "Admission",   "admissions",    "cap"),
    ("syllabus",  "Syllabus",    "syllabus-new",  "book"),
    ("yojna",     "Sarkari Yojna", "sarkari-yojna", "sparkle"),
    ("upcoming",  "Upcoming",    "upcoming",      "clock"),
]

warnings.filterwarnings("ignore")
S = requests.Session()
S.headers["User-Agent"] = "RozgaarKhabarBot/1.0 (+static mirror; contact via repo)"


def get(url, **params):
    for i in range(4):
        try:
            r = S.get(url, params=params, timeout=40)
            r.raise_for_status()
            return r
        except Exception as e:
            print("retry", url, e, file=sys.stderr)
            time.sleep(2 * (i + 1))
    raise SystemExit(f"failed: {url}")


def clean_html(raw):
    soup = BeautifulSoup(raw, "lxml")
    for t in soup(["script", "style", "iframe", "ins", "noscript", "form", "button", "img", "svg"]):
        t.decompose()
    for t in soup.find_all(True):
        keep = {k: v for k, v in t.attrs.items() if k in ("href", "colspan", "rowspan")}
        t.attrs = keep
        if t.name == "a" and t.get("href"):
            t["target"] = "_blank"
            t["rel"] = "noopener nofollow"
        if t.name in ("span", "strong", "b", "em", "font") and not t.get_text(strip=True) and not t.find(True):
            t.decompose()
    body = soup.body or soup
    out = "".join(str(c) for c in body.children)
    return re.sub(r"\n\s*\n+", "\n", out).strip()


def strip_brand(t):
    return re.sub(r"\s{2,}", " ", re.sub(r"rojgar\s*result(\.com)?\s*®?", "", t, flags=re.I)).strip()


def text(s):
    return re.sub(r"\s+", " ", BeautifulSoup(html.unescape(s or ""), "lxml").get_text(" ")).strip()


def facts(body_html):
    """Pull a few key facts (vacancy, last date, ...) out of the overview table."""
    soup = BeautifulSoup(body_html, "lxml")
    out = {}
    for tr in soup.find_all("tr"):
        tds = [text(td.get_text()) for td in tr.find_all(["td", "th"])]
        if len(tds) == 2:
            k, v = tds[0].lower(), tds[1]
            if not v or len(v) > 120:
                continue
            if "vacanc" in k or k.startswith("total post") or k == "total posts":
                out.setdefault("vacancy", v)
            elif "last date" in k and "form" not in k.split("last")[0]:
                out.setdefault("last_date", v)
            elif k.startswith("organi") or k.startswith("department") or k.startswith("conducted"):
                out.setdefault("org", v)
            elif k.startswith("application mode") or k == "mode":
                out.setdefault("mode", v)
            elif k.startswith("official website") and v.startswith("http"):
                out.setdefault("website", v)
            elif k.startswith("job location") or k == "location":
                out.setdefault("location", v)
            elif "qualification" in k:
                out.setdefault("qualification", v)
    return out


# The source site's own promo/social labels and hosts are never shown; every other link is.
SKIP_LINK = re.compile(r"rojgar|whatsapp|telegram|you ?tube|youtu\.be|instagram|facebook|twitter|play\.google|channel|shorts|reels", re.I)
PROMO_LABEL = re.compile(r"rojgar|whatsapp|telegram|you ?tube|instagram|facebook|twitter|\bx\.com|play store|mobile app|android app|channel|shorts|reels|follow us|follow", re.I)
SOCIAL_HOST = re.compile(r"^https?://([^/]*\.)?(youtube\.com|youtu\.be|t\.me|telegram\.(me|org)|wa\.me|whatsapp\.com|facebook\.com|fb\.(me|com)|instagram\.com|twitter\.com|x\.com|play\.google\.com)(/|$)", re.I)
SOURCE_HOST = re.compile(r"^https?://([^/]*\.)?rojgarresult\.com", re.I)


SKIP_HEAD = ("important note", "how to", "helpline", "face book", "facebook", "why ", "what is", "question")
DATE_LABEL = re.compile(r"date|start|begin|last|end|schedule|released", re.I)


GENERIC_ANCHOR = re.compile(r"^(click|here|link|click here|download|open|view|get)$", re.I)


def clean_url(u):
    """Return a tidy absolute http(s) URL, or '' if it is malformed."""
    u = (u or "").strip().rstrip(".,;)")
    m = re.match(r"^https?://([^/\s?#]+)", u)
    if not m or "." not in m.group(1) or m.group(1).startswith(".") or " " in u:
        return ""
    return u


UPLOAD_FILE = re.compile(r"^https?://(www\.)?rojgarresult\.com/wp-content/uploads/[^\s]+\.(pdf|jpg|jpeg|png|docx?|xlsx?)$", re.I)


def link_ok(href):
    """Real outbound link: external sites, or a direct file download (PDF etc.); never pages, social or promo links."""
    u = clean_url(href)
    if not u:
        return False
    if UPLOAD_FILE.match(u):
        return True
    return not (SOURCE_HOST.search(u) or SOCIAL_HOST.search(u) or re.search(r"rojgarresult|rojgarresultdotcom", u, re.I))


def row_links(r):
    """Link buttons from a table row: first cell is the label, every anchor in the other cells is a link."""
    if len(r) < 2:
        return []
    label = text(r[0].get_text())
    if not label or len(label) > 70 or PROMO_LABEL.search(label):
        return []
    anchors = [a for c in r[1:] for a in c.find_all("a", href=True)
               if link_ok(a["href"])]
    out = []
    for i, a in enumerate(anchors):
        a = {"href": clean_url(a["href"]), "t": a.get_text()}
        t = text(a["t"])
        name = label if (len(anchors) == 1 and (not t or GENERIC_ANCHOR.match(t))) else \
            f"{label} - {t if t and not GENERIC_ANCHOR.match(t) else i + 1}"
        out.append((name[:60], a["href"]))
    return out



QUAL_HEAD = re.compile(r"qualif|eligib|education", re.I)

def qual_text(soup):
    """Text that actually states the required education: qualification/eligibility columns of tables,
    two-column 'Qualification | ...' rows, and the list/paragraph right under a qualification heading."""
    bits = []
    for t in soup.find_all("table"):
        rows = [[text(c.get_text()) for c in tr.find_all(["td", "th"])] for tr in t.find_all("tr")]
        rows = [r for r in rows if r]
        if not rows:
            continue
        cols = [i for i, h in enumerate(rows[0]) if QUAL_HEAD.search(h) and len(rows[0]) > 1]
        for r in rows[1:]:
            bits += [r[i] for i in cols if i < len(r)]
        for r in rows:
            if len(r) == 2 and QUAL_HEAD.search(r[0]):
                bits.append(r[1])
    for h in soup.find_all(re.compile(r"^h[1-6]$")):
        label = text(h.get_text())
        if QUAL_HEAD.search(label) and not re.match(r"Q\d", label):
            for sib in h.find_next_siblings(limit=3):
                if sib.name and re.match(r"h[1-6]", sib.name):
                    break
                bits.append(text(sib.get_text(" "))[:600])
    return " | ".join(b for b in bits if b and len(b) < 700)

def details(body_html):
    """Structured facts only (dates, fees, age, eligibility, documents, vacancy split, links).
    Long prose, FAQs, how-to steps and big district tables are intentionally left on the official post."""
    soup = BeautifulSoup(body_html, "lxml")
    out = {"dates": [], "fees": [], "age": [], "elig": [], "docs": [], "vac": [], "tables": [], "steps": [], "info": [], "links": []}

    def pairs_of(rows, maxv=140, maxl=70):
        res = []
        for r in rows:
            if len(r) >= 2:
                a, b = text(r[0].get_text()), text(r[1].get_text())
                if a and b and len(a) <= maxl and "rojgar" not in (a + b).lower():
                    res.append((a, b[:maxv] + ("…" if len(b) > maxv else "")))
        return res

    for t in soup.find_all("table"):
        rows = [[c for c in tr.find_all(["td", "th"])] for tr in t.find_all("tr")]
        rows = [r for r in rows if r]
        if not rows:
            continue
        head = text(rows[0][0].get_text()).lower()
        if head.startswith("how to"):
            # step-by-step instructions (how to apply / fill the form / download) - kept as an ordered list
            ttl = text(rows[0][0].get_text())
            items = [re.sub(r"\s*Recruitment services\s*", " ", text(li.get_text(" "))).strip() for li in t.find_all("li")]
            items = [i[:300] for i in items if i and not re.search(r"rojgar", i, re.I)]
            if items and len(out["steps"]) < 3 and not re.search(r"rojgar", ttl, re.I):
                out["steps"].append({"t": ttl[:120], "i": items[:14]})
            continue
        if any(w in head for w in SKIP_HEAD) or "face book" in head:
            continue
        kept = []
        for r in rows:
            got = row_links(r) if len(r) >= 2 else []
            if got:
                out["links"] += got
            else:
                kept.append(r)
        rows = kept
        if not rows:
            continue
        head = text(rows[0][0].get_text()).lower()
        titled = len(rows[0]) == 1
        body = rows[1:] if titled else rows
        # multi-column data tables (post-wise eligibility, category-wise vacancy, division-wise ...) are kept whole
        ncols = max(len(r) for r in rows)
        if ncols >= 3 and not any(w in head for w in ("important date", "fee", "age limit", "document", "link", "face book")):
            tt = text(rows[0][0].get_text()) if titled else ""
            rest = rows[1:] if titled else rows
            hdr = next((r for r in rest if len(r) >= 3), None)
            if hdr and len(tt) <= 120 and len(out["tables"]) < 6:
                hcells = [text(c.get_text(" ")) for c in hdr]
                if all(0 < len(h) <= 90 for h in hcells) and not re.search(r"click|download|link|follow|join", " ".join(hcells), re.I):
                    hcells = ["Eligibility" if len(h) > 28 and re.search(r"eligib|criteria", h, re.I) else h for h in hcells]
                    ri = rest.index(hdr)
                    data = []
                    for r in rest[ri + 1:]:
                        cells = [text(c.get_text(" "))[:500] for c in r]
                        if len(cells) >= 2 and any(cells) and not re.search(r"rojgar", " ".join(cells), re.I):
                            data.append((cells + [""] * len(hcells))[:len(hcells)])
                    if data:
                        out["tables"].append({"t": tt, "h": hcells, "r": data[:40]})
            if "vacancy" not in head:
                continue
        if "link" in head and titled:
            for r in body:
                if len(r) == 2:
                    lab = text(r[0].get_text())
                    a = r[1].find("a", href=True)
                    if lab and not PROMO_LABEL.search(lab):
                        if a and link_ok(a["href"]):
                            out["links"].append((lab[:50], a["href"]))
                        elif not a and len(text(r[1].get_text())) < 60:
                            out["links"].append((lab[:50], text(r[1].get_text())))
            continue
        if "important date" in head:
            out["dates"] += [(a, b) for a, b in pairs_of(body, 60)
                             if re.search(r"\d|soon|schedule|notif|releas|start|extend|n/?a|not ", b, re.I) and not b.endswith(":")]
        elif "fee" in head and "date" not in head and not out["fees"]:
            out["fees"] = pairs_of(body, 80)[:8]
        elif "age limit" in head:
            out["age"] = pairs_of(body, 70)[:6]
        elif "eligib" in head or "qualification" in head:
            out["elig"] = (out["elig"] + pairs_of(body, 160))[:8]
        elif "document" in head and not out["docs"]:
            items = [text(x.get_text()) for x in rows[0][0].find_all(["li", "p"])] if titled and len(rows) == 1 else []
            if not items:
                items = [" - ".join(text(c.get_text()) for c in r[:2]) for r in body]
            out["docs"] = [i[:100] for i in items if i and "rojgar" not in i.lower()][:10]
        elif "vacancy" in head and not out["vac"] and "district" not in head and "category" not in head:
            for r in body:
                if len(r) >= 2:
                    n, c = text(r[0].get_text()), text(r[1].get_text())
                    if n and re.search(r"\d", c) and len(n) < 90 and len(c) < 30:
                        out["vac"].append((n, c))
            out["vac"] = out["vac"][:12]
        else:
            # untitled / unknown table: keep only if it is a compact key-value list
            kv = [r for r in rows if len(r) == 2 and len(text(r[0].get_text())) <= 45 and 0 < len(text(r[1].get_text())) <= 90]
            if len(rows) >= 2 and len(kv) >= max(2, int(len(rows) * 0.8)) and not (titled and len(kv) < 2):
                out["info"] += pairs_of(kv, 90, 45)
    # links written in paragraphs / lists (not inside a table): keep any external one with a meaningful label
    for a in soup.find_all("a", href=True):
        if a.find_parent("table") or not link_ok(a["href"]):
            continue
        t = text(a.get_text())
        if 3 <= len(t) <= 60 and not GENERIC_ANCHOR.match(t) and not PROMO_LABEL.search(t):
            out["links"].append((t, clean_url(a["href"])))
    # tidy: route date-like info rows to dates, drop link-ish noise, de-duplicate
    info = []
    for a, b in out["info"]:
        if re.search(r"website|channel|click here|link|whatsapp|telegram", a + " " + b, re.I):
            continue
        if DATE_LABEL.search(a) and len(b) <= 40:
            out["dates"].append((a, b))
        else:
            info.append((a, b))
    out["info"] = [(a, b) for a, b in info if not a.endswith(":") and not b.endswith(":")]
    seen_u, ls = set(), []
    for a, u in out["links"]:
        if u not in seen_u:
            seen_u.add(u); ls.append((a, u))
    out["links"] = ls[:300]
    for k in ("dates", "info"):
        seen, uniq = set(), []
        for a, b in out[k]:
            if a.lower() not in seen:
                seen.add(a.lower()); uniq.append((a, b))
        out[k] = uniq[:12]
    out["qual"] = qual_tags(qual_text(soup))
    return {k: v for k, v in out.items() if v}


def main():
    cats = {c["slug"]: c for c in get(f"{API}/categories", per_page=100, _fields="id,name,slug,count").json()}
    sections, posts = [], {}
    for key, label, slug, icon in SECTIONS:
        c = cats.get(slug)
        if not c:
            print("missing category", slug, file=sys.stderr)
            continue
        r = get(f"{API}/posts", categories=c["id"], per_page=(JOBS_LIMIT if key == "jobs" else PER_SECTION), orderby="date", order="desc",
                _fields="id,date,modified,link,title,content")
        ids = []
        for n, p in enumerate(r.json()):
            pid = p["id"]
            body = clean_html(p["content"]["rendered"])
            item = posts.get(pid) or {
                "id": pid,
                "title": strip_brand(text(p["title"]["rendered"])),
                "link": p["link"],
                "date": p["date"],
                "modified": p["modified"],
                "sections": [],
            }
            item["sections"].append(key)
            item.update(facts(body))
            dd = details(body)
            if dd:
                item["d"] = dd
            posts[pid] = item
            ids.append(pid)
        sections.append({"key": key, "label": label, "slug": slug, "icon": icon,
                         "cat": c["id"], "total": c["count"], "ids": ids})
        print(f"{label}: {len(ids)} posts (site total {c['count']})")

    DATA.mkdir(exist_ok=True)
    old_path = DATA / "index.json"
    if old_path.exists():
        prev = json.loads(old_path.read_text("utf-8"))
        if len(posts) < 0.6 * len(prev.get("posts", {})) or len(sections) < len(SECTIONS):
            sys.exit(f"refusing to overwrite data: got {len(posts)} posts / {len(sections)} sections "
                     f"(previously {len(prev.get('posts', {}))} / {len(prev.get('sections', []))})")
    index = {
        "source": BASE,
        "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "sections": sections,
        "posts": posts,
    }
    # only rewrite when real content changed so commits stay quiet
    new = json.dumps({k: v for k, v in index.items() if k != "updated"}, ensure_ascii=False, sort_keys=True)
    old_f = DATA / "index.json"
    old = ""
    if old_f.exists():
        o = json.loads(old_f.read_text("utf-8"))
        old = json.dumps({k: v for k, v in o.items() if k != "updated"}, ensure_ascii=False, sort_keys=True)
    if new != old:
        old_f.write_text(json.dumps(index, ensure_ascii=False, indent=1), "utf-8")
        print("index.json updated")

if __name__ == "__main__":
    main()
