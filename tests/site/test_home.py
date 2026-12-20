"""End-to-end behaviour of the home page in a real browser (Chromium), both languages.

Since 20/12/2026 the home page is the "agents build" design: cursor-shaped agents draw the page from grey boxes on
arrival (Skip / Replay in the bar at the bottom), the giant gold word, the eight-pointed star behind the seven steps and
motion that follows the visitor. The tests below check that this never costs the visitor anything: nothing on screen
stays hidden for long, everything works by keyboard, without script and under reduced motion, and the film still loads
only on play."""
import datetime

import pytest
from conftest import ALLOWED_HOSTS

CLEAN = {'errors': [], 'console': [], 'csp': []}
STATE = """() => ({lang: document.documentElement.lang, dir: document.documentElement.dir, title: document.title,
  video: document.getElementById('vid').getAttribute('src'), poster: document.getElementById('vid').getAttribute('poster'),
  label: document.getElementById('vid').getAttribute('aria-label'),
  wa: [...new Set([...document.querySelectorAll('.js-wa')].map(a => decodeURIComponent(a.href)))],
  pressed: [...document.querySelectorAll('.vl button')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.v)})"""
# layers that are on screen but not drawn yet
WAITING = """() => [...document.querySelectorAll('[data-l]:not(.built)')].filter(e => { if (e.closest('[hidden]')) return false;
  const r = e.getBoundingClientRect(); return r.width && r.height && r.bottom > 72 && r.top < innerHeight; }).length"""
HIDDEN = """() => [...document.querySelectorAll('main *')].filter(e => { const r = e.getBoundingClientRect();
  return r.height > 0 && getComputedStyle(e).opacity === '0' && !e.closest('[aria-hidden=true], .emb'); }).length"""


def top_of(s, sel):
    return s.page.evaluate(f"Math.round(document.querySelector('{sel}').getBoundingClientRect().top)")


def skip_build(s):
    s.page.evaluate("(() => { const b = document.getElementById('pAct'); if (b && document.getElementById('pill').dataset.s === 'build') b.click(); })()")
    s.page.wait_for_timeout(300)


def near_film(s):
    s.page.evaluate("document.getElementById('watch').scrollIntoView({block: 'center'})")
    s.page.wait_for_timeout(400)


# ---------- language ----------
def test_language_switch_round_trip(open_page):
    s = open_page(gl=False)
    near_film(s)
    en = s.page.evaluate(STATE)
    assert en == {'lang': 'en', 'dir': 'ltr', 'title': 'Nasaqvia — AI lead systems for real-estate teams',
                  'video': 'assets/nasaqvia-demo-en-v2.mp4', 'poster': 'assets/nasaqvia-demo-en-v2.jpg', 'label': 'Nasaqvia demo video',
                  'wa': ["https://wa.me/972593430107?text=Hi Nasaqvia, I'd like to know more about your lead system."], 'pressed': ['en']}
    s.page.click('#langBtn')
    ar = s.page.evaluate(STATE)
    assert ar['lang'] == 'ar' and ar['dir'] == 'rtl' and ar['title'] == 'نسقفيا — أنظمة ذكاء اصطناعي لفرق العقارات'
    assert ar['video'] == 'assets/nasaqvia-demo-ar-v2.mp4' and ar['poster'] == 'assets/nasaqvia-demo-ar-v2.jpg' and ar['label'] == 'فيديو تجريبي لنظام نسقفيا'
    assert ar['wa'] == ['https://wa.me/972593430107?text=مرحبًا نسقفيا، أريد معرفة المزيد عن نظام إدارة العملاء.'] and ar['pressed'] == ['ar']
    assert s.page.evaluate("localStorage.getItem('nasaqvia-lang')") == 'ar'
    shown = s.page.evaluate("[...document.querySelectorAll('.en')].filter(e => getComputedStyle(e).display !== 'none').length")
    assert shown == 0, 'no English text may show in Arabic mode'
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
    near_film(s)
    skip_build(s)
    s.page.click('.vl button[data-v="ar"]')
    st = s.page.evaluate(STATE)
    assert (st['lang'], st['video'], st['pressed']) == ('en', 'assets/nasaqvia-demo-ar-v2.mp4', ['ar']), 'the film changes, the page stays'
    s.page.click('.vl button[data-v="en"]')
    assert s.page.evaluate(STATE)['video'] == 'assets/nasaqvia-demo-en-v2.mp4'
    v = s.page.evaluate("(() => { const v = document.getElementById('vid'); return [v.controls, v.preload, v.hasAttribute('playsinline')]; })()")
    assert v == [True, 'none', True]


