#!/usr/bin/env python3
"""Builds the home page (index.html) and the booking page (book.html) into the site folder.

Since 20/12/2026 both pages are the "agents build" design the owner approved in chat: a page that cursor-shaped agents
draw from grey boxes on arrival, with the giant gold word, the eight-pointed star behind the seven steps, and motion that
follows the visitor. The pages are kept here as finished templates (build/pages/), written by hand and reviewed as a whole,
so every word on them is the approved wording. This script only fills in the cache-busting version and the structured
data, then stamps the content security policy (build/csp.py) so every inline block runs under its hash.

Audit WEB-13: each page is also written as a real Arabic document under ar/ (ar/index.html, ar/book.html): the same
template with <html lang="ar" dir="rtl">, Arabic title, description and sharing tags (taken from the pages' own approved
Arabic sentences), its own canonical address, hreflang links both ways, and every relative address one level up. The
visible content is identical; site.js reads data-root="../" to find the assets and to send the language button to the
English page.

The page logic is assets/site/site.js on main (one file for both pages). The earlier generator, which placed the 59 text
pairs of the first site into the previous design, is in this branch's history (before 20/12/2026).

Usage:  python3 build/build_home.py [--site DIR] [--version N]
"""
import argparse, base64, hashlib, json, os, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import csp  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGES = ROOT / 'build/pages'
TARGETS = {'index.html': None, 'book.html': csp.FRAMES['book.html']}

SITE_URL = 'https://nasaqvia.com/'
URLS = {'index.html': ('', 'ar/'), 'book.html': ('book.html', 'ar/book.html')}   # English and Arabic address of each page
# The Arabic documents' head texts, each taken from Arabic the owner approved: the page titles site.js already sets,
# and sentences on the pages themselves (the home lede, the footer line, the booking heading and lede).
AR_HEAD = {
    'index.html': {
        'title': 'نسقفيا — أنظمة ذكاء اصطناعي لفرق العقارات',
        'description': 'كل استفسار عقاري، يُرَدّ عليه ويُرتَّب في أقل من دقيقة. يقرأه الذكاء الاصطناعي، ويرد على العميل بلغته، '
                       'وينبّه الوكيل المناسب، ويتابع حتى يحجز موعد المعاينة.',
        'og:title': 'نسقفيا — ذكاء في كل خطوة',
        'og:description': 'أنظمة ذكاء اصطناعي لفرق العقارات: كل استفسار عقاري، يُرَدّ عليه ويُرتَّب في أقل من دقيقة.',
    },
    'book.html': {
        'title': 'احجز استشارة مجانية — نسقفيا',
        'description': 'استشارتك المجانية مع نسقفيا، 30 دقيقة. نراجع معًا كيف تصل الاستفسارات إلى فريقك اليوم، وكم تتأخر في '
                       'الرد، وما الذي يجب أن يفعله أول مسار لك.',
        'og:title': 'استشارتك المجانية، 30 دقيقة — نسقفيا',
        'og:description': 'نراجع معًا كيف تصل الاستفسارات إلى فريقك اليوم، وما الذي يجب أن يفعله أول مسار لك.',
    },
}
PAGE_LINKS = {'', 'index.html', 'book.html'}   # pages that have an Arabic document: their links stay inside ar/


def alternates(name):
    """hreflang links, the same on both documents of a page."""
    en, ar = (SITE_URL + u for u in URLS[name])
    return (f'<link rel="alternate" hreflang="en" href="{en}">\n<link rel="alternate" hreflang="ar" href="{ar}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{en}">\n')


def _swap(html, pattern, value):
    """Replace the one value captured by pattern (a regex with one group) and check it was there exactly once."""
    found = re.findall(pattern, html)
    assert len(found) == 1, f'{pattern}: found {len(found)}'
    m = re.search(pattern, html)
    return html[:m.start(1)] + value + html[m.end(1):]


def _local(ref):
    """Where a relative address of an English page points from ar/."""
    if re.match(r'(https?:|mailto:|tel:|data:|#)', ref):
        return ref
    path = re.split(r'[?#]', ref)[0]
    if ref.startswith('/'):   # the site's own pages, addressed from the root
        assert path.lstrip('/') in PAGE_LINKS, f'unexpected root address {ref}'
        return './' + ref[1:]
    if path in PAGE_LINKS:
        return ref
    if path == 'privacy.html':
        assert ref == 'privacy.html', ref
        return '../privacy.html?lang=ar'
    return '../' + ref


