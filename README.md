# nasaqvia.com — build sources

This branch holds what builds the site on `main`: the home-page generator (`build/build_home.py`), the bundler for the
two pinned packages (`build/bundle.mjs`), the policy stamper (`build/csp.py`) and the browser test suite (`tests/`).
It is never served. Test evidence stays with the owner's backups, not here.

```
npm ci --ignore-scripts                       # pinned packages from package-lock.json
python3 build/build_home.py --site ../site     # writes index.html
node build/bundle.mjs ../site                  # writes assets/sovereign/object.js and lenis.js
python3 build/csp.py                           # stamps the hashes of every inline block into each page's policy
python3 build/csp.py --check                   # what the site-check workflow on main runs
python3 tools/make_captions.py ../site          # assets/nasaqvia-demo-{en,ar}-v2.vtt from content/captions (after a new film cut)
python3 tools/make_fonts.py ../site             # assets/fonts/ from the pinned @fontsource packages (self-hosted fonts)
pip install -r requirements.txt && python3 -m playwright install chromium
python3 -m pytest tests                        # needs Playwright with Chromium
```

Never edit `index.html` on `main` by hand: change the generator here, rebuild, re-stamp, test, then bring the result to `main`.