# ---------- navigation ----------
@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_menu_links_land_just_below_the_header(open_page, lang):
    s = open_page(lang=lang, gl=False, wait=1200)
    skip_build(s)
    for target in ['#how', '#agencies', '#watch']:
        s.click_at(f'.nav a[href="{target}"]')
        s.page.wait_for_timeout(1600)
        assert 70 <= top_of(s, target) <= 96, (target, top_of(s, target))
    assert s.clean() == CLEAN


def test_deep_link_opens_at_the_section(open_page):
    s = open_page('index.html#demo', gl=False, wait=1500)
    assert 60 <= top_of(s, '#demo') <= 110


def test_buttons_lead_to_the_demo_and_the_booking_page(open_page):
    s = open_page(gl=False)
    assert s.page.get_attribute('.hl .btn-p', 'href') == '#demo'
    assert s.page.evaluate("document.querySelectorAll('a.bk[href=\"book.html\"]').length") == 3
    s.page.click('#langBtn')
    assert s.page.evaluate("[...new Set([...document.querySelectorAll('a.bk')].map(a => a.getAttribute('href')))]") == ['book.html?lang=ar']
    assert s.page.get_attribute('#demo a.btn-p', 'href') == 'https://nasaqvia.app.n8n.cloud/form/lead-intake'


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_mobile_menu(open_page, lang):
    s = open_page(lang=lang, viewport=(390, 844), mobile=True, gl=False)
    p = s.page
    assert p.evaluate("getComputedStyle(document.getElementById('nav')).display") == 'none'
    p.click('#menuBtn')
    p.wait_for_timeout(250)
    state = p.evaluate("""() => ({nav: getComputedStyle(document.getElementById('nav')).display, expanded: document.getElementById('menuBtn').getAttribute('aria-expanded'),
        focus: document.activeElement.getAttribute('href'), links: document.querySelectorAll('#nav a').length})""")
    assert state == {'nav': 'flex', 'expanded': 'true', 'focus': '#watch', 'links': 5}
    p.keyboard.press('Escape')
    assert p.evaluate("[document.getElementById('nav').classList.contains('open'), document.activeElement.id]") == [False, 'menuBtn']
    p.click('#menuBtn')
    p.click('#nav a[href="#demo"]')
    p.wait_for_timeout(1300)
    assert p.evaluate("getComputedStyle(document.getElementById('nav')).display") == 'none'
    assert 40 <= top_of(s, '#demo') <= 110
    assert s.clean() == CLEAN


# ---------- the agents build ----------
def test_the_first_screen_is_drawn_within_seconds(open_page):
    s = open_page(gl=False, viewport=(1366, 625), wait=5600)
    assert s.page.evaluate(WAITING) == 0, 'every part of the first screen is drawn by then'
    assert s.page.evaluate("document.getElementById('pill').dataset.s") == 'build'
    assert s.clean() == CLEAN


@pytest.mark.parametrize('mobile', [False, True])
def test_scrolling_during_the_build_never_leaves_empty_boxes(open_page, mobile):
    """A visitor who scrolls while the agents work never waits long for what is on screen."""
    s = open_page(gl=False, viewport=(390, 760) if mobile else (1366, 700), mobile=mobile, wait=1500)
    worst = 0
    for _ in range(9):
        s.page.evaluate('scrollBy(0, 520)')
        s.page.wait_for_timeout(1900)
        worst = max(worst, s.page.evaluate(WAITING))
    assert worst == 0, worst
    assert s.clean() == CLEAN


def test_skip_and_replay(open_page):
    s = open_page(gl=False, wait=800)
    p = s.page
    skip_build(s)
    st = p.evaluate("[document.getElementById('pill').dataset.s, document.getElementById('pN').textContent === document.getElementById('pT').textContent]")
    assert st == ['done', True]
    assert p.evaluate(HIDDEN) == 0
    p.evaluate("scrollTo({top: 2000, behavior: 'instant'})")
    p.wait_for_timeout(300)
    p.evaluate("document.getElementById('pAct').click()")
    p.wait_for_timeout(600)
    assert p.evaluate("[document.getElementById('pill').dataset.s, Math.round(scrollY)]") == ['build', 0], 'Replay starts again from the top'
    skip_build(s)
    assert s.clean() == CLEAN


def test_keyboard_focus_shows_a_part_that_is_not_drawn_yet(open_page):
    s = open_page(gl=False, wait=300)
    p = s.page
    p.focus('#demo a.btn-p')
    p.wait_for_timeout(100)
    assert p.evaluate("getComputedStyle(document.querySelector('#demo a.btn-p').closest('[data-l]')).opacity") == '1'


def test_build_speed_button_names_its_speed(open_page):
    s = open_page(gl=False, wait=500)
    name = s.page.evaluate("document.getElementById('pSpd').textContent.replace(/\\s+/g, ' ').trim()")
    assert name.startswith('1×') and 'build speed' in name
    s.page.click('#pSpd')
    assert s.page.inner_text('#pSpv') == '2×'


