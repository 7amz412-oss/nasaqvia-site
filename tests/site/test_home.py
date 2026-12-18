"""End-to-end behaviour of the home page in a real browser (Chromium), both languages."""
import datetime

import pytest
from conftest import ALLOWED_HOSTS, VIEWPORTS

CLEAN = {'errors': [], 'console': [], 'csp': []}
STATE = """() => ({lang: document.documentElement.lang, dir: document.documentElement.dir, title: document.title,
  video: document.getElementById('demoVideo').getAttribute('src'), poster: document.getElementById('demoVideo').getAttribute('poster'),
  wa: [...new Set([...document.querySelectorAll('.js-wa')].map(a => decodeURIComponent(a.href)))],
  pressed: [...document.querySelectorAll('[data-vlang]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.vlang)})"""


def top_of(s, sel):
    return s.page.evaluate(f"Math.round(document.querySelector('{sel}').getBoundingClientRect().top)")


# ---------- language ----------
def test_language_switch_round_trip(open_page):
    s = open_page(gl=False)
    en = s.page.evaluate(STATE)
    assert en == {'lang': 'en', 'dir': 'ltr', 'title': 'Nasaqvia — AI lead systems for real-estate teams',
                  'video': 'assets/nasaqvia-demo-en-v2.mp4', 'poster': 'assets/nasaqvia-demo-en-v2.jpg',
                  'wa': ["https://wa.me/972593430107?text=Hi Nasaqvia, I'd like to know more about your lead system."], 'pressed': ['en']}
    s.page.click('#langBtn')
    ar = s.page.evaluate(STATE)
    assert ar['lang'] == 'ar' and ar['dir'] == 'rtl' and ar['title'].startswith('نسقفيا')
    assert ar['video'] == 'assets/nasaqvia-demo-ar-v2.mp4' and ar['poster'] == 'assets/nasaqvia-demo-ar-v2.jpg'
    assert ar['wa'] == ['https://wa.me/972593430107?text=مرحبًا نسقفيا، أريد معرفة المزيد عن نظام إدارة العملاء.'] and ar['pressed'] == ['ar']
    assert s.page.evaluate("localStorage.getItem('nasaqvia-lang')") == 'ar'
    hidden = s.page.evaluate("[...document.querySelectorAll('.en')].filter(e => getComputedStyle(e).display !== 'none').length")
    assert hidden == 0, 'no English text may show in Arabic mode'
    s.page.click('#langBtn')
    assert s.page.evaluate(STATE) == en
    assert s.clean() == CLEAN


def test_language_choice_is_remembered_across_pages(open_page, base):
    s = open_page(lang=None, gl=False)
    s.page.click('#langBtn')
    for path in ['book.html', 'privacy.html', 'index.html']:
        s.page.goto(base + path)
        assert s.page.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['ar', 'rtl'], path


def test_browser_language_picks_arabic_on_first_visit(open_page):
    s = open_page(lang=None, gl=False, locale='ar-AE')
    assert s.page.evaluate('document.documentElement.lang') == 'ar'


def test_video_language_buttons_switch_the_film(open_page):
    s = open_page(gl=False)
    s.page.click('[data-vlang="ar"]')
    st = s.page.evaluate(STATE)
    assert (st['lang'], st['video'], st['pressed']) == ('ar', 'assets/nasaqvia-demo-ar-v2.mp4', ['ar'])
    assert s.page.get_attribute('.vlang', 'aria-label') == 'لغة الفيديو'
    s.page.click('[data-vlang="en"]')
    assert s.page.evaluate(STATE)['video'] == 'assets/nasaqvia-demo-en-v2.mp4'
    v = s.page.evaluate("(() => { const v = document.getElementById('demoVideo'); return [v.controls, v.preload, v.hasAttribute('playsinline')]; })()")
    assert v == [True, 'none', True]


# ---------- navigation ----------
@pytest.mark.slow
@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_menu_links_land_just_below_the_header(open_page, lang):
    s = open_page(lang=lang, gl=False, wait=1800)  # smooth scrolling (Lenis) is active on desktop
    assert s.page.evaluate('!!window.NQVScroll')
    for target in ['#how', '#agencies', '#watch']:
        s.click_at(f'.nav a[href="{target}"]')
        s.page.wait_for_timeout(2600)
        assert 70 <= top_of(s, target) <= 96, (target, top_of(s, target))
        assert s.page.get_attribute(f'.nav a[href="{target}"]', 'aria-current') == 'true'
    s.click_at('.brand')
    s.page.wait_for_timeout(2400)
    assert s.page.evaluate('scrollY') == 0
    assert s.clean() == CLEAN


