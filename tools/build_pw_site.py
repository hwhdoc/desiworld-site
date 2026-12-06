#!/usr/bin/env python3
"""Build a Desi World preview/promote tree with Prince William added to the NOVA rollup."""
from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
from copy import deepcopy
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path("/workspace/desi-world")
LIVE_SRC = ROOT / "site-build-2026-11-12-promote"
CARDS = ROOT / "data/cities/prince-william.live-cards.json"
TODAY = "2026-11-18"
PREVIEW_DIR = ROOT / "site-build-2026-11-18-preview"
PROMOTE_DIR = ROOT / "site-build-2026-11-18-promote"

SCHEMA_TYPE = {
    "faith": "PlaceOfWorship",
    "grocery": "GroceryStore",
    "restaurants": "Restaurant",
    "catering": "FoodEstablishment",
    "halls": "EventVenue",
    "dance-music": "LocalBusiness",
    "beauty": "BeautySalon",
    "events": "Event",
    "marketplace": "Store",
    "associations": "Organization",
    "legal": "LegalService",
    "travel": "TravelAgency",
    "tutors": "EducationalOrganization",
}

CAT_META = {
    "faith": {
        "slug": "faith",
        "label": "Faith",
        "hub_label": "Temples, Gurdwaras & Faith Centers",
        "title": "Temples, Gurdwaras & Faith Centers in Northern Virginia, VA",
        "desc_tmpl": "{n} temples, gurdwaras and faith centers in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Temples, Gurdwaras & Faith Centers",
        "pack_key": "faith",
        "catalog_path": ("faith",),
    },
    "grocery": {
        "slug": "grocery",
        "label": "Grocery",
        "title": "Indian Grocery Stores in Northern Virginia, VA",
        "desc_tmpl": "{n} Indian grocery stores in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Indian Grocery Stores",
        "pack_key": "grocery",
        "catalog_path": ("food", "grocery"),
    },
    "restaurants": {
        "slug": "restaurants",
        "label": "Restaurants",
        "title": "Indian Restaurants in Northern Virginia, VA",
        "desc_tmpl": "{n} Indian restaurants in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Indian Restaurants",
        "pack_key": "restaurants",
        "catalog_path": ("food", "restaurants"),
    },
    "catering": {
        "slug": "catering",
        "label": "Catering",
        "title": "Indian Catering in Northern Virginia, VA",
        "desc_tmpl": "{n} Indian caterers in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Indian Caterers",
        "pack_key": "catering",
        "catalog_path": ("food", "catering"),
    },
    "halls": {
        "slug": "halls",
        "label": "Halls / venues",
        "title": "Banquet Halls & Event Venues in Northern Virginia, VA",
        "desc_tmpl": "{n} halls and event venues used for Desi weddings and functions in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Banquet Halls & Event Venues",
        "pack_key": "halls",
        "catalog_path": ("services", "halls"),
    },
    "dance-music": {
        "slug": "dance-music",
        "label": "Dance / music",
        "title": "Indian Dance & Music Classes in Northern Virginia, VA",
        "desc_tmpl": "{n} Indian dance and music schools in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Indian Dance & Music Classes",
        "pack_key": "dance_music",
        "catalog_path": ("services", "dance_music"),
    },
    "tutors": {
        "slug": "tutors",
        "label": "Tutors / learning centers",
        "title": "Tutors, Learning Centers & Language Schools in Northern Virginia, VA",
        "desc_tmpl": "{n} tutoring centers and language schools in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Tutors, Learning Centers & Language Schools",
        "pack_key": None,
        "catalog_path": ("services", "tutors"),
    },
    "beauty": {
        "slug": "beauty",
        "label": "Beauty",
        "title": "Threading, Brows & South Asian Beauty in Northern Virginia, VA",
        "desc_tmpl": "{n} threading, brow and South Asian beauty salons in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Threading, Brows & South Asian Beauty",
        "pack_key": "beauty",
        "catalog_path": ("services", "beauty"),
    },
    "legal": {
        "slug": "legal",
        "label": "Legal",
        "title": "Lawyers Serving the Indian Community in Northern Virginia, VA",
        "desc_tmpl": "{n} law firms serving the Indian community in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Lawyers Serving the Indian Community",
        "pack_key": None,
        "catalog_path": ("services", "legal"),
    },
    "travel": {
        "slug": "travel",
        "label": "Travel",
        "title": "India Travel Agents & Visa Help in Northern Virginia, VA",
        "desc_tmpl": "{n} travel agents and passport/visa services in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "India Travel Agents & Visa Help",
        "pack_key": None,
        "catalog_path": ("services", "travel"),
    },
    "marketplace": {
        "slug": "marketplace",
        "label": "Marketplace",
        "title": "Indian Clothing, Jewelry & Specialty Shops in Northern Virginia, VA",
        "desc_tmpl": "{n} Indian clothing, jewelry and specialty sellers in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Indian Clothing, Jewelry & Specialty Shops",
        "pack_key": "marketplace",
        "catalog_path": ("marketplace",),
    },
    "associations": {
        "slug": "associations",
        "label": "Associations",
        "title": "Indian Community Associations in Northern Virginia, VA",
        "desc_tmpl": "{n} Indian community associations and cultural centers in Northern Virginia, VA, including {inc}. Addresses, phone numbers and websites — free, curated by Desi World.",
        "aria": "Indian Community Associations",
        "pack_key": "associations",
        "catalog_path": ("associations",),
    },
    "events": {
        "slug": "events",
        "label": "Events",
        "title": "Indian Community Events in Northern Virginia, VA",
        "desc_tmpl": "{n} upcoming Indian community events in Northern Virginia, VA, soonest first, with dates, venues and official links — free, curated by Desi World.",
        "aria": "Indian Community Events",
        "pack_key": "events",
        "catalog_path": ("events",),
    },
}

