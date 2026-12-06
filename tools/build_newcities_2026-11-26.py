#!/usr/bin/env python3
"""Add five new city hubs (Fredericksburg, Petersburg, Charlottesville, Lynchburg, Roanoke) to a copy of
the live allcities tree (deployment 72e65917). Never modifies site-build-2026-11-26-allcities (rollback)."""
import html, json, re, shutil, sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path("/workspace/desi-world")
SRC = ROOT / "site-build-2026-11-26-allcities"
DEST = ROOT / "site-build-2026-11-26-newcities"
PACKS = ROOT / "data/cities"
NOTES = json.loads((ROOT / "build-notes/newcities-notes-final.json").read_text())
TODAY = "2026-11-26"
UPDATED = "Nov 26, 2026"
BASE = "https://www.desiworld.net"

CITIES = [  # order on site after Richmond / NoVA / Hampton Roads
    ("charlottesville", "Charlottesville", "Charlottesville, Albemarle, Fluvanna, Greene and Nelson counties"),
    ("fredericksburg", "Fredericksburg", "the City of Fredericksburg, Stafford County and Spotsylvania County"),
    ("lynchburg", "Lynchburg", "Lynchburg, Forest and Amherst, Appomattox, Bedford and Campbell counties"),
    ("petersburg", "Petersburg", "Petersburg, Colonial Heights, Hopewell, Prince George and Dinwiddie counties and the Chester/Ettrick edge of Chesterfield"),
    ("roanoke", "Roanoke", "Roanoke, Salem and Roanoke, Botetourt, Craig and Franklin counties"),
]

# key, slug, label, hub_label, title_prefix, noun(n), schema type, catalog path, tab group
CATS = [
    ("faith", "faith", "Faith", "Temples, Gurdwaras & Faith Centers", "Temples, Gurdwaras & Faith Centers", ("temple, gurdwara or faith center", "temples, gurdwaras and faith centers"), "PlaceOfWorship", ("faith",), "faith"),
    ("grocery", "grocery", "Grocery", "Indian Grocery Stores", "Indian Grocery Stores", ("Indian grocery store", "Indian grocery stores"), "GroceryStore", ("food", "grocery"), "food"),
    ("restaurants", "restaurants", "Restaurants", "Indian Restaurants", "Indian Restaurants", ("Indian restaurant", "Indian restaurants"), "Restaurant", ("food", "restaurants"), "food"),
    ("catering", "catering", "Catering", "Indian Catering", "Indian Catering", ("Indian caterer", "Indian caterers"), "FoodEstablishment", ("food", "catering"), "food"),
    ("halls", "halls", "Halls / venues", "Banquet Halls & Event Venues", "Banquet Halls & Event Venues", ("hall or event venue used for Desi functions", "halls and event venues used for Desi weddings and functions"), "EventVenue", ("services", "halls"), "services"),
    ("beauty", "beauty", "Beauty", "Threading, Brows & South Asian Beauty", "Threading, Brows & South Asian Beauty", ("threading, brow or South Asian beauty salon", "threading, brow and South Asian beauty salons"), "BeautySalon", ("services", "beauty"), "services"),
    ("marketplace", "marketplace", "Marketplace", "Indian Clothing, Jewelry & Specialty Shops", "Indian Clothing, Jewelry & Specialty Shops", ("Indian specialty seller", "Indian clothing, jewelry and specialty sellers"), "Store", ("marketplace",), "marketplace"),
    ("associations", "associations", "Associations", "Indian Community Associations", "Indian Community Associations", ("Indian community association or student group", "Indian community associations and student groups"), "Organization", ("associations",), "associations"),
    ("events", "events", "Events", "Indian Community Events", "Indian Community Events", ("upcoming Indian community event", "upcoming Indian community events"), "Event", ("events",), "events"),
]
CAT = {c[0]: c for c in CATS}
GROUP_LABEL = {"faith": "Faith", "food": "Food", "services": "Services", "marketplace": "Marketplace", "associations": "Associations", "events": "Events"}

