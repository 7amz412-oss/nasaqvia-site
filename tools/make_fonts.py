"""Audit WEB-05: the two typefaces are served from the site itself instead of Google Fonts, so opening a page sends the
visitor's address to no one else. Both are under the SIL Open Font License, which allows this; the licence files travel
with the fonts.

Source: the pinned @fontsource packages (Schibsted Grotesk 400-700, IBM Plex Sans Arabic 300-600), the same families and
weights the pages asked Google for, plus the two display faces of the home and booking pages (20/12/2026): Reem Kufi 700
(the Arabic words «الأتمتة», «استشارة», «نَسَق») and Instrument Serif italic ("Hello, we are", "Your free"). Only the subsets the site's text needs are kept; unicode-range lets a browser fetch
just the files a page uses.

Usage: python3 tools/make_fonts.py [site-dir]    writes assets/fonts/ (woff2 files, fonts.css, licence files)
"""
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKGS = Path(os.environ.get('NASAQVIA_FONT_PACKAGES', ROOT / 'node_modules' / '@fontsource'))
FAMILIES = {'schibsted-grotesk': ([400, 500, 600, 700], {'latin', 'latin-ext'}),
            'ibm-plex-sans-arabic': ([300, 400, 500, 600], {'arabic', 'latin'}),
            'reem-kufi': ([700], {'arabic'}),
            'instrument-serif': (['400-italic'], {'latin'})}
BLOCK = re.compile(r'/\* (?P<name>[a-z0-9-]+) \*/\s*@font-face \{(?P<body>.*?)\}', re.S)


def main():
    site = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('NASAQVIA_SITE', ROOT.parent / 'nasaqvia-site'))
    out = site / 'assets' / 'fonts'
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    css = ['/* Self-hosted fonts (audit WEB-05). Made by tools/make_fonts.py from @fontsource; SIL Open Font License 1.1. */']
    for fam, (weights, subsets) in FAMILIES.items():
        pkg = PKGS / fam
        for w in weights:
            weight = str(w).split('-')[0]   # '400-italic' is weight 400 in its italic file
            for m in BLOCK.finditer((pkg / f'{w}.css').read_text()):
                subset = m.group('name')[len(fam) + 1:].rsplit(f'-{weight}-', 1)[0]
                if subset not in subsets:
                    continue
                body = m.group('body')
                f = re.search(r'url\(\./files/([^)]+\.woff2)\)', body).group(1)
                shutil.copy(pkg / 'files' / f, out / f)
                body = re.sub(r'src:[^;]+;', f"src: url({f}) format('woff2');", body)
                css.append('@font-face {' + re.sub(r'\s+', ' ', body).strip() + '}')
        shutil.copy(pkg / 'LICENSE', out / f'LICENSE-{fam}.txt')
    (out / 'fonts.css').write_text('\n'.join(css) + '\n')
    files = sorted(p.name for p in out.glob('*.woff2'))
    print(len(files), 'font files,', sum((out / f).stat().st_size for f in files), 'bytes')


if __name__ == '__main__':
    main()
