#!/usr/bin/env python3
"""Stage parked Hampton Roads packs (York County/Poquoson, Suffolk, Portsmouth) into a copy of the
live promote tree. Never touches site-build-2026-11-26-promote (the rollback).
Static HR pages are mirrored live HTML, so they are patched surgically (cards, JSON-LD, counts)."""
import html, json, re, shutil, sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path("/workspace/desi-world")
SRC = ROOT / "site-build-2026-11-26-promote"
DEST = ROOT / "site-build-2026-11-26-allcities"
TODAY = "2026-11-26"
UPDATED = "Nov 26, 2026"
BASE_URL = "https://www.desiworld.net"

NEW_SUBAREAS = [  # inserted before hampton-roads-metro
    {"slug": "york-county", "name": "York County / Poquoson"},
    {"slug": "suffolk", "name": "Suffolk"},
    {"slug": "portsmouth", "name": "Portsmouth"},
]

# Publishable cards (no check flags), short public notes written from the pack facts only.
NEW_CARDS = [
    (("food", "restaurants"), "restaurants", "Restaurant", "Yorktown", {
        "name": "Curry Corridor Grill & Bar",
        "address": "209 Village Ave, Suite F, Yorktown, VA 23693",
        "phone": "(757) 872-3167",
        "url": "https://www.currycorridororderonline.com/",
        "notes": "York County's only Indian restaurant, opened in 2025 off Route 17: North Indian curries, tandoori and biryani, South Indian dosa and idli, Indo-Chinese starters, a full bar and online ordering.",
        "subarea": "york-county"}),
    (("food", "restaurants"), "restaurants", "Restaurant", "Suffolk", {
        "name": "Rajput Indian Cuisine — Suffolk",
        "address": "2099 Sun Harbour Ave, Suite 115, Suffolk, VA 23435",
        "phone": "(757) 484-4444",
        "url": "https://www.rajputonline.com/suffolk/",
        "notes": "Harbour View location (moved to Sun Harbour Ave in April 2024; some directories still show the old Harbour View Blvd address). Lunch buffet, weekend brunch and a full bar. Closed Mondays.",
        "subarea": "suffolk"}),
    (("food", "catering"), "catering", "FoodEstablishment", "Suffolk", {
        "name": "Rajput Indian Cuisine — Suffolk Catering",
        "address": "2099 Sun Harbour Ave, Suite 115, Suffolk, VA 23435",
        "phone": "(757) 484-4444",
        "url": "https://www.rajputonline.com/planning-special-event-indian-catering-suffolk-norfolk-va/",
        "notes": "Catering for weddings, office lunches and home parties, with party trays and plenty of vegetarian and vegan dishes.",
        "subarea": "suffolk"}),
    (("services", "halls"), "halls", "EventVenue", "Suffolk", {
        "name": "Rajput Suffolk Private Dining Room",
        "address": "2099 Sun Harbour Ave, Suite 115, Suffolk, VA 23435",
        "phone": "(757) 484-4444",
        "url": "https://www.rajputonline.com/suffolk/",
        "notes": "A private dining room inside Rajput's Harbour View restaurant for family gatherings, celebrations and company events. OpenTable lists space for up to about 100 guests; confirm size and terms when booking.",
        "subarea": "suffolk"}),
    (("associations",), "associations", "Organization", "Portsmouth", {
        "name": "India Heritage Foundation (IHF)",
        "address": "3235 Academy Ave, Suite 305, Portsmouth, VA 23703",
        "phone": "(757) 686-9300",
        "url": "https://www.ihfva.org/",
        "notes": "Community foundation that supports the Hindu Temple of Hampton Roads in Chesapeake and its programs: Balakendra kids' classes, a seniors group, yoga, a sports day and festival celebrations. The Portsmouth address is an office; programs are held at the temple.",
        "subarea": "portsmouth"}),
]

PAGE_INTRO_TOWNS = {"restaurants": ["Suffolk", "Yorktown"], "catering": ["Suffolk"], "halls": ["Suffolk"], "associations": ["Portsmouth"]}


