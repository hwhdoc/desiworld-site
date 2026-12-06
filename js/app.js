(() => {
  "use strict";

  const FOOD_SUBS = [
    { key: "grocery", label: "Grocery" },
    { key: "restaurants", label: "Restaurants" },
    { key: "catering", label: "Catering" },
  ];

  const SERVICE_SUBS = [
    { key: "halls", label: "Halls / venues" },
    { key: "dance_music", label: "Dance / music" },
    { key: "tutors", label: "Tutors / learning centers" },
    { key: "schools", label: "Schools" },
    { key: "sports", label: "Sports" },
    { key: "wedding", label: "Wedding" },
    { key: "mehndi", label: "Mehndi" },
    { key: "beauty", label: "Beauty" },
    { key: "health", label: "Health / dental" },
    { key: "legal", label: "Legal" },
    { key: "insurance_real_estate", label: "Insurance / real estate" },
    { key: "banking_finance", label: "Banking / loans" },
    { key: "accounting_tax", label: "Accounting / tax (CPA)" },
    { key: "business_broker", label: "Business brokers" },
    { key: "printing_signs", label: "Printing & signs" },
    { key: "auto", label: "Auto" },
    { key: "travel", label: "Travel" },
    { key: "wellness_spiritual", label: "Wellness / spiritual" },
    { key: "nanny_cook_elder", label: "Elder care" },
    { key: "funeral_cremation", label: "Funeral homes & cremation" },
  ];

  // Tags shown as a small label on the card (besides the Indian-owned badge).
  const LABEL_TAGS = ["Wedding hotel"];
  const INFO_MISSING_ASK =
    "Know more about this listing? Email us at hello@desiworld.net and we'll update it.";

  const RAIL_EVENT_COUNT = 3;

  const LISTING_ARRAY_KEYS = ["faith", "marketplace", "associations"];
  const EVENT_MONTHS = {
    jan: 0,
    january: 0,
    feb: 1,
    february: 1,
    mar: 2,
    march: 2,
    apr: 3,
    april: 3,
    may: 4,
    jun: 5,
    june: 5,
    jul: 6,
    july: 6,
    aug: 7,
    august: 7,
    sep: 8,
    sept: 8,
    september: 8,
    oct: 9,
    october: 9,
    nov: 10,
    november: 10,
    dec: 11,
    december: 11,
  };
  const EVENT_DATE_RE = /\b(january|february|september|november|december|august|october|march|april|june|july|jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)\s+(\d{1,2})\b/i;
  const EVENT_YEAR_RE = /\\b(20\\d{2})\\b/;

  function compareListingNames(a, b) {
    return String(a?.name || "").localeCompare(String(b?.name || ""), undefined, {
      sensitivity: "base",
    });
  }

  function eventTimestamp(dates) {
    if (!dates) return Number.POSITIVE_INFINITY;
    const text = String(dates);
    const match = text.match(EVENT_DATE_RE);
    if (!match) return Number.POSITIVE_INFINITY;
    const yearMatch = text.match(EVENT_YEAR_RE);
    const year = yearMatch ? Number(yearMatch[1]) : new Date().getFullYear();
    const date = new Date(year, EVENT_MONTHS[match[1].toLowerCase()], Number(match[2]));
    return Number.isNaN(date.getTime()) ? Number.POSITIVE_INFINITY : date.getTime();
  }

  function sortCatalog(catalog) {
    if (!catalog || typeof catalog !== "object") return catalog;
    LISTING_ARRAY_KEYS.forEach((key) => {
      if (Array.isArray(catalog[key])) catalog[key].sort(compareListingNames);
    });
    [catalog.food, catalog.services].forEach((group) => {
      if (!group || typeof group !== "object") return;
      Object.values(group).forEach((listings) => {
        if (Array.isArray(listings)) listings.sort(compareListingNames);
      });
    });
    if (Array.isArray(catalog.events)) {
      catalog.events.sort((a, b) => eventTimestamp(a.dates) - eventTimestamp(b.dates));
    }
    return catalog;
  }

  const state = {
    catalog: null,
    tab: "home",
    foodSub: "grocery",
    serviceSub: "halls",
    query: "",
    cities: [],
    loc: { state: "", city: "", zip: "", area: "" },
  };

  const els = {
    tagline: document.getElementById("tagline"),
    tabs: document.getElementById("tabs"),
    subnav: document.getElementById("subnav"),
    content: document.getElementById("content"),
    search: document.getElementById("search"),
    railEventsList: document.getElementById("rail-events-list"),
    brandSub: document.getElementById("brand-sub"),
    locFilter: document.getElementById("loc-filter"),
    filterState: document.getElementById("filter-state"),
    filterCity: document.getElementById("filter-city"),
    filterZip: document.getElementById("filter-zip"),
    filterArea: document.getElementById("filter-area"),
    areaField: document.getElementById("area-field"),
    stateField: document.getElementById("state-field"),
    filterClear: document.getElementById("filter-clear"),
    browse: document.getElementById("browse-links"),
  };

  // ZIP from a street address like "3851 Springfield Rd, Glen Allen, VA 23060".
  const ZIP_RE = /\b[A-Z]{2}\s+(\d{5})(?:-\d{4})?\b/;
  function zipOf(item) {
    const m = String(item?.address || "").match(ZIP_RE);
    return m ? m[1] : "";
  }

  function matchesArea(item) {
    return !state.loc.area || item?.subarea === state.loc.area;
  }

  function matchesLocation(item) {
    if (!matchesArea(item)) return false;
    if (!state.loc.zip) return true;
    return zipOf(item) === state.loc.zip;
  }

  // Sub-areas (optional) come from data/cities.json: [{ slug, name }].
  function subareas() {
    const c = currentCity();
    return Array.isArray(c?.subareas) ? c.subareas : [];
  }

  function subareaName(slug) {
    return subareas().find((a) => a.slug === slug)?.name || "";
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function hasIndianOwned(item) {
    return Array.isArray(item.tags) && item.tags.includes("Indian-owned");
  }

  function searchableText(item) {
    return [
      item.name,
      item.address,
      item.area,
      item.phone,
      item.email,
      item.url,
      item.notes,
      item.dates,
      item.venue,
      item.cell,
      ...((item.details && item.details.groups) || []).flatMap((g) => [g.title, ...(g.items || [])]),
      subareaName(item.subarea),
      ...(item.tags || []),
    ]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
  }

  function matchesQuery(item, q) {
    if (!q) return true;
    return searchableText(item).includes(q);
  }

  function editMailto(item, opts = {}) {
    const name = item.name || "this listing";
    const city = item.city || state.catalog?.city || "";
    const tab = opts.tab || "";
    const context = [city, tab].filter(Boolean).join(" · ");
    const body = [
      `Listing: ${name}`,
      context ? `City/tab: ${context}` : "",
      "",
      "What to fix (phone / URL / address / hours / closed):",
      "",
    ].join("\n");
    const subject = `Desi World edit: ${name}`;
    return `mailto:hello@desiworld.net?subject=${encodeURIComponent(
      subject
    )}&body=${encodeURIComponent(body)}`;
  }

  function metaLines(item) {
    const lines = [];
    if (item.address) {
      lines.push(`<p class="meta">${escapeHtml(item.address)}</p>`);
    } else if (item.area) {
      lines.push(`<p class="meta">${escapeHtml(item.area)}</p>`);
    }
    if (item.venue) {
      lines.push(`<p class="meta">${escapeHtml(item.venue)}</p>`);
    }
    if (item.phone) {
      const tel = item.phone.replace(/[^\d+]/g, "");
      lines.push(
        `<p class="meta"><a href="tel:${escapeHtml(tel)}">${escapeHtml(item.phone)}</a></p>`
      );
    }
    if (item.cell) {
      lines.push(
        `<p class="meta">Cell: <a href="tel:${escapeHtml(item.cell.replace(/[^\d+]/g, ""))}">${escapeHtml(item.cell)}</a></p>`
      );
    }
    if (item.fax) {
      lines.push(`<p class="meta">Fax: ${escapeHtml(item.fax)}</p>`);
    }
    if (item.email) {
      lines.push(
        `<p class="meta"><a href="mailto:${escapeHtml(item.email)}">${escapeHtml(item.email)}</a></p>`
      );
    }
    if (item.url) {
      let host = item.url;
      try {
        host = new URL(item.url).hostname.replace(/^www\./, "");
      } catch (_) {}
      lines.push(
        `<p class="meta"><a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(host)}</a></p>`
      );
    }
    return lines.join("");
  }

  // Reusable "help us complete this listing" box. Catalog field:
  //   "info_missing": { "note": "What we could not confirm.", "ask": "Optional custom ask." }
  function infoMissingBox(item) {
    const im = item.info_missing;
    if (!im) return "";
    const note = typeof im === "string" ? im : im.note || "";
    const ask = (typeof im === "object" && im.ask) || INFO_MISSING_ASK;
    const href = `mailto:hello@desiworld.net?subject=${encodeURIComponent(
      `Desi World update: ${item.name || "listing"}`
    )}`;
    const askHtml = escapeHtml(ask).replace(
      "hello@desiworld.net",
      `<a href="${escapeHtml(href)}">hello@desiworld.net</a>`
    );
    return `<div class="info-missing" role="note"><p class="info-missing-title">Help us complete this listing</p>${
      note ? `<p>${escapeHtml(note)}</p>` : ""
    }<p>${askHtml}</p></div>`;
  }

  // Click-to-expand services box. Catalog field:
  //   "details": { "summary": "Services offered", "intro": "...", "groups": [{ "title": "Loans", "items": ["..."] }] }
  function detailsBox(item) {
    const d = item.details;
    if (!d || !Array.isArray(d.groups)) return "";
    const intro = d.intro ? `<p class="card-details-intro">${escapeHtml(d.intro)}</p>` : "";
    const groups = d.groups
      .map(
        (g) =>
          `<p class="card-details-head">${escapeHtml(g.title || "")}</p><ul>${(g.items || [])
            .map((x) => `<li>${escapeHtml(x)}</li>`)
            .join("")}</ul>`
      )
      .join("");
    return `<details class="card-details"><summary>${escapeHtml(d.summary || "Services offered")}</summary><div class="card-details-body">${intro}${groups}</div></details>`;
  }

  function renderCard(item, opts = {}) {
    const labels = (Array.isArray(item.tags) ? item.tags : [])
      .filter((t) => LABEL_TAGS.includes(t))
      .map((t) => `<span class="badge badge-soft">${escapeHtml(t)}</span>`)
      .join("");
    const badge =
      labels;
    const notes = item.notes
      ? `<p class="notes">${escapeHtml(item.notes)}</p>`
      : "";
    const dates = item.dates
      ? `<span class="event-dates">${escapeHtml(item.dates)}</span>`
      : "";
    const eventClass = opts.event ? " event-card" : "";
    const editLink = `<a class="card-edit-link" href="${escapeHtml(
      editMailto(item, opts)
    )}" aria-label="Suggest an edit for ${escapeHtml(item.name)}">Something wrong?</a>`;
    return `
      <article class="card${eventClass}" data-name="${escapeHtml(item.name)}">
        <div class="card-top">
          <h3 class="card-name">${escapeHtml(item.name)}</h3>
          ${badge}
        </div>
        ${metaLines(item)}
        ${notes}
        ${detailsBox(item)}
        ${infoMissingBox(item)}
        ${dates}
        <div class="card-actions">${editLink}</div>
      </article>
    `;
  }

  function renderList(items, emptyMsg, opts = {}) {
    if (!items || items.length === 0) {
      return `<div class="empty-state">${escapeHtml(emptyMsg || "Nothing here yet.")}</div>`;
    }
    return `<div class="card-grid">${items
      .map((i) => renderCard(i, opts))
      .join("")}</div>`;
  }

  function filterList(list) {
    return (list || []).filter(
      (item) => matchesQuery(item, state.query) && matchesLocation(item)
    );
  }

  function setTab(tab) {
    state.tab = tab;
    [...els.tabs.querySelectorAll('[role="tab"]')].forEach((btn) => {
      btn.setAttribute("aria-selected", String(btn.dataset.tab === tab));
    });
    render();
  }

  function renderSubnav() {
    if (state.tab === "food") {
      els.subnav.hidden = false;
      els.subnav.innerHTML = availableSubs(FOOD_SUBS, state.catalog?.food).map(
        (s) =>
          `<button type="button" data-food="${s.key}" aria-pressed="${String(
            state.foodSub === s.key
          )}">${s.label}</button>`
      ).join("");
      return;
    }
    if (state.tab === "services") {
      els.subnav.hidden = false;
      els.subnav.innerHTML = availableSubs(SERVICE_SUBS, state.catalog?.services).map(
        (s) =>
          `<button type="button" data-service="${s.key}" aria-pressed="${String(
            state.serviceSub === s.key
          )}">${s.label}</button>`
      ).join("");
      return;
    }
    els.subnav.hidden = true;
    els.subnav.innerHTML = "";
  }

  // Only show sub-tabs that have listings in the current city.
  function availableSubs(subs, group) {
    const list = subs.filter((s) => ((group || {})[s.key] || []).length);
    return list.length ? list : subs.slice(0, 1);
  }

  function ensureSubs() {
    const food = availableSubs(FOOD_SUBS, state.catalog?.food);
    if (!food.some((s) => s.key === state.foodSub)) state.foodSub = food[0].key;
    const svc = availableSubs(SERVICE_SUBS, state.catalog?.services);
    if (!svc.some((s) => s.key === state.serviceSub)) state.serviceSub = svc[0].key;
  }

  function otherCityLinks() {
    const cur = currentCity();
    return state.cities
      .filter((c) => c !== cur)
      .map(
        (c) =>
          `<button type="button" class="link-btn city-switch" data-goto-city="${escapeHtml(
            `${c.state.toLowerCase()}|${c.slug}`
          )}">${escapeHtml(c.name)}</button>`
      )
      .join(" · ");
  }

  function countVisible(items) {
    return filterList(items).length;
  }

  function renderRail() {
    if (!els.railEventsList || !state.catalog) return;
    // Events are sorted before render; take the next 2–3.
    const upcoming = (state.catalog.events || []).filter(matchesArea).slice(0, RAIL_EVENT_COUNT);
    if (!upcoming.length) {
      els.railEventsList.innerHTML =
        `<p class="rail-empty">No upcoming events listed.</p>`;
      return;
    }
    els.railEventsList.innerHTML = upcoming
      .map((ev) => {
        const venue = ev.venue
          ? `<p class="rail-event-venue">${escapeHtml(ev.venue)}</p>`
          : "";
        const dates = ev.dates
          ? `<span class="rail-event-dates">${escapeHtml(ev.dates)}</span>`
          : "";
        return `
          <button type="button" class="rail-event" data-goto-events="1" aria-label="View ${escapeHtml(
            ev.name
          )} in Events">
            <p class="rail-event-name">${escapeHtml(ev.name)}</p>
            ${dates}
            ${venue}
          </button>
        `;
      })
      .join("");
  }

  function renderMain() {
    const c = state.catalog;
    const q = state.query;
    let html = "";

    const zip = state.loc.zip;
    const area = state.loc.area;
    const areaLabel = subareaName(area);
    if (q || ((zip || area) && state.tab === "home")) {
      // Global search across all listings (also used for a ZIP filter on Home)
      const sections = [];

      const faith = filterList(c.faith);
      if (faith.length) {
        sections.push(
          `<section class="section-block"><h2 class="section-title">Faith</h2>${renderList(
            faith,
            "",
            { tab: "Faith" }
          )}</section>`
        );
      }

      FOOD_SUBS.forEach((s) => {
        const items = filterList(c.food[s.key]);
        if (items.length) {
          sections.push(
            `<section class="section-block"><h2 class="section-title">Food · ${s.label}</h2>${renderList(
              items,
              "",
              { tab: `Food · ${s.label}` }
            )}</section>`
          );
        }
      });

      SERVICE_SUBS.forEach((s) => {
        const items = filterList(c.services[s.key] || []);
        if (items.length) {
          sections.push(
            `<section class="section-block"><h2 class="section-title">Services · ${s.label}</h2>${renderList(
              items,
              "",
              { tab: `Services · ${s.label}` }
            )}</section>`
          );
        }
      });

      const market = filterList(c.marketplace);
      if (market.length) {
        sections.push(
          `<section class="section-block"><h2 class="section-title">Marketplace</h2>${renderList(
            market,
            "",
            { tab: "Marketplace" }
          )}</section>`
        );
      }

      const events = filterList(c.events);
      if (events.length) {
        sections.push(
          `<section class="section-block"><h2 class="section-title">Events</h2><div class="card-grid">${events
            .map((e) => renderCard(e, { event: true, tab: "Events" }))
            .join("")}</div></section>`
        );
      }

      const assoc = filterList(c.associations);
      if (assoc.length) {
        sections.push(
          `<section class="section-block"><h2 class="section-title">Associations</h2>${renderList(
            assoc,
            "",
            { tab: "Associations" }
          )}</section>`
        );
      }
      const total =
        faith.length +
        FOOD_SUBS.reduce((n, s) => n + filterList(c.food[s.key]).length, 0) +
        SERVICE_SUBS.reduce(
          (n, s) => n + filterList(c.services[s.key] || []).length,
          0
        ) +
        market.length +
        events.length +
        assoc.length;

      const what = [
        q ? `“${escapeHtml(q)}”` : "",
        zip ? `ZIP ${escapeHtml(zip)}` : "",
        areaLabel ? escapeHtml(areaLabel) : "",
        q || zip || areaLabel ? "" : escapeHtml(cityName()),
      ]
        .filter(Boolean)
        .join(" in ");
      html += `<p class="search-status">${total} result${total === 1 ? "" : "s"} for ${what}${
        zip ? " · listings without a street address are hidden" : ""
      }</p>`;
      html += sections.length
        ? sections.join("")
        : `<div class="empty-state">No listings match ${what}.</div>`;
      if (q && !zip && !area && state.cities.length > 1) {
        html += `<p class="search-status">Searching ${escapeHtml(cityName())} only · also try ${otherCityLinks()}</p>`;
      }

      els.content.innerHTML = html;
      return;
    }

    if (state.tab === "home") {
      html = `
        <section class="home-panel">
          <h1 class="home-title">Welcome to Desi World</h1>
          <p class="home-lead">A free curated directory for Indian life in ${escapeHtml(cityName())} — temples and faith centers, groceries and restaurants, services, shops, associations, and upcoming events. More cities are coming.</p>
          <p>This is a directory, not a review site. Listings are sorted A–Z (events by date). Order is not a ranking and does not mean we endorse one place over another.</p>
          <p>We review suggestions before they go live and may remove a listing at any time if it looks shut down, misleading, or otherwise unsuitable — listing is at the operator’s discretion.</p>
          <p>See something wrong or missing? Suggest a new listing or a correction.</p>
          <p class="home-actions">
            <a class="home-cta" href="mailto:hello@desiworld.net?subject=Desi%20World%20listing%20suggestion%20or%20edit">Suggest a listing or correction</a>
          </p>
          <p class="home-hint">Use the tabs above for Faith, Food, Services, Marketplace, Associations, and Events.</p>
          ${state.cities.length > 1 ? `<p class="home-switch"><span class="home-switch-new">New</span> Also on Desi World: ${otherCityLinks()}</p>` : ""}
        </section>`;
    } else if (state.tab === "faith") {

      html = renderList(filterList(c.faith), emptyMsg("faith"), { tab: "Faith" });
    } else if (state.tab === "food") {
      const items = filterList(c.food[state.foodSub]);
      const label = FOOD_SUBS.find((s) => s.key === state.foodSub)?.label || "";
      html = `<section class="section-block"><h2 class="section-title sr-only">${escapeHtml(
        label
      )}</h2>${renderList(items, emptyMsg(label.toLowerCase()), {
        tab: `Food · ${label}`,
      })}</section>`;
    } else if (state.tab === "services") {
      if (state.serviceSub === "travel") {
        const items = filterList(c.services.travel);
        if (!items.length) {
          html = `<div class="empty-state">${escapeHtml(
            zip ? emptyMsg("travel") : `None verified in ${cityName()} yet`
          )}</div>`;
        } else {
          html = renderList(items, "", { tab: "Services · Travel" });
        }
      } else {
        const items = filterList(c.services[state.serviceSub]);
        const label =
          SERVICE_SUBS.find((s) => s.key === state.serviceSub)?.label || "";
        html = `<section class="section-block"><h2 class="section-title sr-only">${escapeHtml(
          label
        )}</h2>${renderList(items, emptyMsg(label.toLowerCase()), {
          tab: `Services · ${label}`,
        })}</section>`;
      }
    } else if (state.tab === "marketplace") {
      html = renderList(filterList(c.marketplace), emptyMsg("marketplace"), {
        tab: "Marketplace",
      });
    } else if (state.tab === "associations") {
      html = renderList(
        filterList(c.associations),
        zip ? emptyMsg("association") : "No associations listed yet.",
        { tab: "Associations" }
      );
    } else if (state.tab === "events") {
      const events = filterList(c.events);
      if (!events.length) {
        html = `<div class="empty-state">${escapeHtml(
          zip ? emptyMsg("event") : "No upcoming events listed."
        )}</div>`;
      } else {
        html = `<div class="card-grid">${events
          .map((e) => renderCard(e, { event: true, tab: "Events" }))
          .join("")}</div>`;
      }
    }

    if (area && !zip && state.tab !== "home") {
      html =
        `<p class="search-status">Showing ${escapeHtml(areaLabel)} · <button type="button" class="link-btn" data-clear-area="1">Show all of ${escapeHtml(
          cityName()
        )}</button></p>` + html;
    }
    if (zip && state.tab !== "home") {
      html =
        `<p class="search-status">Showing listings with a ZIP ${escapeHtml(
          zip
        )} address · <button type="button" class="link-btn" data-clear-zip="1">Show all ZIPs</button></p>` +
        html;
    }
    els.content.innerHTML = html;
  }

  function cityName() {
    return currentCity()?.name || "Richmond";
  }

  function emptyMsg(label) {
    if (state.loc.area && !state.loc.zip) return `No ${label} listings in ${subareaName(state.loc.area)} yet.`;
    if (state.loc.zip) return `No ${label} listings with a ZIP ${state.loc.zip} address.`;
    return `No ${label} listings yet.`;
  }

  // ---- State / city / ZIP filter -------------------------------------------
  function currentCity() {
    return (
      state.cities.find(
        (c) => c.state.toLowerCase() === state.loc.state && c.slug === state.loc.city
      ) || state.cities[0]
    );
  }

  function allListings(c) {
    if (!c) return [];
    const out = [...(c.faith || []), ...(c.marketplace || []), ...(c.associations || []), ...(c.events || [])];
    [c.food, c.services].forEach((g) => Object.values(g || {}).forEach((l) => out.push(...(l || []))));
    return out;
  }

  function renderFilter() {
    if (!els.locFilter) return;
    const states = [];
    state.cities.forEach((c) => {
      if (!states.some((s) => s.code === c.state)) states.push({ code: c.state, name: c.state_name });
    });
    els.filterState.innerHTML = states
      .map((s) => `<option value="${escapeHtml(s.code.toLowerCase())}">${escapeHtml(s.name)}</option>`)
      .join("");
    els.filterState.value = state.loc.state;
    els.filterState.disabled = states.length < 2;
    if (els.stateField) els.stateField.hidden = states.length < 2;
    const cities = state.cities.filter((c) => c.state.toLowerCase() === state.loc.state);
    els.filterCity.innerHTML = cities
      .map((c) => `<option value="${escapeHtml(c.slug)}">${escapeHtml(c.name)}</option>`)
      .join("");
    els.filterCity.value = state.loc.city;
    els.filterCity.disabled = cities.length < 2;
    const areas = subareas();
    if (state.loc.area && !areas.some((a) => a.slug === state.loc.area)) state.loc.area = "";
    if (els.filterArea && els.areaField) {
      const areaCounts = {};
      allListings(state.catalog).forEach((i) => {
        if (i.subarea) areaCounts[i.subarea] = (areaCounts[i.subarea] || 0) + 1;
      });
      els.filterArea.innerHTML =
        `<option value="">All areas</option>` +
        areas
          .filter((a) => areaCounts[a.slug])
          .map((a) => `<option value="${escapeHtml(a.slug)}">${escapeHtml(a.name)} (${areaCounts[a.slug]})</option>`)
          .join("");
      els.filterArea.value = state.loc.area;
      els.areaField.hidden = !areas.length;
    }
    const counts = {};
    allListings(state.catalog).filter(matchesArea).forEach((i) => {
      const z = zipOf(i);
      if (z) counts[z] = (counts[z] || 0) + 1;
    });
    const zips = Object.keys(counts).sort();
    if (state.loc.zip && !counts[state.loc.zip]) state.loc.zip = "";
    els.filterZip.innerHTML =
      `<option value="">All ZIPs</option>` +
      zips.map((z) => `<option value="${z}">${z} (${counts[z]})</option>`).join("");
    els.filterZip.value = state.loc.zip;
    els.filterClear.hidden = !(state.loc.zip || state.loc.area);
    els.locFilter.hidden = false;
  }

  function syncUrl() {
    const params = new URLSearchParams(window.location.search);
    const def = state.cities[0];
    const isDefault = def && state.loc.state === def.state.toLowerCase() && state.loc.city === def.slug;
    ["state", "city"].forEach((k) => (isDefault ? params.delete(k) : params.set(k, state.loc[k])));
    state.loc.zip ? params.set("zip", state.loc.zip) : params.delete("zip");
    state.loc.area ? params.set("area", state.loc.area) : params.delete("area");
    params.delete("q");
    const qs = params.toString();
    history.replaceState(null, "", `${window.location.pathname}${qs ? `?${qs}` : ""}${window.location.hash}`);
  }

  async function loadCity() {
    const city = currentCity();
    const path = city?.catalog || "data/catalog.json";
    const res = await fetch(path, { cache: "no-store" });
    if (!res.ok) throw new Error(`Failed to load catalog (${res.status})`);
    state.catalog = await res.json();
    els.tagline.textContent = state.catalog.tagline || "";
    if (city && els.brandSub) els.brandSub.textContent = city.brand_sub || `${city.name}, ${city.state_name}`;
    if (city) els.search.placeholder = `Search ${city.name}…`;
  }

  function render() {
    // Normalize order at render time so every city stays consistent with the standard.
    sortCatalog(state.catalog);
    ensureSubs();
    renderSubnav();
    renderMain();
    renderRail();
    if (els.browse) els.browse.hidden = !(state.tab === "home" && !state.query && !state.loc.zip && !state.loc.area);
  }

  function syncTabsSticky() {
    const header = document.querySelector(".site-header");
    if (!header) return;
    document.documentElement.style.setProperty(
      "--tabs-sticky-top",
      `${Math.round(header.getBoundingClientRect().height)}px`
    );
  }

  function wire() {
    els.tabs.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-tab]");
      if (!btn) return;
      state.query = "";
      els.search.value = "";
      setTab(btn.dataset.tab);
    });

    els.subnav.addEventListener("click", (e) => {
      const food = e.target.closest("[data-food]");
      if (food) {
        state.foodSub = food.dataset.food;
        render();
        return;
      }
      const svc = e.target.closest("[data-service]");
      if (svc) {
        state.serviceSub = svc.dataset.service;
        render();
      }
    });

    if (els.railEventsList) {
      els.railEventsList.addEventListener("click", (e) => {
        const btn = e.target.closest("[data-goto-events]");
        if (!btn) return;
        state.query = "";
        els.search.value = "";
        setTab("events");
      });
    }

    if (els.locFilter) {
      els.locFilter.addEventListener("submit", (e) => e.preventDefault());
      els.filterState.addEventListener("change", async () => {
        state.loc.state = els.filterState.value;
        const first = state.cities.find((c) => c.state.toLowerCase() === state.loc.state);
        state.loc.city = first ? first.slug : "";
        state.loc.zip = "";
        state.loc.area = "";
        await changeCity();
      });
      els.filterCity.addEventListener("change", async () => {
        state.loc.city = els.filterCity.value;
        state.loc.zip = "";
        state.loc.area = "";
        await changeCity();
      });
      els.filterZip.addEventListener("change", () => {
        state.loc.zip = els.filterZip.value;
        els.filterClear.hidden = !(state.loc.zip || state.loc.area);
        syncUrl();
        render();
      });
      if (els.filterArea) {
        els.filterArea.addEventListener("change", () => {
          state.loc.area = els.filterArea.value;
          state.loc.zip = "";
          renderFilter();
          syncUrl();
          render();
        });
      }
      els.filterClear.addEventListener("click", () => {
        state.loc.zip = "";
        state.loc.area = "";
        renderFilter();
        syncUrl();
        render();
      });
    }

    els.content.addEventListener("click", async (e) => {
      const go = e.target.closest("[data-goto-city]");
      if (go) {
        const [st, slug] = String(go.dataset.gotoCity).split("|");
        if (!state.cities.some((c) => c.state.toLowerCase() === st && c.slug === slug)) return;
        state.loc = { state: st, city: slug, zip: "", area: "" };
        await changeCity();
        window.scrollTo({ top: 0 });
        return;
      }
      if (e.target.closest("[data-clear-area]")) {
        state.loc.area = "";
        renderFilter();
        syncUrl();
        render();
        return;
      }
      if (!e.target.closest("[data-clear-zip]")) return;
      state.loc.zip = "";
      renderFilter();
      syncUrl();
      render();
    });

    let searchTimer = null;
    els.search.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        state.query = els.search.value.trim().toLowerCase();
        render();
      }, 120);
    });
  }

  async function changeCity() {
    try {
      await loadCity();
      renderFilter();
      syncUrl();
      render();
    } catch (err) {
      els.content.innerHTML = `<div class="empty-state">Could not load catalog. ${escapeHtml(
        err.message
      )}</div>`;
    }
  }

  async function loadCities() {
    // data/cities.json lists approved cities only (Richmond first = default view).
    try {
      const res = await fetch("data/cities.json", { cache: "no-store" });
      if (res.ok) {
        const list = await res.json();
        if (Array.isArray(list) && list.length) return list;
      }
    } catch (_) {}
    return [
      { state: "VA", state_name: "Virginia", slug: "richmond", name: "Richmond", catalog: "data/catalog.json" },
    ];
  }

  async function init() {
    try {
      state.cities = await loadCities();
      const params = new URLSearchParams(window.location.search);
      const want = state.cities.find(
        (c) =>
          c.state.toLowerCase() === String(params.get("state") || "").toLowerCase() &&
          c.slug === String(params.get("city") || "").toLowerCase()
      );
      const city = want || state.cities[0];
      state.loc = { state: city.state.toLowerCase(), city: city.slug, zip: "", area: "" };
      await loadCity();
      const zipParam = String(params.get("zip") || "");
      if (/^\d{5}$/.test(zipParam)) state.loc.zip = zipParam;
      const areaParam = String(params.get("area") || "").toLowerCase();
      if (subareas().some((a) => a.slug === areaParam)) state.loc.area = areaParam;
      const q = String(params.get("q") || "").trim();
      if (q) {
        state.query = q.toLowerCase();
        els.search.value = q;
      }
      renderFilter();
      wire();
      syncTabsSticky();
      window.addEventListener("resize", syncTabsSticky);
      render();
    } catch (err) {
      els.content.innerHTML = `<div class="empty-state">Could not load catalog. ${escapeHtml(
        err.message
      )}</div>`;
    }
  }

  init();
})();
