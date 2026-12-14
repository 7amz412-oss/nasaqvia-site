/* NASAQVIA — Sovereign Intelligence prototypes: interaction layer.
   Visual only: it uses the page's own language button and video, and never
   changes text, links or forms. Everything is visible without it. */
(function () {
  'use strict';
  var root = document.documentElement;
  var reduce = false;
  try { reduce = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}

  /* video language switch on the player: drives the page's own language button */
  var langBtn = document.getElementById('langBtn');
  var vbtns = [].slice.call(document.querySelectorAll('[data-vlang]'));
  var group = document.querySelector('.vlang');
  function syncV() {
    vbtns.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-vlang') === root.lang ? 'true' : 'false'); });
    if (group) group.setAttribute('aria-label', root.lang === 'ar' ? 'لغة الفيديو' : 'Video language');
  }
  vbtns.forEach(function (b) {
    b.addEventListener('click', function () { if (root.lang !== b.getAttribute('data-vlang') && langBtn) langBtn.click(); });
  });
  syncV();
  new MutationObserver(syncV).observe(root, { attributes: true, attributeFilter: ['lang'] });

  /* header state */
  var top = document.querySelector('.top');
  function onScroll() {
    if (top) top.classList.toggle('scrolled', scrollY > 8);
    pipe();
  }

  /* the process: progress along the path, and which steps the reader has reached */
  var pl = document.getElementById('pipeline');
  var steps = pl ? [].slice.call(pl.children) : [];
  function pipe() {
    if (!pl) return;
    var vh = innerHeight, r = pl.getBoundingClientRect();
    var horizontal = getComputedStyle(pl).getPropertyValue('--axis').trim() === 'x';
    var line = vh * 0.62, p;
    if (horizontal) p = Math.min(1, Math.max(0, (line - r.top) / (vh * 0.45)));
    else p = Math.min(1, Math.max(0, (line - r.top) / r.height));
    if (reduce) p = 1;
    pl.style.setProperty('--p', p.toFixed(4));
    steps.forEach(function (li, i) {
      var on;
      if (horizontal) on = p >= (i + 0.5) / steps.length - 0.02;
      else { var n = li.getBoundingClientRect(); on = reduce || n.top + 24 <= line; }
      li.classList.toggle('on', on);
    });
  }

  /* current section in the menu */
  var links = [].slice.call(document.querySelectorAll('.nav a[href^="#"]'));
  if ('IntersectionObserver' in window && links.length) {
    var map = {};
    links.forEach(function (a) { var s = document.querySelector(a.getAttribute('href')); if (s) map[s.id] = a; });
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        var a = map[e.target.id]; if (!a) return;
        if (e.isIntersecting) { links.forEach(function (x) { x.removeAttribute('aria-current'); }); a.setAttribute('aria-current', 'true'); }
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    Object.keys(map).forEach(function (id) { io.observe(document.getElementById(id)); });
  }

  /* quiet entrances, once; content is visible if this never runs */
  if (!reduce && 'IntersectionObserver' in window) {
    var sel = '.sec-head, .arrange, .stage, .pipeline > li, .demo, .prin, .agencies, .closing > *';
    var els = [].slice.call(document.querySelectorAll(sel));
    var ro = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); ro.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -10% 0px', threshold: 0.05 });
    els.forEach(function (el, i) { el.classList.add('rv'); el.style.setProperty('--i', String(i % 4)); ro.observe(el); });
    requestAnimationFrame(function () { root.classList.add('ready'); });
  } else {
    root.classList.add('ready');
  }

  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', pipe, { passive: true });
  onScroll();
})();