def e(s): return html.escape(s or "", quote=False)
def eq(s): return html.escape(s or "", quote=True)


def edit_mailto(name, tab):
    body = f"Listing: {name}\nCity/tab: Hampton Roads · {tab}\n\nWhat to fix (phone / URL / address / hours / closed):\n\n"
    return "mailto:hello@desiworld.net?subject=" + quote(f"Desi World edit: {name}") + "&body=" + quote(body)


def host_of(url):
    from urllib.parse import urlparse
    return (urlparse(url).hostname or url).replace("www.", "")


def card_html(it, tab_label):
    tel = re.sub(r"[^\d+]", "", it["phone"])
    parts = [f'<article class="card" data-name="{eq(it["name"])}"><div class="card-top"><h3 class="card-name">{e(it["name"])}</h3></div>',
             f'<p class="meta">{e(it["address"])}</p>',
             f'<p class="meta"><a href="tel:{tel}">{e(it["phone"])}</a></p>',
             f'<p class="meta"><a href="{eq(it["url"])}" target="_blank" rel="noopener noreferrer">{e(host_of(it["url"]))}</a></p>',
             f'<p class="notes">{e(it["notes"])}</p>',
             f'<div class="card-actions"><a class="card-edit-link" href="{eq(edit_mailto(it["name"], tab_label))}" aria-label="Suggest an edit for {eq(it["name"])}">Something wrong?</a></div></article>']
    return "".join(parts)


def postal(addr):
    m = re.match(r"^(.*?),\s*([^,]+),\s*([A-Z]{2})(?:\s+(\d{5}))?$", addr.strip())
    out = {"@type": "PostalAddress", "streetAddress": m.group(1), "addressLocality": m.group(2), "addressRegion": m.group(3)}
    if m.group(4): out["postalCode"] = m.group(4)
    out["addressCountry"] = "US"
    return out


def sortkey(name): return name.lower()


def patch_category(slug, typ, new_items, tab_label):
    p = DEST / f"va/hampton-roads/{slug}/index.html"
    t = p.read_text()
    # cards
    m = re.search(r'(<div class="card-grid">)(.*?)(</div></section>)', t, re.S)
    grid = m.group(2)
    cards = re.findall(r'<article class="card[^"]*" data-name="[^"]*">.*?</article>', grid, re.S)
    assert "".join(cards) == grid, slug
    names = [html.unescape(re.search(r'data-name="([^"]*)"', c).group(1)) for c in cards]
    pairs = list(zip(names, cards)) + [(it["name"], card_html(it, tab_label)) for it in new_items]
    pairs.sort(key=lambda x: sortkey(x[0]))
    t = t[:m.start(2)] + "".join(c for _, c in pairs) + t[m.end(2):]
    n = len(pairs)
    old_n = len(cards)
    # JSON-LD
    lm = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', t, re.S)
    ld = json.loads(lm.group(2))
    url = f"{BASE_URL}/va/hampton-roads/{slug}/"
    for node in sorted(ld["@graph"], key=lambda x: x["@type"] != "ItemList"):
        if node["@type"] == "ItemList":
            els = [x["item"] for x in node["itemListElement"]]
            for it in new_items:
                node_new = {"@type": typ, "@id": "", "name": it["name"], "address": postal(it["address"]),
                            "telephone": it["phone"], "url": it["url"], "description": it["notes"]}
                els.append(node_new)
            els.sort(key=lambda x: sortkey(x["name"]))
            node["itemListElement"] = []
            for i, it in enumerate(els, 1):
                it["@id"] = f"{url}#listing-{i}"
                node["itemListElement"].append({"@type": "ListItem", "position": i, "item": it})
            node["numberOfItems"] = n
            first3 = [x["name"] for x in els[:3]]
        if node["@type"] == "CollectionPage":
            d = node["description"]
            d = re.sub(r"^\d+ ", f"{n} ", d)
            inc = f"{first3[0]}, {first3[1]} and {first3[2]}" if len(first3) >= 3 else " and ".join(first3)
            d = re.sub(r"including .*?\. Addresses", f"including {inc}. Addresses", d)
            node["description"] = d
    t = t[:lm.start(2)] + json.dumps(ld, indent=1, ensure_ascii=False) + t[lm.end(2):]
    # meta description + og
    def fix_meta(mm):
        c = html.unescape(mm.group(2))
        c = re.sub(r"^\d+ ", f"{n} ", c)
        if len(first3) >= 3 and old_n < 3:
            full = node_desc
            c = full if len(full) <= 160 else full[:157].rsplit(" ", 1)[0] + "…"
        return mm.group(1) + eq(c) + mm.group(3)
    node_desc = next(x for x in ld["@graph"] if x["@type"] == "CollectionPage")["description"]
    t = re.sub(r'(<meta (?:name="description"|property="og:description") content=")([^"]*)(" />)', fix_meta, t)
    # intro + page-count
    def fix_intro(mm):
        s = mm.group(2)
        s = re.sub(r"^\d+ ", f"{n} ", s)
        towns = PAGE_INTRO_TOWNS[slug]
        am = re.search(r"across (.*?)\. ", s)
        lst = re.split(r", | and ", am.group(1))
        lst += [x for x in towns if x not in lst]
        joined = ", ".join(lst[:-1]) + " and " + lst[-1] if len(lst) > 1 else lst[0]
        s = s[:am.start(1)] + joined + s[am.end(1):]
        return mm.group(1) + s + mm.group(3)
    t, k = re.subn(r'(<p class="page-intro">)([^<]*)(</p>)', fix_intro, t, count=1); assert k == 1
    t, k = re.subn(r'<p class="page-count">\d+ listings · updated [^<]*</p>', f'<p class="page-count">{n} listings · updated {UPDATED}</p>', t); assert k == 1
    p.write_text(t)
    return old_n, n