OLD_FOOT = "Richmond · Northern Virginia · Hampton Roads · more cities coming"
NEW_FOOT = "Richmond · Northern Virginia · Hampton Roads · Charlottesville · Fredericksburg · Lynchburg · Petersburg · Roanoke · more cities coming"
OLD_LIST = "Richmond, Northern Virginia and Hampton Roads"
NEW_LIST = "Richmond, Northern Virginia, Hampton Roads, Charlottesville, Fredericksburg, Lynchburg, Petersburg and Roanoke"


def e(s): return html.escape(s or "", quote=False)
def eq(s): return html.escape(s or "", quote=True)
def skey(s): return s.lower()


def walk(d, p=()):
    if isinstance(d, list):
        for x in d:
            if isinstance(x, dict) and "name" in x: yield p, x
    elif isinstance(d, dict):
        for k, v in d.items():
            if k in ("brand", "tagline", "city", "tabs", "gaps", "rules", "covers"): continue
            yield from walk(v, p + (k,))


def publishable(x):
    if x.get("check_status") or x.get("verify") is True or x.get("hold"): return False
    if x.get("date_iso") and x["date_iso"].split(" to ")[-1] < "2026-11-27": return False
    return True


def build_catalog(slug, name):
    pack = json.loads((PACKS / f"{slug}.json").read_text())
    cat = {"brand": "Desi World", "tagline": f"{name}’s curated one-stop for Indian life — faith, food, services, marketplace, associations, events.",
           "city": f"{name}, Virginia", "tabs": ["Faith", "Food", "Services", "Marketplace", "Associations", "Events"],
           "faith": [], "food": {"grocery": [], "restaurants": [], "catering": []}, "services": {}, "marketplace": [], "associations": [], "events": []}
    held = []
    for path, x in walk(pack):
        if not publishable(x):
            held.append(x["name"]); continue
        card = {k: x[k] for k in ("name", "address", "phone", "email", "url") if x.get(k)}
        for k in ("date_iso", "dates"):
            if x.get(k): card[k] = x[k]
        note = NOTES[f"{slug}|{x['name']}"]
        if note: card["notes"] = note
        cur = cat
        for k in path[:-1]: cur = cur.setdefault(k, {})
        cur.setdefault(path[-1], []).append(card)
    for path in [("faith",), ("food", "grocery"), ("food", "restaurants"), ("food", "catering"), ("marketplace",), ("associations",)] + [("services", k) for k in cat["services"]]:
        cur = cat
        for k in path[:-1]: cur = cur[k]
        cur[path[-1]].sort(key=lambda i: skey(i["name"]))
    cat["events"].sort(key=lambda i: (i.get("date_iso", "9"), skey(i["name"])))
    return cat, held


def at(cat, path):
    cur = cat
    for k in path:
        cur = cur.get(k) if isinstance(cur, dict) else None
        if cur is None: return []
    return cur


def count_all(c):
    n = len(c["faith"]) + len(c["marketplace"]) + len(c["associations"]) + len(c["events"])
    for g in ("food", "services"):
        n += sum(len(v) for v in c[g].values() if isinstance(v, list))
    return n


def town_of(it):
    m = re.search(r",\s*([^,]+?),\s*VA\b", it.get("address") or "")
    if not m: return ""
    t = re.sub(r"\s*\(.*?\)", "", m.group(1)).strip()
    return t


def towns_phrase(items):
    c = Counter(t for t in (town_of(i) for i in items) if t)
    ts = [t for t, _ in c.most_common()]
    if not ts: return ""
    return ts[0] if len(ts) == 1 else ", ".join(ts[:-1]) + " and " + ts[-1]


def including(items):
    n = [i["name"] for i in items[:3]]
    return n[0] if len(n) == 1 else (" and ".join(n) if len(n) == 2 else f"{n[0]}, {n[1]} and {n[2]}")


