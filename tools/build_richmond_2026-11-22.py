#!/usr/bin/env python3
"""Build a Desi World PREVIEW tree adding three Bhavesh-approved Richmond listings (2026-11-22).

Base: live production 55efa867 / site-build-2026-11-18-promote (www.desiworld.net).
Do NOT promote this folder to production as-is: _headers adds X-Robots-Tag: noindex, nofollow.
No public/production deploy is performed by this script.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pw_site  # noqa: E402
from build_pw_site import (  # noqa: E402
    count_all,
    e,
    headers_text,
    render_card,
    schema_item,
    sort_listings,
    town_from,
)

_orig_edit_mailto = build_pw_site.edit_mailto

def _edit_mailto_richmond(name, city="Richmond", tab=""):
    return _orig_edit_mailto(name, city=city, tab=tab)

build_pw_site.edit_mailto = _edit_mailto_richmond

ROOT = Path("/workspace/desi-world")
LIVE_SRC = ROOT / "site-build-2026-11-18-promote"
PREVIEW_DIR = ROOT / "site-build-2026-11-22-preview"
PUBLISHED = ROOT / "data/published-2026-11-22-preview"
TODAY = "2026-11-22"
TODAY_HUMAN = "Nov 22, 2026"
LIVE_CATALOG = Path("/tmp/live-catalog.json")

NEW_ASSOCIATION = {
    "name": "Nepali Community of Greater Richmond (NCRVA)",
    "area": "Richmond, VA 23227",
    "phone": "(601) 291-3886",
    "email": "nepalicommunityrichmondva@ncrva.org",
    "url": "https://www.ncrva.org/",
    "notes": "Nepali community organization for Greater Richmond. Cultural events, community support, and a gathering point for Nepali-Americans and people of Nepali descent.",
}

NEW_HALLS = [
    {
        "name": "Noorani Kabab House",
        "address": "2757 Hungary Spring Road, Henrico, VA 23294",
        "phone": "(804) 217-8055",
        "url": "https://sahmadzai.com/portfolio/noorani/index.html",
        "notes": "Pakistani and Indian restaurant; event reservations for up to 150 people. Catering also available.",
    },
    {
        "name": "Zaiqa party hall",
        "address": "3409 Old Parham Road, Henrico, VA 23294",
        "phone": "(804) 447-1117",
        "email": "info@zaiqarva.com",
        "url": "https://zaiqarva.com/restaurant/",
        "notes": "Party hall at Zaiqa (Indian and Pakistani restaurant) for family or corporate events up to 50.",
    },
]


def hub_town(item: dict) -> str:
    town = town_from(item)
    if town:
        return town
    addr = (item.get("address") or item.get("area") or "").strip()
    # "Richmond, VA 23227" / "Richmond, VA"
    m = re.match(r"^([^,\d][^,]*?),\s*VA\b", addr)
    if m:
        return m.group(1).strip()
    return ""


def hub_li(item: dict) -> str:
    name = e(item["name"])
    town = hub_town(item)
    if town:
        return f'<li><span class="hub-name">{name}</span><span class=hub-town>{e(town)}</span></li>'
    return f'<li><span class="hub-name">{name}</span></li>'


def names_in(catalog) -> set[str]:
    found = set()

    def walk(obj):
        if isinstance(obj, list) and obj and isinstance(obj[0], dict) and "name" in obj[0]:
            for x in obj:
                found.add(x["name"].lower())
            return
        if isinstance(obj, dict):
            for v in obj.values():
                walk(v)

    walk(catalog)
    return found


def add_listings(catalog: dict) -> dict:
    existing = names_in(catalog)
    for item in [NEW_ASSOCIATION, *NEW_HALLS]:
        if item["name"].lower() in existing:
            raise SystemExit(f"Duplicate already in catalog: {item['name']}")
        # also catch close variants
        for n in existing:
            if item["name"].lower() in n or n in item["name"].lower():
                # allow 'Zaiqa party hall' vs unrelated; only flag strong overlap
                if item["name"].split()[0].lower() in n.split()[:2] and item["name"].split()[0].lower() not in {"the"}:
                    # White Tiger style overlap is ok across tabs; within-catalog first-token
                    pass
    catalog["associations"] = sort_listings(catalog["associations"] + [NEW_ASSOCIATION])
    catalog["services"]["halls"] = sort_listings(catalog["services"]["halls"] + NEW_HALLS)
    return catalog


def replace_once(text: str, old: str, new: str, label: str) -> str:
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"Expected 1 occurrence of {label!r}, found {n}")
    return text.replace(old, new)


def patch_counts(text: str, pairs: list[tuple[str, str, str]]) -> str:
    for old, new, label in pairs:
        text = replace_once(text, old, new, label)
    return text


def dump_itemlist(items: list[dict], cat: str, page_url: str) -> str:
    payload = [schema_item(item, cat, i, page_url) for i, item in enumerate(items, start=1)]
    raw = json.dumps(payload, indent=1, ensure_ascii=False)
    # match existing page indent (5 spaces for the array under "itemListElement":)
    # existing starts at column 0 relative; we'll indent each line with 4 spaces after the key line.
    lines = raw.splitlines()
    # raw is "[\n {\n ..." — indent interior to sit in the script
    indented = "[\n" + "\n".join("    " + line if i else line for i, line in enumerate(lines) if False)
    # simpler: indent the json array content with 4 spaces, first bracket on same style as file
    body = json.dumps(payload, indent=1, ensure_ascii=False)
    # add 4 spaces to every line to sit inside the ld+json block
    return "\n".join(("    " + line) if line else line for line in body.splitlines())


def patch_category_page(path: Path, items: list[dict], cat: str, old_n: int, new_n: int, tab_label: str, page_url: str):
    t = path.read_text()
    t = t.replace(f"{old_n} Indian community associations", f"{new_n} Indian community associations")
    t = t.replace(f"{old_n} halls and event venues", f"{new_n} halls and event venues")
    t = t.replace(f'"numberOfItems": {old_n}', f'"numberOfItems": {new_n}')
    t = t.replace(
        f"{old_n} listings · updated Nov 9, 2026",
        f"{new_n} listings · updated {TODAY_HUMAN}",
    )

    # Replace itemListElement array of the listings ItemList (the one with #listing-1)
    pattern = re.compile(
        r'("itemListElement": )\[\s*\{[^\]]*?"@id": "' + re.escape(page_url) + r'#listing-1"[\s\S]*?\]',
        re.S,
    )
    array = dump_itemlist(items, cat, page_url)
    t2, n = pattern.subn(r"\1" + array, t, count=1)
    if n != 1:
        raise SystemExit(f"Failed to replace JSON-LD item list in {path} (matches={n})")
    t = t2

    cards = "".join(render_card(item, tab_label) for item in items)
    t2, n = re.subn(
        r'(<div class="card-grid">).*?(</div></section>)',
        r"\1" + cards + r"\2",
        t,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"Failed to replace card grid in {path} (matches={n})")
    path.write_text(t2)


def patch_richmond_hub(path: Path, catalog: dict):
    t = path.read_text()
    t = t.replace("188 curated listings", "191 curated listings")
    t = t.replace("188 listings across the metro", "191 listings across the metro")

    halls = catalog["services"]["halls"]
    assocs = catalog["associations"]

    def section(href_slug: str, title_html: str, items: list[dict], count: int) -> str:
        lis = "".join(hub_li(i) for i in items)
        return (
            f'<h3 class="hub-cat"><a href="/va/richmond/{href_slug}/">{title_html}</a> '
            f'<span class="hub-count">{count}</span></h3>'
            f'<ul class="hub-list">{lis}</ul>'
            f'<p class="hub-more"><a href="/va/richmond/{href_slug}/">See all {count} with addresses &amp; phones →</a></p>'
        )

    t2, n = re.subn(
        r'<h3 class="hub-cat"><a href="/va/richmond/halls/">.*?</p>',
        section("halls", "Banquet Halls &amp; Event Venues", halls, len(halls)),
        t,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"Failed to patch richmond hub halls section (matches={n})")
    t = t2
    t2, n = re.subn(
        r'<h3 class="hub-cat"><a href="/va/richmond/associations/">.*?</p>',
        section("associations", "Indian Community Associations", assocs, len(assocs)),
        t,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"Failed to patch richmond hub associations section (matches={n})")
    path.write_text(t2)


def patch_va_index(path: Path):
    t = path.read_text()
    t = replace_once(
        t,
        '<a href="/va/richmond/">Richmond, VA</a></h2><p class="page-count">188 listings</p>',
        '<a href="/va/richmond/">Richmond, VA</a></h2><p class="page-count">191 listings</p>',
        "va index Richmond total",
    )
    t = replace_once(
        t,
        '<a href="/va/richmond/halls/">Halls / venues <span class="chip-count">12</span></a>',
        '<a href="/va/richmond/halls/">Halls / venues <span class="chip-count">14</span></a>',
        "va index Richmond halls chip",
    )
    t = replace_once(
        t,
        '<a href="/va/richmond/associations/">Associations <span class="chip-count">16</span></a>',
        '<a href="/va/richmond/associations/">Associations <span class="chip-count">17</span></a>',
        "va index Richmond associations chip",
    )
    path.write_text(t)


def patch_sitemap(path: Path):
    t = path.read_text()
    for loc in (
        "https://www.desiworld.net/va/</loc>",
        "https://www.desiworld.net/va/richmond/</loc>",
        "https://www.desiworld.net/va/richmond/halls/</loc>",
        "https://www.desiworld.net/va/richmond/associations/</loc>",
    ):
        t2, n = re.subn(
            re.escape(loc) + r"<lastmod>[^<]+",
            loc + f"<lastmod>{TODAY}",
            t,
            count=1,
        )
        if n != 1:
            raise SystemExit(f"Failed to patch sitemap lastmod for {loc} (matches={n})")
        t = t2
    path.write_text(t)


def main():
    if not LIVE_SRC.is_dir():
        raise SystemExit(f"Missing base tree: {LIVE_SRC}")
    live = json.loads(LIVE_CATALOG.read_text())
    before = count_all(live)
    if before != 188:
        raise SystemExit(f"Expected live Richmond catalog of 188, found {before}")

    catalog = add_listings(json.loads(json.dumps(live)))  # deep copy
    after = count_all(catalog)
    if after != 191:
        raise SystemExit(f"Expected 191 after adds, found {after}")
    if len(catalog["associations"]) != 17:
        raise SystemExit("associations count != 17")
    if len(catalog["services"]["halls"]) != 14:
        raise SystemExit("halls count != 14")

    if PREVIEW_DIR.exists():
        shutil.rmtree(PREVIEW_DIR)
    shutil.copytree(LIVE_SRC, PREVIEW_DIR, symlinks=True)

    (PREVIEW_DIR / "data" / "catalog.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    )
    (PREVIEW_DIR / "_headers").write_text(headers_text(preview=True))

    PUBLISHED.mkdir(parents=True, exist_ok=True)
    (PUBLISHED / "catalog.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    )

    patch_category_page(
        PREVIEW_DIR / "va/richmond/associations/index.html",
        catalog["associations"],
        "associations",
        16,
        17,
        "Associations",
        "https://www.desiworld.net/va/richmond/associations/",
    )
    patch_category_page(
        PREVIEW_DIR / "va/richmond/halls/index.html",
        catalog["services"]["halls"],
        "halls",
        12,
        14,
        "Halls / venues",
        "https://www.desiworld.net/va/richmond/halls/",
    )
    patch_richmond_hub(PREVIEW_DIR / "va/richmond/index.html", catalog)
    patch_va_index(PREVIEW_DIR / "va/index.html")
    patch_sitemap(PREVIEW_DIR / "sitemap.xml")

    # sanity: new names present, leftover old counts not in those pages
    assoc_html = (PREVIEW_DIR / "va/richmond/associations/index.html").read_text()
    halls_html = (PREVIEW_DIR / "va/richmond/halls/index.html").read_text()
    hub_html = (PREVIEW_DIR / "va/richmond/index.html").read_text()
    for needle in ("Nepali Community of Greater Richmond (NCRVA)", "ncrva.org", "nepalicommunityrichmondva@ncrva.org"):
        if needle not in assoc_html:
            raise SystemExit(f"Missing {needle} in associations HTML")
    if "Nepali Community of Greater Richmond (NCRVA)" not in hub_html:
        raise SystemExit("Missing NCRVA in hub HTML")
    if "5612 Noble" in assoc_html or "5612 Noble" in hub_html:
        raise SystemExit("Residential street should not appear in public preview HTML")
    if "City/tab: Northern Virginia" in assoc_html or "City/tab: Northern Virginia" in halls_html or "Northern%20Virginia" in assoc_html or "Northern%20Virginia" in halls_html:
        raise SystemExit("New/replaced cards still say Northern Virginia")
    for needle in ("Noorani Kabab House", "Zaiqa party hall", "zaiqarva.com", "Hungary Spring"):
        if needle not in halls_html:
            raise SystemExit(f"Missing {needle} in halls HTML")
    for needle in ("Noorani Kabab House", "Zaiqa party hall"):
        if needle not in hub_html:
            raise SystemExit(f"Missing {needle} in hub HTML")
    if "16 listings · updated" in assoc_html or "12 listings · updated" in halls_html:
        raise SystemExit("Old listing counts still on category pages")
    if "188 listings across" in hub_html:
        raise SystemExit("Hub still says 188")

    print(f"Richmond listings: {before} -> {after}")
    print(f"Associations: 16 -> {len(catalog['associations'])}")
    print(f"Halls: 12 -> {len(catalog['services']['halls'])}")
    print("Preview:", PREVIEW_DIR)
    print("Published snapshot:", PUBLISHED / "catalog.json")
    print("Names:", NEW_ASSOCIATION["name"], *(h["name"] for h in NEW_HALLS))


if __name__ == "__main__":
    main()