def test_deep_link_opens_at_the_section(open_page):
    s = open_page('index.html#demo', gl=False, wait=1500)
    assert 60 <= top_of(s, '#demo') <= 110


def test_hero_buttons(open_page):
    s = open_page(gl=False)
    hrefs = s.page.evaluate("[...document.querySelectorAll('.hero .cta-row a')].map(a => a.getAttribute('href'))")
    assert hrefs == ['#demo', 'book.html']
    assert s.page.evaluate("document.querySelectorAll('a[href=\"book.html\"]').length") == 3


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_mobile_menu(open_page, lang):
    s = open_page(lang=lang, viewport=(390, 844), mobile=True, gl=False)
    p = s.page
    assert p.evaluate("getComputedStyle(document.getElementById('siteNav')).display") == 'none'
    p.click('#menuBtn')
    p.wait_for_timeout(250)
    state = p.evaluate("""() => ({nav: getComputedStyle(document.getElementById('siteNav')).display, expanded: document.getElementById('menuBtn').getAttribute('aria-expanded'),
        focus: document.activeElement.getAttribute('href'), inert: ['main', '.foot', '.floats'].map(q => document.querySelector(q).hasAttribute('inert')),
        floats: getComputedStyle(document.querySelector('.wa-float')).display, links: document.querySelectorAll('#siteNav a').length,
        panelTop: Math.round(document.getElementById('siteNav').getBoundingClientRect().top)})""")
    assert state == {'nav': 'flex', 'expanded': 'true', 'focus': '#watch', 'inert': [True, True, True], 'floats': 'none', 'links': 5, 'panelTop': 64}
    p.keyboard.press('Escape')
    assert p.evaluate("[document.documentElement.classList.contains('menu-open'), document.activeElement.id, document.querySelector('main').hasAttribute('inert')]") == [False, 'menuBtn', False]
    p.click('#menuBtn')
    p.click('#siteNav a[href="#demo"]')
    p.wait_for_timeout(1300)
    assert p.evaluate("getComputedStyle(document.getElementById('siteNav')).display") == 'none'
    assert 40 <= top_of(s, '#demo') <= 110
    assert s.clean() == CLEAN


@pytest.mark.slow
def test_page_does_not_scroll_behind_the_open_menu(open_page):
    """Narrow desktop window: smooth scrolling is on, and must stop while the menu panel is open."""
    s = open_page(viewport=(820, 900), gl=False, wait=1800)
    p = s.page
    assert p.evaluate('!!window.NQVScroll')
    p.click('#menuBtn')
    p.mouse.move(400, 500)
    p.mouse.wheel(0, 900)
    p.wait_for_timeout(900)
    assert p.evaluate('scrollY') == 0
    p.keyboard.press('Escape')
    p.mouse.wheel(0, 900)
    p.wait_for_timeout(1500)
    assert p.evaluate('scrollY') > 300
    p.set_viewport_size({'width': 1300, 'height': 900})
    p.wait_for_timeout(300)
    assert not p.evaluate("document.documentElement.classList.contains('menu-open')")


# ---------- the process diagram ----------
DIAGRAM = """() => ({mode: document.getElementById('how').className, active: (document.querySelector('#pipeline li.active') || {dataset: {}}).dataset.step,
  visited: document.querySelectorAll('#pipeline li.visited').length, num: (document.querySelector('.ins-num b') || {}).textContent,
  title: (document.querySelector('.ins-body h3') || {innerText: null}).innerText, body: (document.querySelector('.ins-body p') || {innerText: null}).innerText,
  bars: document.querySelectorAll('.ins-bar i.on').length, joints: document.querySelectorAll('.wires .joint.on').length,
  current: (document.querySelector('#pipeline li[aria-current=step] h3') || {innerText: null}).innerText,
  tabstops: [...document.querySelectorAll('.pick')].filter(b => b.tabIndex === 0).length})"""


