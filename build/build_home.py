#!/usr/bin/env python3
"""Builds the home page (index.html) and the booking page (book.html) into the site folder.

Since 20/12/2026 both pages are the "agents build" design the owner approved in chat: a page that cursor-shaped agents
draw from grey boxes on arrival, with the giant gold word, the eight-pointed star behind the seven steps, and motion that
follows the visitor. The pages are kept here as finished templates (build/pages/), written by hand and reviewed as a whole,
so every word on them is the approved wording. This script only fills in the cache-busting version and the structured
data, then stamps the content security policy (build/csp.py) so every inline block runs under its hash.

The page logic is assets/site/site.js on main (one file for both pages). The earlier generator, which placed the 59 text
pairs of the first site into the previous design, is in this branch's history (before 20/12/2026).

Usage:  python3 build/build_home.py [--site DIR] [--version N]
"""
import argparse, json, os, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import csp  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGES = ROOT / 'build/pages'
TARGETS = {'index.html': None, 'book.html': csp.FRAMES['book.html']}


def structured_data(description):
    data = {
        '@context': 'https://schema.org', '@type': 'Organization', 'name': 'Nasaqvia', 'url': 'https://nasaqvia.com/',
        'logo': 'https://nasaqvia.com/assets/apple-touch-icon.png', 'image': 'https://nasaqvia.com/assets/og-image.jpg',
        'description': description.replace('&#39;', "'").replace('&amp;', '&'), 'email': 'hello@nasaqvia.com',
        'areaServed': 'Worldwide',
        'contactPoint': {'@type': 'ContactPoint', 'contactType': 'sales', 'email': 'hello@nasaqvia.com',
                         'url': 'https://nasaqvia.com/book.html', 'availableLanguage': ['English', 'Arabic']},
    }
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def page(name, version):
    html = (PAGES / name).read_text(encoding='utf-8')
    assert html.count('{{VERSION}}') == 1, f'{name}: the page script must be loaded once, with the version'
    html = html.replace('{{VERSION}}', str(version))
    if '{{STRUCTURED_DATA}}' in html:
        description = re.search(r'<meta name="description" content="(.*?)">', html).group(1)
        html = html.replace('{{STRUCTURED_DATA}}', structured_data(description))
    assert '{{' not in html, f'{name}: a placeholder was left unfilled'
    return csp.stamp(html, TARGETS[name])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default=os.environ.get('NASAQVIA_SITE', str(ROOT.parent / 'nasaqvia-site')))
    ap.add_argument('--version', default=(ROOT / 'build/VERSION').read_text().strip(), help='cache-busting number for the page script')
    a = ap.parse_args()
    for name in TARGETS:
        html = page(name, a.version)
        out = pathlib.Path(a.site) / name
        out.write_text(html, encoding='utf-8')
        print('wrote', out, len(html), 'bytes')


if __name__ == '__main__':
    main()
