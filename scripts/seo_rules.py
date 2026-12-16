"""Minimums and limits shared by the SEO builder and the SEO validator."""
import re

BRAND = 'Sarkari Success'
TITLE_MIN, TITLE_MAX = 15, 70      # characters; longer titles get cut off in search results
DESC_MIN, DESC_MAX = 50, 160
MIN_FAQ = 3                        # a page only gets FAQ markup when it has at least this many real answers
MIN_LANDING_POSTS = 3              # agency / state / qualification pages need at least this many posts
SITEMAP_MAX = 50000


def trim(s, n):
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) <= n:
        return s
    cut = s[:n - 1].rsplit(' ', 1)[0].rstrip(' ,;:-|–')
    return cut + '…'


def fit_title(base, suffix=''):
    """Best title that fits TITLE_MAX: base + suffix + brand, else drop the brand, else the suffix, else trim."""
    base = re.sub(r'\s+', ' ', base).strip()
    cands = []
    if suffix:
        cands += [f'{base} – {suffix} | {BRAND}', f'{base} – {suffix}']
    cands += [f'{base} | {BRAND}', base]
    for c in cands:
        if len(c) <= TITLE_MAX:
            return c
    return trim(base, TITLE_MAX)
