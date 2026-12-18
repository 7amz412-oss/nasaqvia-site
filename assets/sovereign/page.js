/* NASAQVIA — home page interaction layer.
   Visual only: it uses the page's own language button and video, and never
   changes text, links or forms. Everything is readable without it.
   It makes no network requests except loading its two sibling scripts
   (object.js: the WebGL object; lenis.js: smooth scrolling) when they are useful. */
(function () {
  'use strict';
  var root = document.documentElement;
  root.classList.add('pjs');          /* audit WEB-15: the mobile menu and the hero depend on this script, not on the head script */
  root.classList.remove('nopjs');
  var me = document.currentScript;
  var base = me && me.src ? me.src.replace(/page\.js(\?.*)?$/, '') : 'assets/sovereign/';
  var ver = me && me.src ? (me.src.match(/\?v=\d+$/) || [''])[0] : '';
  function load(file, done, failed) {
    var s = document.createElement('script');
    s.src = base + file + ver; s.async = true;
    if (done) s.onload = done;
    if (failed) s.onerror = failed;
    document.head.appendChild(s);
  }
  function idle(fn) { if ('requestIdleCallback' in window) requestIdleCallback(fn, { timeout: 1500 }); else setTimeout(fn, 200); }
  var reduce = false;
  try { reduce = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) {}
  function mq(q) { try { return matchMedia(q); } catch (e) { return { matches: false, addListener: function () {} }; } }
  function onMq(m, fn) { if (m.addEventListener) m.addEventListener('change', fn); else if (m.addListener) m.addListener(fn); }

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

  /* audit WEB-20: labels that only screen readers hear follow the page language too */
  var labels = [
    ['#siteNav', 'Sections', 'الأقسام'],
    ['.ops', 'Example: a customer message turned into a sorted lead', 'مثال: رسالة عميل تتحول إلى طلب مصنّف'],
    ['.top .brand, .top a[aria-label="Nasaqvia home"]', 'Nasaqvia home', 'Nasaqvia — الصفحة الرئيسية']   /* keeps the visible word in the name (WCAG 2.5.3) */
  ].map(function (l) { return [document.querySelector(l[0]), l[1], l[2]]; }).filter(function (l) { return l[0]; });
  function syncLabels() { labels.forEach(function (l) { l[0].setAttribute('aria-label', root.lang === 'ar' ? l[2] : l[1]); }); }
  syncLabels();
  new MutationObserver(syncLabels).observe(root, { attributes: true, attributeFilter: ['lang'] });

  /* the hero object: the WebGL bundle is fetched after first paint; on data-saver or 2G connections
     it is skipped and the still image is shown instead (CSS, .no-webgl) */
  var hero = document.querySelector('[data-nqv-object]');
  var net = navigator.connection || {};
  var lite = net.saveData === true || /(^|-)2g$/.test(net.effectiveType || '');
  if (hero) {
    if (lite) hero.classList.add('no-webgl');
    else idle(function () { load('object.js', null, function () { hero.classList.add('no-webgl'); }); });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) { hero.classList.toggle('off', !es[0].isIntersecting); }).observe(hero);
    }
  }

  /* silky scrolling on desktop pointers; native scrolling on touch and when motion is reduced */
  var lenis = null;
  if (!reduce && !lite && !mq('(pointer: coarse)').matches) {
    idle(function () {
      load('lenis.js', function () {
        if (!window.Lenis) return;
        try {
          lenis = new window.Lenis({ autoRaf: true, lerp: 0.085, wheelMultiplier: 0.95, anchors: true });
          window.NQVScroll = lenis;
          if (root.classList.contains('menu-open')) lenis.stop();
        } catch (e) { lenis = null; }
      });
    });
  }

  /* mobile menu: the same section links, opened as a panel */
  var menuBtn = document.getElementById('menuBtn'), siteNav = document.getElementById('siteNav');
  if (menuBtn && siteNav) {
    var behind = [].slice.call(document.querySelectorAll('main, .foot, .floats'));
    var setMenu = function (open, focus) {
      root.classList.toggle('menu-open', open);
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      behind.forEach(function (el) { if (open) el.setAttribute('inert', ''); else el.removeAttribute('inert'); });
      if (lenis) { if (open) lenis.stop(); else lenis.start(); }
      if (focus) {
        /* moving focus must never move the page */
        var to = open ? siteNav.querySelector('a') : menuBtn;
        if (to) to.focus({ preventScroll: true });
      }
    };
    menuBtn.addEventListener('click', function () { setMenu(!root.classList.contains('menu-open'), true); });
    siteNav.addEventListener('click', function (e) { if (e.target.closest && e.target.closest('a')) setMenu(false, false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && root.classList.contains('menu-open')) setMenu(false, true); });
    onMq(mq('(min-width: 921px)'), function (m) { if (m.matches) setMenu(false, false); });
  }

  /* header state */
  var top = document.querySelector('.top');
  /* scroll work runs at most once per frame */
  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () {
      ticking = false;
      if (top) top.classList.toggle('scrolled', scrollY > 8);
      atEnd();
      pipe();
      clearFilm();
    });
  }

  /* the floating contact buttons step aside while they would sit on the film's control bar */
  var film = document.querySelector('.player');
  var floats = [].slice.call(document.querySelectorAll('.floats a'));
  var stage = film ? (film.closest('.stage') || film) : null;
  function clearFilm() {
    if (!film || !floats.length) return;
    var r = film.getBoundingClientRect(), bar = r.bottom - 84, hit = false, slide = 0;
    /* where the film will rest, not where its entrance slide has it right now */
    try { slide = new DOMMatrixReadOnly(getComputedStyle(stage).transform).m41 || 0; } catch (e) {}
    floats.forEach(function (a) {
      var f = a.getBoundingClientRect();
      if (f.width && f.bottom > bar && f.top < r.bottom && f.right > r.left - slide && f.left < r.right - slide) hit = true;
    });
    root.classList.toggle('floats-aside', hit);
  }
  if (film && floats.length && 'ResizeObserver' in window) new ResizeObserver(clearFilm).observe(film);

  /* the process */
  var pl = document.getElementById('pipeline');
  var steps = pl ? [].slice.call(pl.children) : [];
  var how = document.getElementById('how');
  var diagram = null, axis = null;

  /* progress along the path, and which steps the reader has reached (list layout) */
  function pipe() {
    if (!pl || (how && how.classList.contains('is-diagram'))) return;
    var vh = innerHeight, r = pl.getBoundingClientRect();
    if (axis === null) axis = getComputedStyle(pl).getPropertyValue('--axis').trim();
    var horizontal = axis === 'x';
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

  /* desktop: the steps as a connected system, with an inspector for the selected step */
  if (pl && how && pl.hasAttribute('data-diagram') && steps.length > 1) diagram = (function () {
    var NS = 'http://www.w3.org/2000/svg';
    function el(tag, cls) { var e = document.createElementNS(NS, tag); if (cls) e.setAttribute('class', cls); return e; }
    var sch = document.createElement('div'); sch.className = 'schematic';
    sch.setAttribute('role', 'group');
    var hint = document.createElement('p'); hint.className = 'sr-hint'; hint.id = 'steps-hint';
    var stopBtn = document.createElement('button'); stopBtn.type = 'button'; stopBtn.className = 'tour-stop'; stopBtn.hidden = true;
    function words() {
      var ar = root.lang === 'ar';
      sch.setAttribute('aria-label', ar ? 'المسار بسبع خطوات' : 'The process in seven steps');
      hint.textContent = ar ? 'استخدم الأسهم للتنقل بين الخطوات.' : 'Use the arrow keys to move between the steps.';
      stopBtn.textContent = ar ? 'إيقاف الجولة' : 'Stop the tour';
    }
    words();
    new MutationObserver(words).observe(root, { attributes: true, attributeFilter: ['lang'] });
    var board = document.createElement('div'); board.className = 'board';
    pl.parentNode.insertBefore(sch, pl);
    sch.appendChild(hint);
    sch.appendChild(board);
    var svg = el('svg', 'wires'); svg.setAttribute('aria-hidden', 'true'); svg.setAttribute('focusable', 'false');
    var base = el('path', 'base'), prog = el('path', 'prog'), joints = el('g'), packet = el('rect', 'packet');
    packet.setAttribute('width', '8'); packet.setAttribute('height', '8');
    svg.appendChild(base); svg.appendChild(prog); svg.appendChild(joints); svg.appendChild(packet);
    board.appendChild(svg); board.appendChild(pl);
    var ins = document.createElement('div'); ins.className = 'inspector'; ins.setAttribute('aria-hidden', 'true');
    function div(cls, parent) { var d = document.createElement('div'); d.className = cls; parent.appendChild(d); return d; }
    var numBox = div('ins-num', ins), insNum = document.createElement('b'), numOf = document.createElement('span');
    insNum.textContent = '01'; numOf.textContent = '/ 0' + steps.length;
    numBox.appendChild(insNum); numBox.appendChild(numOf);
    var insBody = div('ins-body', ins), barBox = div('ins-bar', ins), insBars = [];
    for (var k = 0; k < steps.length; k++) insBars.push(barBox.appendChild(document.createElement('i')));
    sch.appendChild(ins);
    sch.appendChild(stopBtn);

    var picks = steps.map(function (li, i) {
      var h = li.querySelector('h3'), d = li.querySelector('p');
      if (h && !h.id) h.id = 'step-t' + (i + 1);
      if (d && !d.id) d.id = 'step-d' + (i + 1);
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'pick'; b.tabIndex = i === 0 ? 0 : -1;
      if (h) b.setAttribute('aria-labelledby', h.id);
      b.setAttribute('aria-describedby', (d ? d.id + ' ' : '') + 'steps-hint');
      b.addEventListener('click', function () { stopAuto(); select(i, true); });
      b.addEventListener('keydown', function (e) {
        var rtl = root.dir === 'rtl', n = null;
        if (e.key === 'ArrowDown' || e.key === (rtl ? 'ArrowLeft' : 'ArrowRight')) n = Math.min(steps.length - 1, i + 1);
        else if (e.key === 'ArrowUp' || e.key === (rtl ? 'ArrowRight' : 'ArrowLeft')) n = Math.max(0, i - 1);
        else if (e.key === 'Home') n = 0; else if (e.key === 'End') n = steps.length - 1;
        if (n === null) return;
        e.preventDefault(); stopAuto(); select(n, true); picks[n].focus();
      });
      li.addEventListener('mouseenter', function () { if (on) { stopAuto(); select(i, true); } });
      li.appendChild(b);
      return b;
    });

    var on = false, active = 0, L = [0], total = 1, jointEls = [], anim = 0;
    function layout() {
      if (!on) return;
      /* layout offsets, not on-screen boxes: entrance transforms must not bend the wires */
      var R = steps.map(function (li) {
        var x = pl.offsetLeft + li.offsetLeft, y = pl.offsetTop + li.offsetTop, w = li.offsetWidth, h = li.offsetHeight;
        return { l: x, r: x + w, t: y, b: y + h, cx: x + w / 2, cy: y + h / 2 };
      });
      var d = 'M' + R[0].cx.toFixed(1) + ' ' + R[0].cy.toFixed(1);
      L = [0];
      for (var i = 1; i < R.length; i++) {
        d += ' L' + R[i].cx.toFixed(1) + ' ' + R[i].cy.toFixed(1);
        L.push(L[i - 1] + Math.hypot(R[i].cx - R[i - 1].cx, R[i].cy - R[i - 1].cy));
      }
      total = L[L.length - 1] || 1;
      base.setAttribute('d', d); prog.setAttribute('d', d);
      base.style.strokeDasharray = total; base.style.setProperty('--len', total);
      prog.style.strokeDasharray = total;
      /* solder points where each wire meets a step */
      while (joints.firstChild) joints.removeChild(joints.firstChild);
      jointEls = [];
      for (var s = 0; s < R.length - 1; s++) {
        var a = R[s], c = R[s + 1], pts;
        if (Math.abs(a.cy - c.cy) < 2) {
          var fwd = c.cx > a.cx;
          pts = [[fwd ? a.r : a.l, a.cy], [fwd ? c.l : c.r, c.cy]];
        } else pts = [[a.cx, a.b], [c.cx, c.t]];
        var pair = pts.map(function (p) {
          var j = el('rect', 'joint'); j.setAttribute('x', (p[0] - 3.5).toFixed(1)); j.setAttribute('y', (p[1] - 3.5).toFixed(1));
          j.setAttribute('width', '7'); j.setAttribute('height', '7'); joints.appendChild(j); return j;
        });
        jointEls.push(pair);
      }
      paint(false);
    }
    function paint(animate) {
      prog.style.transition = animate && !reduce ? '' : 'none';
      prog.style.strokeDashoffset = total - L[active];
      if (!animate) { prog.getBoundingClientRect(); prog.style.transition = ''; }
      jointEls.forEach(function (pair, s) { pair.forEach(function (j) { j.classList.toggle('on', s < active); }); });
    }
    function travel(from, to) {
      if (reduce || from === to || !base.getTotalLength) return;
      cancelAnimationFrame(anim);
      var a = L[from], b = L[to], t0 = performance.now(), dur = Math.min(1100, 380 + Math.abs(b - a) * 0.9);
      packet.classList.add('go');
      (function step(now) {
        var u = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - u, 3);
        var pt = base.getPointAtLength(a + (b - a) * e);
        packet.setAttribute('x', (pt.x - 4).toFixed(1)); packet.setAttribute('y', (pt.y - 4).toFixed(1));
        if (u < 1) anim = requestAnimationFrame(step); else packet.classList.remove('go');
      })(t0);
    }
    var swapT = 0;
    function fill(i) {
      var h = steps[i].querySelector('h3'), d = steps[i].querySelector('p');
      while (insBody.firstChild) insBody.removeChild(insBody.firstChild);
      [h, d].forEach(function (n) { if (!n) return; var c = n.cloneNode(true); c.removeAttribute('id'); insBody.appendChild(c); });
      insNum.textContent = (i + 1 < 10 ? '0' : '') + (i + 1);
      insBars.forEach(function (bar, j) { bar.classList.toggle('on', j <= i); });
    }
    function select(i, animate) {
      var prev = active; active = i;
      steps.forEach(function (li, j) {
        li.classList.toggle('active', j === i); li.classList.toggle('visited', j < i);
        if (j === i) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
        picks[j].tabIndex = j === i ? 0 : -1;
      });
      paint(animate);
      if (animate) travel(prev, i);
      clearTimeout(swapT);
      if (animate && !reduce && prev !== i) {
        insBody.classList.add('swap');
        swapT = setTimeout(function () { fill(i); insBody.classList.remove('swap'); }, 200);
      } else fill(i);
    }

    /* one guided pass through the steps when the diagram first comes into view; any touch stops it */
    var auto = 0, paused = false, ran = false;
    function stopAuto() { clearInterval(auto); auto = 0; ran = true; stopBtn.hidden = true; }
    stopBtn.addEventListener('click', function () { stopAuto(); if (picks[active]) picks[active].focus(); });
    function startAuto() {
      if (ran || reduce || !on) return; ran = true;
      stopBtn.hidden = false;
      auto = setInterval(function () {
        if (paused || document.hidden) return;
        if (active >= steps.length - 1) { stopAuto(); return; }
        select(active + 1, true);
      }, 3200);
    }
    sch.addEventListener('focusin', function () { paused = true; });
    /* a reader moving with the keyboard gets no moving content at all */
    document.addEventListener('keydown', function (e) { if (e.key === 'Tab' && !ran) ran = true; else if (e.key === 'Tab' && auto) stopAuto(); });
    sch.addEventListener('focusout', function () { paused = false; });
    if ('IntersectionObserver' in window && !reduce) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          paused = !e.isIntersecting;
          if (e.isIntersecting && on) { sch.classList.add('in'); setTimeout(startAuto, 1500); }
        });
      }, { threshold: 0.35 }).observe(sch);
    } else sch.classList.add('in');

    var m = mq('(min-width: 1101px)');
    function inView() { var r = sch.getBoundingClientRect(); return r.bottom > innerHeight * 0.35 && r.top < innerHeight * 0.65; }
    function apply() {
      on = !!m.matches;
      how.classList.toggle('is-diagram', on);
      if (on) {
        layout(); select(active, false);
        if (inView()) { sch.classList.add('in'); setTimeout(startAuto, 1500); }
      }
      else {
        clearInterval(auto); auto = 0; stopBtn.hidden = true;
        steps.forEach(function (li) { li.classList.remove('active', 'visited'); li.removeAttribute('aria-current'); });
      }
      pipe();
    }
    onMq(m, apply);
    if ('ResizeObserver' in window) new ResizeObserver(function () { layout(); }).observe(board);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(layout);
    new MutationObserver(function () { setTimeout(layout, 30); }).observe(root, { attributes: true, attributeFilter: ['lang'] });
    apply();
    return { select: select, layout: layout };
  })();

  /* current section in the menu */
  var atEnd = function () {};
  var links = [].slice.call(document.querySelectorAll('.nav a[href^="#"]'));
  if ('IntersectionObserver' in window && links.length) {
    var map = {};
    links.forEach(function (a) { var s = document.querySelector(a.getAttribute('href')); if (s) map[s.id] = a; });
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        var a = map[e.target.id] || null;
        links.forEach(function (x) { if (x !== a) x.removeAttribute('aria-current'); });
        if (a) a.setAttribute('aria-current', 'true');
      });
      atEnd();
    }, { rootMargin: '-45% 0px -50% 0px' });
    /* sections and the opening screens; the closing part belongs to the last section until the very end of the page */
    [].slice.call(document.querySelectorAll('main > section:not(.closing)')).forEach(function (el) { io.observe(el); });
    var chosen = 0;
    links.forEach(function (a) { a.addEventListener('click', function () { chosen = Date.now(); }); });
    atEnd = function () {
      if (Date.now() - chosen < 2500) return;
      if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) links.forEach(function (x) { x.removeAttribute('aria-current'); });
    };
  }

  /* quiet entrances, once; content is visible if this never runs */
  if (!reduce && 'IntersectionObserver' in window) {
    var sel = '.sec-head, .arrange, .stage, .pipeline > li, .inspector, .demo, .prin, .agencies, .closing > :not(.closing-mark)';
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
  addEventListener('resize', function () { axis = null; pipe(); clearFilm(); }, { passive: true });
  new MutationObserver(function () { setTimeout(clearFilm, 60); }).observe(root, { attributes: true, attributeFilter: ['lang'] });
  onScroll();
})();
