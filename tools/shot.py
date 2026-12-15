"""Screenshot helper for visual review.
Usage: python3 tools/shot.py OUT.png PAGE [--lang ar] [--vp 390x844] [--mobile] [--y bottom|N] [--sel CSS] [--gl] [--full] [--wait MS] [--js 'code']
"""
import argparse, sys
from playwright.sync_api import sync_playwright
from qa_common import GL_ARGS, install_routes, serve


def main():
    a = argparse.ArgumentParser()
    a.add_argument('out'); a.add_argument('page')
    a.add_argument('--lang', default='en'); a.add_argument('--vp', default='1440x900'); a.add_argument('--mobile', action='store_true')
    a.add_argument('--y', default='0'); a.add_argument('--sel'); a.add_argument('--gl', action='store_true'); a.add_argument('--full', action='store_true')
    a.add_argument('--wait', type=int, default=1200); a.add_argument('--js'); a.add_argument('--reduce', action='store_true'); a.add_argument('--site')
    o = a.parse_args()
    w, h = map(int, o.vp.split('x'))
    with serve(o.site) as base, sync_playwright() as p:
        b = p.chromium.launch(args=GL_ARGS)
        kw = dict(viewport={'width': w, 'height': h})
        if o.mobile:
            kw.update(is_mobile=True, has_touch=True, device_scale_factor=2)
        if o.reduce:
            kw['reduced_motion'] = 'reduce'
        ctx = b.new_context(**kw)
        install_routes(ctx, o.lang, desktop_tier=not o.mobile)
        if not o.gl:
            ctx.route('**/object.js*', lambda r: r.abort())
        pg = ctx.new_page()
        pg.goto(base + o.page)
        pg.wait_for_timeout(o.wait)
        if o.sel:
            pg.evaluate("(s) => document.querySelector(s).scrollIntoView({block: 'center'})", o.sel)
        elif o.y != '0':
            y = 'document.documentElement.scrollHeight' if o.y == 'bottom' else o.y
            pg.evaluate(f'window.NQVScroll ? NQVScroll.scrollTo({y}, {{immediate: true}}) : scrollTo(0, {y})')
        pg.wait_for_timeout(1300)
        if o.js:
            print(pg.evaluate(o.js))
            pg.wait_for_timeout(700)
        pg.screenshot(path=o.out, full_page=o.full)
        b.close()


if __name__ == '__main__':
    sys.exit(main())
