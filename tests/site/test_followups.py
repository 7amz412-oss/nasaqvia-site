"""Audit follow-ups after launch (WEB-14, WEB-15, WEB-16, WEB-17, WEB-20), in a real browser."""
import pytest

CLEAN = {'errors': [], 'console': [], 'csp': []}
CURRENT = "[...document.querySelectorAll('.nav a[aria-current]')].map(a => a.getAttribute('href'))"


# ---------- WEB-17: the menu highlight ----------
def test_menu_highlight_clears_at_the_top_and_the_end(open_page):
    s = open_page(gl=False)
    p = s.page
    p.evaluate("document.getElementById('how').scrollIntoView({block: 'start'})")
    p.wait_for_timeout(700)
    assert p.evaluate(CURRENT) == ['#how']
    p.evaluate("scrollTo(0, 0)")
    p.wait_for_timeout(700)
    assert p.evaluate(CURRENT) == [], 'nothing is highlighted on the opening screen'
    p.evaluate("document.getElementById('agencies').scrollIntoView({block: 'start'})")
    p.wait_for_timeout(700)
    assert p.evaluate(CURRENT) == ['#agencies']
    p.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
    p.wait_for_timeout(900)
    assert p.evaluate(CURRENT) == [], 'nothing is highlighted at the end of the page'
    assert s.clean() == CLEAN


# ---------- WEB-15: page.js blocked ----------
@pytest.mark.parametrize('mobile', [False, True])
def test_without_page_script_the_page_stays_usable(open_page, mobile):
    s = open_page(gl=False, viewport=(390, 844) if mobile else (1440, 900), mobile=mobile, wait=200)
    s.ctx.route('**/page.js*', lambda r: r.abort())
    s.page.reload()
    s.page.wait_for_timeout(4600)
    st = s.page.evaluate("""() => ({cls: [...document.documentElement.classList].filter(c => ['js', 'pjs', 'nopjs'].includes(c)).sort(),
        still: getComputedStyle(document.querySelector('.obj-still')).display, menu: getComputedStyle(document.getElementById('menuBtn')).display})""")
    assert st['cls'] == ['js', 'nopjs'] and st['still'] == 'block'
    assert st['menu'] == 'none', 'no menu button that cannot open'


def test_with_page_script_the_mark_is_set(open_page):
    s = open_page(gl=False, viewport=(390, 844), mobile=True, wait=4600)
    st = s.page.evaluate("[document.documentElement.classList.contains('pjs'), document.documentElement.classList.contains('nopjs'), getComputedStyle(document.getElementById('menuBtn')).display]")
    assert st[:2] == [True, False] and st[2] != 'none'


# ---------- WEB-16: the diagram after the window grows ----------
def test_diagram_wires_and_tour_start_after_widening(open_page):
    s = open_page(gl=False, viewport=(1000, 900))
    p = s.page
    p.evaluate("document.getElementById('how').scrollIntoView({block: 'center'})")
    p.wait_for_timeout(500)
    assert p.evaluate("document.getElementById('how').className") == ''
    p.set_viewport_size({'width': 1300, 'height': 900})
    p.wait_for_timeout(600)
    p.evaluate("document.querySelector('.schematic').scrollIntoView({block: 'center'})")
    p.wait_for_timeout(300)
    assert p.evaluate("document.querySelector('.schematic').classList.contains('in')")
    p.wait_for_timeout(5200)
    assert int(p.evaluate("document.querySelector('#pipeline li.active').dataset.step")) >= 2, 'the guided pass ran'
    assert s.clean() == CLEAN


# ---------- WEB-20: labels and the guided pass ----------
def test_screen_reader_labels_follow_the_language(open_page):
    s = open_page(gl=False, lang='ar')
    labels = s.page.evaluate("""() => [document.getElementById('siteNav').getAttribute('aria-label'), document.querySelector('.ops').getAttribute('aria-label'),
        document.querySelector('.top .brand').getAttribute('aria-label'), document.querySelector('.schematic').getAttribute('aria-label'),
        document.getElementById('steps-hint').textContent]""")
    assert labels == ['الأقسام', 'مثال: رسالة عميل تتحول إلى طلب مصنّف', 'Nasaqvia — الصفحة الرئيسية', 'المسار بسبع خطوات', 'استخدم الأسهم للتنقل بين الخطوات.']
    s.page.click('#langBtn')
    assert s.page.get_attribute('#siteNav', 'aria-label') == 'Sections'
    assert 'steps-hint' in s.page.get_attribute('#pipeline li:first-child .pick', 'aria-describedby')


