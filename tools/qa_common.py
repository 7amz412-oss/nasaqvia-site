"""Shared helpers for the Nasaqvia QA tools and tests.

The site under test is a plain folder of static files (the deploy branch checkout).
Set NASAQVIA_SITE to its path; default is ../nasaqvia-site next to this repo.
Tests serve it from a local HTTP server and never touch the public site or n8n.
"""
import contextlib, functools, http.server, os, pathlib, re, socket, threading

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = pathlib.Path(os.environ.get('NASAQVIA_SITE', ROOT.parent / 'nasaqvia-site')).resolve()
PAGES = ['index.html', 'book.html', 'privacy.html', '404.html']
GL_ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

# Local stand-ins for third-party hosts, so tests are hermetic and send nothing outside.
FONT_DIR = pathlib.Path(os.environ.get('NASAQVIA_FONTS', '/home/claude/devtools/fonts'))
BLOCKED = []  # every request to an unexpected outside host, across the run
SCHED_STUB = ('<!doctype html><html><body style="margin:0;height:100vh;display:grid;place-items:center;'
              'font:15px system-ui;color:#555;background:#fff"><div>Google Calendar booking widget (stubbed in tests)</div></body></html>')


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_error(self, code, message=None, explain=None):
        # GitHub Pages serves /404.html for unknown paths; mirror that so the 404 page can be tested.
        if code == 404 and (SITE / '404.html').exists():
            body = (SITE / '404.html').read_bytes()
            self.send_response(404)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)


@contextlib.contextmanager
def serve(site=None):
    """Serve the site folder on a free localhost port; yields the base URL."""
    site = pathlib.Path(site or SITE)
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    handler = functools.partial(_Quiet, directory=str(site))
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', port), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        yield f'http://127.0.0.1:{port}/'
    finally:
        httpd.shutdown()


def font_css():
    f = FONT_DIR / 'local-fonts-all.css'
    return f.read_text() if f.exists() else ''


def install_routes(ctx, lang=None, desktop_tier=True, sync=True):
    """Route third-party hosts to local stand-ins and preset the language (sync Playwright API)."""
    init = ''
    if lang:
        init += "try{localStorage.setItem('nasaqvia-lang','%s')}catch(e){}" % lang
    if desktop_tier:
        init += (";Object.defineProperty(navigator,'hardwareConcurrency',{get:()=>8});"
                 "Object.defineProperty(navigator,'deviceMemory',{get:()=>8});")
    if init:
        ctx.add_init_script(init)
    css = font_css()

    def fonts(route):
        route.fulfill(status=200, content_type='text/css', body=css)

    def font_file(route):
        m = re.search(r'/__local(v?)/([^/]+)/files/([^?]+)', route.request.url)
        if not m:
            return route.abort()
        base = FONT_DIR / 'node_modules' / ('@fontsource-variable' if m.group(1) else '@fontsource')
        route.fulfill(status=200, content_type='font/woff2', path=str(base / m.group(2) / 'files' / m.group(3)))

    def sched(route):
        route.fulfill(status=200, content_type='text/html', body=SCHED_STUB)

    def outside(route):
        BLOCKED.append(route.request.url)
        route.abort()

    # Registered first, so the specific stand-ins below win; anything else that is not localhost is refused.
    ctx.route(re.compile(r'^(?!https?://127\.0\.0\.1[:/])https?://'), outside)
    ctx.route('https://fonts.googleapis.com/**', fonts)
    ctx.route('https://fonts.gstatic.com/**', font_file)
    ctx.route('https://calendar.google.com/**', sched)