SUBNAV = [
    ("faith", "Faith"),
    ("grocery", "Grocery"),
    ("restaurants", "Restaurants"),
    ("catering", "Catering"),
    ("halls", "Halls / venues"),
    ("dance-music", "Dance / music"),
    ("tutors", "Tutors / learning centers"),
    ("beauty", "Beauty"),
    ("legal", "Legal"),
    ("travel", "Travel"),
    ("marketplace", "Marketplace"),
    ("associations", "Associations"),
    ("events", "Events"),
]

TABS = [
    ("/", "Home", "home"),
    ("/va/northern-virginia/faith/", "Faith", "faith"),
    ("/va/northern-virginia/grocery/", "Food", "food"),
    ("/va/northern-virginia/#services", "Services", "services"),
    ("/va/northern-virginia/marketplace/", "Marketplace", "marketplace"),
    ("/va/northern-virginia/associations/", "Associations", "associations"),
    ("/va/northern-virginia/events/", "Events", "events"),
]


def e(text):
    return html.escape(text or "", quote=False)


def eq(text):
    return html.escape(text or "", quote=True)


def sort_listings(items, is_events=False):
    items = list(items)
    if is_events:
        def ek(it):
            iso = (it.get("date_iso") or "9999-99-99").split(" to ")[0]
            return (iso, it["name"].lower())
        return sorted(items, key=ek)
    return sorted(items, key=lambda it: it["name"].lower())


def at_path(catalog, path):
    cur = catalog
    for p in path:
        if cur is None:
            return []
        cur = cur.get(p) if isinstance(cur, dict) else None
    return cur or []


def count_all(catalog):
    n = 0
    n += len(catalog.get("faith") or [])
    food = catalog.get("food") or {}
    for b in food.values():
        if isinstance(b, list):
            n += len(b)
    services = catalog.get("services") or {}
    for b in services.values():
        if isinstance(b, list):
            n += len(b)
    n += len(catalog.get("marketplace") or [])
    n += len(catalog.get("associations") or [])
    n += len(catalog.get("events") or [])
    return n


def including(items):
    names = [i["name"] for i in items[:3]]
    if not names:
        return "none yet"
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{names[0]}, {names[1]} and {names[2]}"


def town_from(item):
    addr = item.get("address") or item.get("area") or ""
    # Take the token just before , VA
    m = re.search(r",\s*([^,]+),\s*VA\b", addr)
    if m:
        return m.group(1).strip()
    # Gainesville, VA with no further comma already handled
    return ""


def tel_href(phone):
    return re.sub(r"[^\d+]", "", phone or "")


def host_of(url):
    try:
        host = urlparse(url).hostname or url
    except Exception:
        host = url
    return host.replace("www.", "") if host else url


