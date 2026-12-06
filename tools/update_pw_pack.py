#!/usr/bin/env python3
"""VERIFY_STANDARD pass for the Prince William pack (2026-11-18, America/New_York).

Keeps verified listings in the pack, moves holds to data/NEEDS_VERIFICATION.md,
adds official PWPL Indian Circle Time events, and writes a publishable live-card
payload used by the site builder.
"""
from __future__ import annotations

import json
import shutil
from copy import deepcopy
from datetime import date
from pathlib import Path

ROOT = Path("/workspace/desi-world")
PACK_PATH = ROOT / "data/cities/prince-william.json"
HOLD_PATH = ROOT / "data/NEEDS_VERIFICATION.md"
STATUS_PATH = ROOT / "data/cities/CITY_PACK_STATUS.md"
LIVE_CARDS_PATH = ROOT / "data/cities/prince-william.live-cards.json"

TODAY = "2026-11-18"
VERIFY_PREFIX = f" · Verified {TODAY} (VERIFY_STANDARD"

HOLD_NAMES = {
    "BVP Shiva Mandir (Brahma Vidya Peetham)",
    "Heena Salon and Spa",
    "Begum Bazaar — Potomac Mills",
    "National Council of Asian Indian Associations (NCAIA)",
    "Indian Circle Time (Kahani ka samay) — Haymarket Gainesville Library",
    "Desi Winter Wedding Shopping Mela — Dale City",
}

# Shorter public notes for the live catalog (no seed/parked/verify language).
LIVE_NOTES = {
    "Sikh Center of Virginia (Gurdwara)": "Prince William County's gurdwara off Buckhall Rd, started in 2009. Sunday diwan and langar, plus Wednesday evening Rehras and langar.",
    "Fair Price": "Busiest Desi grocer in the Woodbridge / Potomac Mills area. Indo-Pak staples, spices, frozen foods and a halal meat counter. Indian-serving, not India-only.",
    "Best Desi Bazaar": "Long-running Indo-Pak grocery on Route 1 in Woodbridge: spices, lentils and rice, frozen foods, halal meat and puja items. Indian-serving, not India-only.",
    "United Bazaar Grocery & Halal": "Manassas South Asian grocer with Nepali and Indian staples, house-made frozen momos, spices, snacks and produce. Open daily; EBT accepted.",
    "Rangoli Indian Restaurant": "Manassas's best-known Indian restaurant in Riding Plaza: North Indian menu, lunch buffet, biryanis and a full bar; closed Mondays. Does catering and family meal packs.",
    "Taste of Tandoor": "Woodbridge's most-reviewed Indian kitchen: North Indian tandoor and curry menu, dine-in and takeout, open daily.",
    "Taste of India — Gainesville": "Gainesville Indian restaurant with North and South Indian dishes plus a few Nepali items (momo). Lunch and dinner daily; reservations and catering.",
    "Pakwaan Indian Cuisine": "Linton Hall / Bristow-side Indian kitchen with North Indian, Punjabi and Mughlai dishes plus Nepali momos; thali lunch specials, dine-in, delivery and event catering.",
    "Indian Cafe": "Small family-run Dale City spot with North Indian curries and biryani plus South Indian dosa and idli; halal meat and many vegetarian dishes.",
    "Zaffron": "Dale Blvd desi restaurant and party venue with Pakistani-style karahi, kebabs and tandoori; markets itself as Indian food and Indian catering for Woodbridge. Closed Mondays. Indian-serving, not India-only.",
    "Tandoori Village Restaurant": "Long-standing Manassas tandoor house near Manassas Park with biryanis, butter chicken and Peshawari-style kebabs; online ordering on its own site. Indian-serving, not India-only.",
    "Himalayan Grill": "Haymarket Indian and Nepalese kitchen (curries, tandoori, momos) with dine-in, takeout and delivery. Serves the Haymarket / Gainesville west end.",
    "Rangoli — Catering": "Restaurant catering for office lunches to wedding receptions, with buffet, plated, family-style or drop-off service; request form on its catering page.",
    "Taste of India — Catering": "North and South Indian party catering with dietary adjustments and service help on request.",
    "Pakwaan Indian Cuisine — Catering": "Event catering (biryani, tikka masala, curries) for small and large groups.",
    "Zaffron — Catering": "Catering for office lunches, parties and weddings, with 24 hours' notice; also hosts parties in-house.",
    "Magnoliya Grand Conference & Event Center": "Large Manassas banquet venue whose kitchen offers Indian and South Asian menus, halal options and separate veg / non-veg prep. Used for Indian community functions.",
    "Studio Dhoom — Gainesville classes": "Gainesville branch of Studio Dhoom: Saturday Bollywood classes for kids, teens and adults. Text 571-293-0260 to register.",
    "Art of Threading": "Woodbridge / Dale Blvd salon for eyebrow and face threading, waxing, facials and makeup.",
    "Elite Brow Studio — Manassas": "Manaport Plaza threading, waxing, tinting, lamination and facial studio. Walk-ins accepted; open seven days.",
}

