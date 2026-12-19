#!/usr/bin/env python3
"""Builds index.html (the home page) into the site folder.

Every visible sentence comes verbatim from content/live-baseline.html (the page that was
live before the redesign): its 59 English/Arabic text pairs are extracted and placed into
the new layout by position, so wording and translations cannot drift. The only texts added
by the redesign are navigation labels, "Menu", "Skip to content", the Telegram label and
the decorative star names.

Usage:  python3 build/build_home.py [--site DIR] [--version N]
"""
import argparse, json, math, os, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import csp  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE = (ROOT / 'content/live-baseline.html').read_text(encoding='utf-8')
# fonts: self-hosted in assets/fonts (audit WEB-05; tools/make_fonts.py)
TELEGRAM = 'https://t.me/nasaqvia?direct'

# ---------- content, verbatim from the original page ----------
_pairs = re.findall(r'<span class="en">(.*?)</span>\s*<span class="ar">(.*?)</span>', LIVE, re.S)
assert len(_pairs) == 59, len(_pairs)
P = [(e.strip(), a.strip()) for e, a in _pairs]
# Texts the owner approved changing (claims register BIZ-02). Each change names the exact text it replaces, so a change
# to the baseline, or a change nobody approved, stops the build instead of slipping through.
APPROVED = json.loads((ROOT / 'content/approved-text-changes.json').read_text(encoding='utf-8'))
for _c in APPROVED['changes']:
    _e, _a = P[_c['pair']]
    assert (' '.join(_e.split()), ' '.join(_a.split())) == (_c['en_before'], _c['ar_before']), ('approved change no longer matches', _c['pair'])
    P[_c['pair']] = (_c['en_after'], _c['ar_after'])


def b(i):
    e, a = P[i]
    return f'<span class="en">{e}</span><span class="ar">{a}</span>'


def _one(pattern, flags=0):
    m = re.search(pattern, LIVE, flags)
    assert m, pattern
    return m.group(1)


TITLE = _one(r'<title>(.*?)</title>')
DESCRIPTION = _one(r'<meta name="description" content="(.*?)">')
# Global positioning (owner, 19/12/2026): Nasaqvia serves real-estate teams in every country, not only the UAE.
GLOBAL_OLD, GLOBAL_NEW = 'real-estate teams in the UAE:', 'real-estate teams worldwide:'
assert DESCRIPTION.count(GLOBAL_OLD) == 1, 'the description changed: review the global wording before building'
DESCRIPTION = DESCRIPTION.replace(GLOBAL_OLD, GLOBAL_NEW)
OG_TITLE = _one(r'<meta property="og:title" content="(.*?)">')
OG_DESCRIPTION = _one(r'<meta property="og:description" content="(.*?)">')
BUBBLE = _one(r'<p dir="rtl" lang="ar">(.*?)</p>')
WA_PATH = _one(r'<path d="(M12\.04 2C6\.58[^"]*)"')
LANG_SCRIPT = _one(r"(<script>\s*\(function\(\)\{\s*var root = document\.documentElement, btn = document\.getElementById\('langBtn'\);.*?</script>)", re.S)
# Audit WEB-11: calling load() after switching the source made browsers ignore preload="none", so an Arabic visitor
# downloaded the whole 5 MB film on arrival. The source and poster still change; load() runs only if the film was playing.
_OLD_SWITCH = "if (v.getAttribute('src') !== src) { v.pause(); v.setAttribute('src', src); v.setAttribute('poster', poster); v.load(); }"
_NEW_SWITCH = ("if (v.getAttribute('src') !== src) { var started = !v.paused || v.currentTime > 0; v.pause(); "
               "v.setAttribute('src', src); v.setAttribute('poster', poster); if (started) v.load(); }")
assert _OLD_SWITCH in LANG_SCRIPT or _NEW_SWITCH in LANG_SCRIPT, 'the language script changed: review WEB-11 before building'
LANG_SCRIPT = LANG_SCRIPT.replace(_OLD_SWITCH, _NEW_SWITCH)
# Audit WEB-13: a link with ?lang=ar opens the home page in Arabic, whatever the visitor's browser says (shared links, ads)
_OLD_PICK = "set(saved === 'ar' ? 'ar' : 'en');"
_NEW_PICK = "var q = (location.search.match(/[?&]lang=(ar|en)/) || [])[1];\n    set(q || (saved === 'ar' ? 'ar' : 'en'));"
assert _OLD_PICK in LANG_SCRIPT or _NEW_PICK in LANG_SCRIPT, 'the language script changed: review WEB-13 before building'
if _NEW_PICK not in LANG_SCRIPT:
    LANG_SCRIPT = LANG_SCRIPT.replace(_OLD_PICK, _NEW_PICK)