def host_of(u): return (urlparse(u).hostname or u).replace("www.", "")


def mailto(subject, body=None):
    s = "mailto:hello@desiworld.net?subject=" + quote(subject)
    return s + ("&body=" + quote(body) if body else "")


def card_html(it, city, tab):
    bits = [f'<article class="card{" event-card" if it.get("date_iso") else ""}" data-name="{eq(it["name"])}"><div class="card-top"><h3 class="card-name">{e(it["name"])}</h3></div>']
    if it.get("address"): bits.append(f'<p class="meta">{e(it["address"])}</p>')
    if it.get("phone"): bits.append(f'<p class="meta"><a href="tel:{re.sub(r"[^0-9+]", "", it["phone"])}">{e(it["phone"])}</a></p>')
    if it.get("email"): bits.append(f'<p class="meta"><a href="mailto:{eq(it["email"])}">{e(it["email"])}</a></p>')
    if it.get("url"): bits.append(f'<p class="meta"><a href="{eq(it["url"])}" target="_blank" rel="noopener noreferrer">{e(host_of(it["url"]))}</a></p>')
    if it.get("notes"): bits.append(f'<p class="notes">{e(it["notes"])}</p>')
    if it.get("dates"): bits.append(f'<span class="event-dates">{e(it["dates"])}</span>')
    body = f"Listing: {it['name']}\nCity/tab: {city} · {tab}\n\nWhat to fix (phone / URL / address / hours / closed):\n\n"
    bits.append(f'<div class="card-actions"><a class="card-edit-link" href="{eq(mailto("Desi World edit: " + it["name"], body))}" aria-label="Suggest an edit for {eq(it["name"])}">Something wrong?</a></div></article>')
    return "".join(bits)


def postal(addr):
    m = re.match(r"^(.*?),\s*([^,]+),\s*([A-Z]{2})(?:\s+(\d{5}))?(?:\s*\(.*\))?$", (addr or "").strip())
    if not m: return {"@type": "PostalAddress", "streetAddress": addr} if addr else None
    o = {"@type": "PostalAddress", "streetAddress": m.group(1), "addressLocality": re.sub(r"\s*\(.*?\)", "", m.group(2)), "addressRegion": m.group(3)}
    if m.group(4): o["postalCode"] = m.group(4)
    o["addressCountry"] = "US"
    return o


def schema_item(it, typ, pos, url):
    node = {"@type": typ, "@id": f"{url}#listing-{pos}", "name": it["name"]}
    pa = postal(it.get("address"))
    if typ == "Event":
        loc = {"@type": "Place", "name": it.get("address") or it["name"]}
        if pa: loc["address"] = pa
        node["location"] = loc
        if it.get("date_iso"): node["startDate"] = it["date_iso"].split(" to ")[0]
    elif pa:
        node["address"] = pa
    for k, s in (("phone", "telephone"), ("url", "url"), ("email", "email"), ("notes", "description")):
        if it.get(k): node[s] = it[k]
    return {"@type": "ListItem", "position": pos, "item": node}


def head(title, desc, url, ld):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>{e(title)}</title>
  <meta name="description" content="{eq(desc)}" />
  <link rel="canonical" href="{eq(url)}" />
  <meta name="robots" content="index, follow" />
  <meta name="theme-color" content="#c45c26" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="Desi World" />
  <meta property="og:title" content="{eq(title)}" />
  <meta property="og:description" content="{eq(desc)}" />
  <meta property="og:url" content="{eq(url)}" />
  <meta property="og:image" content="https://www.desiworld.net/assets/hero-himalaya.jpg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/css/styles.css" />
  <script type="application/ld+json">{json.dumps(ld, indent=1, ensure_ascii=False)}</script>
