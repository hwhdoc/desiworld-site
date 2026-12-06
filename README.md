# Desi World (desiworld.net)

A static directory for Indian-American communities in U.S. cities. The live site currently covers Virginia communities including Richmond, Northern Virginia, Hampton Roads, Charlottesville, Fredericksburg, Lynchburg, Petersburg, and Roanoke.

Live site: [https://desiworld.net](https://desiworld.net)

## Stack

Static HTML, CSS, and JavaScript. Listings are stored as JSON under `data/`. Python scripts in `tools/` generate the state, city, and category pages.

## What's in this repo

- The current public site (home page, city pages under `va/`, styles, scripts, and images)
- `data/` — the public listing catalogs used by the live site
- `tools/` — the Python generators used to rebuild city and category pages

## Run it locally

```bash
python3 -m http.server 8765
```

Then open [http://127.0.0.1:8765](http://127.0.0.1:8765). A local HTTP server is required because the app loads JSON with `fetch`.

## Deploy

The site is hosted on **Cloudflare Pages**, with the custom domain `desiworld.net`. Upload the site root (the folder that contains `index.html`) as the Pages project. The Python scripts in `tools/` are for rebuilding pages; they are not needed at request time.