def test_diagram_click_keyboard_and_hover(open_page):
    s = open_page(gl=False)
    p = s.page
    p.evaluate("document.getElementById('how').scrollIntoView({block: 'center'})")
    p.wait_for_timeout(500)
    d = p.evaluate(DIAGRAM)
    assert (d['mode'], d['active'], d['num'], d['title'], d['tabstops']) == ('is-diagram', '1', '01', 'Captured', 1)
    p.click('#pipeline li:nth-child(4) .pick')
    p.wait_for_timeout(600)
    d = p.evaluate(DIAGRAM)
    assert d == {'mode': 'is-diagram', 'active': '4', 'visited': 3, 'num': '04', 'title': 'Agent alerted', 'body': d['body'], 'bars': 4, 'joints': 6,
                 'current': 'Agent alerted', 'tabstops': 1}
    assert d['body'].startswith('Hot leads reach the right agent')
    p.focus('#pipeline li:nth-child(4) .pick')
    p.keyboard.press('ArrowRight')
    p.wait_for_timeout(500)
    assert p.evaluate(DIAGRAM)['active'] == '5' and p.evaluate("document.activeElement.closest('li').dataset.step") == '5'
    p.keyboard.press('End')
    p.wait_for_timeout(500)
    assert p.evaluate(DIAGRAM)['num'] == '07'
    p.keyboard.press('Home')
    p.hover('#pipeline li:nth-child(3)')
    p.wait_for_timeout(500)
    assert p.evaluate(DIAGRAM)['title'] == 'Saved first'  # owner-approved wording, content/approved-text-changes.json
    assert s.clean() == CLEAN


def test_diagram_is_mirrored_and_translated_in_arabic(open_page):
    s = open_page(lang='ar', gl=False)
    p = s.page
    p.evaluate("document.getElementById('how').scrollIntoView({block: 'center'})")
    p.click('#pipeline li:nth-child(2) .pick')
    p.wait_for_timeout(600)
    xs = p.evaluate("[...document.querySelectorAll('#pipeline li')].slice(0, 4).map(li => Math.round(li.getBoundingClientRect().left))")
    assert xs == sorted(xs, reverse=True), 'steps 1-4 run right to left'
    assert p.evaluate(DIAGRAM)['title'] == 'القراءة بالذكاء الاصطناعي'
    path = p.evaluate("document.querySelector('.wires .base').getAttribute('d')")
    first_x, second_x = float(path.split()[0][1:]), float(path.split('L')[1].split()[0])
    assert first_x > second_x, 'the wire starts on the right'
    p.focus('#pipeline li:nth-child(2) .pick')
    p.keyboard.press('ArrowLeft')  # visually forward in a right-to-left layout
    p.wait_for_timeout(400)
    assert p.evaluate(DIAGRAM)['active'] == '3'


def test_diagram_becomes_a_readable_list_on_narrow_screens_and_back(open_page):
    s = open_page(gl=False)
    p = s.page
    p.evaluate("document.getElementById('how').scrollIntoView({block: 'center'})")
    p.click('#pipeline li:nth-child(5) .pick')
    p.set_viewport_size({'width': 900, 'height': 900})
    p.wait_for_timeout(500)
    listed = p.evaluate("""() => ({mode: document.getElementById('how').className, inspector: getComputedStyle(document.querySelector('.inspector')).display,
        picks: getComputedStyle(document.querySelector('.pick')).display, texts: [...document.querySelectorAll('#pipeline li p')].filter(e => e.getBoundingClientRect().height > 10).length})""")
    assert listed == {'mode': '', 'inspector': 'none', 'picks': 'none', 'texts': 7}
    p.set_viewport_size({'width': 1440, 'height': 900})
    p.wait_for_timeout(600)
    d = p.evaluate(DIAGRAM)
    assert (d['mode'], d['active'], d['joints']) == ('is-diagram', '5', 8)
    assert s.clean() == CLEAN


@pytest.mark.slow
def test_diagram_guided_pass_advances_then_yields_to_the_reader(open_page):
    s = open_page(gl=False)
    p = s.page
    p.evaluate("document.getElementById('how').scrollIntoView({block: 'center'})")
    p.wait_for_timeout(5600)
    assert int(p.evaluate(DIAGRAM)['active']) >= 2, 'the diagram walks through the steps once on its own'
    p.click('#pipeline li:nth-child(6) .pick')
    p.wait_for_timeout(4000)
    assert p.evaluate(DIAGRAM)['active'] == '6', 'and stops the moment the reader takes over'