# Audit WEB-04: the film's captions follow the film. The track is switched with the source; it is fetched only when the
# visitor turns captions on, and a caption that was showing keeps showing in the new language.
_ARIA = "v.setAttribute('aria-label', lang === 'ar' ? 'فيديو تجريبي لنظام نسقفيا' : 'Nasaqvia demo video');"
_TRACK = ("var tr = v.querySelector('track');\n"
          "        if (tr && tr.getAttribute('srclang') !== lang) { var showing = tr.track && tr.track.mode === 'showing'; "
          "tr.setAttribute('src', 'assets/nasaqvia-demo-' + lang + '-v2.vtt'); tr.setAttribute('srclang', lang); "
          "tr.setAttribute('label', lang === 'ar' ? 'العربية' : 'English'); if (showing && tr.track) tr.track.mode = 'showing'; }")
assert LANG_SCRIPT.count(_ARIA) == 1, 'the language script changed: review WEB-04 before building'
if _TRACK not in LANG_SCRIPT:
    LANG_SCRIPT = LANG_SCRIPT.replace(_ARIA, _ARIA + '\n        ' + _TRACK)
# WhatsApp: the company's number on the WhatsApp Cloud API (+972 59 343 0107) answers by itself (WF-12, 18/12/2026, approved by
# the owner). The baseline script still points at +970, the same digits on the owner's own WhatsApp app.
WA_OLD, WA_NEW = 'https://wa.me/970593430107', 'https://wa.me/972593430107'
assert LANG_SCRIPT.count(WA_OLD) + LANG_SCRIPT.count(WA_NEW) == 1, 'the language script changed: review the WhatsApp link before building'
LANG_SCRIPT = LANG_SCRIPT.replace(WA_OLD, WA_NEW)
assert '<path d="M10 9v46M22 9v46M10 9l32 46M22 9l32 46M42 9v46M54 9v46"/>' in LIVE  # the logo, reused unchanged

LOGO = '''<svg viewBox="0 0 64 64" aria-hidden="true" fill="none" stroke="#d4af37" stroke-width="3.2" stroke-linecap="round">
        <path d="M10 9v46M22 9v46M10 9l32 46M22 9l32 46M42 9v46M54 9v46"/>
        <circle cx="10" cy="9" r="3.6" fill="#f1e4bb" stroke="none"/>
        <circle cx="22" cy="9" r="3.6" fill="#f1e4bb" stroke="none"/>
        <circle cx="42" cy="55" r="3.6" fill="#f1e4bb" stroke="none"/>
        <circle cx="54" cy="55" r="3.6" fill="#f1e4bb" stroke="none"/>
      </svg>'''
MARK = ('<svg viewBox="0 0 64 64" preserveAspectRatio="xMaxYMid meet"><path d="M10 9v46M22 9v46M10 9l32 46M22 9l32 46M42 9v46M54 9v46"/>'
        '<circle cx="10" cy="9" r="3.6"/><circle cx="22" cy="9" r="3.6"/><circle cx="42" cy="55" r="3.6"/><circle cx="54" cy="55" r="3.6"/></svg>')
WA_ICON = f'<path d="{WA_PATH}"/>'
TG_ICON = ('<path d="M21.94 4.3 18.62 19.9c-.25 1.1-.9 1.37-1.83.85l-5.05-3.72-2.44 2.35c-.27.27-.5.5-1.02.5l.36-5.15 9.38-8.47c.41-.36-.09-.57-.63-.2'
           'L5.8 13.35 .82 11.8c-1.08-.34-1.1-1.08.23-1.6L20.5 2.98c.9-.33 1.69.21 1.44 1.32Z"/>')

# navigation: links to the existing sections (new labels, added with the corporate menu)
NAV = [('#watch', 'Watch', 'شاهد'), ('#how', 'Process', 'المسار'), ('#demo', 'Live demo', 'التجربة'),
       ('#principles', 'How we work', 'طريقة عملنا'), ('#agencies', 'Agencies', 'الوكالات')]
STEPS = [(22 + 2 * k, 23 + 2 * k) for k in range(7)]
PRINCIPLES = [(41 + 2 * k, 42 + 2 * k) for k in range(4)]