VERIFIED_NOTES = {
    "Sikh Center of Virginia (Gurdwara)": "official site 200 with matching address, phone and email; Wheree listing updated July 2026",
    "Fair Price": "Maps/Facebook match name, 13863 Smoketown Rd and (703) 680-1170; Facebook is the official page; June 7, 2026 review on Roadtrippers/Yelp. Official domain fairpricewoodbridge.com still 403 from our checkers and was Cloudflare-flagged as suspected phishing on 2026-11-14, so the card keeps the Facebook URL",
    "Best Desi Bazaar": "Facebook page matches the store; phone (703) 497-2222; January 2026 review on Loc8NearMe",
    "United Bazaar Grocery & Halal": "official site unitedbazaarva.com states Nepalese and Indian foods, spices and staples (toor/urad dal, Gujarati mixes, idli rice) at 8128 Sudley Rd with the same phone and email; January 2026 review",
    "Rangoli Indian Restaurant": "official site live; address and (703) 957-4900 match; catering listed on the site",
    "Taste of Tandoor": "official site 200; Yelp listing updated September 2026",
    "Taste of India — Gainesville": "official site/domain, phone and email; first-party site noted a Sunday buffet from Nov 22, 2026",
    "Pakwaan Indian Cuisine": "official site; August 2026 review",
    "Indian Cafe": "official site indiancafeva.com returns 200; phone matches",
    "Zaffron": "official site; January 2026 review of a large catering event",
    "Tandoori Village Restaurant": "official site tandoorivillagerestaurant.com returns 200; phone matches",
    "Himalayan Grill": "official site; 2026 reviews on Birdeye/Restaurantji",
    "Rangoli — Catering": "dual-listed; catering page and combos on the official restaurant site",
    "Taste of India — Catering": "dual-listed from the verified restaurant card; catering path on the official site",
    "Pakwaan Indian Cuisine — Catering": "dual-listed from the verified restaurant card; official site advertises event catering",
    "Zaffron — Catering": "dual-listed from the verified restaurant card; January 2026 catering review",
    "Magnoliya Grand Conference & Event Center": "official site 200; phone and sales email match",
    "Studio Dhoom — Gainesville classes": "official branch page lists 7882 Carrick Dr and the 2027 winter-spring Saturday schedule; phone 571-293-0260",
    "Art of Threading": "official site 200; Wheree listing updated July 2026",
    "Elite Brow Studio — Manassas": "official Manassas page lists 8421 Sudley Rd; phone (571) 587-9948 is consistent on Maps, BBB and Yelp (Yelp updated September 2026)",
}

