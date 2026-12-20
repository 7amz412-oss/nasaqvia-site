"""Static checks on the deployable files: nothing here needs a browser."""
import base64, datetime, hashlib, json, pathlib, re, shutil, subprocess, sys, tempfile

import pytest

import csp

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAGES = ['index.html', 'book.html', 'privacy.html', '404.html', 'ar/index.html', 'ar/book.html']
INDEXABLE = {'index.html': 'https://nasaqvia.com/', 'book.html': 'https://nasaqvia.com/book.html', 'privacy.html': 'https://nasaqvia.com/privacy.html',
             'ar/index.html': 'https://nasaqvia.com/ar/', 'ar/book.html': 'https://nasaqvia.com/ar/book.html'}
ARABIC = {'ar/index.html': 'index.html', 'ar/book.html': 'book.html'}   # audit WEB-13: Arabic document -> its English page
TEXT_EXT = {'.html', '.js', '.css', '.txt', '.xml', '.svg', '.md', '.json', ''}
EXTERNAL_HOSTS = {  # every host the site may link to or load from
    'nasaqvia.com', 'wa.me', 't.me', 'nasaqvia.app.n8n.cloud', 'calendar.google.com',
    'schema.org', 'www.w3.org', 'www.sitemaps.org',  # the last three are namespace identifiers, never requested
}
SECRET_PATTERNS = {
    'Telegram bot token': r'\b\d{8,10}:[A-Za-z0-9_-]{35}\b',
    'Google API key': r'AIza[0-9A-Za-z_-]{35}',
    'Meta access token': r'EAA[A-Za-z0-9]{60,}',
    'Google OAuth token': r'ya29\.[A-Za-z0-9_-]{20,}',
    'Anthropic key': r'sk-ant-[A-Za-z0-9_-]{20,}',
    'OpenAI key': r'\bsk-[A-Za-z0-9]{32,}\b',
    'GitHub token': r'\bgh[pousr]_[A-Za-z0-9]{30,}\b',
    'private key': r'BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY',
    'n8n API key / JWT': r'\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}',
    'credential assignment': r'(?i)\b(api[_-]?key|secret|passwd|password|access[_-]?token)\b\s*[:=]\s*["\'][^"\']{8,}["\']',
}


def site_files(site):
    return [f for f in site.rglob('*') if f.is_file() and '.git' not in f.parts[len(site.parts):len(site.parts) + 1]]


def html(site, name):
    return (site / name).read_text(encoding='utf-8')


def tags(text, tag):
    return re.findall(rf'<{tag}\b[^>]*>', text)


# ---------- secrets ----------
def test_no_secrets_in_any_file(site):
    found = []
    for f in site_files(site):
        if f.suffix.lower() not in TEXT_EXT:
            continue
        text = f.read_text(encoding='utf-8', errors='ignore')
        for name, pat in SECRET_PATTERNS.items():
            for m in re.finditer(pat, text):
                found.append(f'{f.relative_to(site)}: {name}: {m.group(0)[:16]}…')
    assert not found, found


def test_no_secrets_in_git_history(site):
    """Every version of every file that was ever committed on any branch."""
    if not (site / '.git').exists():
        pytest.skip('not a git checkout')
    log = subprocess.run(['git', 'log', '--all', '-p', '--no-color'], cwd=site, capture_output=True, text=True, errors='ignore').stdout
    added = '\n'.join(ln[1:] for ln in log.split('\n') if ln.startswith('+') and not ln.startswith('+++'))
    found = [name for name, pat in SECRET_PATTERNS.items() if re.search(pat, added)]
    assert not found, found


def test_only_expected_file_types_are_published(site):
    allowed = {'.html', '.js', '.css', '.txt', '.xml', '.svg', '.ico', '.png', '.jpg', '.webp', '.mp4', '.vtt', '.woff2', '.md', ''}
    # the site-check workflow lives on main so that GitHub runs it; it holds no secret and the repository is public anyway
    odd = [str(f.relative_to(site)) for f in site_files(site) if f.suffix.lower() not in allowed
           and not (f.suffix.lower() == '.yml' and f.relative_to(site).parts[:2] == ('.github', 'workflows'))]
    assert not odd, odd
    names = {f.name for f in site_files(site)}
    assert not names & {'.env', 'config.json', 'credentials.json', 'id_rsa', '.npmrc'}


