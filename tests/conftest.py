"""Shared fixtures. The suite is hermetic: it serves the site folder on localhost, stubs the
one third-party host the pages use (Google Calendar, on the booking page) and blocks everything else."""
import pathlib, sys

import pytest
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'build'))
from qa_common import GL_ARGS, SITE, install_routes, serve  # noqa: E402

VIEWPORTS = [(360, 740), (390, 844), (414, 896), (768, 1024), (834, 1194), (1024, 768), (1180, 820), (1280, 800), (1440, 900), (1920, 1080)]
ALLOWED_HOSTS = {'127.0.0.1', 'calendar.google.com'}

CSP_SPY = """
window.__csp = [];
document.addEventListener('securitypolicyviolation', function (e) {
  window.__csp.push(e.violatedDirective + ' | ' + (e.blockedURI || 'inline') + ' | ' + (e.sourceFile || '') + ':' + e.lineNumber);
});
"""


class Session:
    """One page plus everything it logged: script errors, console errors, CSP violations, requests."""

    def __init__(self, ctx, page):
        self.ctx, self.page = ctx, page
        self.errors, self.console, self.requests, self.failed = [], [], [], []
        page.on('pageerror', lambda e: self.errors.append(str(e)))
        page.on('console', lambda m: self.console.append(m.text) if m.type == 'error' else None)
        page.on('request', lambda r: self.requests.append(r.url))
        page.on('requestfailed', lambda r: self.failed.append(r.url))

    def csp(self):
        return self.page.evaluate('window.__csp || []')

    def hosts(self):
        from urllib.parse import urlparse
        return {urlparse(u).hostname for u in self.requests if u.startswith('http')}

    def jump(self, y):
        """Go straight to a scroll position (no smooth animation), whichever scroller is active."""
        self.page.evaluate("(y) => { if (y === 'end') y = document.documentElement.scrollHeight; window.NQVScroll ? NQVScroll.scrollTo(y, {immediate: true}) : scrollTo({top: y, behavior: 'instant'}); }", y)

    def scroll_through(self, step=600):
        h = self.page.evaluate('document.documentElement.scrollHeight')
        for y in range(0, h, step):
            self.jump(y)
            self.page.wait_for_timeout(60)

    def click_at(self, selector):
        """A real pointer click at the element's centre, without Playwright's scroll-into-view step."""
        x, y = self.page.evaluate("(q) => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }", selector)
        self.page.mouse.click(x, y)

    def clean(self):
        """No script errors, no console errors, no CSP violations."""
        noise = ('GPU stall', 'Failed to load resource')  # the second is asserted separately via self.failed
        console = [c for c in self.console if not any(n in c for n in noise)]
        return {'errors': self.errors, 'console': console, 'csp': self.csp()}


@pytest.fixture(scope='session')
def base():
    with serve() as url:
        yield url


@pytest.fixture(scope='session')
def pw():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope='session')
def browser(pw):
    b = pw.chromium.launch(args=GL_ARGS)
    yield b
    b.close()


@pytest.fixture(scope='session')
def browser_nogl(pw):
    b = pw.chromium.launch(args=['--disable-webgl', '--disable-3d-apis'])
    yield b
    b.close()


@pytest.fixture
def open_page(browser, base):
    made = []

    def _open(path='index.html', lang='en', viewport=(1440, 900), mobile=False, gl=True, wait=900, on=None, init=None, **ctx_kw):
        kw = dict(viewport={'width': viewport[0], 'height': viewport[1]})
        if mobile:
            kw.update(is_mobile=True, has_touch=True, device_scale_factor=2)
        kw.update(ctx_kw)
        ctx = (on or browser).new_context(**kw)
        install_routes(ctx, lang, desktop_tier=not mobile)
        ctx.add_init_script(CSP_SPY)
        if init:
            ctx.add_init_script(init)
        if not gl:  # skip the heavy WebGL bundle: the page must fall back to the still image
            ctx.route('**/object.js*', lambda r: r.abort())
        page = ctx.new_page()
        s = Session(ctx, page)
        made.append(ctx)
        page.goto(base + path)
        page.wait_for_timeout(wait)
        return s

    yield _open
    for c in made:
        c.close()


@pytest.fixture(scope='session')
def site():
    return SITE