def test_tablet_shows_the_process_as_a_list_with_scroll_progress(open_page):
    s = open_page(viewport=(834, 1194), mobile=True, gl=False)
    p = s.page
    assert p.evaluate("document.getElementById('how').className") == ''
    p.evaluate("document.getElementById('pipeline').scrollIntoView({block: 'start'})")
    p.wait_for_timeout(500)
    first = p.evaluate("document.querySelectorAll('#pipeline li.on').length")
    p.evaluate('scrollBy(0, 500)')
    p.wait_for_timeout(500)
    assert p.evaluate("document.querySelectorAll('#pipeline li.on').length") > first >= 1


# ---------- layout ----------
def test_entrances_never_leave_content_hidden(open_page):
    s = open_page(gl=False)
    s.scroll_through(400)
    s.page.wait_for_timeout(2600)
    hidden = s.page.evaluate("[...document.querySelectorAll('.rv')].filter(e => !e.classList.contains('in') || getComputedStyle(e).opacity !== '1').map(e => e.className)")
    assert not hidden, hidden
    record = s.page.evaluate("[...document.querySelectorAll('.arrange dd, .arrange .done p')].map(e => getComputedStyle(e).opacity)")
    assert set(record) == {'1'}


# ---------- the hero object ----------
@pytest.mark.slow
def test_webgl_object_loads_after_first_paint(open_page):
    s = open_page(wait=5500, init='window.NQV_KEEP_OBJECT = true')
    p = s.page
    assert 'object.js' not in (p.content().split('</head>')[1].split('<script src')[0]), 'not a static script tag'
    hero = p.evaluate("""() => ({cls: document.querySelector('[data-nqv-object]').className, canvas: document.querySelectorAll('.hero-object canvas').length,
        hidden: document.querySelector('.hero-object canvas').getAttribute('aria-hidden'), still: getComputedStyle(document.querySelector('.obj-still')).display})""")
    assert hero == {'cls': 'hero-object gl-ready', 'canvas': 1, 'hidden': 'true', 'still': 'none'}
    assert any('assets/sovereign/object.js?v=' in u for u in s.requests)
    assert not any('object-still.webp' in u for u in s.requests), 'the still image is not downloaded when WebGL works'
    assert s.clean() == CLEAN


@pytest.mark.slow
def test_lost_gpu_context_falls_back_to_the_still(open_page):
    s = open_page(wait=5000, init='window.NQV_KEEP_OBJECT = true')
    p = s.page
    p.evaluate("(() => { const c = document.querySelector('.hero-object canvas'); const gl = c.getContext('webgl2') || c.getContext('webgl'); gl.getExtension('WEBGL_lose_context').loseContext(); })()")
    p.wait_for_timeout(700)
    assert 'no-webgl' in p.evaluate("document.querySelector('[data-nqv-object]').className")
    assert p.evaluate("[getComputedStyle(document.querySelector('.obj-still')).display, getComputedStyle(document.querySelector('.hero-object canvas')).display]") == ['block', 'none']
    assert s.errors == []


def test_no_webgl_shows_the_still(open_page, browser_nogl):
    s = open_page(on=browser_nogl, wait=2500)
    p = s.page
    assert p.evaluate("document.querySelector('[data-nqv-object]').className") == 'hero-object no-webgl'
    assert 'object-still.webp' in p.evaluate("getComputedStyle(document.querySelector('.obj-still')).backgroundImage")
    assert any('object-still.webp' in u for u in s.requests)
    assert s.errors == [] and s.csp() == []


def test_blocked_script_shows_the_still(open_page):
    s = open_page(gl=False, wait=1500)
    assert s.page.evaluate("document.querySelector('[data-nqv-object]').className") == 'hero-object no-webgl'


def test_data_saver_skips_the_heavy_scripts(open_page, browser, base):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
    ctx.add_init_script("Object.defineProperty(navigator, 'connection', {get: () => ({saveData: true, effectiveType: '4g'})});")
    requests = []
    page = ctx.new_page()
    page.on('request', lambda r: requests.append(r.url))
    from qa_common import install_routes
    install_routes(ctx, 'en')
    page.goto(base + 'index.html')
    page.wait_for_timeout(2500)
    assert not [u for u in requests if 'object.js' in u or 'lenis.js' in u]
    assert page.evaluate("document.querySelector('[data-nqv-object]').className") == 'hero-object no-webgl'
    ctx.close()