# ---------- content security policy ----------
def test_csp_is_current_on_every_page(site):
    for name, frame in csp.PAGES.items():
        text = html(site, name)
        assert csp.stamp(text, frame) == text, f'{name}: run python3 build/csp.py'


@pytest.mark.parametrize('name', PAGES)
def test_csp_is_strict(site, name):
    text = html(site, name)
    head = text[:text.index('</head>')]
    m = re.search(r'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="([^"]*)">', head)
    assert m, 'the policy must be the first tag after the charset, before any script or style'
    policy = dict(p.strip().split(' ', 1) if ' ' in p.strip() else (p.strip(), '') for p in m.group(1).split(';'))
    assert policy['default-src'] == "'none'"
    assert policy['base-uri'] == "'none'" and policy['form-action'] == "'none'"
    for directive, value in policy.items():
        assert "'unsafe-inline'" not in value and "'unsafe-eval'" not in value and '*' not in value, (directive, value)
        assert 'http:' not in value and 'data:' not in value, (directive, value)
    assert policy['script-src'].startswith("'self'")
    assert policy.get('frame-src') == ('https://calendar.google.com' if name.split('/')[-1] == 'book.html' else None)
    scripts, styles = csp.inline_blocks(text)
    assert len(re.findall("'sha256-", policy['script-src'])) == len(scripts)
    assert len(re.findall("'sha256-", policy['style-src'])) == len(styles)


@pytest.mark.parametrize('name', PAGES)
def test_no_inline_handlers_styles_or_script_urls(site, name):
    """The policy would block these silently, so they must not exist in the markup."""
    body = re.sub(r'<script\b.*?</script>|<style\b.*?</style>', '', html(site, name), flags=re.S)
    for tag in re.findall(r'<[a-zA-Z][^>]*>', body):
        assert not re.search(r'\son[a-z]+\s*=', tag), tag
        assert not re.search(r'\sstyle\s*=', tag), tag
        assert 'javascript:' not in tag.lower(), tag


@pytest.mark.parametrize('name', PAGES)
def test_frame_guard_is_the_first_script(site, name):
    text = html(site, name)
    first = re.search(r'<script\b[^>]*>(.*?)</script>', text, re.S)
    assert first and 'self!==top' in first.group(1) and 'nasaqvia' in first.group(1)
    assert text.index(first.group(0)) < text.index('</head>')
    assert '<meta name="referrer" content="strict-origin-when-cross-origin">' in text


# Audit WEB-12: the policy trusts every file on the site ('self'), so the scripts each page may run are pinned here.
SCRIPTS = {  # page: (inline scripts that execute, external scripts)
    'index.html': (1, ['assets/site/site.js']),
    'book.html': (1, ['assets/site/site.js']),
    'privacy.html': (2, []),
    '404.html': (2, []),
    'ar/index.html': (1, ['../assets/site/site.js']),
    'ar/book.html': (1, ['../assets/site/site.js']),
}


def test_every_html_file_is_a_known_page(site):
    """A new page must be added to the pinned lists (and is then stamped and checked like the others)."""
    found = sorted(str(f.relative_to(site)) for f in site.rglob('*.html') if '.git' not in f.parts)
    assert found == sorted(PAGES) == sorted(SCRIPTS)


@pytest.mark.parametrize('name', PAGES)
def test_each_page_runs_only_its_pinned_scripts(site, name):
    text = html(site, name)
    inline, external = SCRIPTS[name]
    assert len(csp.inline_blocks(text)[0]) == inline
    srcs = re.findall(r'<script\b[^>]*\ssrc="([^"]+)"[^>]*>', text)
    assert [s.split('?')[0] for s in srcs] == external
    digest = 'sha384-' + base64.b64encode(hashlib.sha384((site / 'assets/site/site.js').read_bytes()).digest()).decode()
    for tag in re.findall(r'<script\b[^>]*\ssrc="[^"]+"[^>]*>', text):
        assert re.search(r'\sintegrity="([^"]+)"', tag).group(1) == digest, 'stale or missing integrity hash on ' + tag
    # dynamic script loading would bypass the pinned list
    own = text + (site / 'assets/site/site.js').read_text(encoding='utf-8') if external else text
    assert "createElement('script')" not in own and 'createElement("script")' not in own