def edit_mailto(name, city="Northern Virginia", tab=""):
    context = " · ".join([p for p in (city, tab) if p])
    body = f"Listing: {name}\n"
    if context:
        body += f"City/tab: {context}\n"
    body += "\nWhat to fix (phone / URL / address / hours / closed):\n\n"
    subject = f"Desi World edit: {name}"
    return "mailto:hello@desiworld.net?subject=" + quote(subject) + "&body=" + quote(body)


def suggest_mailto():
    return "mailto:hello@desiworld.net?subject=" + quote("Desi World listing suggestion or edit")


def meta_lines(item):
    parts = []
    if item.get("address"):
        parts.append(f'<p class="meta">{e(item["address"])}</p>')
    elif item.get("area"):
        parts.append(f'<p class="meta">{e(item["area"])}</p>')
    if item.get("phone"):
        parts.append(
            f'<p class="meta"><a href="tel:{eq(tel_href(item["phone"]))}">{e(item["phone"])}</a></p>'
        )
    if item.get("email"):
        parts.append(
            f'<p class="meta"><a href="mailto:{eq(item["email"])}">{e(item["email"])}</a></p>'
        )
    if item.get("url"):
        parts.append(
            f'<p class="meta"><a href="{eq(item["url"])}" target="_blank" rel="noopener noreferrer">{e(host_of(item["url"]))}</a></p>'
        )
    return "".join(parts)


def render_card(item, tab_label, is_event=False):
    cls = 'card event-card' if is_event else 'card'
    bits = [
        f'<article class="{cls}" data-name="{eq(item["name"])}">',
        '<div class="card-top">',
        f'<h3 class="card-name">{e(item["name"])}</h3>',
        "</div>",
        meta_lines(item),
    ]
    if item.get("notes"):
        bits.append(f'<p class="notes">{e(item["notes"])}</p>')
    if is_event and item.get("dates"):
        bits.append(f'<span class="event-dates">{e(item["dates"])}</span>')
    bits.append('<div class="card-actions">')
    bits.append(
        f'<a class="card-edit-link" href="{eq(edit_mailto(item["name"], tab=tab_label))}" aria-label="Suggest an edit for {eq(item["name"])}">Something wrong?</a>'
    )
    bits.append("</div></article>")
    return "".join(bits)


def postal(item):
    addr = item.get("address") or item.get("area") or ""
    # Best-effort split: street, city, ST ZIP
    m = re.match(r"^(.*?),\s*([^,]+),\s*([A-Z]{2})(?:\s+(\d{5}))?$", addr.strip())
    if not m:
        return {"@type": "PostalAddress", "streetAddress": addr} if addr else None
    out = {
        "@type": "PostalAddress",
        "streetAddress": m.group(1),
        "addressLocality": m.group(2),
        "addressRegion": m.group(3),
        "addressCountry": "US",
    }
    if m.group(4):
        out["postalCode"] = m.group(4)
    return out


def schema_item(item, cat, position, page_url):
    typ = SCHEMA_TYPE[cat]
    node = {"@type": typ, "@id": f"{page_url}#listing-{position}", "name": item["name"]}
    if typ == "Event":
        loc = {"@type": "Place", "name": item.get("address") or item["name"]}
        pa = postal(item)
        if pa:
            loc["address"] = pa
        node["location"] = loc
        iso = (item.get("date_iso") or "").split(" to ")[0]
        if iso:
            node["startDate"] = iso
        if item.get("url"):
            node["url"] = item["url"]
        node["eventAttendanceMode"] = "https://schema.org/OfflineEventAttendanceMode"
        node["eventStatus"] = "https://schema.org/EventScheduled"
    else:
        pa = postal(item)
        if pa:
            node["address"] = pa
        if item.get("phone"):
            node["telephone"] = item["phone"]
        if item.get("url"):
            node["url"] = item["url"]
        if item.get("email"):
            node["email"] = item["email"]
    if item.get("notes"):
        node["description"] = item["notes"]
    return {"@type": "ListItem", "position": position, "item": node}


def fonts_and_css():
    return """  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/css/styles.css" />
"""


