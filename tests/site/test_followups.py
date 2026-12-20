"""Audit follow-ups after launch (WEB-05, WEB-14, WEB-20), carried over to the 20/12/2026 design, in a real browser."""
import pytest

CLEAN = {'errors': [], 'console': [], 'csp': []}


# ---------- WEB-20: screen-reader labels follow the language ----------
LABELS = """() => [...document.querySelectorAll('[data-ar-label]')].map(e => e.getAttribute('aria-label'))"""


@pytest.mark.parametrize('page', ['index.html', 'book.html'])
def test_screen_reader_labels_follow_the_language(open_page, page):
    s = open_page(page, gl=False, lang='ar')
    ar = s.page.evaluate(LABELS)
    assert 'الأقسام' in ar and 'Nasaqvia — الصفحة الرئيسية' in ar and 'محادثة' in ar
    assert not [label for label in ar if label in ('Sections', 'Chat', 'Nasaqvia home')]
    if page == 'index.html':
        assert 'مثال: رسالة عميل تتحول إلى طلب مصنّف' in ar and 'لغة الفيديو' in ar
    s.page.click('#langBtn')
    en = s.page.evaluate(LABELS)
    assert 'Sections' in en and 'Chat' in en and 'Nasaqvia home' in en
    assert s.clean() == CLEAN


# ---------- WEB-14: print ----------
@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('page', ['index.html', 'book.html'])
def test_print_shows_every_section(open_page, page, lang):
    """Printing in the middle of the agents' build still prints every part, on white."""
    s = open_page(page, gl=False, lang=lang, wait=600)
    p = s.page
    p.emulate_media(media='print')
    st = p.evaluate("""() => ({hiddenSections: [...document.querySelectorAll('main > section')].filter(e => getComputedStyle(e).opacity === '0' || e.getBoundingClientRect().height < 20).length,
        faded: [...document.querySelectorAll('[data-l]')].filter(e => !e.closest('[hidden]') && getComputedStyle(e).opacity !== '1').length,
        floats: [...document.querySelectorAll('.floats, .pill, #agents')].filter(e => getComputedStyle(e).display !== 'none').length,
        bg: getComputedStyle(document.body).backgroundColor})""")
    assert st == {'hiddenSections': 0, 'faded': 0, 'floats': 0, 'bg': 'rgb(255, 255, 255)'}
    pdf = p.pdf(format='A4')
    assert len(pdf) > 20000


# ---------- WEB-05: opening a page talks to the site only ----------
@pytest.mark.parametrize('path,outside', [('index.html', set()), ('privacy.html', set()), ('404.html', set()), ('book.html', {'calendar.google.com'})])
def test_pages_load_their_fonts_from_the_site(open_page, path, outside):
    from urllib.parse import urlparse
    s = open_page(path, gl=False, wait=2000)
    if path == 'book.html':
        s.page.evaluate("document.getElementById('sched').scrollIntoView()")   # the calendar frame is lazy
        s.page.wait_for_timeout(1200)
    hosts = {urlparse(u).hostname for u in s.requests} - {'127.0.0.1'}
    assert hosts == outside, hosts
    fonts = s.page.evaluate("document.fonts.ready.then(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, '')))")
    assert 'Schibsted Grotesk' in fonts
    assert any('/assets/fonts/' in u and u.endswith('.woff2') for u in s.requests)


@pytest.mark.parametrize('page', ['index.html', 'book.html'])
def test_arabic_text_uses_the_self_hosted_faces(open_page, page):
    s = open_page(page, gl=False, lang='ar', wait=2000)
    fonts = s.page.evaluate("document.fonts.ready.then(() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g, '')))")
    assert 'IBM Plex Sans Arabic' in fonts and 'Reem Kufi' in fonts, fonts
