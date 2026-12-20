# nasaqvia.com — build sources

This branch holds what builds the site on `main`: the page builder (`build/build_home.py`, which writes the home and
booking pages from `build/pages/`), the bundler for the two pinned packages (`build/bundle.mjs`), the policy stamper
(`build/csp.py`) and the browser test suite (`tests/`). It is never served. Test evidence stays with the owner's backups, not here.

Since 20/12/2026 the home and booking pages are the "agents build" design the owner approved in chat. Their texts are
fixed in `content/approved-pages.json` (`python3 tools/snapshot_text.py ../site` after a new approval). Their script is
`assets/site/site.js` on `main`, edited there directly. The builder loads it with an integrity hash (SRI) and a
`?v=` taken from its content, so after any edit to `site.js` rebuild both pages, or the browser blocks the script
(the tests and the site-check catch a stale hash). Each page's list of scripts is pinned in `tests/site/test_static.py`
(audit WEB-12): a new page or script needs a line there.

Since WEB-13 each of the two pages is also written as a real Arabic document: `ar/index.html` (nasaqvia.com/ar/) and
`ar/book.html`. `build_home.py` makes them from the same template: `lang="ar" dir="rtl"`, Arabic title, description and
sharing tags (from Arabic already approved on the pages, in `AR_HEAD`), their own canonical address, hreflang links on
both documents, and every relative address one level up (`data-root="../"` tells `site.js`). The visible content is the
same, and the tests check it. On an Arabic document the language button opens the English page (`?lang=en`); visiting
one saves Arabic as the visitor's choice. Add a new Arabic head text to `AR_HEAD` only after the owner approves it.

The 3D object and its bundles are no longer used by any page but are still built, so
the site-check stays exact; they can be retired together with `bundle.mjs` later.

```
npm ci --ignore-scripts                       # pinned packages from package-lock.json
python3 build/build_home.py --site ../site     # writes index.html and book.html from build/pages/
node build/bundle.mjs ../site                  # writes assets/sovereign/object.js and lenis.js
python3 build/csp.py                           # stamps the hashes of every inline block into each page's policy
python3 build/csp.py --check                   # what the site-check workflow on main runs
python3 tools/make_captions.py ../site          # assets/nasaqvia-demo-{en,ar}-v2.vtt from content/captions (after a new film cut)
python3 tools/make_fonts.py ../site             # assets/fonts/ from the pinned @fontsource packages (self-hosted fonts)
pip install -r requirements.txt && python3 -m playwright install chromium
python3 -m pytest tests                        # needs Playwright with Chromium
```

Never edit `index.html` on `main` by hand: change the generator here, rebuild, re-stamp, test, then bring the result to `main`.