# the first script in the page: refuse to render inside someone else's frame (clickjacking; a meta CSP
# cannot carry frame-ancestors), then set language and motion before first paint
EARLY = ("(function(){var d=document.documentElement;"
         "if(self!==top&&/(^|\\.)nasaqvia\\.com$/.test(location.hostname)){d.style.display='none';try{top.location.replace(location.href);}catch(e){}}"
         "var s=null;try{s=localStorage.getItem('nasaqvia-lang');}catch(e){}"
         "if(!s&&(navigator.language||'').slice(0,2)==='ar')s='ar';var q=(location.search.match(/[?&]lang=(ar|en)/)||[])[1];if(q)s=q;if(s==='ar'){d.lang='ar';d.dir='rtl';}"
         "var rm=false;try{rm=matchMedia('(prefers-reduced-motion: reduce)').matches;}catch(e){}d.classList.add('js');if(!rm)d.classList.add('motion');"
         # audit WEB-15: if page.js never runs (blocked, failed), show the still object after a moment
         "setTimeout(function(){if(!d.classList.contains('pjs'))d.classList.add('nopjs');},4000);})();")


def astrolabe():
    """The star plate behind the object: an astrolabe face with six stars under their Arabic names,
    joined into one constellation (decorative, aria-hidden)."""
    L = ['<svg class="astro" viewBox="0 0 600 600" aria-hidden="true" focusable="false">',
         '<defs><radialGradient id="nqvSky" cx="50%" cy="46%" r="50%"><stop offset="0" stop-color="#3D5CFF" stop-opacity=".16"/>'
         '<stop offset=".55" stop-color="#3D5CFF" stop-opacity=".05"/><stop offset="1" stop-color="#3D5CFF" stop-opacity="0"/></radialGradient></defs>',
         '<circle cx="300" cy="300" r="298" fill="url(#nqvSky)"/>', '<g class="plate">']
    for r, cls in [(292, 'ln'), (262, 'ln'), (226, 'ln'), (150, 'ln dash')]:
        L.append(f'<circle cx="300" cy="300" r="{r}" class="{cls}"/>')
    circ = 2 * math.pi * 277   # degree scale: 360 fine ticks and 36 major ticks, drawn as dash patterns
    L.append(f'<circle cx="300" cy="300" r="277" class="tick" stroke-dasharray="0.7 {circ / 360 - 0.7:.3f}"/>')
    circ2 = 2 * math.pi * 274
    L.append(f'<circle cx="300" cy="300" r="274" class="tick major" stroke-dasharray="1 {circ2 / 36 - 1:.3f}"/>')
    L.append('<path class="ln dash" d="M8 300H592M300 8V592"/>')
    L.append('<circle cx="300" cy="262" r="188" class="ln dash"/>')
    L.append('</g><g class="rete">')
    spec = [(225, 'النسر الواقع', 4.6), (298, 'الطائر', 3.4), (330, 'الدبران', 4.2), (-2, 'منكب الجوزاء', 3.6), (100, 'الشعرى', 5), (192, 'سهيل', 3.6)]
    stars = [(round(300 + 240 * math.cos(math.radians(a))), round(300 + 240 * math.sin(math.radians(a))), name, r) for a, name, r in spec]
    pts = ' '.join(f'{x},{y}' for x, y, *_ in stars) + f' {stars[0][0]},{stars[0][1]}'
    L.append(f'<polyline class="const" points="{pts}"/>')
    for x, y, name, r in stars:
        L.append(f'<circle class="star" cx="{x}" cy="{y}" r="{r}"/>')
        if r >= 4.2:
            L.append(f'<circle class="halo" cx="{x}" cy="{y}" r="{r + 6}"/>')
        L.append(f'<text x="{x}" y="{y - 16 if y < 300 else y + 26}" text-anchor="middle" class="nm">{name}</text>')
    L.append('</g></svg>')
    return ''.join(L)


