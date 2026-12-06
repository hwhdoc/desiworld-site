#!/usr/bin/env python3
"""Regenerate Richmond static SEO pages in site-build-2026-11-26-promote for 194 listings (2026-11-26).

Adds /va/richmond/health/ and /va/richmond/auto/ collection pages (cloned from the
accounting-tax page layout), links them from every Richmond subnav / related list / hub /
VA index / home browse block, bumps 191 -> 194, and updates sitemap.xml.
No deploy. Idempotent guard: refuses to run twice (checks for existing health page).
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pw_site  # noqa
from build_pw_site import e, render_card, schema_item, SCHEMA_TYPE

_orig = build_pw_site.edit_mailto
build_pw_site.edit_mailto = lambda name, city="Richmond, Virginia", tab="": _orig(name, city="Richmond, Virginia", tab=tab)
SCHEMA_TYPE["health"] = "Dentist"
SCHEMA_TYPE["auto"] = "AutoBodyShop"

ROOT = Path("/workspace/desi-world/site-build-2026-11-26-promote")
RIC = ROOT / "va/richmond"
TODAY, TODAY_HUMAN = "2026-11-26", "Nov 26, 2026"
BASE = "https://www.desiworld.net/va/richmond/"

PAGES = {
    "health": dict(key="health", crumb="Health / dental",
        title="Dentists &amp; Health Care in Richmond, VA", title_raw="Dentists & Health Care in Richmond, VA",
        hub_label="Dentists &amp; Health Care", link_label="Dentists &amp; Health Care in Richmond",
        noun1="dental and health practice", nounN="dental and health practices"),
    "auto": dict(key="auto", crumb="Auto",
        title="Auto Body &amp; Car Repair in Richmond, VA", title_raw="Auto Body & Car Repair in Richmond, VA",
        hub_label="Auto Body &amp; Car Repair", link_label="Auto Body &amp; Car Repair in Richmond",
        noun1="auto body and repair shop", nounN="auto body and repair shops"),
}

def one(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected 1 match, found {n}")
    return text.replace(old, new)

def sub1(pattern, repl, text, label, flags=re.S):
    t, n = re.subn(pattern, repl, text, count=1, flags=flags)
    if n != 1:
        raise SystemExit(f"{label}: regex matched {n}")
    return t

catalog = json.loads((ROOT / "data/catalog.json").read_text())
from build_pw_site import count_all
total = count_all(catalog)
if total != 194:
    raise SystemExit(f"catalog total {total} != 194")
if (RIC / "health").exists():
    raise SystemExit("health page already exists; refusing to re-run")

def inc_list(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]

tmpl = (RIC / "accounting-tax/index.html").read_text()

for slug, m in PAGES.items():
    items = catalog["services"][m["key"]]
    n = len(items)
    noun = m["noun1"] if n == 1 else m["nounN"]
    url = BASE + slug + "/"
    names = [i["name"] for i in items]
    desc_raw = f"{n} {noun} in Richmond, VA, including {inc_list(names)}. Addresses, phone numbers and websites — free, curated by Desi World."
    t = tmpl
    t = t.replace("https://www.desiworld.net/va/richmond/accounting-tax/", url)
    t = one(t, "<title>CPAs, Accounting &amp; Tax Help in Richmond, VA | Desi World</title>", f"<title>{m['title']} | Desi World</title>", "title")
    t = one(t, 'property="og:title" content="CPAs, Accounting &amp; Tax Help in Richmond, VA | Desi World"', f'property="og:title" content="{m["title"]} | Desi World"', "og:title")
    old_desc = "1 CPA and tax firm in Richmond, VA, including Chirag Patel CPA PLLC. Addresses, phone numbers and websites — free, curated by Desi World."
    t = t.replace(e(old_desc), e(desc_raw)).replace(old_desc, json.dumps(desc_raw)[1:-1])
    t = one(t, '"name": "CPAs, Accounting & Tax Help in Richmond, VA | Desi World"', f'"name": {json.dumps(m["title_raw"] + " | Desi World")}', "ld name")
    t = one(t, '"name": "Accounting / tax (CPA)"', f'"name": {json.dumps(m["crumb"])}', "crumb ld")
    t = one(t, '"name": "CPAs, Accounting & Tax Help in Richmond, VA",', f'"name": {json.dumps(m["title_raw"])},', "itemlist name")
    t = one(t, '"numberOfItems": 1,', f'"numberOfItems": {n},', "numberOfItems")
    arr = json.dumps([schema_item(i, slug, k, url) for k, i in enumerate(items, 1)], indent=1, ensure_ascii=False)
    arr = "\n".join(("   " + l) if k else l for k, l in enumerate(arr.splitlines()))
    t = sub1(r'("itemListElement": )\[\s*\{\s*"@type": "ListItem",\s*"position": 1,\s*"item": \{\s*"@type": "AccountingService".*?\n   \]', lambda mm: mm.group(1) + arr, t, "itemListElement")
    t = one(t, '<li aria-current="page">Accounting / tax (CPA)</li>', f'<li aria-current="page">{e(m["crumb"])}</li>', "crumb html")
    t = one(t, '<h1 class="page-title">CPAs, Accounting &amp; Tax Help in Richmond, VA</h1>', f'<h1 class="page-title">{m["title"]}</h1>', "h1")
    t = one(t, "1 CPA and tax firm in the Richmond, Virginia area.", f"{n} {noun} in the Richmond, Virginia area.", "intro")
    t = one(t, '<a href="/va/richmond/accounting-tax/" aria-current="page">', '<a href="/va/richmond/accounting-tax/">', "subnav current")
    t = one(t, "1 listing · updated Oct 31, 2026", f"{n} listing{'s' if n != 1 else ''} · updated {TODAY_HUMAN}", "page-count")
    t = one(t, 'aria-label="CPAs, Accounting &amp; Tax Help"', f'aria-label="{m["hub_label"]}"', "section aria")
    cards = "".join(render_card(i, "Services") for i in items)
    t = sub1(r'(<div class="card-grid">).*?(</div></section>)', lambda mm: mm.group(1) + cards + mm.group(2), t, "cards")
    if "Chirag" in t or "accounting-tax/#" in t or "CPA PLLC" in t:
        raise SystemExit(f"template leftovers in {slug}")
    (RIC / slug).mkdir()
    (RIC / slug / "index.html").write_text(t)

# --- nav links on every Richmond page, root home and VA index
def add_navs(t, path, current=None):
    def a(slug, label):
        cur = ' aria-current="page"' if current == slug else ""
        return f'<a href="/va/richmond/{slug}/"{cur}>{label}</a>'
    # Services/Richmond subnavs + home browse block: insert after Beauty link and before Travel link
    t, n1 = re.subn(r'(<a href="/va/richmond/beauty/"(?: aria-current="page")?>Beauty</a>)', lambda mm: mm.group(1) + a("health", "Health / dental"), t)
    t, n2 = re.subn(r'(<a href="/va/richmond/travel/"(?: aria-current="page")?>Travel</a>)', lambda mm: a("auto", "Auto") + mm.group(1), t)
    # related link-lists (a page omits itself from its own list)
    H = f'<li><a href="/va/richmond/health/">{PAGES["health"]["link_label"]}</a></li>'
    A = f'<li><a href="/va/richmond/auto/">{PAGES["auto"]["link_label"]}</a></li>'
    n3 = n4 = 0
    if '<ul class="link-list">' in t and current not in PAGES:
        t, n3 = re.subn(r'(<li><a href="/va/richmond/beauty/">[^<]*</a></li>)', lambda mm: mm.group(1) + H, t)
        if n3 == 0:
            t, n3 = re.subn(r'(<li><a href="/va/richmond/legal/">)', lambda mm: H + mm.group(1), t)
        t, n4 = re.subn(r'(<li><a href="/va/richmond/travel/">)', lambda mm: A + mm.group(1), t)
        if n4 == 0:
            t, n4 = re.subn(r'(<li><a href="/va/richmond/funeral-cremation/">)', lambda mm: A + mm.group(1), t)
    elif current in PAGES:
        other = "auto" if current == "health" else "health"
        if current == "health":
            t, n3 = re.subn(r'(<li><a href="/va/richmond/travel/">)', lambda mm: A + mm.group(1), t); n4 = n3
        else:
            t, n3 = re.subn(r'(<li><a href="/va/richmond/beauty/">[^<]*</a></li>)', lambda mm: mm.group(1) + H, t); n4 = n3
    if n1 != n2 or n3 != n4:
        raise SystemExit(f"unbalanced nav insert in {path}: {n1},{n2},{n3},{n4}")
    return t, n1 + n3

changed = []
for p in sorted(RIC.glob("*/index.html")):
    slug = p.parent.name
    t, n = add_navs(p.read_text(), p, current=slug if slug in PAGES else None)
    if n == 0:
        raise SystemExit(f"no nav found in {p}")
    p.write_text(t); changed.append(str(p.relative_to(ROOT)))

home = ROOT / "index.html"
t, n = add_navs(home.read_text(), home)
if n == 0: raise SystemExit("home browse block not patched")
home.write_text(t); changed.append("index.html")

# --- Richmond hub
hub = RIC / "index.html"
t = hub.read_text()
t, n = add_navs(t, hub)
if "191" not in t: raise SystemExit("hub has no 191")
t = t.replace("191 curated listings", "194 curated listings").replace("191 listings across the metro", "194 listings across the metro")
if re.search(r"\b191\b", t): raise SystemExit("hub still has 191")
def hub_section(slug):
    from build_richmond_helpers import hub_li  # noqa
hub_li_mod = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util
spec = importlib.util.spec_from_file_location("r1122", str(Path(__file__).resolve().parent / "build_richmond_2026-11-22.py"))
r1122 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r1122)
def section(slug):
    items = catalog["services"][PAGES[slug]["key"]]
    lis = "".join(r1122.hub_li(i) for i in items)
    c = len(items)
    return (f'<h3 class="hub-cat"><a href="/va/richmond/{slug}/">{PAGES[slug]["hub_label"]}</a> <span class="hub-count">{c}</span></h3>'
            f'<ul class="hub-list">{lis}</ul><p class="hub-more"><a href="/va/richmond/{slug}/">See all {c} with addresses &amp; phones →</a></p>')
t = one(t, '<h3 class="hub-cat"><a href="/va/richmond/legal/">', section("health") + '<h3 class="hub-cat"><a href="/va/richmond/legal/">', "hub health")
t = one(t, '<h3 class="hub-cat"><a href="/va/richmond/travel/">', section("auto") + '<h3 class="hub-cat"><a href="/va/richmond/travel/">', "hub auto")
# hub JSON-LD ItemList of category pages: insert and renumber
def ld_entry(name, url):
    return {"@type": "ListItem", "position": 0, "name": name, "url": url}
mm = re.search(r'("itemListElement": )(\[\s*\{\s*"@type": "ListItem",\s*"position": 1,\s*"name": "Temples.*?\n   \])', t, re.S)
if not mm: raise SystemExit("hub ld list not found")
arr = json.loads(mm.group(2))
urls = [x["url"] for x in arr]
ib = urls.index(BASE + "beauty/") + 1
arr.insert(ib, ld_entry(PAGES["health"]["title_raw"], BASE + "health/"))
urls = [x["url"] for x in arr]
arr.insert(urls.index(BASE + "travel/"), ld_entry(PAGES["auto"]["title_raw"], BASE + "auto/"))
for k, x in enumerate(arr, 1): x["position"] = k
s = json.dumps(arr, indent=1, ensure_ascii=False)
s = "\n".join(("   " + l) if k else l for k, l in enumerate(s.splitlines()))
t = t[:mm.start(2)] + s + t[mm.end(2):]
t = re.sub(r'("numberOfItems": )(\d+)', lambda q: q.group(1) + str(len(arr)) if int(q.group(2)) == len(arr) - 2 else q.group(0), t)
hub.write_text(t); changed.append("va/richmond/index.html")

# --- VA index
va = ROOT / "va/index.html"
t = va.read_text()
t = one(t, '<a href="/va/richmond/">Richmond, VA</a></h2><p class="page-count">191 listings</p>', '<a href="/va/richmond/">Richmond, VA</a></h2><p class="page-count">194 listings</p>', "va total")
t = one(t, '<a href="/va/richmond/beauty/">Beauty <span class="chip-count">13</span></a>', '<a href="/va/richmond/beauty/">Beauty <span class="chip-count">13</span></a><a href="/va/richmond/health/">Health / dental <span class="chip-count">1</span></a>', "va health chip")
t = one(t, '<a href="/va/richmond/travel/">Travel <span class="chip-count">', '<a href="/va/richmond/auto/">Auto <span class="chip-count">2</span></a><a href="/va/richmond/travel/">Travel <span class="chip-count">', "va auto chip")
va.write_text(t); changed.append("va/index.html")

# --- sitemap
sm = ROOT / "sitemap.xml"
t = sm.read_text()
for loc in ("https://www.desiworld.net/va/</loc>", "https://www.desiworld.net/va/richmond/</loc>"):
    t = sub1(re.escape(loc) + r"<lastmod>[^<]+", lambda q, loc=loc: loc + f"<lastmod>{TODAY}", t, f"lastmod {loc}")
new = "".join(f'  <url><loc>{BASE}{s}/</loc><lastmod>{TODAY}</lastmod><priority>0.8</priority></url>\n' for s in ("health", "auto"))
t = one(t, "  <url><loc>https://www.desiworld.net/va/richmond/travel/</loc>", new + "  <url><loc>https://www.desiworld.net/va/richmond/travel/</loc>", "sitemap insert")
sm.write_text(t); changed.append("sitemap.xml")
print("Richmond total:", total)
print("changed", len(changed), "files")
