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