def head(title, desc, canonical, jsonld, noindex=False):
    robots = "noindex, nofollow" if noindex else "index, follow"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>{e(title)}</title>
  <meta name="description" content="{eq(desc)}" />
  <link rel="canonical" href="{eq(canonical)}" />
  <meta name="robots" content="{robots}" />
  <meta name="theme-color" content="#c45c26" />
  <meta property="og:type" content="website" />
  <meta property="og:site_name" content="Desi World" />
  <meta property="og:title" content="{eq(title)}" />
  <meta property="og:description" content="{eq(desc)}" />
  <meta property="og:url" content="{eq(canonical)}" />
  <meta property="og:image" content="https://www.desiworld.net/assets/hero-himalaya.jpg" />
{fonts_and_css()}  <script type="application/ld+json">{json.dumps(jsonld, indent=1, ensure_ascii=False)}</script>
</head>
"""


def header_nav(active=None):
    tabs = []
    for href, label, key in TABS:
        # Food tab is "active" for grocery/restaurants/catering via href only; no aria-current on existing pages for inner tabs consistently.
        tabs.append(f'<a href="{eq(href)}">{e(label)}</a>')
    tab_html = "".join(tabs)
    return f"""<body class="seo-page">
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="hero-banner" aria-hidden="true"><div class="hero-banner-photo"></div><div class="hero-banner-wash"></div></div>
    <div class="header-inner">
      <div class="brand">
        <p class="brand-mark"><a href="/">Desi World</a></p>
        <p class="brand-sub">Northern Virginia</p>
      </div>
      <form class="search-wrap" action="/" method="get" role="search">
        <label class="sr-only" for="search">Search listings</label>
        <svg class="search-icon" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
        <input type="hidden" name="state" value="va" /><input type="hidden" name="city" value="northern-virginia" />
        <input id="search" name="q" type="search" placeholder="Search Northern Virginia…" autocomplete="off" enterkeyhint="search" />
      </form>
    </div>
  </header>
  <nav class="tabs" aria-label="Sections">{tab_html}</nav>
"""


def subnav_html():
    links = "".join(
        f'<a href="/va/northern-virginia/{slug}/\">{e(label)}</a>' for slug, label in SUBNAV
    )
    return f'<nav class="subnav" aria-label="Northern Virginia categories">{links}</nav>'


def upcoming_events(catalog, n=3, today=TODAY):
    evs = sort_listings(catalog.get("events") or [], is_events=True)
    future = []
    for ev in evs:
        iso = (ev.get("date_iso") or "").split(" to ")[-1]
        if iso and iso >= today:
            future.append(ev)
    return future[:n]


def right_rail(catalog):
    evs = upcoming_events(catalog)
    ev_html = "".join(
        f'<a class="rail-event" href="/va/northern-virginia/events/"><p class="rail-event-name">{e(ev["name"])}</p>'
        f'<span class="rail-event-dates">{e(ev.get("dates") or "")}</span></a>'
        for ev in evs
    )
    return f"""    <aside class="right-rail" aria-label="Upcoming and suggestions"><section class="rail-card rail-events"><h2 class="rail-heading">Upcoming events in Northern Virginia</h2><div class="rail-events-list">{ev_html}</div></section>
      <section class="rail-card rail-suggest">
        <h2 class="rail-heading">Know a place we’re missing — or a fix?</h2>
        <p class="rail-suggest-copy">Suggest a new listing or a fix to an existing one — we’ll review it for the catalog.</p>
        <a class="rail-suggest-btn" href="{eq(suggest_mailto())}">Suggest a listing or edit</a>
      </section>
    </aside>
"""


def footer():
    return f"""  <footer class="site-footer">
    <p>Richmond · Northern Virginia · Hampton Roads · more cities coming · <a class="domain" href="/">desiworld.net</a></p>
    <p class="footer-fine">Desi World is an information directory. Listings aren't endorsements. To report wrong info or a safety concern, email <a href="mailto:hello@desiworld.net">hello@desiworld.net</a>.</p>
    <p class="footer-credit">Header photo via <a href="https://unsplash.com" target="_blank" rel="noopener noreferrer">Unsplash</a>.</p>
    <p class="footer-legal"><a href="/terms/">Terms</a> · <a href="/disclaimer/">Disclaimer</a> · Free to be listed. Check details directly with each business or organizer. We may remove listings that are closed, wrong or unsafe.</p>
    <p class="footer-copy">© 2026 Bhavesh Patel. All rights reserved. No copying, translation or republishing without written permission.<span class="cn" aria-hidden="true">ref dw-7c41e0b9a2d65f38</span></p>
  </footer>
  <script src="/js/page.js" defer></script>