</head>
"""


def meta_desc(s): return s if len(s) <= 160 else s[:158].rsplit(" ", 1)[0].rstrip(",;:—") + "…"


class City:
    def __init__(self, slug, name, coverage, cat):
        self.slug, self.name, self.coverage, self.cat = slug, name, coverage, cat
        self.base = f"/va/{slug}/"
        self.app = f"/?state=va&amp;city={slug}"
        self.present = [c for c in CATS if at(cat, c[7])]

    def has(self, key): return any(c[0] == key for c in self.present)

    def tab_href(self, group):
        cs = [c for c in self.present if c[8] == group]
        if group == "services": return f"{self.base}#services" if cs else self.app
        return f"{self.base}{cs[0][1]}/" if cs else self.app

    def header(self, active_group=None):
        tabs = [f'<a href="{self.app}">Home</a>']
        for g in ("faith", "food", "services", "marketplace", "associations", "events"):
            cur = ' aria-current="page"' if g == active_group else ""
            tabs.append(f'<a href="{self.tab_href(g)}"{cur}>{GROUP_LABEL[g]}</a>')
        return f"""<body class="seo-page">
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="hero-banner" aria-hidden="true"><div class="hero-banner-photo"></div><div class="hero-banner-wash"></div></div>
    <div class="header-inner">
      <div class="brand">
        <p class="brand-mark"><a href="/">Desi World</a></p>
        <p class="brand-sub">{e(self.name)}</p>
      </div>
      <form class="search-wrap" action="/" method="get" role="search">
        <label class="sr-only" for="search">Search listings</label>
        <svg class="search-icon" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
        <input type="hidden" name="state" value="va" /><input type="hidden" name="city" value="{self.slug}" />
        <input id="search" name="q" type="search" placeholder="Search {eq(self.name)}…" autocomplete="off" enterkeyhint="search" />
      </form>
    </div>
  </header>
  <nav class="tabs" aria-label="Sections">{"".join(tabs)}</nav>
"""

    def rail(self):
        evs = [i for i in self.cat["events"] if i.get("date_iso", "") >= "2026-11-27"][:3]
        ev = ""
        if evs:
            ev = (f'<section class="rail-card rail-events"><h2 class="rail-heading">Upcoming events in {e(self.name)}</h2><div class="rail-events-list">'
                  + "".join(f'<a class="rail-event" href="{self.base}events/"><p class="rail-event-name">{e(i["name"])}</p><span class="rail-event-dates">{e(i.get("dates", ""))}</span></a>' for i in evs)
                  + "</div></section>")
        return f"""    <aside class="right-rail" aria-label="Upcoming and suggestions">{ev}
      <section class="rail-card rail-suggest">
        <h2 class="rail-heading">Know a place we’re missing — or a fix?</h2>
        <p class="rail-suggest-copy">Suggest a new listing or a fix to an existing one — we’ll review it for the catalog.</p>
        <a class="rail-suggest-btn" href="{eq(mailto("Desi World listing suggestion or edit"))}">Suggest a listing or edit</a>
      </section>
    </aside>
