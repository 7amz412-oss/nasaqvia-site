#!/usr/bin/env python3
"""Regenerates the rendered images from the site's own assets, so they stay in step with the design.

  assets/object-still.webp   the 3D object, finished pose, transparent (shown when WebGL is unavailable)
  assets/og-image.jpg        1200x630 share preview (WhatsApp, LinkedIn, X)
  favicon.ico                16/32/48 from favicon.svg

Needs Playwright's Chromium (software WebGL is fine). Usage: python3 build/render_images.py [still] [og] [favicon]
"""
import io, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
from PIL import Image
from playwright.sync_api import sync_playwright
from qa_common import GL_ARGS, SITE, install_routes, serve

STILL = '''<!DOCTYPE html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:transparent}
.o{position:relative;width:806px;height:660px}.o canvas{position:absolute;inset:0;width:100%;height:100%}</style></head>
<body><div class="o" data-nqv-object></div><script src="assets/sovereign/object.js"></script></body></html>'''


def og_html():
    idx = (SITE / 'index.html').read_text(encoding='utf-8')
    h1 = re.search(r'<h1 id="hero-title">\s*<span class="en">(.*?)</span><span class="ar">(.*?)</span>', idx, re.S)
    logo = re.search(r'<a class="brand"[^>]*>\s*(<svg.*?</svg>)', idx, re.S).group(1)
    plate = re.sub(r'<text[^>]*>.*?</text>', '', (SITE / 'assets/astro.svg').read_text(encoding='utf-8'))
    (SITE / '_plate.svg').write_text(plate, encoding='utf-8')
    return f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;600;700&family=IBM+Plex+Sans+Arabic:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
html,body{{margin:0;width:1200px;height:630px;background:#090C10;overflow:hidden}}
body{{position:relative;font-family:"Schibsted Grotesk",Arial,sans-serif;color:#EDEBE4}}
.grid{{position:absolute;inset:0 56px;background:repeating-linear-gradient(90deg,rgba(237,235,228,.08) 0 1px,transparent 1px calc((100% + 20px)/12));-webkit-mask:linear-gradient(#000,transparent 30%,transparent 75%,#000)}}
.sky{{position:absolute;right:-70px;top:-55px;width:740px;height:740px;background:url(_plate.svg) center/contain no-repeat}}
.obj{{position:absolute;right:-18px;top:44px;width:680px;height:557px;background:url(assets/object-still.webp) center/contain no-repeat}}
.brand{{position:absolute;left:56px;top:48px;display:flex;align-items:center;gap:14px}}
.brand svg{{width:34px;height:34px}} .brand b{{font-weight:600;font-size:16px;letter-spacing:.34em}}
.txt{{position:absolute;left:56px;top:150px;width:540px}}
.rule{{width:56px;height:2px;background:#C5A66B;margin-bottom:30px}}
h1{{margin:0;font-weight:600;font-size:56px;line-height:1.02;letter-spacing:-.036em;text-wrap:balance}}
.ar{{margin-top:28px;font:500 24px/1.5 "IBM Plex Sans Arabic",sans-serif;direction:rtl;text-align:left;white-space:nowrap;color:#BFC1BC}}
.ruler{{position:absolute;left:56px;right:56px;bottom:40px;height:9px;opacity:.6;background:linear-gradient(rgba(237,235,228,.2),rgba(237,235,228,.2)) 0 100%/100% 1px no-repeat,repeating-linear-gradient(90deg,rgba(237,235,228,.2) 0 1px,transparent 1px 10px) 0 100%/100% 5px no-repeat,repeating-linear-gradient(90deg,#BFC1BC 0 1px,transparent 1px 100px) 0 100%/100% 9px no-repeat}}
</style></head><body>
<div class="grid"></div><div class="sky"></div><div class="obj"></div>
<div class="brand">{logo}<b>NASAQVIA</b></div>
<div class="txt"><div class="rule"></div><h1>{h1.group(1).strip()}</h1><div class="ar">{h1.group(2).strip()}</div></div>
<div class="ruler"></div></body></html>'''


def main(what):
    with serve() as base, sync_playwright() as p:
        b = p.chromium.launch(args=GL_ARGS)
        if 'still' in what:
            (SITE / '_still.html').write_text(STILL, encoding='utf-8')
            ctx = b.new_context(viewport={'width': 806, 'height': 660}, device_scale_factor=1.5, reduced_motion='reduce')
            pg = ctx.new_page(); pg.goto(base + '_still.html'); pg.wait_for_timeout(5000)
            png = pg.screenshot(omit_background=True); ctx.close()
            (SITE / '_still.html').unlink()
            Image.open(io.BytesIO(png)).convert('RGBA').save(SITE / 'assets/object-still.webp', 'WEBP', quality=88, method=6)
            print('object-still.webp', (SITE / 'assets/object-still.webp').stat().st_size)
        if 'og' in what:
            (SITE / '_og.html').write_text(og_html(), encoding='utf-8')
            ctx = b.new_context(viewport={'width': 1200, 'height': 630}); install_routes(ctx, 'en')
            pg = ctx.new_page(); pg.goto(base + '_og.html'); pg.wait_for_timeout(1500)
            pg.screenshot(path=str(SITE / 'assets/og-image.jpg'), type='jpeg', quality=88); ctx.close()
            (SITE / '_og.html').unlink(); (SITE / '_plate.svg').unlink()
            print('og-image.jpg', (SITE / 'assets/og-image.jpg').stat().st_size)
        if 'favicon' in what:
            svg = (SITE / 'favicon.svg').read_text(encoding='utf-8')
            pg = b.new_page(viewport={'width': 256, 'height': 256})
            pg.set_content(f'<html><body style="margin:0;background:transparent"><style>svg{{width:256px;height:256px;display:block}}</style>{svg}</body></html>')
            png = pg.screenshot(omit_background=True)
            Image.open(io.BytesIO(png)).convert('RGBA').save(SITE / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
            print('favicon.ico', (SITE / 'favicon.ico').stat().st_size)
        b.close()


if __name__ == '__main__':
    main(sys.argv[1:] or ['still', 'og', 'favicon'])