def test_scripts_do_not_use_eval_or_html_sinks(site):
    own = (site / 'assets/sovereign/page.js').read_text(encoding='utf-8') + (site / 'assets/site/site.js').read_text(encoding='utf-8')
    for name in PAGES:
        own += '\n'.join(csp.inline_blocks(html(site, name))[0])
    for sink in ['eval(', 'new Function', 'innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'setTimeout("', "setTimeout('"]:
        assert sink not in own, sink
    for bundle in ['object.js', 'lenis.js']:
        text = (site / 'assets/sovereign' / bundle).read_text(encoding='utf-8')
        assert 'eval(' not in text and 'new Function(' not in text, bundle


# ---------- links and references ----------
@pytest.mark.parametrize('name', PAGES)
def test_new_tab_links_cannot_reach_the_opener(site, name):
    for a in tags(html(site, name), 'a'):
        if 'target="_blank"' in a:
            assert re.search(r'rel="[^"]*noopener', a), a


@pytest.mark.parametrize('name', PAGES)
def test_local_references_exist(site, name):
    text = html(site, name)
    refs = set(re.findall(r'(?:href|src|poster|data-src-[a-z]+|data-poster-[a-z]+)="([^"#][^"]*)"', text))
    refs |= set(re.findall(r'url\(([^)]+)\)', text))
    missing = []
    for r in refs:
        r = r.strip('\'"')
        if re.match(r'(https?:|mailto:|tel:|data:|#)', r):
            continue
        path = r.split('?')[0].split('#')[0]
        base = site if path.startswith('/') else (site / name).parent   # relative to the page's own folder
        target = (base / path.lstrip('/')).resolve()
        if target.is_dir():
            target = target / 'index.html'
        if not target.exists() or site.resolve() not in target.parents:
            missing.append(r)
    assert not missing, missing


def test_stylesheet_references_exist(site):
    css_file = site / 'assets/sovereign/pages.css'
    for r in re.findall(r'url\(([^)]+)\)', css_file.read_text(encoding='utf-8')):
        r = r.strip('\'"')
        if not r.startswith('data:'):
            assert (css_file.parent / r).resolve().exists(), r


@pytest.mark.parametrize('name', PAGES)
def test_in_page_anchors_resolve(site, name):
    text = html(site, name)
    ids = set(re.findall(r'\sid="([^"]+)"', text))
    for target in re.findall(r'href="#([^"]+)"', text):
        assert target in ids, target
    assert len(ids) == len(re.findall(r'\sid="([^"]+)"', text)), 'duplicate id'


def test_external_hosts_are_the_known_ones(site):
    seen = set()
    for f in [site / n for n in PAGES] + [site / 'assets/site/site.js', site / 'assets/sovereign/page.js', site / 'assets/sovereign/pages.css', site / 'robots.txt', site / 'sitemap.xml']:
        seen |= set(re.findall(r'https?://([A-Za-z0-9.-]+)', f.read_text(encoding='utf-8')))
    assert seen <= EXTERNAL_HOSTS, seen - EXTERNAL_HOSTS
    for name in PAGES:
        assert 'http://' not in re.sub(r'xmlns="http://www\.w3\.org/[^"]*"', '', html(site, name)), f'{name}: insecure URL'


def test_contact_links_are_consistent(site):
    for name in PAGES:
        text = html(site, name)
        assert set(re.findall(r'href="(https://wa\.me/[^"?]*)', text)) <= {'https://wa.me/972593430107'}
        assert set(re.findall(r'href="(https://t\.me/[^"]*)"', text)) == {'https://t.me/nasaqvia?direct'}
        assert set(re.findall(r'href="mailto:([^"?]+)', text)) <= {'hello@nasaqvia.com'}
    assert 'href="https://nasaqvia.app.n8n.cloud/form/lead-intake" target="_blank" rel="noopener"' in html(site, 'index.html')


# ---------- search engines and sharing ----------
def test_search_and_sharing_metadata(site):
    for name, url in INDEXABLE.items():
        text = html(site, name)
        assert re.search(r'<title>[^<]{10,70}</title>', text), name
        assert re.search(r'<meta name="description" content="[^"]{50,220}">', text), name
        assert f'<link rel="canonical" href="{url}">' in text, name
        assert 'name="robots" content="noindex"' not in text, name
        assert '<meta property="og:image" content="https://nasaqvia.com/assets/og-image.jpg">' in text, name
        assert '<meta name="twitter:card" content="summary_large_image">' in text, name
    assert 'name="robots" content="noindex"' in html(site, '404.html')
    sitemap = (site / 'sitemap.xml').read_text()
    assert sorted(re.findall(r'<loc>(.*?)</loc>', sitemap)) == sorted(INDEXABLE.values())
    assert 'Sitemap: https://nasaqvia.com/sitemap.xml' in (site / 'robots.txt').read_text()
    assert (site / 'CNAME').read_text().strip() == 'nasaqvia.com'


@pytest.mark.parametrize('ar,en', ARABIC.items())
def test_arabic_documents_are_real_and_linked_both_ways(site, ar, en):
    """Audit WEB-13: /ar/ and /ar/book.html are Arabic documents (language, title, description, sharing tags, canonical)
    with the same visible content as their English page, and both documents name each other with hreflang."""
    a, e = html(site, ar), html(site, en)
    assert a.startswith('<!DOCTYPE html>\n<html lang="ar" dir="rtl" data-root="../">') and '<html lang="en" dir="ltr">' in e
    arabic = re.compile(r'[\u0600-\u06FF]')
    for pattern in (r'<title>([^<]*)</title>', r'<meta name="description" content="([^"]*)">',
                    r'<meta property="og:title" content="([^"]*)">', r'<meta property="og:description" content="([^"]*)">'):
        ar_text, en_text = re.search(pattern, a).group(1), re.search(pattern, e).group(1)
        assert arabic.search(ar_text) and not arabic.search(en_text) and ar_text != en_text, pattern
    assert '<meta property="og:locale" content="ar_AR">\n<meta property="og:locale:alternate" content="en_US">' in a
    assert '<meta property="og:locale" content="en_US">\n<meta property="og:locale:alternate" content="ar_AR">' in e
    assert f'<meta property="og:url" content="{INDEXABLE[ar]}">' in a and f'<meta property="og:url" content="{INDEXABLE[en]}">' in e
    links = (f'<link rel="alternate" hreflang="en" href="{INDEXABLE[en]}">\n<link rel="alternate" hreflang="ar" href="{INDEXABLE[ar]}">\n'
             f'<link rel="alternate" hreflang="x-default" href="{INDEXABLE[en]}">\n')
    assert a.count('hreflang=') == e.count('hreflang=') == 3 and links in a and links in e
    # the same visible page: the bodies match once the addresses are set aside
    body = lambda t: re.sub(r'\s(?:href|src|poster)="[^"]*"', '', t[t.index('<body'):])
    assert body(a) == body(e)
    # inside ar/, the booking and home links stay Arabic; the privacy page opens in Arabic; assets come from one level up
    hrefs = set(re.findall(r'<a\b[^>]*\shref="([^"]+)"', a))
    assert {h for h in hrefs if 'book.html' in h} <= {'book.html'}
    assert {h for h in hrefs if 'privacy' in h} == {'../privacy.html?lang=ar'}
    assert not [h for h in hrefs if h.startswith('/')], 'no link leaves ar/ for the English root'
    assert not re.findall(r'(?:="|url\(|\')assets/', a)


def test_structured_data_is_valid_and_truthful(site):
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html(site, 'index.html'), re.S)
    data = json.loads(m.group(1))
    assert data['@type'] == 'Organization' and data['name'] == 'Nasaqvia' and data['url'] == 'https://nasaqvia.com/'
    assert data['email'] == 'hello@nasaqvia.com'
    assert not {'aggregateRating', 'review', 'address', 'telephone'} & set(data), 'only facts that are on the site'
    assert data['areaServed'] == 'Worldwide' and 'UAE' not in data['description']  # global positioning, 19/12/2026


def test_positioning_is_global(site):
    """19/12/2026, owner: Nasaqvia serves every country. No page limits the service to one country. (The demo card and film
    still show one example buyer in Dubai Marina: an example, not a limit.)"""
    for name in PAGES:
        text = html(site, name)
        for word in ('in the UAE', 'United Arab Emirates', 'في الإمارات'):
            assert word not in text, (name, word)
    assert 'real-estate teams worldwide' in html(site, 'index.html') and 'لفرق العقارات حول العالم' in html(site, 'index.html')


def test_images_and_icons(site):
    from PIL import Image
    assert Image.open(site / 'assets/og-image.jpg').size == (1200, 630)
    assert Image.open(site / 'assets/apple-touch-icon.png').size == (180, 180)
    assert {(16, 16), (32, 32), (48, 48)} <= set(Image.open(site / 'favicon.ico').info['sizes'])
    still = Image.open(site / 'assets/object-still.webp')
    assert still.mode == 'RGBA' and still.getpixel((2, 2))[3] == 0, 'the still must have a transparent background'


def test_security_txt(site):
    for path in ['.well-known/security.txt', 'security.txt']:
        text = (site / path).read_text()
        assert 'Contact: mailto:hello@nasaqvia.com' in text
        expires = datetime.datetime.fromisoformat(re.search(r'Expires: (\S+)', text).group(1).replace('Z', '+00:00'))
        now = datetime.datetime.now(datetime.timezone.utc)
        assert now + datetime.timedelta(days=30) < expires <= now + datetime.timedelta(days=366), 'renew security.txt'
    assert (site / '.nojekyll').exists(), 'GitHub Pages must serve files as they are (and the .well-known folder)'


def test_no_stale_or_preview_pages(site):
    pages = sorted(f.relative_to(site).as_posix() for f in site.rglob('*.html') if '.git' not in f.parts)
    assert pages == sorted(PAGES), pages


# ---------- size budgets ----------
# 20/12/2026: the home and booking pages carry their whole stylesheet, their fonts' @font-face rules and the giant word as
# inline SVG, so the first screen paints from one request (about 24 KB and 19 KB over the wire, gzip).
@pytest.mark.parametrize('path,limit_kb', [
    ('index.html', 110), ('book.html', 90), ('privacy.html', 30), ('404.html', 12), ('assets/site/site.js', 32),
    ('assets/sovereign/page.js', 24), ('assets/sovereign/pages.css', 16), ('assets/sovereign/lenis.js', 30),
    ('assets/sovereign/object.js', 600), ('assets/object-still.webp', 60), ('assets/og-image.jpg', 140),
    ('assets/nasaqvia-demo-en-v2.jpg', 80), ('assets/nasaqvia-demo-ar-v2.jpg', 80),
])
def test_size_budget(site, path, limit_kb):
    assert (site / path).stat().st_size <= limit_kb * 1024, f'{path}: {(site / path).stat().st_size / 1024:.1f} KB'


# ---------- syntax ----------
def test_scripts_parse(site):
    node = shutil.which('node')
    if not node:
        pytest.skip('node not installed')
    with tempfile.TemporaryDirectory() as tmp:
        files = [site / 'assets/site/site.js', site / 'assets/sovereign/page.js', site / 'assets/sovereign/object.js', site / 'assets/sovereign/lenis.js']
        for name in PAGES:
            for i, body in enumerate(csp.inline_blocks(html(site, name))[0]):
                f = pathlib.Path(tmp) / f"{name.replace('/', '_')}.{i}.js"
                f.write_text(body, encoding='utf-8')
                files.append(f)
        for f in files:
            r = subprocess.run([node, '--check', str(f)], capture_output=True, text=True)
            assert r.returncode == 0, (f.name, r.stderr[:300])


def test_html_validates(site):
    binary = ROOT / 'node_modules/.bin/html-validate'
    if not binary.exists():
        pytest.skip('html-validate not installed (npm install)')
    r = subprocess.run([str(binary), '--config', str(ROOT / 'tests/htmlvalidate.json')] + [str(site / n) for n in PAGES], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-1500:]


def test_bundles_carry_their_licence_notices(site):
    """Audit WEB-21: the MIT notices of three.js and Lenis travel with the published code."""
    obj = (site / 'assets/sovereign/object.js').read_text(); lenis = (site / 'assets/sovereign/lenis.js').read_text()
    assert 'Three.js Authors' in obj and 'SPDX-License-Identifier: MIT' in obj
    assert lenis.startswith('/*! Lenis') and 'MIT License' in lenis


def test_policy_stamper_edge_cases():
    """Audit WEB-23: upper-case tags are hashed, data-src does not make a script external, data blocks are skipped."""
    import csp
    scripts, styles = csp.inline_blocks('<SCRIPT data-src="x">a()</SCRIPT><script src="y"></script><Style>b{}</STYLE>'
                                        '<script type="application/ld+json">{}</script>')
    assert scripts == ['a()'] and styles == ['b{}']
    assert set(csp.PAGES) >= {'index.html', 'book.html', 'privacy.html', '404.html'} and csp.PAGES['book.html']
