"""Layout on every page, both languages, from a 320px phone to a 1920px desktop."""
import pytest
from conftest import VIEWPORTS
from qa_common import PAGES

SIZES = [(320, 640)] + VIEWPORTS
CUT = """() => [...document.querySelectorAll('h1,h2,h3,p,li,a,button,dt,dd,small,iframe,video,img')].filter(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (!r.width || !r.height || cs.visibility === 'hidden' || cs.position === 'fixed' && e.matches('.skip')) return false;
    if (e.closest('.skip, .wa-label, #how.is-diagram .step-body, .menu-btn, [aria-hidden=true]')) return false;   // visually hidden labels and decoration
    return r.left < -1 || r.right > innerWidth + 1; }).map(e => e.tagName + ':' + (e.className || '') + ':' + e.textContent.trim().slice(0, 24) + ' ' + Math.round(e.getBoundingClientRect().left) + '..' + Math.round(e.getBoundingClientRect().right))"""
HEADER = """() => { const items = [...document.querySelectorAll('.top a, .top button')].map(e => ({n: e.className.split(' ')[0] || e.id, r: e.getBoundingClientRect()})).filter(i => i.r.width);
    const out = items.filter(i => i.r.left < 8 || i.r.right > innerWidth - 8 || i.r.top < 0 || i.r.bottom > document.querySelector('.top').getBoundingClientRect().bottom + 1).map(i => i.n + ' is cut off');
    for (let a = 0; a < items.length; a++) for (let b = a + 1; b < items.length; b++) { const A = items[a].r, B = items[b].r;
      if (items[a].n !== 'brand' || !items[b].n.startsWith('wordmark')) if (A.left < B.right - 1 && B.left < A.right - 1 && A.top < B.bottom && B.top < A.bottom) out.push(items[a].n + ' overlaps ' + items[b].n); }
    return out; }"""


@pytest.mark.slow
@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('viewport', SIZES, ids=[f'{w}x{h}' for w, h in SIZES])
@pytest.mark.parametrize('page', PAGES)
def test_nothing_overflows_or_is_cut_off(open_page, page, viewport, lang):
    s = open_page(page, lang=lang, viewport=viewport, mobile=viewport[0] < 900, gl=False, wait=500)
    assert s.page.evaluate(HEADER) == [], 'header controls stay on screen and apart'
    s.scroll_through()
    width = s.page.evaluate('[document.documentElement.scrollWidth, innerWidth]')
    assert width[0] <= width[1], width
    cut = s.page.evaluate(CUT)
    assert not cut, cut
    assert s.clean() == {'errors': [], 'console': [], 'csp': []}


COVERED = """() => { const fl = [...document.querySelectorAll('.floats a')].map(a => a.getBoundingClientRect()).filter(r => r.width);
    return [...document.querySelectorAll('main a, main button, footer a, footer button, footer span, footer p')].filter(e => { const r = e.getBoundingClientRect();
      if (!r.width || r.bottom < 0 || r.top > innerHeight || e.children.length && !e.matches('a, button')) return false;
      return fl.some(f => r.left < f.right && f.left < r.right && r.top < f.bottom && f.top < r.bottom); }).map(e => e.tagName + ':' + e.textContent.trim().slice(0, 30)); }"""


@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('viewport', [(320, 640), (390, 844), (768, 1024), (1024, 768), (1280, 800), (1440, 900)], ids=lambda v: f'{v[0]}x{v[1]}')
@pytest.mark.parametrize('page', PAGES)
def test_floating_buttons_never_sit_on_the_end_of_the_page(open_page, page, viewport, lang):
    """At the very end a reader cannot scroll further, so nothing there may be under the floating buttons."""
    s = open_page(page, lang=lang, viewport=viewport, mobile=viewport[0] < 900, gl=False, wait=500)
    s.jump('end')
    s.page.wait_for_timeout(500)
    assert s.page.evaluate(COVERED) == []


@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('viewport', [(390, 844), (1280, 800), (1440, 900)], ids=lambda v: f'{v[0]}x{v[1]}')
def test_floating_buttons_step_aside_for_the_video_controls(open_page, viewport, lang):
    """Since 20/12/2026 the buttons wait for the first screen to pass and for the agents to finish; then they show,
    leave the film's control bar free, and come back."""
    s = open_page(lang=lang, viewport=viewport, mobile=viewport[0] < 900, gl=False, wait=700)
    p = s.page
    p.evaluate("document.getElementById('pAct').click()")   # the agents' build is skipped
    shown = "[...document.querySelectorAll('.floats a')].map(a => getComputedStyle(a).visibility)"
    s.jump(1200)
    p.wait_for_timeout(700)
    assert p.evaluate(shown) == ['visible', 'visible']
    # put the film's control bar exactly where the buttons live
    s.jump(p.evaluate("(() => { const r = document.querySelector('.player').getBoundingClientRect(); return Math.round(scrollY + r.bottom - innerHeight + 30); })()"))
    p.wait_for_timeout(700)
    clear = p.evaluate("""(() => { const v = document.querySelector('.player').getBoundingClientRect();
        return [...document.querySelectorAll('.floats a')].every(a => { const f = a.getBoundingClientRect();
            return getComputedStyle(a).visibility === 'hidden' || f.right <= v.left || f.left >= v.right || f.bottom <= v.bottom - 84 || f.top >= v.bottom; }); })()""")
    assert clear, 'the buttons leave the control bar free'
    assert p.evaluate("(() => { const v = document.getElementById('vid').getBoundingClientRect(); const x = document.documentElement.dir === 'rtl' ? v.left + 40 : v.right - 40; const h = document.elementFromPoint(x, v.bottom - 20); return h && h.id; })()") == 'vid'
    s.jump(1200)
    p.wait_for_timeout(700)
    assert p.evaluate(shown) == ['visible', 'visible'], 'and return afterwards'