def test_arriving_from_another_page_builds_at_double_speed(open_page, base):
    s = open_page('book.html', gl=False, wait=500)
    s.page.click('.brand')
    s.page.wait_for_timeout(600)
    assert s.page.inner_text('#pSpv') == '2×'
    assert s.page.evaluate('Object.keys(localStorage)') == ['nasaqvia-lang'], 'nothing counts visits'


# ---------- the star and the motion ----------
def test_star_is_decorative_and_names_the_stars(open_page):
    s = open_page(gl=False)
    assert s.page.get_attribute('.emb', 'aria-hidden') == 'true'
    names = s.page.evaluate("[...document.querySelectorAll('.emb .e-nm')].map(t => t.textContent)")
    assert names == ['الطائر', 'الدبران', 'منكب الجوزاء', 'الشعرى', 'سهيل', 'النسر الواقع']
    s.page.wait_for_timeout(4200)
    assert s.page.evaluate("document.querySelectorAll('.eb1 .nd.on').length") >= 2, 'one inquiry passes the seven steps'
    s.page.evaluate("scrollTo({top: 3000, behavior: 'instant'})")
    s.page.wait_for_timeout(500)
    assert s.page.evaluate("document.querySelectorAll('.eb1 .on').length") == 0, 'it rests off screen'


def test_pointer_moves_the_light_and_tilts_the_star(open_page):
    s = open_page(gl=False, wait=500)
    p = s.page
    skip_build(s)
    p.mouse.move(300, 300)
    p.mouse.move(320, 320)
    p.wait_for_timeout(900)
    assert p.evaluate("document.querySelector('.hero').classList.contains('live')")
    assert 'rotateY(' in p.evaluate("document.querySelector('.emb').style.transform")
    assert p.evaluate("document.querySelector('.hglow').style.transform").startswith('translate3d(')
    assert s.clean() == CLEAN


def test_reduced_motion(open_page):
    s = open_page(gl=False, wait=2200, reduced_motion='reduce')
    p = s.page
    assert not {'mo', 'jb', 'mv'} & set(p.evaluate('document.documentElement.className').split())
    assert p.evaluate("getComputedStyle(document.getElementById('pill')).display") == 'none'
    assert p.evaluate("document.querySelectorAll('#agents .ag').length") == 0
    s.scroll_through()
    assert p.evaluate(HIDDEN) == 0
    p.mouse.move(400, 300)
    p.wait_for_timeout(300)
    assert p.evaluate("document.querySelector('.emb').style.transform") == ''
    assert s.clean() == CLEAN


def test_page_is_complete_without_javascript(open_page):
    s = open_page(gl=False, java_script_enabled=False)
    p = s.page
    assert p.evaluate("document.querySelector('h1').innerText.replace(/\\s+/g, ' ').trim()") == 'Hello, we are NASAQVIA.'
    assert p.locator('#steps .step').count() == 7 and p.locator('#steps .step p').first.is_visible()
    assert p.locator('#demo a.btn-p').get_attribute('href') == 'https://nasaqvia.app.n8n.cloud/form/lead-intake'
    assert p.locator('#principles h3').count() == 4 and p.locator('#principles h3').last.is_visible()
    assert p.evaluate(HIDDEN) == 0
    assert p.evaluate("getComputedStyle(document.getElementById('menuBtn')).display") == 'none', 'no menu button that cannot open'


def test_blocked_page_script_shows_everything(open_page):
    s = open_page(gl=False, wait=200)
    s.ctx.route('**/site.js*', lambda r: r.abort())
    s.page.reload()
    s.page.wait_for_timeout(3600)
    assert 'jb' not in s.page.evaluate('document.documentElement.className').split(), 'the fail-safe shows the page'
    assert s.page.evaluate(HIDDEN) == 0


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
    links = s.page.evaluate("[...document.querySelectorAll('.floats a')].map(a => [a.className.split(' ')[0], a.getAttribute('href').split('?')[0], a.target, a.rel, a.querySelector('.sr .en').textContent.trim()])")
    assert links == [['tg-float', 'https://t.me/nasaqvia', '_blank', 'noopener', 'Chat on Telegram'],
                     ['wa-float', 'https://wa.me/972593430107', '_blank', 'noopener', 'Chat on WhatsApp']]
    assert s.page.evaluate("document.querySelector('.floats').tagName") == 'ASIDE'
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
    s.page.click('#langBtn')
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
TRACK = "(() => { const t = document.querySelector('#vid track'); return [t.kind, t.getAttribute('src'), t.srclang, t.label]; })()"


