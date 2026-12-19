"""Regression against the page that was live before the redesign: every sentence, translation,
link and behaviour it had must still be there, and nothing unexpected may have been added."""
import json, pathlib, re

import pytest
from qa_common import install_routes, serve

ROOT = pathlib.Path(__file__).resolve().parents[2]

INVENTORY = r"""
() => {
  const norm = s => s.replace(/\s+/g, ' ').trim();
  const texts = {en: [], ar: [], both: []};
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {acceptNode: n => {
    const p = n.parentElement;
    if (!p || p.closest('script,style,noscript,template,svg')) return NodeFilter.FILTER_REJECT;
    return norm(n.textContent) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT; }});
  while (walker.nextNode()) {
    const n = walker.currentNode, c = n.parentElement.closest('.en, .ar');
    texts[c ? (c.classList.contains('en') ? 'en' : 'ar') : 'both'].push(norm(n.textContent));
  }
  const meta = q => (document.querySelector(q) || {}).content || null;
  const v = document.getElementById('demoVideo');
  return {
    texts,
    links: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href').split('?')[0] + ' | ' + (a.target || '') + ' | ' + (a.rel || '')),
    head: {title: document.title, description: meta('meta[name=description]'), ogTitle: meta('meta[property="og:title"]'),
           ogDescription: meta('meta[property="og:description"]'), ogUrl: meta('meta[property="og:url"]')},
    logo: [...document.querySelectorAll('header svg path')].map(p => p.getAttribute('d'))[0],
    video: v ? ['src', 'poster', 'data-src-en', 'data-src-ar', 'data-poster-en', 'data-poster-ar'].map(a => v.getAttribute(a)) : null,
    state: {lang: document.documentElement.lang, dir: document.documentElement.dir, title: document.title,
            wa: [...new Set([...document.querySelectorAll('.js-wa')].map(a => decodeURIComponent(a.href)))], year: document.getElementById('yr').textContent},
  };
}
"""
# The only visible text the redesign added (everything else must come from the original page).
ADDED = {
    'en': {'Watch', 'Process', 'Live demo', 'How we work', 'Agencies', 'Menu', 'Skip to content', 'Chat on Telegram'},
    'ar': {'شاهد', 'المسار', 'التجربة', 'طريقة عملنا', 'الوكالات', 'القائمة', 'انتقل إلى المحتوى', 'تواصل معنا على تيليغرام'},
    'both': {'English', 'العربية', '01', '/ 07', 'Download the demo video',
             # interface words the diagram script writes in the page language (audit WEB-20)
             'Stop the tour', 'Use the arrow keys to move between the steps.', 'إيقاف الجولة', 'استخدم الأسهم للتنقل بين الخطوات.'},
}
SEPARATORS = {'·', '©', '© ', '·'}
# Texts the owner approved changing (claims register BIZ-02): the page must carry the new wording and none of the old.
CHANGES = json.loads((ROOT / 'content/approved-text-changes.json').read_text(encoding='utf-8'))['changes']
RENAMED = {'en': {c['en_before']: c['en_after'] for c in CHANGES}, 'ar': {c['ar_before']: c['ar_after'] for c in CHANGES}}


def inventory(browser, url, lang, toggle=False):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
    install_routes(ctx, lang)
    ctx.route('**/object.js*', lambda r: r.abort())
    page = ctx.new_page()
    page.goto(url)
    page.wait_for_timeout(1200)
    if toggle:
        page.click('#langBtn')
        page.wait_for_timeout(300)
    data = page.evaluate(INVENTORY)
    ctx.close()
    return data


# 18/12/2026, approved by the owner: WhatsApp moved to the company's Cloud API number (+972 59 343 0107), which answers by itself.
NUMBER = {'+970': '+972'}
moved = lambda link: link.replace('wa.me/970593430107', 'wa.me/972593430107')
state = lambda st: {**st, 'wa': [moved(x) for x in st.get('wa') or []]} if 'wa' in st else st


@pytest.fixture(scope='module')
def pages(browser, base):
    with serve(ROOT / 'content') as old:
        return {lang: (inventory(browser, old + 'live-baseline.html', lang), inventory(browser, base + 'index.html', lang)) for lang in ('en', 'ar')}


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_every_original_text_is_still_on_the_page(pages, lang):
    old, new = pages[lang]
    for bucket in ('en', 'ar'):
        missing = [t for t in old['texts'][bucket] if RENAMED[bucket].get(t, t) not in new['texts'][bucket]]
        assert not missing, (bucket, missing)
    assert len(old['texts']['en']) == len(old['texts']['ar']) == 59
    # text outside the language spans (numbers, addresses): compare word by word, the footer line was re-laid as a column
    words = lambda items: {w for t in items for w in re.split(r'\s+', t) if w and w not in SEPARATORS}
    everything = words(new['texts']['both']) | words(new['texts']['en']) | words(new['texts']['ar'])
    kept = {NUMBER.get(w, w) for w in words(old['texts']['both'])}
    assert kept <= everything, kept - everything


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_no_unexpected_text_was_added(pages, lang):
    old, new = pages[lang]
    for bucket in ('en', 'ar'):
        extra = set(new['texts'][bucket]) - {RENAMED[bucket].get(t, t) for t in old['texts'][bucket]} - ADDED[bucket]
        assert not extra, (bucket, extra)
    old_words = {NUMBER.get(w, w) for t in old['texts']['both'] for w in t.split()}
    extra = {t for t in new['texts']['both'] if not set(t.split()) <= old_words} - ADDED['both'] - SEPARATORS
    assert not extra, extra


def test_original_links_are_kept(pages):
    old, new = pages['en']
    old_links = {moved(l) for l in old['links']}
    missing = old_links - set(new['links'])
    assert not missing, missing
    added = {l.split(' | ')[0] for l in set(new['links']) - old_links}
    assert added == {'#main', '#watch', '#how', '#principles', '#agencies', 'https://t.me/nasaqvia'}, added


# 19/12/2026, owner: Nasaqvia serves real-estate teams in every country. The description says "worldwide" instead of "in the UAE".
GLOBAL = lambda head: {**head, 'description': head['description'].replace('real-estate teams in the UAE:', 'real-estate teams worldwide:')}


def test_head_logo_and_video_are_unchanged(pages):
    old, new = pages['en']
    assert new['head'] == GLOBAL(old['head']) and 'UAE' not in new['head']['description']
    assert new['logo'] == old['logo']
    assert new['video'] == old['video']


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_language_behaviour_matches_the_original(browser, base, pages, lang):
    old, new = pages[lang]
    assert new['state'] == state(old['state'])
    with serve(ROOT / 'content') as old_base:
        a = inventory(browser, old_base + 'live-baseline.html', lang, toggle=True)
    b = inventory(browser, base + 'index.html', lang, toggle=True)
    assert b['state'] == state(a['state']) and b['video'] == a['video']
    assert a['state']['lang'] != lang


@pytest.mark.parametrize('lang', ['en', 'ar'])
def test_approved_text_changes_are_applied_and_nothing_else_changed(pages, lang):
    old, new = pages[lang]
    for bucket in ('en', 'ar'):
        for before, after in RENAMED[bucket].items():
            assert before in old['texts'][bucket], ('the approved change names a text the original page did not have', before)
            assert after in new['texts'][bucket] and before not in new['texts'][bucket], (bucket, before)
    assert len(CHANGES) == 6
