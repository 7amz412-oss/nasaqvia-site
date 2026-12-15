"""Accessibility audit with axe-core (WCAG 2.2 A/AA + best practices) on every page,
both languages, desktop and mobile. Prints a summary and writes evidence JSON.

Usage: python3 tools/audit_a11y.py [out.json]
"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright
from qa_common import GL_ARGS, PAGES, ROOT, install_routes, serve

AXE = None
for cand in [ROOT / 'node_modules/axe-core/axe.min.js', pathlib.Path('/home/claude/devtools/qa/node_modules/axe-core/axe.min.js')]:
    if cand.exists():
        AXE = cand.read_text()
        break
assert AXE, 'axe-core not installed (npm i)'
TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']


def run(out=None):
    results, total = [], 0
    with serve() as base, sync_playwright() as p:
        b = p.chromium.launch(args=GL_ARGS)
        for page in PAGES:
            for lang in ('en', 'ar'):
                for name, vp, mobile in (('desktop', (1440, 900), False), ('mobile', (390, 844), True)):
                    kw = dict(viewport={'width': vp[0], 'height': vp[1]})
                    if mobile:
                        kw.update(is_mobile=True, has_touch=True, device_scale_factor=2)
                    ctx = b.new_context(**kw)
                    install_routes(ctx, lang, desktop_tier=not mobile)
                    pg = ctx.new_page()
                    pg.goto(base + page)
                    pg.wait_for_timeout(1500)
                    # let entrance transitions finish so contrast is measured on settled content
                    h = pg.evaluate('document.documentElement.scrollHeight')
                    for y in range(0, h, 600):
                        pg.evaluate(f'window.NQVScroll ? NQVScroll.scrollTo({y},{{immediate:true}}) : scrollTo(0,{y})')
                        pg.wait_for_timeout(80)
                    pg.wait_for_timeout(1400)
                    pg.evaluate(AXE)  # through the debugger: the page CSP refuses injected <script> tags
                    res = pg.evaluate('(tags) => axe.run(document, {runOnly: {type: "tag", values: tags}})', TAGS)
                    v = [{'id': x['id'], 'impact': x['impact'], 'help': x['help'], 'nodes': [n['target'] for n in x['nodes']][:6],
                          'summary': x['nodes'][0].get('failureSummary', '')[:300]} for x in res['violations']]
                    total += len(v)
                    results.append({'page': page, 'lang': lang, 'view': name, 'violations': v, 'passes': len(res['passes'])})
                    print(f"{page:13} {lang} {name:7} violations={len(v)} passes={len(res['passes'])} " + ', '.join(f"{x['id']}({x['impact']},{len(x['nodes'])})" for x in v))
                    ctx.close()
        b.close()
    if out:
        pathlib.Path(out).write_text(json.dumps(results, ensure_ascii=False, indent=1))
    print('TOTAL violations:', total)
    return total


if __name__ == '__main__':
    sys.exit(1 if run(sys.argv[1] if len(sys.argv) > 1 else None) else 0)