def test_film_has_captions_in_the_page_language(open_page):
    s = open_page(gl=False)
    near_film(s)
    assert s.page.evaluate(TRACK) == ['captions', 'assets/nasaqvia-demo-en-v2.vtt', 'en', 'English']
    s.page.click('#langBtn')
    assert s.page.evaluate(TRACK) == ['captions', 'assets/nasaqvia-demo-ar-v2.vtt', 'ar', 'العربية']
    s.page.evaluate("document.querySelector('#vid track').track.mode = 'showing'")
    for _ in range(40):
        if s.page.evaluate("document.querySelector('#vid track').readyState") == 2:
            break
        s.page.wait_for_timeout(125)
    first = s.page.evaluate("document.querySelector('#vid track').track.cues[0].text")
    assert first.startswith('الساعة الحادية عشرة')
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


# ---------- the Arabic documents under /ar/ (audit WEB-13) ----------
AR_TITLES = {'ar/': 'نسقفيا — أنظمة ذكاء اصطناعي لفرق العقارات', 'ar/book.html': 'احجز استشارة مجانية — نسقفيا'}
SHOWN_EN = "[...document.querySelectorAll('.en')].filter(e => getComputedStyle(e).display !== 'none').length"


@pytest.mark.parametrize('path', ['ar/', 'ar/book.html'])
def test_arabic_address_opens_arabic_for_an_english_visitor(open_page, base, path):
    """An English browser that even chose English before still gets Arabic at /ar/: the address decides."""
    s = open_page(path, lang='en', gl=False)
    p = s.page
    assert p.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['ar', 'rtl']
    assert p.title() == AR_TITLES[path] and p.evaluate(SHOWN_EN) == 0
    s.scroll_through()
    p.wait_for_timeout(300)
    assert s.failed == [] and s.clean() == CLEAN
    own = [u for u in s.requests if u.startswith(base)]
    assert not [u for u in own if u.startswith(base + 'ar/assets/') or u.startswith(base + 'ar/favicon')], 'assets come from the root'
    assert base + 'assets/fonts/ibm-plex-sans-arabic-arabic-400-normal.woff2' in own
    assert [u.split('?')[0] for u in own if '/site.js' in u] == [base + 'assets/site/site.js']
    # the visit counts as the visitor's language choice
    assert p.evaluate("localStorage.getItem('nasaqvia-lang')") == 'ar'


def test_arabic_home_film_captions_and_links(open_page, base):
    s = open_page('ar/', lang='en', gl=False)
    p = s.page
    near_film(s)
    st = p.evaluate(STATE)
    assert st['video'] == '../assets/nasaqvia-demo-ar-v2.mp4' and st['poster'] == '../assets/nasaqvia-demo-ar-v2.jpg' and st['pressed'] == ['ar']
    assert p.evaluate("document.getElementById('vid').src") == base + 'assets/nasaqvia-demo-ar-v2.mp4'
    assert p.evaluate(TRACK) == ['captions', '../assets/nasaqvia-demo-ar-v2.vtt', 'ar', 'العربية']
    assert p.evaluate("[...new Set([...document.querySelectorAll('a.bk')].map(a => a.href))]") == [base + 'ar/book.html']
    assert p.evaluate("[...new Set([...document.querySelectorAll('a[href*=privacy]')].map(a => a.href))]") == [base + 'privacy.html?lang=ar']
    assert st['wa'] == ['https://wa.me/972593430107?text=مرحبًا نسقفيا، أريد معرفة المزيد عن نظام إدارة العملاء.']
    assert s.clean() == CLEAN


def test_arabic_booking_page_calendar_and_links(open_page, base):
    s = open_page('ar/book.html', lang='en')
    p = s.page
    assert (p.get_attribute('#sched', 'src') or '').endswith('&hl=ar')
    homes = p.evaluate("[...new Set([...document.querySelectorAll('a[href^=\"./\"]')].map(a => a.href.split('#')[0]))]")
    assert homes == [base + 'ar/'], 'the home links stay on the Arabic home'
    assert s.clean() == CLEAN


@pytest.mark.parametrize('path,english', [('ar/', ''), ('ar/book.html', 'book.html')])
def test_arabic_document_language_button_opens_the_english_page(open_page, base, path, english):
    s = open_page(path, lang=None, gl=False, locale='ar-AE')
    p = s.page
    with p.expect_navigation():
        p.click('#langBtn')
    p.wait_for_timeout(300)
    assert p.url == base + english + '?lang=en'
    assert p.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['en', 'ltr']
    assert p.evaluate("localStorage.getItem('nasaqvia-lang')") == 'en'
    p.goto(base + english)   # the choice outlasts the address, even in an Arabic browser
    assert p.evaluate('document.documentElement.lang') == 'en'
    assert s.clean() == CLEAN


def test_arabic_document_is_remembered_on_the_other_pages(open_page, base):
    s = open_page('ar/', lang=None, gl=False)   # an English browser, no earlier choice
    for path in ['index.html', 'book.html', 'privacy.html']:
        s.page.goto(base + path)
        assert s.page.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['ar', 'rtl'], path
