# nasaqvia.com

The public website of **Nasaqvia** (AI lead systems for real-estate teams), served by GitHub Pages from the root of the `main` branch. Plain static files: no server code, no cookies, no analytics.

| Path | What it is |
| --- | --- |
| `index.html` | Home page. **Generated** by `build/build_home.py` on the `source` branch; do not edit by hand. |
| `book.html`, `privacy.html`, `404.html` | Booking, privacy policy and not-found pages (hand-maintained). |
| `assets/sovereign/page.js`, `pages.css` | Interaction layer and inner-page styles (hand-maintained). |
| `assets/sovereign/object.js`, `lenis.js` | Bundled from pinned packages by `build/bundle.mjs` on the `source` branch. |
| `.well-known/security.txt` | How to report a security issue. |

## Working on the site

Build tooling, tests and documentation live on the [`source`](../../tree/source) branch. Every change is made on a development branch, tested there, and reaches `main` only as a fast-forward after the owner approves it. `main` is the live site.

Each page carries its Content-Security-Policy in a `<meta>` tag with SHA-256 hashes of its inline scripts and styles. After editing any inline block, run `python3 build/csp.py` (from the `source` branch) or the page's scripts will be blocked.

## Reporting a security issue

Email **hello@nasaqvia.com**. See [`security.txt`](../.well-known/security.txt).