def patch_hub(adds_by_slug, total_old, total_new):
    p = DEST / "va/hampton-roads/index.html"
    t = p.read_text()
    for slug, items in adds_by_slug.items():
        pat = re.compile(r'(<h3 class="hub-cat"><a href="/va/hampton-roads/%s/">[^<]*</a> <span class="hub-count">)(\d+)(</span></h3><ul class="hub-list">)(.*?)(</ul><p class="hub-more"><a href="/va/hampton-roads/%s/">See all )(\d+)( with)' % (slug, slug), re.S)
        m = pat.search(t); assert m, slug
        lis = re.findall(r"<li>.*?</li>", m.group(4))
        pairs = [(html.unescape(re.search(r'hub-name">(.*?)</span>', li).group(1)), li) for li in lis]
        for it, town in items:
            pairs.append((it["name"], f'<li><span class="hub-name">{e(it["name"])}</span><span class=hub-town>{e(town)}</span></li>'))
        pairs.sort(key=lambda x: sortkey(x[0]))
        n = len(pairs)
        t = t[:m.start()] + m.group(1) + str(n) + m.group(3) + "".join(li for _, li in pairs) + m.group(5) + str(n) + m.group(7) + t[m.end():]
    old_towns = "Virginia Beach, Norfolk, Chesapeake, Newport News, Hampton and Williamsburg"
    new_towns = "Virginia Beach, Norfolk, Chesapeake, Portsmouth, Suffolk, Newport News, Hampton, Williamsburg and York County"
    t = t.replace(f"{total_old} curated listings for Indian life in Hampton Roads — {old_towns}", f"{total_new} curated listings for Indian life in Hampton Roads — {new_towns}")
    old_intro = f"{total_old} listings across Virginia Beach, Norfolk and Chesapeake on the Southside and Newport News, Hampton and Williamsburg on the Peninsula."
    new_intro = f"{total_new} listings across Virginia Beach, Norfolk, Chesapeake, Portsmouth and Suffolk on the Southside and Newport News, Hampton, Williamsburg and York County on the Peninsula."
    assert old_intro in t
    t = t.replace(old_intro, new_intro)
    assert str(total_old) + " curated" not in t and old_intro not in t
    p.write_text(t)


