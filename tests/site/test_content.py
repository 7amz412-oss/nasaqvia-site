"""Wording: the home and booking pages say exactly what the owner approved (20/12/2026), in both languages.

content/approved-pages.json holds every English/Arabic text pair of the two pages, in page order (tools/snapshot_text.py).
A text that changes without a new approval, a sentence that loses its translation, or a translation without its
English, fails here. The texts the previous design carried over from the first site are in this branch's history."""
import json, pathlib, re, sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'tools'))
from snapshot_text import pairs  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
APPROVED = json.loads((ROOT / 'content/approved-pages.json').read_text(encoding='utf-8'))


@pytest.mark.parametrize('name', ['index.html', 'book.html', 'ar/index.html', 'ar/book.html'])
def test_pages_say_exactly_the_approved_text(site, name):
    """The Arabic documents (audit WEB-13) carry exactly the approved texts of their English page."""
    now = pairs((site / name).read_text(encoding='utf-8'))
    was = APPROVED['pages'][name.removeprefix('ar/')]
    assert now == was, [p for p in now if p not in was][:5] or [p for p in was if p not in now][:5]


@pytest.mark.parametrize('name', ['index.html', 'book.html'])
def test_every_sentence_has_both_languages(site, name):
    for en, ar in pairs((site / name).read_text(encoding='utf-8')):
        assert en.strip() and ar.strip(), (en, ar)
        assert re.search(r'[\u0600-\u06FF]', ar) or re.fullmatch(r'[A-Za-z0-9 .,·/×&;:()+-]+', ar), ('the Arabic side is Arabic', en, ar)


def test_no_claim_beyond_what_the_site_can_show(site):
    """Global compliance rules: no compliance or certification badges, no invented clients or results."""
    for name in ['index.html', 'book.html']:
        text = re.sub(r'<[^>]+>', ' ', (site / name).read_text(encoding='utf-8'))
        for word in ['GDPR compliant', 'ISO 27001', 'SOC 2', 'certified', 'trusted by', 'our clients include', '% more', 'guaranteed']:
            assert word.lower() not in text.lower(), (name, word)


def test_the_samples_are_labelled_as_samples(site):
    home = (site / 'index.html').read_text(encoding='utf-8')
    assert 'Sample inquiry' in home and 'استفسار تجريبي' in home
