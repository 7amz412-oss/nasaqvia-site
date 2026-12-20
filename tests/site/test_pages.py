"""The inner pages: booking, privacy and not-found."""
import datetime
import re

import pytest

CLEAN = {'errors': [], 'console': [], 'csp': []}
SCHED = 'https://calendar.google.com/calendar/appointments/schedules/AcZssZ2la3h-taEhzhTRsNcJe1CcswstcUNw9aCBa0tCH7kxCjCLpfR1DxjxVHnfdQe9CWFsMOFG-kao?gv=true'


# ---------- booking ----------
def test_booking_calendar_follows_the_language(open_page):
    s = open_page('book.html', lang=None)
    p = s.page
    assert p.title() == 'Book a free consultation — Nasaqvia'
    assert p.get_attribute('#sched', 'src') == SCHED + '&hl=en' and p.get_attribute('#sched', 'title') == 'Book a call with Nasaqvia'
    assert p.get_attribute('.sched-open', 'href') == SCHED and p.get_attribute('.sched-open', 'target') == '_blank' and p.get_attribute('.sched-open', 'rel') == 'noopener'
    p.click('#langBtn')
    assert p.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['ar', 'rtl']
    assert p.get_attribute('#sched', 'src') == SCHED + '&hl=ar' and p.title() == 'احجز استشارة مجانية — نسقفيا'
    assert p.evaluate("localStorage.getItem('nasaqvia-lang')") == 'ar'
    wa = p.evaluate("[...new Set([...document.querySelectorAll('.js-wa')].map(a => decodeURIComponent(a.href)))]")
    assert wa == ['https://wa.me/972593430107?text=مرحبًا نسقفيا، أريد ترتيب موعد للاستشارة.']
    p.click('#langBtn')
    wa = p.evaluate("[...new Set([...document.querySelectorAll('.js-wa')].map(a => decodeURIComponent(a.href)))]")
    assert wa == ["https://wa.me/972593430107?text=Hi Nasaqvia, I'd like to arrange a time for the consultation."]
    assert s.clean() == CLEAN


def test_booking_calendar_loads_in_its_frame(open_page):
    s = open_page('book.html', wait=1500)
    p = s.page
    p.evaluate("document.getElementById('sched').scrollIntoView()")   # the frame is lazy
    p.wait_for_timeout(1500)
    frames = [f.url for f in p.frames if 'calendar.google.com' in f.url]
    assert frames == [SCHED + '&hl=en'], 'the only framed document is the Google booking page'
    assert s.csp() == [], 'and the page policy allows exactly that frame'
    box = p.evaluate("(r => [Math.round(r.width), Math.round(r.height)])(document.getElementById('sched').getBoundingClientRect())")
    assert box[0] > 600 and box[1] >= 1000


@pytest.mark.parametrize('page', ['book.html', 'privacy.html'])
def test_lang_parameter_opens_a_page_in_that_language(open_page, page):
    s = open_page(page + '?lang=ar', lang=None)
    assert s.page.evaluate('[document.documentElement.lang, document.documentElement.dir]') == ['ar', 'rtl']
    s2 = open_page(page + '?lang=en', lang='ar')
    assert s2.page.evaluate('document.documentElement.lang') == 'en', 'the parameter wins over the saved choice'
    s3 = open_page(page + '?lang=%3Cscript%3E', lang=None)
    assert s3.page.evaluate('document.documentElement.lang') == 'en', 'anything but ar or en is ignored'


def test_booking_page_content(open_page):
    s = open_page('book.html')
    p = s.page
    h1 = "() => document.querySelector('h1').innerText.replace(/\\s+/g, ' ').trim()"
    assert p.evaluate(h1) == 'Your free 30-minute consultation.'
    assert p.locator('.cv li').count() == 3, 'the three points of the call'
    assert p.get_attribute('.brand', 'href') == '/'
    assert set(p.evaluate("[...document.querySelectorAll('.nav a')].map(a => a.getAttribute('href'))")) == {'/#watch', '/#how', '/#demo', '/#principles', '/#agencies'}
    assert p.evaluate("[...document.querySelectorAll('a.btn-p')].every(a => a.getAttribute('href') === '#times')"), 'every gold button opens the calendar'
    assert p.inner_text('#yr') == str(datetime.date.today().year)
    s.page.click('#langBtn')
    assert p.evaluate(h1) == 'استشارتك المجانية، 30 دقيقة.'