@pytest.mark.slow
def test_guided_pass_can_be_stopped(open_page):
    s = open_page(gl=False)
    p = s.page
    p.evaluate("document.getElementById('how').scrollIntoView({block: 'center'})")
    p.wait_for_timeout(2000)
    assert p.is_visible('.tour-stop') and p.inner_text('.tour-stop') == 'Stop the tour'
    p.click('.tour-stop')
    at = p.evaluate("document.querySelector('#pipeline li.active').dataset.step")
    p.wait_for_timeout(3800)
    assert p.evaluate("document.querySelector('#pipeline li.active').dataset.step") == at, 'the pass stopped'
    assert not p.is_visible('.tour-stop')
    assert p.evaluate("document.activeElement.className") == 'pick'
    assert s.clean() == CLEAN


# ---------- WEB-14: print ----------
@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_print_shows_every_section(open_page, lang):
    s = open_page(gl=False, lang=lang)
    p = s.page
    p.emulate_media(media='print')
    st = p.evaluate("""() => ({hiddenSections: [...document.querySelectorAll('main > section')].filter(e => getComputedStyle(e).opacity === '0' || e.getBoundingClientRect().height < 20).length,
        steps: [...document.querySelectorAll('#pipeline li')].filter(li => getComputedStyle(li).opacity === '1' && li.querySelector('p').getBoundingClientRect().height > 10).length,
        faded: [...document.querySelectorAll('.rv')].filter(e => getComputedStyle(e).opacity !== '1').length,
        floats: [...document.querySelectorAll('.wa-float, .tg-float')].filter(e => getComputedStyle(e).display !== 'none').length,
        bg: getComputedStyle(document.body).backgroundColor})""")
    assert st == {'hiddenSections': 0, 'steps': 7, 'faded': 0, 'floats': 0, 'bg': 'rgb(255, 255, 255)'}
    pdf = p.pdf(format='A4')
    assert len(pdf) > 20000


# ---------- WEB-06: a device too slow for the object gets the still image ----------
@pytest.mark.slow
def test_slow_device_ends_on_the_still_image(open_page):
    s = open_page(wait=100)
    cdp = s.ctx.new_cdp_session(s.page)
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    s.page.reload()
    for _ in range(80):                    # the object loads after first paint, then measures its first frames
        s.page.wait_for_timeout(250)
        if 'no-webgl' in s.page.evaluate("document.querySelector('.hero-object').className"):
            break
    st = s.page.evaluate("""() => ({q: document.querySelector('.hero-object').dataset.nqvQuality, frame: +document.querySelector('.hero-object').dataset.nqvFrame,
        still: getComputedStyle(document.querySelector('.obj-still')).display, canvas: getComputedStyle(document.querySelector('.hero-object canvas')).display})""")
    assert st['q'] == 'still' and st['frame'] > 40 and st['still'] == 'block' and st['canvas'] == 'none'
    assert s.errors == []


def test_probe_decision_matches_the_measured_frame_time(open_page):
    s = open_page(wait=7000)
    st = s.page.evaluate("() => [document.querySelector('.hero-object').className, +document.querySelector('.hero-object').dataset.nqvFrame]")
    cls, frame = st
    assert frame > 0, 'the probe ran'
    assert ('no-webgl' in cls) == (frame > 40), st


# ---------- WEB-05: opening a page talks to the site only ----------
@pytest.mark.parametrize('path,outside', [('index.html', set()), ('privacy.html', set()), ('404.html', set()), ('book.html', {'calendar.google.com'})])
def test_pages_load_their_fonts_from_the_site(open_page, path, outside):
    from urllib.parse import urlparse
    s = open_page(path, gl=False, wait=2000)
    hosts = {urlparse(u).hostname for u in s.requests} - {'127.0.0.1'}
    assert hosts == outside, hosts
    fonts = s.page.evaluate("document.fonts.ready.then(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, '')))")
    assert 'Schibsted Grotesk' in fonts
    assert any('/assets/fonts/' in u and u.endswith('.woff2') for u in s.requests)


def test_arabic_text_uses_the_self_hosted_arabic_face(open_page):
    s = open_page(gl=False, lang='ar', wait=2000)
    fonts = s.page.evaluate("document.fonts.ready.then(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, '')))")
    assert 'IBM Plex Sans Arabic' in fonts
