"""Accessibility: automated WCAG 2.2 A/AA rules (axe-core) plus keyboard behaviour that rules cannot see."""
import pathlib

import pytest
from conftest import SITE  # noqa: F401
from qa_common import PAGES, ROOT

AXE = (ROOT / 'node_modules/axe-core/axe.min.js').read_text()
TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']
VIEWS = [('desktop', (1440, 900), False), ('mobile', (390, 844), True)]


def axe(s, context='document'):
    s.page.evaluate(AXE)  # through the debugger: the page CSP refuses injected <script> tags
    res = s.page.evaluate('(tags) => axe.run(%s, {runOnly: {type: "tag", values: tags}})' % context, TAGS)
    return [f"{v['id']} ({v['impact']}): {[n['target'] for n in v['nodes']][:4]}" for v in res['violations']], res


@pytest.mark.slow
@pytest.mark.parametrize('view', VIEWS, ids=[v[0] for v in VIEWS])
@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('page', PAGES)
def test_axe_finds_no_violations(open_page, page, lang, view):
    s = open_page(page, lang=lang, viewport=view[1], mobile=view[2], gl=False, wait=1200)
    s.scroll_through()
    s.page.wait_for_timeout(1500)  # entrance transitions settle, so contrast is measured on final colours
    violations, res = axe(s)
    assert not violations, violations
    assert len(res['passes']) >= 20


@pytest.mark.parametrize('view', VIEWS, ids=[v[0] for v in VIEWS])
@pytest.mark.parametrize('page', ['ar/', 'ar/book.html'])
def test_axe_finds_no_violations_on_the_arabic_documents(open_page, page, view):
    """Audit WEB-13: the documents under /ar/ (Arabic from their first byte, whatever the visitor chose before)."""
    s = open_page(page, lang='en', viewport=view[1], mobile=view[2], gl=False, wait=1200)
    assert s.page.evaluate('document.documentElement.lang') == 'ar'
    s.scroll_through()
    s.page.wait_for_timeout(1500)
    violations, res = axe(s)
    assert not violations, violations
    assert len(res['passes']) >= 20


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_axe_with_the_mobile_menu_open(open_page, lang):
    s = open_page(lang=lang, viewport=(390, 844), mobile=True, gl=False)
    s.page.click('#menuBtn')
    s.page.wait_for_timeout(400)
    violations, _ = axe(s)
    assert not violations, violations


def test_axe_on_the_step_filter_and_the_compare_slider(open_page):
    s = open_page(gl=False)
    s.page.evaluate("document.getElementById('pAct').click()")
    s.page.evaluate("document.getElementById('how').scrollIntoView({block: 'center'})")
    s.page.click('.tabs button[data-c="ai"]')
    s.page.fill('#q', 'reply')
    s.page.wait_for_timeout(400)
    violations, _ = axe(s, "document.getElementById('how')")
    assert not violations, violations
    s.page.evaluate("document.getElementById('demo').scrollIntoView({block: 'center'})")
    s.page.focus('#cmpR')
    s.page.keyboard.press('ArrowLeft')
    violations, _ = axe(s, "document.getElementById('demo')")
    assert not violations, violations


# ---------- keyboard ----------
FOCUS = """() => { const e = document.activeElement; if (!e || e === document.body || e === document.documentElement) return null;
  const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
  const x = Math.min(Math.max(r.left + r.width / 2, 1), innerWidth - 2), y = (Math.max(r.top, 0) + Math.min(r.bottom, innerHeight)) / 2;   // middle of the part on screen
  const hit = document.elementFromPoint(x, y);
  const ring = (parseFloat(cs.outlineWidth) > 0 && cs.outlineStyle !== 'none') || (e.tagName === 'VIDEO' && !e.matches(':focus-visible')) || e.tagName === 'IFRAME';   // inner controls and framed documents draw their own ring
  return {name: (e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.className && e.className.baseVal === undefined ? '.' + String(e.className).split(' ')[0] : '')) + (e.getAttribute('href') ? '[' + e.getAttribute('href').slice(0, 28) + ']' : ''),
    inHeader: !!e.closest('.top'), top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight, y: Math.round(scrollY),
    visible: r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight,
    covered: !(hit && (e.contains(hit) || hit.contains(e))), coveredBy: hit ? hit.tagName.toLowerCase() + '.' + String(hit.className).split(' ')[0] : null, ring: ring}; }"""