# ---------- privacy ----------
def test_privacy_policy_says_the_same_in_both_languages(open_page):
    s = open_page('privacy.html')
    shape = s.page.evaluate("""() => ['en', 'ar'].map(l => { const d = document.querySelector('main > div.' + l);
        return {h1: d.querySelectorAll('h1').length, h2: d.querySelectorAll('h2').length, p: d.querySelectorAll('p').length, li: d.querySelectorAll('li').length,
          links: [...d.querySelectorAll('a')].map(a => a.getAttribute('href')), strong: d.querySelectorAll('strong').length}; })""")
    en, ar = shape
    assert en['h1'] == ar['h1'] == 1 and en['h2'] == ar['h2'] == 12
    assert en['p'] == ar['p'] and en['li'] == ar['li'] and en['links'] == ar['links']
    assert set(en['links']) == {'mailto:hello@nasaqvia.com', 'https://wa.me/972593430107'}
    text = s.page.inner_text('main > div.en')
    for promise in ['24 months', 'at most two follow-up emails', 'reply STOP', 'within 30 days', 'does not use advertising or tracking cookies', 'not your name, email or phone number',
                    'Automatic replies on WhatsApp and Telegram', 'not your name or phone number', 'last ten messages for 30 days']:
        assert promise in text, promise
    dates = s.page.evaluate("[...document.querySelectorAll('.meta')].map(m => m.textContent)")
    assert re.fullmatch(r'Last updated: \d{1,2} \w+ 20\d\d', dates[0]) and dates[1].startswith('آخر تحديث: ')
    assert re.search(r'\d{1,2}', dates[0]).group() == re.search(r'\d{1,2}', dates[1]).group(), 'both versions carry the same date'


def test_privacy_page_switches_language(open_page):
    s = open_page('privacy.html', lang=None)
    p = s.page
    assert p.title() == 'Privacy policy — Nasaqvia' and p.inner_text('h1:visible') == 'Privacy policy'
    p.click('#langBtn')
    assert p.title() == 'سياسة الخصوصية — نسقفيا' and p.inner_text('h1:visible') == 'سياسة الخصوصية'
    assert p.evaluate("getComputedStyle(document.querySelector('main > div.en')).display") == 'none'
    assert s.clean() == CLEAN


def test_privacy_is_linked_from_every_page(open_page):
    for path in ['index.html', 'book.html', '404.html']:
        s = open_page(path, gl=False, wait=300)
        hrefs = s.page.evaluate("[...document.querySelectorAll('footer a')].map(a => a.getAttribute('href'))")
        assert any(h in ('privacy.html', '/privacy.html') for h in hrefs), (path, hrefs)


# ---------- not found ----------
@pytest.mark.parametrize('path', ['no-such-page', 'deep/er/missing.html', 'index.htm', 'BOOK.HTML'])
def test_unknown_addresses_show_the_not_found_page(open_page, base, path):
    s = open_page(path, gl=False, wait=500)
    p = s.page
    assert p.inner_text('h1') == "This page isn't here." and p.title() == 'Page not found — Nasaqvia'
    assert p.evaluate("getComputedStyle(document.querySelector('.top')).position") == 'fixed', 'the stylesheet loads from any depth (root-relative path)'
    links = p.evaluate("[...document.querySelectorAll('main a')].map(a => a.getAttribute('href'))")
    assert links[0] == '/' and all(h.startswith(('/', 'https://', 'mailto:')) for h in links), links
    assert p.evaluate("document.querySelector('meta[name=robots]').content") == 'noindex'
    assert s.csp() == [] and s.errors == []


def test_not_found_responds_with_404(base):
    import urllib.request, urllib.error
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(base + 'nothing-here')
    assert e.value.code == 404


def test_not_found_switches_language(open_page):
    s = open_page('missing', lang=None, gl=False, wait=300)
    s.page.click('#langBtn')
    assert s.page.inner_text('h1') == 'هذه الصفحة غير موجودة.' and s.page.title() == 'الصفحة غير موجودة — نسقفيا'
    assert s.page.evaluate("localStorage.getItem('nasaqvia-lang')") == 'ar'


# ---------- shared ----------
@pytest.mark.parametrize('page', ['book.html', 'privacy.html', 'missing'])
def test_inner_pages_work_without_javascript(open_page, page):
    s = open_page(page, gl=False, java_script_enabled=False, wait=300)
    assert s.page.locator('h1').first.is_visible()
    assert s.page.locator('.top .brand').is_visible() and s.page.locator('footer').is_visible()


@pytest.mark.parametrize('page', ['book.html', 'privacy.html', '404.html'])
def test_inner_pages_store_only_the_language(open_page, page):
    s = open_page(page, lang=None, wait=600)
    s.page.click('#langBtn')
    assert s.page.evaluate('[document.cookie, Object.keys(localStorage).join(), sessionStorage.length]') == ['', 'nasaqvia-lang', 0]