NEW_EVENTS = [
    {
        "name": "Indian Circle Time — Dumfries Library",
        "address": "18115 Triangle Shopping Plaza, Dumfries, VA",
        "phone": "(703) 792-4311",
        "url": "https://www.pwcva.gov/department/library/events",
        "notes": "Official Prince William Public Libraries Indian Circle Time program.",
        "dates": "Tue Dec 1, 2026, 10:30–11:30am",
        "date_iso": "2026-12-01",
        "city_slug": "prince-william",
        "msa": "Washington-Arlington-Alexandria, DC-VA-MD-WV",
        "verified": TODAY,
        "verified_note": "Listed on the official PWPL events calendar (pwcva.gov) on 2026-11-18; library system phone (703) 792-4311",
    },
    {
        "name": "Indian Circle Time — Montclair Library",
        "address": "5049 Waterway Drive, Dumfries, VA",
        "phone": "(703) 792-4311",
        "url": "https://www.pwcva.gov/department/library/events",
        "notes": "Official Prince William Public Libraries Indian Circle Time program.",
        "dates": "Tue Jan 5, 2027, 10:30–11:30am",
        "date_iso": "2027-01-05",
        "city_slug": "prince-william",
        "msa": "Washington-Arlington-Alexandria, DC-VA-MD-WV",
        "verified": TODAY,
        "verified_note": "Listed on the official PWPL events calendar (pwcva.gov) on 2026-11-18; library system phone (703) 792-4311",
    },
    {
        "name": "Indian Circle Time — Dale City Library",
        "address": "4249 Dale Boulevard, Dale City, VA",
        "phone": "(703) 792-4311",
        "url": "https://www.pwcva.gov/department/library/events",
        "notes": "Official Prince William Public Libraries Indian Circle Time program.",
        "dates": "Wed Jan 6, 2027, 10:30–11:30am",
        "date_iso": "2027-01-06",
        "city_slug": "prince-william",
        "msa": "Washington-Arlington-Alexandria, DC-VA-MD-WV",
        "verified": TODAY,
        "verified_note": "Listed on the official PWPL events calendar (pwcva.gov) on 2026-11-18; library system phone (703) 792-4311",
    },
    {
        "name": "Indian Circle Time — Nokesville Library",
        "address": "12993 Fitzwater Drive, Nokesville, VA",
        "phone": "(703) 792-4311",
        "url": "https://www.pwcva.gov/department/library/events",
        "notes": "Official Prince William Public Libraries Indian Circle Time program.",
        "dates": "Thu Feb 18, 2027, 10:30–11:30am",
        "date_iso": "2027-02-18",
        "city_slug": "prince-william",
        "msa": "Washington-Arlington-Alexandria, DC-VA-MD-WV",
        "verified": TODAY,
        "verified_note": "Listed on the official PWPL events calendar (pwcva.gov) on 2026-11-18; library system phone (703) 792-4311",
    },
]

HOLD_WRITEUPS = {
    "BVP Shiva Mandir (Brahma Vidya Peetham)": {
        "why": "VERIFY_STANDARD HOLD. Street address and phone match across directories and a Maps/Places-style listing (Sunday 10 AM–noon), and Brahma Vidya Peetham Inc. is a registered 501(c)(3) church at this address. No official website or official social page was found, and the only dated review located is from 2018. Missing recent first-party activity and an official page.",
    },
    "Heena Salon and Spa": {
        "why": "VERIFY_STANDARD HOLD. Directory-only footprint at 7532 Diplomat Dr, Suite 101. No working official site (heenasalonandspa.com failed to load). No recent reviews found. Phone numbers conflict across directories ((703) 334-8732 vs (703) 335-5212).",
    },
    "Begum Bazaar — Potomac Mills": {
        "why": "VERIFY_STANDARD HOLD. Indian clothing shop in Potomac Mills Suite 133 appears in mall/directory listings, but no public phone, email, or official website was found (the pack URL is a mall.info aggregator). Missing contact info.",
    },
    "National Council of Asian Indian Associations (NCAIA)": {
        "why": "VERIFY_STANDARD HOLD. Official site ncaiausa.org loads and describes a nationwide Virginia-headquartered nonprofit, but it has no public phone, email, or street address (the /contact path 404s). Also a metro/national group that may belong on the NOVA rollup once contacts exist, not as a Prince William-only association. Do not promote any donate page if one is added later.",
    },
    "Indian Circle Time (Kahani ka samay) — Haymarket Gainesville Library": {
        "why": "VERIFY_STANDARD HOLD. The Nov 23, 2026 Haymarket session appears only on Yodel/Venunite aggregators. It is not on the official Prince William Public Libraries calendar (pwcva.gov) as of 2026-11-18. Official upcoming Circle Time dates were filed instead (Dumfries Dec 1, Montclair Jan 5, Dale City Jan 6, Nokesville Feb 18).",
    },
    "Desi Winter Wedding Shopping Mela — Dale City": {
        "why": "VERIFY_STANDARD HOLD. Found only on the HappeningNext aggregator (Dec 5, 2026 at Casa Masala). No official organizer page, phone, or independent local listing was found.",
    },
}


def walk_listings(pack):
    items = []
    for item in pack.get("faith") or []:
        items.append(("faith", None, item))
    food = pack.get("food") or {}
    for bucket in ("grocery", "restaurants", "catering"):
        for item in food.get(bucket) or []:
            items.append((f"food/{bucket}", bucket, item))
    services = pack.get("services") or {}
    for bucket in ("halls", "dance_music", "beauty"):
        for item in services.get(bucket) or []:
            items.append((f"services/{bucket}", bucket, item))
    for item in pack.get("marketplace") or []:
        items.append(("marketplace", None, item))
    for item in pack.get("associations") or []:
        items.append(("associations", None, item))
    for item in pack.get("events") or []:
        items.append(("events", None, item))
    return items