def walk(s, key, limit=80):
    seen = []
    for _ in range(limit):
        s.page.keyboard.press(key)
        s.page.wait_for_timeout(450)  # a focus-driven scroll (smooth) has time to finish
        f = s.page.evaluate(FOCUS)
        if f is None or (seen and f['name'] == seen[0]['name']):
            break
        if seen and f['name'] == seen[-1]['name'] and f['name'].startswith('#demoVideo'):
            continue  # the video's own controls: several stops inside one element
        seen.append(f)
    return seen


@pytest.mark.slow
@pytest.mark.parametrize('view', VIEWS, ids=[v[0] for v in VIEWS])
@pytest.mark.parametrize('page', PAGES)
def test_keyboard_focus_is_always_visible(open_page, page, view):
    """Tab forward through the whole page, then Shift+Tab back from the end: every stop is on
    screen, not hidden under the fixed header, and shows a focus ring (WCAG 2.4.7, 2.4.11)."""
    s = open_page(page, viewport=view[1], mobile=view[2], gl=False, wait=1200)
    forward = walk(s, 'Tab')
    assert len(forward) >= 6, forward
    assert forward[0]['name'].startswith('a.skip'), 'the skip link is the first stop'
    s.page.evaluate('document.activeElement.blur()')
    s.jump('end')
    s.page.wait_for_timeout(500)
    backward = walk(s, 'Shift+Tab')
    assert len(backward) == len(forward), (len(forward), len(backward))
    for stop in forward + backward:
        assert stop['visible'], stop
        assert stop['inHeader'] or not stop['covered'], stop
        assert stop['ring'], stop


@pytest.mark.parametrize('view', VIEWS, ids=[v[0] for v in VIEWS])
@pytest.mark.parametrize('page', PAGES)
def test_focusing_the_header_does_not_move_the_page(open_page, page, view):
    """A reader who has scrolled down and tabs back into the header must stay where they are."""
    s = open_page(page, viewport=view[1], mobile=view[2], gl=False, wait=1200)
    p = s.page
    height = p.evaluate('document.documentElement.scrollHeight - innerHeight')
    if height < 300:
        pytest.skip('page does not scroll at this size')
    y = min(1400, height)
    s.jump(y)
    p.wait_for_timeout(600)
    start = p.evaluate('Math.round(scrollY)')
    moved = []
    for sel in p.evaluate("[...document.querySelectorAll('.top a, .top button')].filter(e => e.getBoundingClientRect().width > 0).map((e, i) => { e.dataset.t = i; return '[data-t=\"' + i + '\"]'; })"):
        p.focus(sel)
        p.wait_for_timeout(500)
        now = p.evaluate('Math.round(scrollY)')
        if abs(now - start) > 2:
            moved.append((sel, start, now))
            s.jump(y)
            p.wait_for_timeout(400)
    assert not moved, moved


def test_skip_link_jumps_to_the_content(open_page):
    s = open_page(gl=False)
    p = s.page
    p.keyboard.press('Tab')
    assert p.evaluate("document.activeElement.className") == 'skip'
    box = p.evaluate("(r => [Math.round(r.top), Math.round(r.left)])(document.activeElement.getBoundingClientRect())")
    assert box[0] >= 0 and box[1] >= 0, 'the skip link becomes visible on focus'
    p.keyboard.press('Enter')
    p.wait_for_timeout(1200)
    assert p.evaluate('location.hash') == '#main'
    p.keyboard.press('Tab')
    assert p.evaluate("!!document.activeElement.closest('main')"), 'the next Tab lands inside the main content'