def test_touch_devices_keep_native_scrolling(open_page):
    s = open_page(viewport=(390, 844), mobile=True, gl=False, wait=2500)
    assert not [u for u in s.requests if 'lenis.js' in u]
    assert s.page.evaluate('typeof window.NQVScroll') == 'undefined'


def test_star_plate_is_decorative(open_page):
    s = open_page(gl=False)
    names = s.page.evaluate("[...document.querySelectorAll('.astro text')].map(t => t.textContent)")
    assert names == ['النسر الواقع', 'الطائر', 'الدبران', 'منكب الجوزاء', 'الشعرى', 'سهيل']
    assert s.page.get_attribute('.hero-object', 'aria-hidden') == 'true'
    s.page.evaluate('scrollTo(0, 3000)')
    s.page.wait_for_timeout(500)
    assert 'off' in s.page.evaluate("document.querySelector('.hero-object').className"), 'animations pause off screen'


# ---------- reduced motion, no script ----------
def test_reduced_motion(open_page):
    s = open_page(gl=False, wait=2200, reduced_motion='reduce')
    p = s.page
    assert 'motion' not in p.evaluate('document.documentElement.className').split()
    assert not [u for u in s.requests if 'lenis.js' in u]
    s.scroll_through()
    hidden = p.evaluate("[...document.querySelectorAll('main *')].filter(e => getComputedStyle(e).opacity === '0' && e.getBoundingClientRect().height > 0 && !e.closest('.wires')).length")
    assert hidden == 0
    assert p.evaluate("getComputedStyle(document.querySelector('.astro .rete')).animationName") == 'none'
    assert s.clean() == CLEAN


def test_page_is_complete_without_javascript(open_page):
    s = open_page(gl=False, java_script_enabled=False)
    p = s.page
    assert p.inner_text('h1').startswith('Every property inquiry')
    assert p.locator('#pipeline li p').count() == 7 and p.locator('#pipeline li p').first.is_visible()
    assert p.locator('.obj-still').evaluate("e => getComputedStyle(e).display") == 'block'
    assert p.locator('#demo a.btn').get_attribute('href') == 'https://nasaqvia.app.n8n.cloud/form/lead-intake'
    assert p.locator('.prin').count() == 4 and p.locator('.prin').last.is_visible()


# ---------- privacy and hygiene ----------
def test_requests_stay_on_known_hosts_and_nothing_is_stored(open_page):
    s = open_page(wait=4500)
    s.scroll_through()
    assert s.hosts() <= ALLOWED_HOSTS, s.hosts() - ALLOWED_HOSTS
    assert not s.failed, s.failed
    p = s.page
    assert p.evaluate('document.cookie') == ''
    assert p.evaluate('Object.keys(localStorage)') == ['nasaqvia-lang'] and p.evaluate('sessionStorage.length') == 0
    methods = {r.split(':')[0] for r in s.requests if not r.startswith('http')}
    assert methods <= {'data', 'blob'}, methods


def test_floating_contact_links(open_page):
    s = open_page(gl=False)
    links = s.page.evaluate("[...document.querySelectorAll('.floats a')].map(a => [a.className.split(' ')[0], a.getAttribute('href').split('?')[0], a.target, a.rel, a.innerText.trim()])")
    assert links == [['tg-float', 'https://t.me/nasaqvia', '_blank', 'noopener', 'Chat on Telegram'],
                     ['wa-float', 'https://wa.me/972593430107', '_blank', 'noopener', 'Chat on WhatsApp']]
    assert s.page.evaluate("document.querySelector('.floats').tagName") == 'ASIDE'
    # the company channel's direct-messages chat, not a personal account
    assert s.page.evaluate("document.querySelector('.tg-float').getAttribute('href')") == 'https://t.me/nasaqvia?direct'


def test_footer_year_is_current(open_page):
    s = open_page(gl=False)
    assert s.page.inner_text('#yr') == str(datetime.date.today().year)