"""

    def crumbs(self, last=None):
        items = [("Desi World", "/"), ("Virginia", "/va/"), (self.name, self.base if last else None)]
        if last: items.append((last, None))
        lis = "".join(f'<li><a href="{eq(h)}">{e(n)}</a></li>' if h else f'<li aria-current="page">{e(n)}</li>' for n, h in items)
        ld = {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + (h or (self.base + (cat_slug_for(last) if last else "")))} for i, (n, h) in enumerate(items)]}
        return f'<nav class="breadcrumbs" aria-label="Breadcrumb"><ol>{lis}</ol></nav>', ld

    def category_page(self, c, footer):
        key, slug, label, hub_label, tprefix, noun, typ, path, group = c
        items = at(self.cat, path)
        n = len(items)
        url = f"{BASE}{self.base}{slug}/"
        title = f"{tprefix} in {self.name}, VA"
        nounw = noun[0] if n == 1 else noun[1]
        if key == "events":
            desc = f"{n} {nounw} in {self.name}, VA, soonest first, with dates, venues and official links — free, curated by Desi World."
            intro = f"{n} {nounw} in {self.name}, soonest first, with dates and official links. We list dated events from organizers’ own pages and drop them once they’ve passed."
        else:
            desc = f"{n} {nounw} in {self.name}, VA, including {including(items)}. Addresses, phone numbers and websites — free, curated by Desi World."
            tp = towns_phrase(items)
            intro = f"{n} {nounw} in {self.name}{' across ' + tp if tp else ''}. Each listing shows the address, phone and website we could confirm from public sources. Sorted A–Z — the order is not a ranking."
        bc_html, bc_ld = self.crumbs(label)
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "@id": url, "url": url, "name": title + " | Desi World", "description": desc,
             "isPartOf": {"@type": "WebSite", "name": "Desi World", "url": BASE + "/"}},
            bc_ld,
            {"@type": "ItemList", "name": title, "numberOfItems": n,
             "itemListOrder": "https://schema.org/ItemListOrderAscending" if key == "events" else "https://schema.org/ItemListUnordered",
             "itemListElement": [schema_item(it, typ, i + 1, url) for i, it in enumerate(items)]}]}
        sibs = [x for x in self.present if x[8] == group]
        subnav = ""
        if len(sibs) > 1:
            subnav = (f'<nav class="subnav" aria-label="{GROUP_LABEL[group]} categories">'
                      + "".join(f'<a href="{self.base}{x[1]}/"{" aria-current=\"page\"" if x[0] == key else ""}>{e(x[2])}</a>' for x in sibs) + "</nav>")
        related = "".join(f'<li><a href="{self.base}{x[1]}/">{e(x[4])} in {e(self.name)}</a></li>' for x in self.present if x[0] != key)
        cards = "".join(card_html(it, self.name, label) for it in items)
        page = (head(title + " | Desi World", meta_desc(desc), url, ld) + self.header(group)
                + '  <div class="page-layout">\n    <main id="main" class="main">\n      ' + bc_html
                + f'\n      <h1 class="page-title">{e(title)}</h1>\n      \n      <p class="page-intro">{e(intro)}</p>\n      {subnav}\n'
                + f'      <p class="page-count">{n} listing{"s" if n != 1 else ""} · updated {UPDATED}</p>\n'
                + f'      <section class="section-block" aria-label="{eq(hub_label)}"><div class="card-grid">{cards}</div></section>\n'
                + '      <section class="related-links">\n'
                + (f'        <h2 class="section-title">More in {e(self.name)}</h2>\n        <ul class="link-list">{related}</ul>\n' if related else "")
                + f'        <p class="related-back"><a href="{self.base}">All {e(self.name)} listings</a> · <a href="{self.app}">Search Desi World</a></p>\n'
                + "      </section>\n    </main>\n" + self.rail() + "  </div>\n" + footer)
        out = DEST / f"va/{self.slug}/{slug}/index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page)
        return n

    def hub_page(self, footer):
        total = count_all(self.cat)
        url = BASE + self.base
        title = f"Indian Businesses, Temples & Community in {self.name}, VA | Desi World"
        kinds = ", ".join(x[2].lower() for x in self.present if x[0] != "events")
        desc = f"{total} curated listings for Indian life in the {self.name} area — {self.coverage}: {kinds}."
        intro = f"Everything on Desi World for the {self.name} area in one place — {total} listings across {self.coverage}. Pick a category for full addresses, phone numbers and websites."
        bc_html, bc_ld = self.crumbs()
        ld = {"@context": "https://schema.org", "@graph": [
            {"@type": "CollectionPage", "@id": url, "url": url, "name": title, "description": desc,
             "about": {"@type": "Place", "name": self.name, "containedInPlace": {"@type": "State", "name": "Virginia"}}},
            bc_ld,
            {"@type": "ItemList", "name": f"Desi World categories in {self.name}, VA",
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f"{x[4]} in {self.name}, VA", "url": f"{url}{x[1]}/"} for i, x in enumerate(self.present)]}]}
        subnav = f'<nav class="subnav" aria-label="{eq(self.name)} categories">' + "".join(f'<a href="{self.base}{x[1]}/">{e(x[2])}</a>' for x in self.present) + "</nav>"
        secs = []
        for g in ("faith", "food", "services", "marketplace", "associations", "events"):
            cs = [x for x in self.present if x[8] == g]
            if not cs: continue
            inner = ""
            for x in cs:
                items = at(self.cat, x[7])
                lis = "".join(f'<li><span class="hub-name">{e(i["name"])}</span>' + (f'<span class=hub-town>{e(town_of(i))}</span>' if town_of(i) else "") + "</li>" for i in items)
                inner += (f'<h3 class="hub-cat"><a href="{self.base}{x[1]}/">{e(x[3])}</a> <span class="hub-count">{len(items)}</span></h3><ul class="hub-list">{lis}</ul>'
                          f'<p class="hub-more"><a href="{self.base}{x[1]}/">See all {len(items)} with addresses &amp; phones →</a></p>')
            secs.append(f'<section class="section-block hub-group" id="{g}"><h2 class="section-title">{GROUP_LABEL[g]}</h2>{inner}</section>')
        page = (head(title, meta_desc(desc), url, ld) + self.header()
                + '  <div class="page-layout">\n    <main id="main" class="main">\n      ' + bc_html
                + f'\n      <h1 class="page-title">Indian Life in {e(self.name)}</h1>\n      \n      <p class="page-intro">{e(intro)}</p>\n      {subnav}\n      '
                + "".join(secs) + f'\n      <p class="related-back"><a href="{self.app}">Search Desi World</a></p>\n    </main>\n'
                + self.rail() + "  </div>\n" + footer)
        out = DEST / f"va/{self.slug}/index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page)
        return total


_SLUGS = {c[2]: c[1] for c in CATS}
def cat_slug_for(label): return _SLUGS[label] + "/"


def footer_html():
    return f"""  <footer class="site-footer">
    <p>{NEW_FOOT} · <a class="domain" href="/">desiworld.net</a></p>
    <p class="footer-fine">Desi World is an information directory. Listings aren't endorsements. To report wrong info or a safety concern, email <a href="mailto:hello@desiworld.net">hello@desiworld.net</a>.</p>
    <p class="footer-credit">Header photo via <a href="https://unsplash.com" target="_blank" rel="noopener noreferrer">Unsplash</a>.</p>
    <p class="footer-legal"><a href="/terms/">Terms</a> · <a href="/disclaimer/">Disclaimer</a> · Free to be listed. Check details directly with each business or organizer. We may remove listings that are closed, wrong or unsafe.</p>
    <p class="footer-copy">© 2026 Bhavesh Patel. All rights reserved. No copying, translation or republishing without written permission.<span class="cn" aria-hidden="true">ref dw-7c41e0b9a2d65f38</span></p>
  </footer>
  <script src="/js/page.js" defer></script>