# ---------- structure ----------
@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('page', PAGES)
def test_headings_and_landmarks(open_page, page, lang):
    s = open_page(page, lang=lang, gl=False, wait=500)
    info = s.page.evaluate("""() => { const shown = e => e.getClientRects().length > 0;
      const hs = [...document.querySelectorAll('h1,h2,h3,h4')].filter(shown).map(h => +h.tagName[1]);
      return {levels: hs, h1: hs.filter(l => l === 1).length, main: document.querySelectorAll('main').length,
        header: document.querySelectorAll('header').length, footer: document.querySelectorAll('footer').length, nav: document.querySelectorAll('nav').length,
        lang: document.documentElement.lang, dir: document.documentElement.dir, title: document.title.length}; }""")
    assert info['h1'] == 1 and info['main'] == 1 and info['header'] == 1 and info['footer'] == 1
    jumps = [(a, b) for a, b in zip(info['levels'], info['levels'][1:]) if b - a > 1]
    assert not jumps, f'heading levels skip: {jumps}'
    assert (info['lang'], info['dir']) == ((lang, 'rtl') if lang == 'ar' else (lang, 'ltr')) and info['title'] > 5


TARGETS = """() => [...document.querySelectorAll('a, button')].map(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (!r.width || cs.visibility === 'hidden') return null;
    if (cs.display === 'inline' && e.closest('p, li') ) return null;                      // links inside a sentence are exempt (WCAG 2.5.8)
    let w = r.width, h = r.height;
    for (const pseudo of ['::before', '::after']) {                                        // an invisible pseudo-element may extend the hit area
      const ps = getComputedStyle(e, pseudo);
      if (ps.content === 'none' || ps.position !== 'absolute') continue;
      const grow = k => Math.max(0, -parseFloat(ps[k]) || 0);
      w = Math.max(w, r.width + grow('left') + grow('right')); h = Math.max(h, r.height + grow('top') + grow('bottom'));
    }
    const primary = e.matches('.btn, .menu-btn, .menu, .lang, .wa-float, .tg-float, .back');
    return {el: e.outerHTML.replace(/\\s+/g, ' ').slice(0, 70), w: Math.round(w), h: Math.round(h), need: primary ? 44 : 24};
  }).filter(Boolean)"""


@pytest.mark.parametrize('lang', ['en', 'ar'])
@pytest.mark.parametrize('page', PAGES)
def test_touch_targets_are_large_enough(open_page, page, lang):
    """WCAG 2.5.8 (AA) asks for 24x24 CSS px. Primary controls here must give a 44px finger target
    in at least one direction and never less than 40px in the other."""
    s = open_page(page, lang=lang, viewport=(390, 844), mobile=True, gl=False, wait=700)
    targets = s.page.evaluate(TARGETS)
    assert len(targets) >= 5
    small = [t for t in targets if min(t['w'], t['h']) < (40 if t['need'] == 44 else 24) or max(t['w'], t['h']) < t['need']]
    assert not small, small


@pytest.mark.parametrize('page', PAGES)
def test_language_button_answers_a_fingertip_off_centre(open_page, page):
    s = open_page(page, viewport=(390, 844), mobile=True, gl=False, wait=700)
    box = s.page.evaluate("(r => [r.left + r.width / 2, r.bottom + 5, r.left - 6, r.top + r.height / 2])(document.getElementById('langBtn').getBoundingClientRect())")
    s.page.mouse.click(box[0], box[1])   # just below the visible label
    assert s.page.evaluate('document.documentElement.lang') == 'ar'
    box = s.page.evaluate("(r => [r.left + r.width / 2, r.bottom + 5, r.left - 6, r.top + r.height / 2])(document.getElementById('langBtn').getBoundingClientRect())")
    s.page.mouse.click(box[2], box[3])   # just beside it
    assert s.page.evaluate('document.documentElement.lang') == 'en'


def test_text_can_be_enlarged_to_200_percent(open_page):
    """WCAG 1.4.4: at 200% zoom (a 720px-wide layout viewport) nothing is cut off or overlaps."""
    s = open_page(viewport=(720, 450), gl=False, wait=700)
    s.scroll_through(300)
    width = s.page.evaluate('[document.documentElement.scrollWidth, innerWidth]')
    assert width[0] <= width[1], width


def test_reflow_at_320px(open_page):
    """WCAG 1.4.10: content reflows to a 320px column without two-dimensional scrolling."""
    for path in PAGES:
        s = open_page(path, viewport=(320, 640), mobile=True, gl=False, wait=600)
        s.scroll_through(400)
        width = s.page.evaluate('[document.documentElement.scrollWidth, innerWidth]')
        assert width[0] <= width[1], (path, width)
