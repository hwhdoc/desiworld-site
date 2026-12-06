// Static SEO pages: keep the tab bar pinned under the sticky header (same as js/app.js).
(() => {
  "use strict";
  function syncTabsSticky() {
    const header = document.querySelector(".site-header");
    if (!header) return;
    document.documentElement.style.setProperty(
      "--tabs-sticky-top",
      `${Math.round(header.getBoundingClientRect().height)}px`
    );
  }
  syncTabsSticky();
  window.addEventListener("resize", syncTabsSticky);
})();
