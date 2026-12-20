#!/usr/bin/env python3
"""Content-Security-Policy for the static pages.

GitHub Pages cannot send response headers, so each page carries its policy in a
<meta http-equiv> tag. Inline scripts and styles are allowed by SHA-256 hash only
(no 'unsafe-inline'), so any edit to an inline block must be followed by:

    python3 build/csp.py            # re-stamp every page in the site folder
    python3 build/csp.py --check    # exit 1 if any page's policy is stale (used by tests)

frame-ancestors, sandbox and report-uri are ignored in <meta> policies; clickjacking
is handled by the small frame guard in each page's first inline script.
"""
import base64, hashlib, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = pathlib.Path(os.environ.get('NASAQVIA_SITE', ROOT.parent / 'nasaqvia-site')).resolve()
FRAMES = {'book.html': 'https://calendar.google.com'}   # the only page that embeds another site
# audit WEB-23: every page in the site folder is stamped, so a new page cannot ship without a policy; since WEB-13 the
# folders too (the Arabic documents in ar/). Keys are paths from the site folder, frames go by file name.
PAGES = {p.relative_to(SITE).as_posix(): FRAMES.get(p.name) for p in sorted(SITE.rglob('*.html'))
         if not any(part.startswith('.') for part in p.relative_to(SITE).parts)}
META = re.compile(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">\n?')
JS_TYPES = {'', 'text/javascript', 'application/javascript', 'module'}


def _hash(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode('utf-8')).digest()).decode() + "'"


def inline_blocks(html):
    """(executable inline scripts, inline styles) as written between the tags."""
    scripts = []
    # audit WEB-23: tags in any letter case; only an attribute named exactly src (not data-src) makes a script external
    for attrs, body in re.findall(r'<script\b([^>]*)>(.*?)</script\s*>', html, re.S | re.I):
        if re.search(r'(?:^|\s)src\s*=', attrs, re.I):
            continue
        m = re.search(r'(?:^|\s)type\s*=\s*"([^"]*)"', attrs, re.I)
        if (m.group(1).strip().lower() if m else '') in JS_TYPES:  # JSON-LD and other data blocks never execute
            scripts.append(body)
    styles = re.findall(r'<style\b[^>]*>(.*?)</style\s*>', html, re.S | re.I)
    return scripts, styles


def policy(html, frame_src=None):
    scripts, styles = inline_blocks(html)
    parts = [
        "default-src 'none'",
        ' '.join(["script-src 'self'"] + [_hash(s) for s in scripts]),
        ' '.join(["style-src 'self'"] + [_hash(s) for s in styles]),
        "font-src 'self'",  # self-hosted since audit WEB-05
        "img-src 'self'",
        "media-src 'self'",
    ]
    if frame_src:
        parts.append('frame-src ' + frame_src)
    parts += ["base-uri 'none'", "form-action 'none'", "upgrade-insecure-requests"]
    return '; '.join(parts)


def stamp(html, frame_src=None):
    """Return html with an up-to-date CSP meta as the first tag after <meta charset>."""
    html = META.sub('', html)
    tag = f'<meta http-equiv="Content-Security-Policy" content="{policy(html, frame_src)}">\n'
    m = re.search(r'<meta charset="utf-8">\n', html)
    assert m, 'page must start its head with <meta charset="utf-8">'
    return html[:m.end()] + tag + html[m.end():]


def main(check=False):
    stale = []
    for name, frame in PAGES.items():
        f = SITE / name
        old = f.read_text(encoding='utf-8')
        new = stamp(old, frame)
        if old != new:
            stale.append(name)
            if not check:
                f.write_text(new, encoding='utf-8')
        print(('STALE ' if old != new and check else 'ok    ' if old == new else 'stamped ') + name)
    return 1 if (check and stale) else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