def minify_css(css):
    """Light, safe minification for the inlined stylesheet: comments and indentation only."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    lines = [ln.strip() for ln in css.split('\n')]
    return '\n'.join(ln for ln in lines if ln)


def structured_data():
    data = {
        '@context': 'https://schema.org', '@type': 'Organization', 'name': 'Nasaqvia', 'url': 'https://nasaqvia.com/',
        'logo': 'https://nasaqvia.com/assets/apple-touch-icon.png', 'image': 'https://nasaqvia.com/assets/og-image.jpg',
        'description': DESCRIPTION.replace('&#39;', "'").replace('&amp;', '&'), 'email': 'hello@nasaqvia.com',
        'areaServed': 'Worldwide',
        'contactPoint': {'@type': 'ContactPoint', 'contactType': 'sales', 'email': 'hello@nasaqvia.com',
                         'url': 'https://nasaqvia.com/book.html', 'availableLanguage': ['English', 'Arabic']},
    }
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def page(version):
    q = f'?v={version}'
    nav = '\n'.join(f'        <a href="{h}"><span class="en">{e}</span><span class="ar">{a}</span></a>' for h, e, a in NAV)
    steps = '\n'.join(f'''        <li data-step="{n + 1}">
          <span class="node" aria-hidden="true"><span class="num">{n + 1}</span></span>
          <div class="step-body"><h3>{b(t)}</h3><p>{b(d)}</p></div>
        </li>''' for n, (t, d) in enumerate(STEPS))
    principles = '\n'.join(f'''        <div class="prin">
          <h3>{b(t)}</h3>
          <p>{b(d)}</p>
        </div>''' for t, d in PRINCIPLES)
    rows = []
    for dt, dd, kind in [(7, 8, None), (9, None, 'tag'), (11, None, 'aed'), (12, 13, None), (14, 15, None)]:
        val = f'<span class="tag">{b(10)}</span>' if kind == 'tag' else 'AED 1,500,000' if kind == 'aed' else b(dd)
        rows.append(f'            <div class="row"><dt>{b(dt)}</dt><dd>{val}</dd></div>')
    rows = '\n'.join(rows)
    css = minify_css((ROOT / 'build/home.css').read_text(encoding='utf-8'))
    return f'''<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="{DESCRIPTION}">
<meta property="og:title" content="{OG_TITLE}">
<meta property="og:description" content="{OG_DESCRIPTION}">
<meta property="og:url" content="https://nasaqvia.com/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Nasaqvia">
<meta property="og:locale" content="en_US">
<meta property="og:locale:alternate" content="ar_AR">
<meta property="og:image" content="https://nasaqvia.com/assets/og-image.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="https://nasaqvia.com/">
<meta name="theme-color" content="#090c10">
<link rel="icon" href="favicon.ico" sizes="32x32">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link href="assets/fonts/fonts.css" rel="stylesheet">
<script>{EARLY}</script>
<style>
{css}
</style>
<script type="application/ld+json">{structured_data()}</script>
</head>
<body>
<a class="skip" href="#main"><span class="en">Skip to content</span><span class="ar">انتقل إلى المحتوى</span></a>
<header class="top">
  <a class="brand" href="#" aria-label="Nasaqvia home">
      {LOGO}
      <span class="wordmark">NASAQVIA</span>
  </a>
  <nav class="nav" id="siteNav" aria-label="Sections">
{nav}
  </nav>
  <div class="top-actions">
    <button class="lang" type="button" id="langBtn">
      <span class="en" lang="ar">{P[0][0]}</span><span class="ar" lang="en">{P[0][1]}</span>
    </button>
    <a class="btn btn-primary btn-small" href="book.html">
      {b(1)}
    </a>
    <button class="menu-btn" type="button" id="menuBtn" aria-expanded="false" aria-controls="siteNav"><i aria-hidden="true"></i><span class="en">Menu</span><span class="ar">القائمة</span></button>
  </div>
</header>

<main id="main">
  <section class="hero" aria-labelledby="hero-title">
    <div class="hero-text">
      <h1 id="hero-title">
        {b(2)}
      </h1>
      <p class="lede">
        {b(3)}
      </p>
      <div class="cta-row">
        <a class="btn btn-primary" href="#demo">{b(4)}</a>
        <a class="btn btn-secondary" href="book.html">{b(5)}</a>
      </div>
    </div>
    <div class="hero-object" data-nqv-object aria-hidden="true">
      {astrolabe()}
      <div class="obj-still"></div>
    </div>
  </section>

  <section class="ops" aria-label="Example: a customer message turned into a sorted lead">
    <div class="arrange">
      <div class="inbound">
        <small class="msg-label">{b(6)}</small>
        <p dir="rtl" lang="ar">{BUBBLE}</p>
      </div>
      <div class="flow" aria-hidden="true"><i></i><i></i><i></i></div>
      <div class="record">
          <dl>
{rows}
          </dl>
          <div class="done">
            <p>{b(16)}</p>
            <p>{b(17)}</p>
          </div>
      </div>
    </div>
  </section>

  <section id="watch">
    <div class="sec-head">
      <h2>{b(18)}</h2>
      <p class="intro">{b(19)}</p>
    </div>
    <div class="stage">
      <div class="vlang" role="group" aria-label="Video language">
        <button type="button" data-vlang="en" lang="en" aria-pressed="false">English</button>
        <button type="button" data-vlang="ar" lang="ar" aria-pressed="false">العربية</button>
      </div>
      <div class="player">
        <video id="demoVideo" controls playsinline preload="none"
          src="assets/nasaqvia-demo-en-v2.mp4" poster="assets/nasaqvia-demo-en-v2.jpg"
          data-src-en="assets/nasaqvia-demo-en-v2.mp4" data-poster-en="assets/nasaqvia-demo-en-v2.jpg"
          data-src-ar="assets/nasaqvia-demo-ar-v2.mp4" data-poster-ar="assets/nasaqvia-demo-ar-v2.jpg"
          aria-label="Nasaqvia demo video">
          <track kind="captions" src="assets/nasaqvia-demo-en-v2.vtt" srclang="en" label="English">
          <a href="assets/nasaqvia-demo-en-v2.mp4">Download the demo video</a>
        </video>
      </div>
    </div>
  </section>

  <section id="how">
    <div class="sec-head">
      <h2>{b(20)}</h2>
      <p class="intro">{b(21)}</p>
    </div>
    <ol class="pipeline" id="pipeline" data-diagram>
{steps}
    </ol>
  </section>

  <section id="demo">
    <div class="demo">
      <div class="demo-copy">
        <h2>{b(36)}</h2>
        <p class="intro">{b(37)}</p>
      </div>
      <div class="launch">
        <a class="btn btn-primary btn-large" href="https://nasaqvia.app.n8n.cloud/form/lead-intake" target="_blank" rel="noopener">{b(38)}</a>
        <p class="note">{b(39)}</p>
      </div>
    </div>
  </section>

  <section id="principles">
    <div class="sec-head">
      <h2>{b(40)}</h2>
    </div>
    <div class="principles">
{principles}
    </div>
  </section>

  <section id="agencies">
    <div class="agencies">
      <div>
        <h2>{b(49)}</h2>
        <p class="intro">{b(50)}</p>
      </div>
      <a class="btn btn-secondary" href="mailto:hello@nasaqvia.com?subject=n8n%20build%20for%20our%20agency">{b(51)}</a>
    </div>
  </section>

  <section class="closing">
    <div class="closing-mark" aria-hidden="true">{MARK}</div>
    <h2>{b(52)}</h2>
    <p class="intro">{b(53)}</p>
    <div class="cta-row">
      <a class="btn btn-primary" href="book.html">{b(54)}</a>
      <a class="btn btn-secondary js-wa" href="https://wa.me/972593430107" target="_blank" rel="noopener"><svg class="wa" viewBox="0 0 24 24" aria-hidden="true">{WA_ICON}</svg>{b(55)}</a>
      <a class="btn btn-secondary" href="mailto:hello@nasaqvia.com">hello@nasaqvia.com</a>
    </div>
  </section>
</main>

<footer class="foot">
  <div class="foot-grid">
    <div class="foot-brand">
      {LOGO}
      <span class="tagline">{b(56)}</span>
    </div>
    <div class="foot-links">
      <a class="wa-link" href="privacy.html">{b(57)}</a>
      <a class="mail" href="mailto:hello@nasaqvia.com">hello@nasaqvia.com</a>
      <a class="wa-link js-wa" href="https://wa.me/972593430107" target="_blank" rel="noopener" dir="ltr">WhatsApp +972 59 343 0107</a>
    </div>
    <span class="copy">© <span id="yr">2026</span> Nasaqvia</span>
  </div>
</footer>

<aside class="floats">
<a class="tg-float" href="{TELEGRAM}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true">{TG_ICON}</svg><span class="wa-label"><span class="en">Chat on Telegram</span><span class="ar">تواصل معنا على تيليغرام</span></span></a>
<a class="wa-float js-wa" href="https://wa.me/972593430107" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true">{WA_ICON}</svg><span class="wa-label">{b(58)}</span></a>
</aside>

{LANG_SCRIPT}
<script src="assets/sovereign/page.js{q}" defer></script>
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default=os.environ.get('NASAQVIA_SITE', str(ROOT.parent / 'nasaqvia-site')))
    ap.add_argument('--version', default=(ROOT / 'build/VERSION').read_text().strip(), help='cache-busting number for the scripts')
    a = ap.parse_args()
    html = csp.stamp(page(a.version))
    out = pathlib.Path(a.site) / 'index.html'
    out.write_text(html, encoding='utf-8')
    print('wrote', out, len(html), 'bytes')


if __name__ == '__main__':
    main()
