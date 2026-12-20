"""Writes content/approved-pages.json: every English/Arabic text pair of the home and booking pages, in page order.

Run it only after the owner has approved the wording of a page (the home and booking pages: 20/12/2026, in chat):
tests/site/test_content.py then fails on any text that changes without a new approval.

Usage: python3 tools/snapshot_text.py [site-dir]
"""
import json, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAIR = re.compile(r'<span class="en"(?: lang="ar")?>(.*?)</span><span class="ar"(?: lang="en")?>(.*?)</span>', re.S)


def pairs(html):
    body = html[html.index('<body'):]
    return [[' '.join(e.split()), ' '.join(a.split())] for e, a in PAIR.findall(body)]


def main():
    site = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('NASAQVIA_SITE', ROOT.parent / 'nasaqvia-site'))
    data = {'approved': '2026-12-20, by the owner in chat ("تمام انشر بشكل رسمي")',
            'pages': {name: pairs((site / name).read_text(encoding='utf-8')) for name in ['index.html', 'book.html']}}
    (ROOT / 'content/approved-pages.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print({k: len(v) for k, v in data['pages'].items()})


if __name__ == '__main__':
    main()