</body>
</html>
"""


def breadcrumbs(items):
    lis = []
    for i, (name, href) in enumerate(items):
        if href and i < len(items) - 1:
            lis.append(f'<li><a href="{eq(href)}">{e(name)}</a></li>')
        else:
            lis.append(f'<li aria-current="page">{e(name)}</li>')
    return '<nav class="breadcrumbs" aria-label="Breadcrumb"><ol>' + "".join(lis) + "</ol></nav>"


def crumb_schema(items):
    els = []
    for i, (name, href) in enumerate(items, start=1):
        el = {"@type": "ListItem", "position": i, "name": name}
        if href:
            el["item"] = href
        els.append(el)
    return {"@type": "BreadcrumbList", "itemListElement": els}


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def merge_catalog(base, cards):
    cat = deepcopy(base)
    listings = cards["listings"]
    def add(path, items):
        cur = cat
        for p in path[:-1]:
            cur = cur.setdefault(p, {})
        key = path[-1]
        existing = cur.get(key) or []
        # no duplicate names+addresses
        have = {(i.get("name"), i.get("address") or i.get("phone")) for i in existing}
        for it in items:
            sig = (it.get("name"), it.get("address") or it.get("phone"))
            if sig not in have:
                existing.append(it)
                have.add(sig)
        is_ev = path[-1] == "events"
        cur[key] = sort_listings(existing, is_events=is_ev)

    add(("faith",), listings["faith"])
    add(("food", "grocery"), listings["grocery"])
    add(("food", "restaurants"), listings["restaurants"])
    add(("food", "catering"), listings["catering"])
    add(("services", "halls"), listings["halls"])
    add(("services", "dance_music"), listings["dance_music"])
    add(("services", "beauty"), listings["beauty"])
    add(("marketplace",), listings["marketplace"])
    add(("associations",), listings["associations"])
    add(("events",), listings["events"])

    # Update tagline to mention Prince William
    cat["tagline"] = (
        "Northern Virginia’s curated one-stop for Indian life — faith, food, services, marketplace, associations, events."
    )
    return cat


def build_category(out_root, catalog, cat_key, noindex=False):
    meta = CAT_META[cat_key]
    items = sort_listings(at_path(catalog, meta["catalog_path"]), is_events=(cat_key == "events"))
    n = len(items)
    inc = including(items)
    if cat_key == "events":
        desc = meta["desc_tmpl"].format(n=n)
    else:
        desc = meta["desc_tmpl"].format(n=n, inc=inc)
        if n == 1:
            desc = desc.replace("centers and language schools", "center and language school") if cat_key == "tutors" else desc
    title = meta["title"] + " | Desi World"
    url = f"https://www.desiworld.net/va/northern-virginia/{meta['slug']}/"
    crumbs = [
        ("Desi World", "https://www.desiworld.net/"),
        ("Virginia", "https://www.desiworld.net/va/"),
        ("Northern Virginia", "https://www.desiworld.net/va/northern-virginia/"),
        (meta["label"], url),
    ]
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": url,
                "url": url,
                "name": meta["title"] + " | Desi World",
                "description": desc,
                "isPartOf": {"@type": "WebSite", "name": "Desi World", "url": "https://www.desiworld.net/"},
            },
            crumb_schema(crumbs),
            {
                "@type": "ItemList",
                "name": meta["title"],
                "numberOfItems": n,
                "itemListOrder": "https://schema.org/ItemListUnordered" if cat_key != "events" else "https://schema.org/ItemListOrderAscending",
                "itemListElement": [schema_item(it, cat_key, i + 1, url) for i, it in enumerate(items)],
            },
        ],
    }
    cards = "".join(render_card(it, meta["label"], is_event=(cat_key == "events")) for it in items)
    page = (
        head(title, desc, url, jsonld, noindex=noindex)
        + header_nav()
        + '  <div class="page-layout">\n    <main id="main" class="main">\n      '
        + breadcrumbs([("Desi World", "/"), ("Virginia", "/va/"), ("Northern Virginia", "/va/northern-virginia/"), (meta["label"], None)])
        + f'\n      <h1 class="page-title">{e(meta["title"])}</h1>\n      '
        + subnav_html()
        + f'\n      <section class="section-block" aria-label="{eq(meta["aria"])}"><div class="card-grid">{cards}</div></section>\n'
        + '      <section class="related-pages">\n'
        + '        <p class="related-back"><a href="/va/northern-virginia/">All Northern Virginia listings</a> · <a href="/?state=va&amp;city=northern-virginia">Search Desi World</a></p>\n'
        + "      </section>\n    </main>\n"
        + right_rail(catalog)
        + "  </div>\n"
        + footer()
    )
    write(out_root / f"va/northern-virginia/{meta['slug']}/index.html", page)
    return n


def build_hub(out_root, catalog, noindex=False):
    total = count_all(catalog)
    title = "Indian Businesses, Temples & Community in Northern Virginia, VA | Desi World"
    desc = (
        f"{total} curated listings for Indian life in Northern Virginia — Arlington, Alexandria, Fairfax, "
        "Chantilly, Herndon, Reston, Ashburn, Sterling and Prince William County (Manassas, Woodbridge and Gainesville): grocery,…"
    )
    url = "https://www.desiworld.net/va/northern-virginia/"
    intro = (
        f"Everything on Desi World for Northern Virginia in one place — {total} listings from Arlington and Alexandria "
        "to Fairfax, Chantilly, Herndon, Reston, Ashburn, Sterling and Prince William County (Manassas, Woodbridge and Gainesville), "
        "plus a few DC-metro-wide groups. Pick a category for full addresses, phone numbers and websites."
    )
    crumbs = [
        ("Desi World", "https://www.desiworld.net/"),
        ("Virginia", "https://www.desiworld.net/va/"),
        ("Northern Virginia", url),
    ]
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "@id": url,
                "url": url,
                "name": title,
                "description": (
                    f"{total} curated listings for Indian life in Northern Virginia — Arlington, Alexandria, Fairfax, "
                    "Chantilly, Herndon, Reston, Ashburn, Sterling and Prince William County: grocery, restaurants, temples, caterers, services and events."
                ),
                "about": {
                    "@type": "Place",
                    "name": "Northern Virginia",
                    "containedInPlace": {"@type": "State", "name": "Virginia"},
                },
            },
            crumb_schema(crumbs),
        ],
    }

    def hub_group(cat_key, section_id=None):
        meta = CAT_META[cat_key]
        items = sort_listings(at_path(catalog, meta["catalog_path"]), is_events=(cat_key == "events"))
        label = meta.get("hub_label") or meta["title"].split(" in Northern Virginia")[0]
        lis = []
        for it in items:
            town = town_from(it)
            town_html = f'<span class=hub-town>{e(town)}</span>' if town else ""
            lis.append(f'<li><span class="hub-name">{e(it["name"])}</span>{town_html}</li>')
        sid = f' id="{section_id}"' if section_id else ""
        # Group wrappers: faith has its own section; we'll compose in caller
        return (
            f'<h3 class="hub-cat"><a href="/va/northern-virginia/{meta["slug"]}/\">{e(label)}</a> '
            f'<span class="hub-count">{len(items)}</span></h3><ul class="hub-list">{"".join(lis)}</ul>'
        )

    # Match existing grouping: Faith, Food (grocery/restaurants/catering), Services, Marketplace, Associations, Events
    body_sections = (
        f'<section class="section-block hub-group" id="faith"><h2 class="section-title">Faith</h2>{hub_group("faith")}</section>'
        f'<section class="section-block hub-group" id="food"><h2 class="section-title">Food</h2>'
        f'{hub_group("grocery")}{hub_group("restaurants")}{hub_group("catering")}</section>'
        f'<section class="section-block hub-group" id="services"><h2 class="section-title">Services</h2>'
        f'{hub_group("halls")}{hub_group("dance-music")}{hub_group("tutors")}{hub_group("beauty")}{hub_group("legal")}{hub_group("travel")}</section>'
        f'<section class="section-block hub-group" id="marketplace"><h2 class="section-title">Marketplace</h2>{hub_group("marketplace")}</section>'
        f'<section class="section-block hub-group" id="associations"><h2 class="section-title">Associations</h2>{hub_group("associations")}</section>'
        f'<section class="section-block hub-group" id="events"><h2 class="section-title">Events</h2>{hub_group("events")}</section>'
    )
    page = (
        head(title, desc, url, jsonld, noindex=noindex)
        + header_nav()
        + '  <div class="page-layout">\n    <main id="main" class="main">\n      '
        + breadcrumbs([("Desi World", "/"), ("Virginia", "/va/"), ("Northern Virginia", None)])
        + '\n      <h1 class="page-title">Indian Life in Northern Virginia</h1>\n      \n      '
        + f'<p class="page-intro">{e(intro)}</p>\n      '
        + subnav_html()
        + "\n      "
        + body_sections
        + '\n      <p class="related-back"><a href="/?state=va&amp;city=northern-virginia">Search Desi World</a></p>\n    </main>\n'
        + right_rail(catalog)
        + "  </div>\n"
        + footer()
    )
    write(out_root / "va/northern-virginia/index.html", page)
    return total


def patch_va_index(path: Path, total: int):
    t = path.read_text()
    t2, n = re.subn(
        r'(<a href="/va/northern-virginia/">Northern Virginia, VA</a></h2><p class="page-count">)206( listings</p>)',
        rf"\g<1>{total}\2",
        t,
        count=1,
    )
    if n != 1:
        # try a looser pattern
        t2, n = re.subn(
            r'(href="/va/northern-virginia/"[^>]*>Northern Virginia, VA</a></h2><p class="page-count">)\d+( listings</p>)',
            rf"\g<1>{total}\2",
            t,
            count=1,
        )
    if n != 1:
        raise SystemExit(f"Failed to patch va/index.html count (matches={n})")
    # Also replace Cloudflare email with raw mailto if present — leave as-is for pages we didn't regenerate
    path.write_text(t2)


def patch_sitemap(path: Path):
    t = path.read_text()
    t = re.sub(
        r"(https://www\.desiworld\.net/va/northern-virginia/[^<]*</loc><lastmod>)[^<]+",
        rf"\g<1>{TODAY}",
        t,
    )
    t = re.sub(
        r"(https://www\.desiworld\.net/va/</loc><lastmod>)[^<]+",
        rf"\g<1>{TODAY}",
        t,
    )
    path.write_text(t)


def headers_text(preview: bool) -> str:
    lines = [
        "/*",
        "  Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; img-src 'self' data:; font-src 'self' https://fonts.gstatic.com; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'",
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains",
        "  X-Frame-Options: DENY",
        "  X-Content-Type-Options: nosniff",
        "  Referrer-Policy: strict-origin-when-cross-origin",
        "  Permissions-Policy: camera=(), microphone=(), geolocation=()",
    ]
    if preview:
        lines.append("  X-Robots-Tag: noindex, nofollow")
    lines.append("")
    return "\n".join(lines)


def copy_base(dest: Path):
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(LIVE_SRC, dest, symlinks=True)


def build_tree(dest: Path, catalog, cities, preview: bool):
    (dest / "data" / "northern-virginia.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    )
    (dest / "data" / "cities.json").write_text(
        json.dumps(cities, indent=2, ensure_ascii=False) + "\n"
    )
    dest.joinpath("_headers").write_text(headers_text(preview))
    total = build_hub(dest, catalog, noindex=preview)
    for key in CAT_META:
        build_category(dest, catalog, key, noindex=preview)
    patch_va_index(dest / "va" / "index.html", total)
    patch_sitemap(dest / "sitemap.xml")
    return total


def main():
    cards = json.loads(CARDS.read_text())
    base = json.loads((LIVE_SRC / "data" / "northern-virginia.json").read_text())
    cities = json.loads((LIVE_SRC / "data" / "cities.json").read_text())
    catalog = merge_catalog(base, cards)

    # Add subarea to cities.json
    for city in cities:
        if city.get("slug") == "northern-virginia":
            subs = city.setdefault("subareas", [])
            if not any(s.get("slug") == "prince-william" for s in subs):
                # insert before nova-metro
                entry = {"slug": "prince-william", "name": "Prince William / Manassas / Woodbridge"}
                idx = next((i for i, s in enumerate(subs) if s.get("slug") == "nova-metro"), len(subs))
                subs.insert(idx, entry)
            break

    before = count_all(base)
    # preview + promote trees
    copy_base(PREVIEW_DIR)
    total = build_tree(PREVIEW_DIR, catalog, cities, preview=True)
    copy_base(PROMOTE_DIR)
    build_tree(PROMOTE_DIR, catalog, cities, preview=False)
    added = total - before
    print(f"NOVA listings: {before} -> {total} (+{added})")
    print("Preview:", PREVIEW_DIR)
    print("Promote:", PROMOTE_DIR)
    # sanity: prince-william present
    pw = [i for i in catalog["food"]["grocery"] if i.get("subarea") == "prince-william"]
    print("PWC groceries:", [i["name"] for i in pw])


if __name__ == "__main__":
    main()