def arabic(html, name):
    """The Arabic document of an English page (audit WEB-13). Fails loudly if the page has anything it does not expect."""
    head = AR_HEAD[name]
    assert html.count('<html lang="en" dir="ltr">') == 1, name
    html = html.replace('<html lang="en" dir="ltr">', '<html lang="ar" dir="rtl" data-root="../">')
    html = _swap(html, r'<title>([^<]*)</title>', head['title'])
    for key in ('description',):
        html = _swap(html, r'<meta name="' + key + r'" content="([^"]*)">', head[key])
    for key in ('og:title', 'og:description'):
        html = _swap(html, r'<meta property="' + key + r'" content="([^"]*)">', head[key])
    url = SITE_URL + URLS[name][1]
    html = _swap(html, r'<meta property="og:url" content="([^"]*)">', url)
    html = _swap(html, r'<link rel="canonical" href="([^"]*)">', url)
    html = _swap(html, r'<meta property="og:locale" content="(en_US)">', 'ar_AR')
    html = _swap(html, r'<meta property="og:locale:alternate" content="(ar_AR)">', 'en_US')
    if name == 'book.html':   # the calendar frame opens in Arabic straight away, not English then Arabic
        html = _swap(html, r'<iframe id="sched"[^>]*\ssrc="https://calendar\.google\.com/[^"]*&amp;hl=(en)"', 'ar')
    # every relative address one level up; links to pages that have an Arabic document stay in ar/
    html = re.sub(r'(\s(?:href|src|poster)=")([^"]*)(")', lambda m: m.group(1) + _local(m.group(2)) + m.group(3), html)
    html = re.sub(r'url\((?![#\'"])([^)]*)\)', lambda m: 'url(' + _local(m.group(1)) + ')', html)
    html = html.replace("'assets/", "'../assets/")
    left = re.findall(r'(?:="|url\(|\')(?:assets/|favicon\.)', html) + re.findall(r'\s(?:href|src)="/', html)
    assert not left, f'{name}: addresses left pointing inside ar/: {left[:5]}'
    return html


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


def sri(site):
    """Audit WEB-12: Subresource Integrity for the page script. The browser refuses assets/site/site.js unless its bytes
    match the hash in the page, so a changed or half-deployed script can never run; CI rebuilds the pages, so a script
    edited without a rebuild fails the site check."""
    data = (pathlib.Path(site) / 'assets/site/site.js').read_bytes()
    return 'sha384-' + base64.b64encode(hashlib.sha384(data).digest()).decode()


def page(name, version, site, lang='en'):
    html = (PAGES / name).read_text(encoding='utf-8')
    canonical = re.search(r'<link rel="canonical" href="[^"]*">\n', html).group(0)
    html = html.replace(canonical, canonical + alternates(name))
    if lang == 'ar':
        html = arabic(html, name)
    assert html.count('{{VERSION}}') == 1, f'{name}: the page script must be loaded once, with the version'
    assert html.count('{{SITE_JS_SRI}}') == 1, f'{name}: the page script must carry its integrity hash'
    html = html.replace('{{VERSION}}', str(version)).replace('{{SITE_JS_SRI}}', sri(site))
    if '{{STRUCTURED_DATA}}' in html:
        description = re.search(r'<meta name="description" content="(.*?)">', html).group(1)
        html = html.replace('{{STRUCTURED_DATA}}', structured_data(description))
    assert '{{' not in html, f'{name}: a placeholder was left unfilled'
    return csp.stamp(html, TARGETS[name])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default=os.environ.get('NASAQVIA_SITE', str(ROOT.parent / 'nasaqvia-site')))
    ap.add_argument('--version', default=None, help='cache-busting value for the page script (default: from its content)')
    a = ap.parse_args()
    # The address of the page script changes whenever its bytes do, so a browser never pairs a cached old copy with
    # the new integrity hash (which would block the script).
    a.version = a.version or hashlib.sha256((pathlib.Path(a.site) / 'assets/site/site.js').read_bytes()).hexdigest()[:10]
    for name in TARGETS:
        for lang, rel in zip(('en', 'ar'), ('', 'ar/')):
            html = page(name, a.version, a.site, lang)
            out = pathlib.Path(a.site) / rel / name
            out.parent.mkdir(exist_ok=True)
            out.write_text(html, encoding='utf-8')
            print('wrote', out, len(html), 'bytes')


if __name__ == '__main__':
    main()