</body>
</html>
"""


def main():
    if DEST.exists(): sys.exit(f"{DEST} exists")
    shutil.copytree(SRC, DEST, symlinks=True)
    cities_json = json.loads((DEST / "data/cities.json").read_text())
    footer = footer_html()
    built = []
    for slug, name, cov in CITIES:
        cat, held = build_catalog(slug, name)
        (DEST / f"data/{slug}.json").write_text(json.dumps(cat, indent=2, ensure_ascii=False) + "\n")
        cities_json.append({"state": "VA", "state_name": "Virginia", "slug": slug, "name": name, "brand_sub": name,
                            "catalog": f"data/{slug}.json", "path": f"/va/{slug}/"})
        c = City(slug, name, cov, cat)
        counts = {x[1]: c.category_page(x, footer) for x in c.present}
        total = c.hub_page(footer)
        built.append((c, total, counts, held))
        print(f"{name}: {total} cards, pages {counts}, held/excluded {held}")
    (DEST / "data/cities.json").write_text(json.dumps(cities_json, indent=2, ensure_ascii=False) + "\n")

    # /va/ index: sections, ItemList, intro text
    p = DEST / "va/index.html"; t = p.read_text()
    secs = ""
    for c, total, counts, _ in built:
        chips = "".join(f'<a href="{c.base}{x[1]}/">{e(x[2])} <span class="chip-count">{counts[x[1]]}</span></a>' for x in c.present)
        secs += (f'<section class="section-block state-city"><h2 class="section-title"><a href="{c.base}">{e(c.name)}, VA</a></h2>'
                 f'<p class="page-count">{total} listings</p><nav class="subnav" aria-label="{eq(c.name)} categories">{chips}</nav></section>')
    anchor = '<section class="section-block state-city"><h2 class="section-title"><a href="/va/hampton-roads/">'
    i = t.index(anchor); j = t.index("</section>", i) + len("</section>")
    t = t[:j] + secs + t[j:]
    m = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', t, re.S)
    ld = json.loads(m.group(2))
    for node in ld["@graph"]:
        if node["@type"] == "ItemList":
            for c, *_ in built:
                node["itemListElement"].append({"@type": "ListItem", "position": len(node["itemListElement"]) + 1, "name": f"{c.name}, VA", "url": BASE + c.base})
    t = t[:m.start(2)] + json.dumps(ld, indent=1, ensure_ascii=False) + t[m.end(2):]
    assert "we currently cover Richmond, Northern Virginia and Hampton Roads" in t
    t = t.replace("we currently cover Richmond, Northern Virginia and Hampton Roads", "we currently cover " + NEW_LIST)
    p.write_text(t)

    # Home page browse block
    p = DEST / "index.html"; t = p.read_text()
    blocks = ""
    for c, *_ in built:
        groups = ""
        for g in ("faith", "food", "services", "marketplace", "associations", "events"):
            cs = [x for x in c.present if x[8] == g]
            if cs:
                groups += f'<div class="browse-group"><h3 class="browse-tab">{GROUP_LABEL[g]}</h3><div class="subnav">' + "".join(f'<a href="{c.base}{x[1]}/">{e(x[2])}</a>' for x in cs) + "</div></div>"
        blocks += f'<div class="browse-city"><h2 class="section-title">Browse <a href="{c.base}">{e(c.name)}, VA</a></h2>{groups}</div>'
    k = t.index('<p class="browse-states">')
    t = t[:k] + blocks + t[k:]
    p.write_text(t)

    # Sitewide text: footer city list and "Richmond, Northern Virginia and Hampton Roads" descriptions
    nf = 0
    for f in DEST.rglob("*.html"):
        s = f.read_text(); s2 = s.replace(OLD_FOOT, NEW_FOOT)
        if f in (DEST / "index.html", DEST / "va/index.html"):
            s2 = s2.replace(OLD_LIST, NEW_LIST)
        if s2 != s: f.write_text(s2); nf += 1
    print("pages with footer/list text updated:", nf)

    # Sitemap
    p = DEST / "sitemap.xml"; t = p.read_text()
    add = ""
    for c, *_ in built:
        add += f"  <url><loc>{BASE}{c.base}</loc><lastmod>{TODAY}</lastmod><priority>0.9</priority></url>\n"
        for x in c.present:
            add += f"  <url><loc>{BASE}{c.base}{x[1]}/</loc><lastmod>{TODAY}</lastmod><priority>0.8</priority></url>\n"
    t = re.sub(r"(<loc>https://www\.desiworld\.net/</loc><lastmod>)[^<]+", rf"\g<1>{TODAY}", t)
    t = re.sub(r"(<loc>https://www\.desiworld\.net/va/</loc><lastmod>)[^<]+", rf"\g<1>{TODAY}", t)
    t = t.replace("</urlset>", add + "</urlset>")
    p.write_text(t)


if __name__ == "__main__":
    main()