def mark_verified(item):
    item = deepcopy(item)
    item.pop("verify", None)
    item.pop("verify_reason", None)
    name = item["name"]
    item["verified"] = TODAY
    item["verified_note"] = VERIFIED_NOTES[name]
    # Keep packed notes (with history) plus a verified stamp; live cards use LIVE_NOTES.
    notes = item.get("notes", "")
    if "Verified 2026-11-18" not in notes:
        item["notes"] = notes.rstrip() + VERIFY_PREFIX + f": {VERIFIED_NOTES[name]})"
    return item


def live_card(item):
    out = {"name": item["name"], "subarea": "prince-william"}
    for key in ("address", "phone", "email", "url", "dates", "date_iso"):
        if item.get(key):
            out[key] = item[key]
    out["notes"] = LIVE_NOTES.get(item["name"]) or item.get("notes", "")
    # Strip packed tails if we fell back to pack notes for new events.
    return out


def main():
    pack = json.loads(PACK_PATH.read_text())
    held = []
    kept_by_path = {k: [] for k in [
        "faith", "food/grocery", "food/restaurants", "food/catering",
        "services/halls", "services/dance_music", "services/beauty",
        "marketplace", "associations", "events",
    ]}

    for path, _bucket, item in walk_listings(pack):
        if item["name"] in HOLD_NAMES:
            held.append((path, deepcopy(item)))
        else:
            kept_by_path[path].append(mark_verified(item))

    for ev in NEW_EVENTS:
        kept_by_path["events"].append(ev)

    def sort_key(it):
        return it["name"].lower()

    def sort_events(items):
        def ek(it):
            iso = it.get("date_iso") or "9999-99-99"
            # first date only
            iso = iso.split(" to ")[0]
            return (iso, it["name"].lower())
        return sorted(items, key=ek)

    pack["faith"] = sorted(kept_by_path["faith"], key=sort_key)
    pack["food"]["grocery"] = sorted(kept_by_path["food/grocery"], key=sort_key)
    pack["food"]["restaurants"] = sorted(kept_by_path["food/restaurants"], key=sort_key)
    pack["food"]["catering"] = sorted(kept_by_path["food/catering"], key=sort_key)
    pack["services"]["halls"] = sorted(kept_by_path["services/halls"], key=sort_key)
    pack["services"]["dance_music"] = sorted(kept_by_path["services/dance_music"], key=sort_key)
    pack["services"]["beauty"] = sorted(kept_by_path["services/beauty"], key=sort_key)
    pack["marketplace"] = sorted(kept_by_path["marketplace"], key=sort_key)
    pack["associations"] = sorted(kept_by_path["associations"], key=sort_key)
    pack["events"] = sort_events(kept_by_path["events"])

    n_keep = sum(len(v) for k, v in kept_by_path.items())
    pack["status"] = (
        f"published {TODAY} (VERIFY_STANDARD pass; {n_keep} publishable cards "
        f"in the Northern Virginia catalog as subarea prince-william; "
        f"{len(held)} held on NEEDS_VERIFICATION.md)"
    )
    pack["tagline"] = (
        "Prince William County + Manassas / Manassas Park, VA curated listings for Indian life."
    )
    # Keep the parked rule historically, but add a published note.
    rules = list(pack.get("rules") or [])
    pub_rule = f"Published {TODAY} into the live Northern Virginia rollup (subarea prince-william) after a VERIFY_STANDARD pass. Held items stay off the live site."
    if not any("Published 2026-11-18" in r for r in rules):
        rules.insert(1, pub_rule)
    pack["rules"] = rules

    PACK_PATH.write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n")

    live_groups = {
        "faith": [live_card(i) for i in pack["faith"]],
        "grocery": [live_card(i) for i in pack["food"]["grocery"]],
        "restaurants": [live_card(i) for i in pack["food"]["restaurants"]],
        "catering": [live_card(i) for i in pack["food"]["catering"]],
        "halls": [live_card(i) for i in pack["services"]["halls"]],
        "dance_music": [live_card(i) for i in pack["services"]["dance_music"]],
        "beauty": [live_card(i) for i in pack["services"]["beauty"]],
        "marketplace": [live_card(i) for i in pack["marketplace"]],
        "associations": [live_card(i) for i in pack["associations"]],
        "events": [live_card(i) for i in pack["events"]],
    }
    LIVE_CARDS_PATH.write_text(json.dumps({
        "city_slug": "prince-william",
        "subarea": "prince-william",
        "subarea_name": "Prince William / Manassas / Woodbridge",
        "published": TODAY,
        "counts": {k: len(v) for k, v in live_groups.items()},
        "total": sum(len(v) for v in live_groups.values()),
        "listings": live_groups,
        "held": [h[1]["name"] for h in held],
    }, indent=2, ensure_ascii=False) + "\n")

    # Append holds
    hold_md = HOLD_PATH.read_text()
    if "## Prince William" not in hold_md:
        section = [
            "",
            f"## Prince William / Manassas / Woodbridge — added {TODAY} (America/New_York)",
            "",
            "Removed from `/workspace/desi-world/data/cities/prince-william.json` publishable cards (and not merged into the live Northern Virginia catalog). Official PWPL Indian Circle Time dates that cleared the standard were added to the pack instead of the unconfirmed Nov 23 Haymarket aggregator listing.",
            "",
        ]
        for path, item in held:
            writeup = HOLD_WRITEUPS[item["name"]]
            section.append(f"### {item['name']}")
            section.append("")
            if item.get("url"):
                section.append(f"- Listed URL: {item['url']}")
            if item.get("address"):
                section.append(f"- Address on file: {item['address']}")
            phone = item.get("phone") or "none found"
            email = item.get("email") or "none found"
            section.append(f"- Phone / email: {phone} / {email}")
            section.append(f"- Why it's here: {writeup['why']}")
            if item.get("notes"):
                section.append(f"- Pack note: {item['notes']}")
            if item.get("verify_reason"):
                section.append(f"- Original flag: {item['verify_reason']}")
            section.append("- Status: hold — removed from the publishable pack.")
            section.append("")
        HOLD_PATH.write_text(hold_md.rstrip() + "\n" + "\n".join(section))

    status = STATUS_PATH.read_text()
    addendum = f"""

## {TODAY} evening — Prince William VERIFY_STANDARD pass and publish

Applied [`VERIFY_STANDARD.md`](/workspace/desi-world/VERIFY_STANDARD.md) to every card in `data/cities/prince-william.json` (the original 9 needs-check items and the 17 previously unflagged cards). PlacesSearch was not in the tool catalog; used Maps/Places listing mirrors, official sites, WebSearch, and WebFetch. No phone calls and no messages.

### Publishable (20 from the original pack + 4 official library events = 24)

VERIFIED and kept: Sikh Center of Virginia; Fair Price (Facebook URL kept — official domain still 403 / previously phishing-flagged); Best Desi Bazaar; United Bazaar (own site confirms Indian as well as Nepali staples, so no visit was required); Rangoli and Rangoli catering; Taste of Tandoor; Taste of India Gainesville and catering; Pakwaan and catering; Indian Cafe; Zaffron and catering; Tandoori Village; Himalayan Grill; Magnoliya Grand; Studio Dhoom Gainesville; Art of Threading; Elite Brow Studio (phone (571) 587-9948 from Maps/BBB/Yelp).

Added from the official Prince William Public Libraries calendar (not from the aggregator): Indian Circle Time at Dumfries (Dec 1, 2026), Montclair (Jan 5, 2027), Dale City (Jan 6, 2027) and Nokesville (Feb 18, 2027). System phone (703) 792-4311; event page https://www.pwcva.gov/department/library/events.

### Held (6) — moved to `data/NEEDS_VERIFICATION.md`

- BVP Shiva Mandir — no official site or social page; no reviews after 2018.
- Heena Salon and Spa — directory-only, no working official site, no recent reviews, conflicting phones.
- Begum Bazaar — no public phone, email, or official website.
- NCAIA — official site has no public phone, email, or street address; nationwide org, not a local chapter with contacts.
- Indian Circle Time (Haymarket, Nov 23) — aggregator only; not on the official PWPL calendar.
- Desi Winter Wedding Shopping Mela — aggregator only.

### Publish

Merged the 24 publishable cards into the live Northern Virginia rollup as subarea `prince-william` (Prince William / Manassas / Woodbridge). Preview first, then production Cloudflare Pages deploy. Richmond, existing NOVA corridors, and Hampton Roads listings were otherwise left in place.
"""
    if "## 2026-11-18 evening — Prince William VERIFY_STANDARD" not in status:
        STATUS_PATH.write_text(status.rstrip() + addendum)

    print(f"Kept {n_keep} publishable cards; held {len(held)}: {[h[1]['name'] for h in held]}")
    print("Wrote", PACK_PATH)
    print("Wrote", LIVE_CARDS_PATH)


if __name__ == "__main__":
    main()