def patch_va_index(total_old, total_new, cat_counts):
    p = DEST / "va/index.html"
    t = p.read_text()
    t, k = re.subn(r'(<a href="/va/hampton-roads/">Hampton Roads, VA</a></h2><p class="page-count">)%d( listings</p>)' % total_old, rf"\g<1>{total_new}\2", t); assert k == 1
    for slug, n in cat_counts.items():
        t, k = re.subn(r'(<a href="/va/hampton-roads/%s/">[^<]*<span class="chip-count">)\d+(</span>)' % slug, rf"\g<1>{n}\2", t)
        assert k <= 1
    p.write_text(t)


def fix_marketplace_tab():
    # Pre-existing broken link: HR has no marketplace page (404 on live). Point the tab at the app view instead.
    n = 0
    for p in (DEST / "va/hampton-roads").rglob("index.html"):
        t = p.read_text()
        t2 = t.replace('<a href="/va/hampton-roads/marketplace/">Marketplace</a>', '<a href="/?state=va&amp;city=hampton-roads">Marketplace</a>')
        if t2 != t:
            n += 1; p.write_text(t2)
    return n


def patch_sitemap(slugs):
    p = DEST / "sitemap.xml"
    t = p.read_text()
    for path in ["/va/", "/va/hampton-roads/"] + [f"/va/hampton-roads/{s}/" for s in slugs]:
        t, k = re.subn(r"(<loc>%s</loc><lastmod>)[^<]+" % re.escape(BASE_URL + path), rf"\g<1>{TODAY}", t); assert k == 1, path
    p.write_text(t)


def count_all(c):
    n = len(c.get("faith") or []) + len(c.get("marketplace") or []) + len(c.get("associations") or []) + len(c.get("events") or [])
    for grp in ("food", "services"):
        for v in (c.get(grp) or {}).values():
            if isinstance(v, list): n += len(v)
    return n


def main():
    if DEST.exists():
        sys.exit(f"{DEST} exists; remove it first")
    shutil.copytree(SRC, DEST, symlinks=True)
    cat = json.loads((DEST / "data/hampton-roads.json").read_text())
    before = count_all(cat)
    for path, *_rest, it in NEW_CARDS:
        cur = cat
        for k in path[:-1]: cur = cur[k]
        lst = cur[path[-1]]
        assert not any(x["name"] == it["name"] for x in lst), it["name"]
        lst.append(it)
        lst.sort(key=lambda x: sortkey(x["name"]))
    after = count_all(cat)
    (DEST / "data/hampton-roads.json").write_text(json.dumps(cat, indent=2, ensure_ascii=False) + "\n")
    cities = json.loads((DEST / "data/cities.json").read_text())
    for c in cities:
        if c["slug"] == "hampton-roads":
            subs = c["subareas"]
            idx = next(i for i, s in enumerate(subs) if s["slug"] == "hampton-roads-metro")
            for s in reversed(NEW_SUBAREAS):
                if not any(x["slug"] == s["slug"] for x in subs): subs.insert(idx, s)
    (DEST / "data/cities.json").write_text(json.dumps(cities, indent=2, ensure_ascii=False) + "\n")
    labels = {"restaurants": "Restaurants", "catering": "Catering", "halls": "Halls / venues", "associations": "Associations"}
    by_slug = {}
    for path, slug, typ, town, it in NEW_CARDS:
        by_slug.setdefault(slug, []).append((typ, town, it))
    cat_counts = {}
    for slug, lst in by_slug.items():
        o, n = patch_category(slug, lst[0][0], [it for _, _, it in lst], labels[slug])
        cat_counts[slug] = n
        print(f"  page {slug}: {o} -> {n}")
    patch_hub({s: [(it, town) for _, town, it in lst] for s, lst in by_slug.items()}, before, after)
    patch_va_index(before, after, cat_counts)
    print("  marketplace tab fixed on", fix_marketplace_tab(), "pages")
    patch_sitemap(list(by_slug))
    print(f"Hampton Roads: {before} -> {after}")


if __name__ == "__main__":
    main()
