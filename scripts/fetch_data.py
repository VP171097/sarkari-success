#!/usr/bin/env python3
"""Pull the latest posts from rojgarresult.com (WordPress REST API) into static JSON.

Output:
  data/index.json         -> sections + lightweight post summaries (used by the home page)
  Only headlines, links and a few key facts are stored; full articles stay on the source site.
"""
import warnings, json, re, sys, time, html, pathlib, datetime as dt
import requests
from bs4 import BeautifulSoup

BASE = "https://rojgarresult.com"
API = BASE + "/wp-json/wp/v2"
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PER_SECTION = 40       # summaries per section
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
S.headers["User-Agent"] = "SarkariSuccessBot/1.0 (+static mirror; contact via repo)"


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
            elif "qualification" in k:
                out.setdefault("qualification", v)
    return out


SKIP_LINK = re.compile(r"rojgar|whatsapp|telegram|youtube|instagram|facebook|twitter|play\.google|channel|shorts|reels", re.I)


def details(body_html):
    """Structured facts only: dates, fees, age limits, vacancy split and action links."""
    soup = BeautifulSoup(body_html, "lxml")
    out = {"dates": [], "fees": [], "age": [], "vac": [], "links": []}
    for t in soup.find_all("table"):
        rows = [[c for c in tr.find_all(["td", "th"])] for tr in t.find_all("tr")]
        rows = [r for r in rows if r]
        if not rows:
            continue
        head = text(rows[0][0].get_text()).lower()
        body = rows[1:] if len(rows[0]) == 1 else rows
        pairs = [(text(r[0].get_text()), text(r[1].get_text())) for r in body if len(r) == 2]
        if "important date" in head:
            out["dates"] = [(a, b) for a, b in pairs if b and len(b) < 60 and "rojgar" not in (a + b).lower()][:10]
        elif "fee" in head and "important" not in head:
            out["fees"] = [(a, b) for a, b in pairs if b and len(b) < 80][:8]
        elif "age limit" in head:
            out["age"] = [(a, b) for a, b in pairs if b and len(b) < 60][:6]
        elif "vacancy" in head or "post" in head and len(rows) > 1 and len(rows[1]) >= 2 and not out["vac"]:
            vac = []
            for r in rows[1:] if len(rows[0]) == 1 else rows[1:]:
                if len(r) >= 2:
                    n, c = text(r[0].get_text()), text(r[1].get_text())
                    if n and re.search(r"\d", c) and len(n) < 90 and len(c) < 30:
                        vac.append((n, c))
            if vac and not out["vac"]:
                out["vac"] = vac[:12]
        if "link" in head:
            for r in rows[1:]:
                if len(r) == 2:
                    lab = text(r[0].get_text())
                    a = r[1].find("a", href=True)
                    if lab and not SKIP_LINK.search(lab):
                        if a and not SKIP_LINK.search(a["href"]):
                            out["links"].append((lab[:50], a["href"]))
                        elif not a and len(text(r[1].get_text())) < 60:
                            out["links"].append((lab[:50], text(r[1].get_text())))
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