@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('mobile', [False, True])
def test_film_is_not_downloaded_before_play(open_page, lang, mobile):
    """Audit WEB-11: nothing ending in .mp4 is requested until the visitor presses play, in either language."""
    s = open_page(lang=lang, gl=False, mobile=mobile, viewport=(390, 844) if mobile else (1440, 900), wait=2500)
    s.scroll_through()
    assert not [u for u in s.requests if '.mp4' in u], [u for u in s.requests if '.mp4' in u]
    st = s.page.evaluate(STATE)
    assert (st['video'], st['poster']) == (f'assets/nasaqvia-demo-{lang}-v2.mp4', f'assets/nasaqvia-demo-{lang}-v2.jpg')
    s.page.click('#langBtn')                                  # switching while the film is stopped changes the film, still without fetching it
    other = 'ar' if lang == 'en' else 'en'
    st = s.page.evaluate(STATE)
    assert (st['video'], st['poster']) == (f'assets/nasaqvia-demo-{other}-v2.mp4', f'assets/nasaqvia-demo-{other}-v2.jpg')
    s.page.wait_for_timeout(800)
    assert not [u for u in s.requests if '.mp4' in u]
    assert s.clean() == CLEAN


@pytest.mark.parametrize('page', ['index.html', '404.html', 'book.html', 'privacy.html'])
def test_lang_in_the_address_decides_the_language(open_page, page):
    """Audit WEB-13: ?lang=ar opens Arabic for an English browser, ?lang=en opens English for an Arabic one, on all four pages."""
    s = open_page(path=page + '?lang=ar', lang='en', gl=False)
    assert s.page.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['ar', 'rtl']
    assert s.clean() == CLEAN
    s = open_page(path=page + '?lang=en', lang='ar', gl=False)
    assert s.page.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['en', 'ltr']


# ---------- captions (audit WEB-04) ----------
TRACK = "(() => { const t = document.querySelector('#demoVideo track'); return [t.kind, t.getAttribute('src'), t.srclang, t.label, t.track.mode]; })()"


def test_film_has_captions_in_the_page_language(open_page):
    s = open_page(gl=False)
    assert s.page.evaluate(TRACK) == ['captions', 'assets/nasaqvia-demo-en-v2.vtt', 'en', 'English', 'disabled']
    s.page.evaluate("document.querySelector('#demoVideo track').track.mode = 'showing'")
    s.page.click('#langBtn')
    assert s.page.evaluate(TRACK) == ['captions', 'assets/nasaqvia-demo-ar-v2.vtt', 'ar', 'العربية', 'showing']
    for _ in range(40):
        if s.page.evaluate("document.querySelector('#demoVideo track').readyState") == 2:
            break
        s.page.wait_for_timeout(125)
    first = s.page.evaluate("document.querySelector('#demoVideo track').track.cues[0].text")
    assert first.startswith('الساعة الحادية عشرة')
    s.page.click('#langBtn')
    assert s.page.evaluate(TRACK) == ['captions', 'assets/nasaqvia-demo-en-v2.vtt', 'en', 'English', 'showing']
    assert not [u for u in s.requests if '.mp4' in u], 'turning captions on must not fetch the film'
    assert s.clean() == CLEAN


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_caption_files_cover_the_whole_voice_over(site, lang):
    import re
    text = (site / 'assets' / f'nasaqvia-demo-{lang}-v2.vtt').read_text(encoding='utf-8')
    assert text.startswith('WEBVTT\n')
    times = re.findall(r'^(\d\d):(\d\d):(\d\d)\.(\d{3}) --> (\d\d):(\d\d):(\d\d)\.(\d{3})$', text, re.M)
    secs = [(int(h) * 3600 + int(m) * 60 + int(x) + int(ms) / 1000, int(h2) * 3600 + int(m2) * 60 + int(x2) + int(ms2) / 1000)
            for h, m, x, ms, h2, m2, x2, ms2 in times]
    assert len(secs) == 26
    assert all(a < b for a, b in secs) and all(b <= c for (_, b), (c, _) in zip(secs, secs[1:]))
    assert secs[-1][1] <= {'en': 96.87, 'ar': 119.33}[lang]
    claim = {'en': 'twenty-four sample inquiries', 'ar': 'استفسارًا تجريبيًا'}[lang]
    assert claim in text, 'the captions say what the film now says (BIZ-02 claim 6)'
