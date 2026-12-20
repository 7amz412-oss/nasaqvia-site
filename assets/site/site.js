// Runs after the first frame, so nothing here forces the page's first layout.
function nasaqviaInit() {
const D = document, H = D.documentElement;
H.classList.add('sj');   // the page script runs: the phone menu button can open
const $ = s => D.querySelector(s);
const $$ = (s, r = D) => [...r.querySelectorAll(s)];
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
};
// '../' on the Arabic documents under /ar/ (audit WEB-13): the assets and the English pages are one level up
const ROOT = H.dataset.root === '../' ? '../' : '';
let stopTour = () => {};
let tourActive = () => false;

/* ---------- language ---------- */
const q = $('#q'), vid = $('#vid'), sched = $('#sched');
let vidNear = false, vidLang = 'en';
function setV(l) {
  if (!vid) return;
  vidLang = l;
  const vn = l === 'ar' ? 'فيديو تجريبي لنظام نسقفيا' : 'Nasaqvia demo video';
  if (vid.getAttribute('aria-label') !== vn) vid.setAttribute('aria-label', vn);
  $$('.vl button').forEach(b => { const v = String(b.dataset.v === l); if (b.getAttribute('aria-pressed') !== v) b.setAttribute('aria-pressed', v); });
  if (!vidNear) return;
  const playing = vid.currentTime > 0 && !vid.paused;
  vid.pause();
  vid.poster = ROOT + 'assets/nasaqvia-demo-' + l + '-v2.jpg';
  vid.src = ROOT + 'assets/nasaqvia-demo-' + l + '-v2.mp4';
  vid.querySelectorAll('track').forEach(x => x.remove());
  const tr = D.createElement('track');
  tr.kind = 'captions'; tr.src = ROOT + 'assets/nasaqvia-demo-' + l + '-v2.vtt'; tr.srclang = l;
  tr.label = l === 'ar' ? 'العربية' : 'English';
  vid.append(tr);
  if (playing) vid.play().catch(() => {});
}
// the film and its poster load only when the section comes near
if (vid) {
  const vo = new IntersectionObserver(es => {
    if (es.some(e => e.isIntersecting)) { vo.disconnect(); vidNear = true; setV(vidLang); }
  }, { rootMargin: '600px 0px' });
  vo.observe(vid);
}
function setLang(l, save) {
  const dir = l === 'ar' ? 'rtl' : 'ltr';
  if (H.lang !== l) H.lang = l;
  if (H.dir !== dir) H.dir = dir;
  if (save) store.set('nasaqvia-lang', l);
  const book = 'book.html' + (l === 'ar' && !ROOT ? '?lang=ar' : '');   // in ar/ the booking page is Arabic already
  $$('a.bk').forEach(a => { if (a.getAttribute('href') !== book) a.setAttribute('href', book); });
  // screen-reader labels follow the language
  $$('[data-ar-label]').forEach(e => {
    if (!e.dataset.enLabel) e.dataset.enLabel = e.getAttribute('aria-label');
    const v = l === 'ar' ? e.dataset.arLabel : e.dataset.enLabel;
    if (e.getAttribute('aria-label') !== v) e.setAttribute('aria-label', v);
  });
  const ph = l === 'ar' ? 'ابحث عن خطوة' : 'Search a step';
  if (q && q.placeholder !== ph) q.placeholder = ph;
  setV(l);
  if (sched) {
    const want = sched.dataset.src + '&hl=' + l;
    if (sched.getAttribute('src') !== want) sched.setAttribute('src', want);
  }
  // the page title and the first WhatsApp message follow the language (the same texts as before 20/12/2026)
  const t = sched ? (l === 'ar' ? 'احجز استشارة مجانية — نسقفيا' : 'Book a free consultation — Nasaqvia')
                  : (l === 'ar' ? 'نسقفيا — أنظمة ذكاء اصطناعي لفرق العقارات' : 'Nasaqvia — AI lead systems for real-estate teams');
  if (D.title !== t) D.title = t;
  const waText = sched ? (l === 'ar' ? 'مرحبًا نسقفيا، أريد ترتيب موعد للاستشارة.' : "Hi Nasaqvia, I'd like to arrange a time for the consultation.")
                       : (l === 'ar' ? 'مرحبًا نسقفيا، أريد معرفة المزيد عن نظام إدارة العملاء.' : "Hi Nasaqvia, I'd like to know more about your lead system.");
  const wa = 'https://wa.me/972593430107?text=' + encodeURIComponent(waText);
  $$('.js-wa').forEach(a => { if (a.getAttribute('href') !== wa) a.setAttribute('href', wa); });
}
// an Arabic document counts as the visitor's choice, so the English pages, the privacy page and a later visit follow it
setLang(H.lang === 'ar' ? 'ar' : 'en', !!ROOT);
$('#langBtn').addEventListener('click', () => {
  if (ROOT) {   // the Arabic document: English is the same page one level up
    store.set('nasaqvia-lang', 'en');
    location.href = ROOT + (sched ? 'book.html' : '') + '?lang=en' + location.hash;
    return;
  }
  const was = tourActive();
  setLang(H.lang === 'ar' ? 'en' : 'ar', true);
  if (was) stopTour();
});
$$('.vl button').forEach(b => b.addEventListener('click', () => setV(b.dataset.v)));

/* ---------- header, menu, floating chat buttons ---------- */
const top = $('#top'), nav = $('#nav'), mb = $('#menuBtn'), fl = $('.floats');
let lastS = null, lastF = null;
const player = $('.player');
let lastV = null;
const onScroll = () => {
  const s = scrollY > 8, f = scrollY > innerHeight * 0.6;
  if (s !== lastS) { lastS = s; top.classList.toggle('s', s); }
  if (f !== lastF) { lastF = f; fl.classList.toggle('on', f); H.classList.toggle('fon', f); }
  if (player) {
    const v = player.getBoundingClientRect(), r = fl.getBoundingClientRect();
    const under = v.bottom > r.top - 8 && v.bottom - 90 < r.bottom && v.left < r.right && v.right > r.left;
    if (under !== lastV) { lastV = under; H.classList.toggle('vfl', under); }
  }
};
addEventListener('scroll', onScroll, { passive: true });
requestAnimationFrame(() => setTimeout(onScroll, 0));
// the closing has its own WhatsApp button, so the floating ones step aside there
const cl = $('.closing');
if (cl && window.IntersectionObserver) {
  new IntersectionObserver(es => { H.classList.toggle('cin', es[0].isIntersecting); }, { rootMargin: '0px 0px -15% 0px' }).observe(cl);
}
const closeMenu = back => { nav.classList.remove('open'); mb.setAttribute('aria-expanded', 'false'); if (back) mb.focus(); };
mb.addEventListener('click', () => {
  const o = nav.classList.toggle('open');
  mb.setAttribute('aria-expanded', String(o));
  if (o) { const first = nav.querySelector('a'); if (first) first.focus(); }
});
addEventListener('keydown', e => { if (e.key === 'Escape' && nav.classList.contains('open')) closeMenu(true); });
nav.addEventListener('click', e => {
  if (e.target.closest('a')) { nav.classList.remove('open'); mb.setAttribute('aria-expanded', 'false'); }
});
// keyboard focus never lands under the fixed header or the bar at the bottom
addEventListener('focusin', e => {
  const t = e.target;
  if (!t || !t.getBoundingClientRect || t.closest('.top, .pill, .floats') || !t.matches(':focus-visible')) return;
  const r = t.getBoundingClientRect(), lo = 84, hi = innerHeight - 96;
  if (r.top >= lo && r.bottom <= hi) return;
  H.style.scrollBehavior = 'auto'; void getComputedStyle(H).scrollBehavior;
  t.scrollIntoView({ block: r.height > hi - lo ? 'start' : 'center' });
  H.style.scrollBehavior = '';
});
const yr = $('#yr'), y = String(new Date().getFullYear());
if (yr && yr.textContent !== y) yr.textContent = y;

/* ---------- step filter ---------- */
if (q) {
let cat = 'all';
const cards = $$('#steps .step');
function filt() {
  const v = (q.value || '').trim().toLowerCase();
  let n = 0;
  cards.forEach(c => {
    const ok = (cat === 'all' || c.dataset.cat === cat) && (!v || c.textContent.toLowerCase().includes(v));
    c.hidden = !ok;
    if (ok) n++;
  });
  $('#none').hidden = n > 0;
}
$$('.tabs button').forEach(b => b.addEventListener('click', () => {
  cat = b.dataset.c;
  $$('.tabs button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
  filt();
}));
q.addEventListener('input', filt);
}

/* ---------- draft / live compare ---------- */
const cmp = $('#cmp'), rng = $('#cmpR');
if (cmp && rng) {
let sweeping = 0;
function pos(p) {
  p = Math.max(0, Math.min(100, p));
  cmp.style.setProperty('--pos', p + '%');
  rng.value = Math.round(p);
}
// a person's touch or drag ends the opening sweep
rng.addEventListener('pointerdown', () => cancelAnimationFrame(sweeping));
rng.addEventListener('input', () => { cancelAnimationFrame(sweeping); pos(+rng.value); });
let swept = false;
function sweep() {
  if (RM || swept) return;
  swept = true;
  const a = 92, b = 38, dur = 1700, t0 = performance.now();
  const f = now => {
    const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
    pos(a + (b - a) * e);
    if (k < 1) sweeping = requestAnimationFrame(f);
  };
  sweeping = requestAnimationFrame(f);
}
if (!RM) {
  const so = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { so.disconnect(); setTimeout(sweep, 700); }
  }), { threshold: 0.5 });
  so.observe(cmp);
}
}

/* ---------- hero card frame: its live size, like a design tool ---------- */
const cdim = $('#cdim'), cardBox = $('.card');
if (cdim && cardBox && window.ResizeObserver) {
  new ResizeObserver(es => {
    const r = es[0].contentRect, c = cardBox.getBoundingClientRect();
    cdim.textContent = Math.round(c.width || r.width) + ' × ' + Math.round(c.height || r.height);
  }).observe(cardBox);
}

/* ---------- the star behind "7 steps": one inquiry arrives and passes the seven steps ---------- */
const eb = $('.eb1');
if (eb && !RM && window.IntersectionObserver) {
  const sg = $$('.sg', eb), nd = $$('.nd', eb), core = eb.querySelector('.core');
  let seen = false, tm = 0;
  const T = (f, ms) => { clearTimeout(tm); tm = setTimeout(f, ms); };
  const clear = () => { sg.concat(nd, [core]).forEach(x => x.classList.remove('on')); };
  function play(i) {
    if (i < sg.length) {
      sg[i].classList.add('on');
      T(() => { (i < nd.length ? nd[i] : core).classList.add('on'); play(i + 1); }, 560);
      return;
    }
    // hold the finished path, fade it, then start again
    T(() => { eb.classList.add('out'); T(() => { clear(); T(() => { eb.classList.remove('out'); T(() => play(0), 600); }, 650); }, 950); }, 3400);
  }
  new IntersectionObserver(es => {
    const v = es[0].isIntersecting;
    if (v === seen) return;
    seen = v; clearTimeout(tm);
    if (v) T(() => play(0), 900); else { eb.classList.remove('out'); clear(); }
  }).observe(eb);
}

/* ---------- the page moves with the visitor ---------- */
if (!RM) {
  H.classList.add('mv');
  const fine = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const hero = $('.hero'), glow = $('.hglow'), emb = $('.emb'), prog = $('.prog i');
  const words = $$('.mark svg, .mark .kfm'), orns = $$('.orn svg');
  const clamp = (v, a) => Math.max(-a, Math.min(a, v));
  let px = -1, py = -1, raf = 0, heroOn = true, heroTop = 0, ec = null, hot = false;
  // eased values: light position, word drift, star tilt and turn
  const cur = { gx: 0, gy: 0, wx: 0, wy: 0, rx: 0, ry: 0, rz: 0 }, tgt = { ...cur };
  function measure() {
    heroTop = hero.getBoundingClientRect().top + scrollY;
    if (emb) { const r = emb.getBoundingClientRect(); ec = { x: r.left + r.width / 2, y: r.top + scrollY + r.height / 2, rad: r.width * 0.36 }; }
  }
  function aim() {
    const W = innerWidth, Hh = innerHeight, sy = scrollY;
    tgt.rz = Math.min(sy, 1400) * 0.012 * (H.dir === 'rtl' ? -1 : 1);
    if (px < 0) return;
    tgt.gx = px; tgt.gy = py + sy - heroTop;
    tgt.wx = -(px / W - 0.5) * 16; tgt.wy = -(py / Hh - 0.5) * 8;
    if (ec) {
      const dx = px - ec.x, dy = py + sy - ec.y;
      tgt.ry = clamp(dx / W * 26, 12); tgt.rx = clamp(-dy / Hh * 26, 12);
      const h = Math.hypot(dx, dy) < ec.rad;
      if (h !== hot) { hot = h; emb.classList.toggle('hot', h); }
    }
  }
  function frame() {
    raf = 0;
    let moving = false;
    for (const k in cur) { const d = tgt[k] - cur[k]; if (Math.abs(d) > 0.05) { cur[k] += d * 0.1; moving = true; } else cur[k] = tgt[k]; }
    if (heroOn) {
      if (glow && px >= 0) glow.style.transform = 'translate3d(' + cur.gx.toFixed(1) + 'px,' + cur.gy.toFixed(1) + 'px,0)';
      const wt = 'translate3d(' + cur.wx.toFixed(2) + 'px,' + cur.wy.toFixed(2) + 'px,0)';
      words.forEach(w => { w.style.transform = wt; });
      if (emb) emb.style.transform = 'translateY(-50%) perspective(1100px) rotateX(' + cur.rx.toFixed(2) + 'deg) rotateY(' + cur.ry.toFixed(2) + 'deg) rotate(' + cur.rz.toFixed(2) + 'deg)';
    }
    if (moving) raf = requestAnimationFrame(frame);
  }
  const kick = () => { if (!raf) raf = requestAnimationFrame(frame); };
  // the reading line and the section ornaments follow the scroll
  let sraf = 0, max = 0, maxAt = 0;
  function scrolled() {
    sraf = 0;
    const sy = scrollY, now = performance.now();
    // the page's height is read at most twice a second, so scrolling never forces a layout
    if (now - maxAt > 500) { maxAt = now; max = D.documentElement.scrollHeight - innerHeight; }
    if (prog) prog.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, sy / max) : 0).toFixed(4) + ')';
    orns.forEach((o, i) => { o.style.transform = 'rotate(' + (sy * 0.12 * (i % 2 ? -1 : 1)).toFixed(1) + 'deg)'; });
    aim(); kick();
  }
  addEventListener('scroll', () => { if (!sraf) sraf = requestAnimationFrame(scrolled); }, { passive: true });
  new IntersectionObserver(es => { heroOn = es[0].isIntersecting; }).observe(hero);
  requestAnimationFrame(() => setTimeout(() => { measure(); scrolled(); }, 0));
  let rw = 0;
  addEventListener('resize', () => { clearTimeout(rw); rw = setTimeout(() => { measure(); aim(); kick(); }, 150); });
  if (fine) {
    addEventListener('pointermove', e => {
      if (e.pointerType !== 'mouse') return;
      if (px < 0) { hero.classList.add('live'); cur.gx = e.clientX; cur.gy = e.clientY + scrollY - heroTop; }
      px = e.clientX; py = e.clientY; aim(); kick();
    }, { passive: true });
    D.documentElement.addEventListener('pointerleave', () => { if (emb && hot) { hot = false; emb.classList.remove('hot'); } });
    // gold buttons lean towards the pointer
    $$('.btn-p').forEach(b => {
      b.addEventListener('pointermove', e => {
        const r = b.getBoundingClientRect();
        b.style.translate = clamp((e.clientX - r.left - r.width / 2) * 0.2, 9).toFixed(1) + 'px ' + clamp((e.clientY - r.top - r.height / 2) * 0.32, 7).toFixed(1) + 'px';
      });
      b.addEventListener('pointerleave', () => { b.style.translate = ''; });
    });
    // step cards tilt towards the pointer, with a light that follows it
    $$('#steps .shot, .cv li').forEach(c => {
      c.addEventListener('pointermove', e => {
        const r = c.getBoundingClientRect(), nx = (e.clientX - r.left) / r.width - 0.5, ny = (e.clientY - r.top) / r.height - 0.5;
        c.classList.add('tl');
        c.style.rotate = (-ny).toFixed(3) + ' ' + nx.toFixed(3) + ' 0 ' + (Math.hypot(nx, ny) * 12).toFixed(2) + 'deg';
        c.style.translate = '0 -4px';
        c.style.setProperty('--sx', (e.clientX - r.left).toFixed(0) + 'px');
        c.style.setProperty('--sy', (e.clientY - r.top).toFixed(0) + 'px');
      });
      c.addEventListener('pointerleave', () => { c.classList.remove('tl'); c.style.rotate = ''; c.style.translate = ''; });
    });
  }
}

/* ---------- agents: the page builds itself on every visit, like the reel ---------- */
if (!RM) {
  window.__nqv = true;
  const layer = $('#agents'), pill = $('#pill');
  const pN = $('#pN'), pT = $('#pT'), pB = $('#pB'), pA = $('#pA');
  const layers = $$('[data-l]'), total = layers.length;
  const secs = $$('[data-build]').map(el => ({ el, st: 0, items: $$('[data-l]', el) }));
  const COUNT = 22;
  // the cursor and the crosshair it turns into while drawing, built with DOM calls (no HTML strings)
  const NS = 'http://www.w3.org/2000/svg';
  const svgEl = (tag, attrs) => { const n = D.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };
  const CUR = D.createDocumentFragment();
  (() => {
    const cu = svgEl('svg', { class: 'cu', viewBox: '0 0 17 21', 'aria-hidden': 'true' });
    cu.append(svgEl('path', { d: 'M1.2 1.2v15.6l4.2-4 2.9 6.5 2.7-1.2-2.8-6.3h6z', fill: '#EDEBE4', stroke: '#090C10', 'stroke-width': '1.2', 'stroke-linejoin': 'round' }));
    const cx = svgEl('svg', { class: 'cx', viewBox: '0 0 17 17', 'aria-hidden': 'true' });
    cx.append(svgEl('path', { d: 'M8.5 1v15M1 8.5h15', stroke: '#090C10', 'stroke-width': '3.4', 'stroke-linecap': 'round' }),
              svgEl('path', { d: 'M8.5 1v15M1 8.5h15', stroke: '#EDEBE4', 'stroke-width': '1.4', 'stroke-linecap': 'round' }));
    CUR.append(cu, cx);
  })();
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  let gen = 0, speed = 1, queue = [], rest = 0, running = false, film = false;
  const seen = new Set();
  let agents = [];

  function put(a, ms) {
    a.e.style.transition = 'transform ' + ms + 'ms cubic-bezier(.45,.05,.2,1),opacity .5s';
    a.e.style.transform = 'translate3d(' + a.x + 'px,' + a.y + 'px,0)';
  }
  function makeAgents() {
    if (agents.length) return;
    const W = innerWidth, Y = scrollY, VH = innerHeight;
    for (let i = 0; i < COUNT; i++) {
      const e = D.createElement('div');
      e.className = 'ag';
      e.append(CUR.cloneNode(true));
      layer.append(e);
      const a = { e, x: W * (0.04 + 0.92 * Math.random()), y: Y + VH * (0.08 + 0.84 * Math.random()), busy: false, working: false, tok: 0 };
      put(a, 0);
      agents.push(a);
    }
  }
  function pr(el) {
    if (el.closest('[hidden]')) return null;
    const b = el.getBoundingClientRect();
    if (!b.width || !b.height) return null;
    return { x: b.left + scrollX, y: b.top + scrollY, w: b.width, h: b.height };
  }
  function ui() {
    const n = Math.min(seen.size, total);
    pN.textContent = n;
    pT.textContent = total;
    pB.style.width = (n / total * 100) + '%';
    const w = agents.filter(a => a.working).length;
    pA.textContent = running && w ? w : COUNT;
    const done = n >= total;
    H.classList.toggle('bld', !done);
    if (pill.dataset.s !== (done ? 'done' : 'build')) {
      pill.dataset.s = done ? 'done' : 'build';
      if (done) collapseSoon(1200); else openBar(false);
    }
  }
  // once the page is built, the bar shrinks to a small circle; a tap opens it again
  let minT = 0, swT = 0, barHover = false;
  const pMin = $('#pMin');
  function collapseSoon(ms) {
    clearTimeout(minT);
    minT = setTimeout(() => {
      // a keyboard user inside the bar keeps it open; a mouse click does not
      if (pill.dataset.s !== 'done' || barHover || pill.classList.contains('min') || pill.querySelector(':focus-visible')) return;
      if (pill.contains(D.activeElement)) D.activeElement.blur();
      pill.classList.add('sw');
      clearTimeout(swT);
      swT = setTimeout(() => { pill.classList.add('min'); pill.classList.remove('sw'); pMin.setAttribute('aria-expanded', 'false'); }, 220);
    }, ms);
  }
  function openBar(focus) {
    clearTimeout(minT); clearTimeout(swT);
    const show = () => { pill.classList.remove('min', 'sw'); pMin.setAttribute('aria-expanded', 'true'); if (focus) $('#pAct').focus(); };
    if (!pill.classList.contains('min')) { show(); return; }
    pill.classList.add('sw');
    swT = setTimeout(show, 200);
  }
  function finishEl(el, now) {
    if (seen.has(el)) return;
    seen.add(el);
    el.classList.add('built');
    if (now) el.classList.add('now');
    ui();
  }
  function enqueue(s) {
    if (s.st) return;
    s.st = 1;
    // read every box first, then draw the grey boxes, so the page is laid out once
    const todo = s.items.filter(el => !seen.has(el)).map(el => [el, pr(el)]);
    const frag = D.createDocumentFragment();
    todo.forEach(([el, r]) => {
      let g = null;
      if (r) {
        g = D.createElement('div');
        g.className = 'ghost';
        g.style.left = r.x + 'px'; g.style.top = r.y + 'px'; g.style.width = r.w + 'px'; g.style.height = r.h + 'px';
        frag.append(g);
      }
      queue.push({ el, g, r, lim: s === secs[0] ? 4600 : 1400, v: 0 });
    });
    layer.append(frag);
    watch();
    wake();
  }
  // nothing a visitor is looking at stays a grey box for long: past its time on screen, it shows
  let tick = 0;
  function watch() {
    clearInterval(tick);
    tick = setInterval(() => {
      if (!queue.length) { clearInterval(tick); return; }
      const now = performance.now(), t = scrollY + 72, b = scrollY + innerHeight;
      let n = 0;
      queue = queue.filter(j => {
        const r = j.r;
        if (seen.has(j.el)) { if (j.g) j.g.remove(); return false; }
        if (r && r.y < b && r.y + r.h > t) {
          if (!j.v) j.v = now;
          else if (now - j.v > j.lim / speed) { if (j.g) j.g.remove(); finishEl(j.el); n++; return false; }
        }
        return true;
      });
      if (n && !queue.length && agents.every(x => !x.working)) sectionDone();
    }, 200);
  }
  // agents take what is on screen first, top to bottom; what was scrolled past shows at once
  function pick() {
    const t = scrollY + 72, b = scrollY + innerHeight;
    let bi = -1, bk = Infinity;
    for (let i = queue.length - 1; i >= 0; i--) {
      const j = queue[i], r = j.r;
      if (seen.has(j.el) || !r || r.y + r.h < t) {
        queue.splice(i, 1); bi -= bi > i ? 1 : 0;
        if (j.g) j.g.remove();
        finishEl(j.el, true);
        continue;
      }
      const k = (r.y < b ? 0 : 1e7) + r.y + r.x / 1e4;
      if (k <= bk) { bk = k; bi = i; }
    }
    return bi < 0 ? null : queue.splice(bi, 1)[0];
  }
  function wake() {
    clearTimeout(rest);
    if (!queue.length) return;
    running = true;
    layer.classList.remove('rest');
    const g = gen;
    agents.forEach((a, i) => { if (!a.busy) { a.busy = true; setTimeout(() => run(a, g), i * 45); } });
  }
  async function drift(a, g) {
    const ms = (900 + Math.random() * 900) / speed;
    const t = scrollY + 90, b = scrollY + innerHeight - 50;
    if (a.y < t || a.y > b) {
      a.x = innerWidth * (0.06 + 0.88 * Math.random()); a.y = t + (b - t) * Math.random();
    } else {
      a.x = Math.max(8, Math.min(innerWidth - 24, a.x + (Math.random() - 0.5) * 260));
      a.y = Math.max(t, Math.min(b, a.y + (Math.random() - 0.5) * 200));
    }
    put(a, ms);
    await sleep(ms);
  }
  async function run(a, g) {
    a.busy = true;
    const t = ++a.tok;
    while (g === gen && a.tok === t) {
      const j = pick();
      if (j) { await job(a, j, g); continue; }
      if (agents.some(x => x.working)) { await drift(a, g); continue; }
      break;
    }
    if (a.tok === t) a.busy = false;
    if (g === gen && !queue.length && agents.every(x => !x.working)) sectionDone();
  }
  function sectionDone() {
    clearTimeout(rest);
    rest = setTimeout(() => {
      running = false;
      ui();
      if (film && nextFilm()) return;
      film = false;
      layer.classList.add('rest');
    }, 500 / speed);
  }
  function nextFilm() {
    const nx = secs.find(s => s.st === 0);
    if (!nx) return false;
    const y = nx.el.getBoundingClientRect().top + scrollY - 76;
    scrollTo({ top: y, behavior: 'smooth' });
    return true;
  }
  async function job(a, j, g) {
    const r = pr(j.el);
    if (!r) { if (j.g) j.g.remove(); finishEl(j.el, true); return; }
    a.working = true; ui();
    const d = Math.hypot(r.x - a.x, r.y - a.y);
    const ms = Math.min(900, Math.max(240, d * 0.65)) / speed;
    a.x = r.x; a.y = r.y; put(a, ms);
    await sleep(ms);
    if (g !== gen) { a.working = false; return; }
    a.e.classList.add('dr');
    const b = D.createElement('div');
    b.className = 'sel';
    b.style.left = r.x + 'px'; b.style.top = r.y + 'px'; b.style.width = '0px'; b.style.height = '0px';
    for (let k = 0; k < 4; k++) b.append(D.createElement('i'));
    const dim = D.createElement('span'); dim.className = 'dim'; b.append(dim);
    layer.append(b);
    const dm = Math.min(620, Math.max(220, (r.w + r.h) * 0.4)) / speed;
    void b.offsetWidth;
    b.style.transition = 'width ' + dm + 'ms cubic-bezier(.3,.1,.2,1),height ' + dm + 'ms cubic-bezier(.3,.1,.2,1),opacity .4s';
    b.style.width = r.w + 'px'; b.style.height = r.h + 'px';
    a.x = r.x + r.w; a.y = r.y + r.h; put(a, dm);
    await sleep(dm);
    a.e.classList.remove('dr');
    if (g !== gen) { b.remove(); a.working = false; return; }
    dim.dataset.d = Math.round(r.w) + ' × ' + Math.round(r.h);
    b.classList.add('on');
    if (j.g) j.g.remove();
    finishEl(j.el);
    await sleep(200 / speed);
    a.working = false; ui();
    setTimeout(() => { b.classList.add('out'); setTimeout(() => b.remove(), 450); }, 360 / speed);
  }
  function clearMarks() { $$('#agents .sel,#agents .ghost').forEach(x => x.remove()); }
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { const s = secs.find(x => x.el === e.target); if (s) enqueue(s); }
  }), { rootMargin: '0px 0px -12% 0px', threshold: 0 });

  function stop() {
    gen++; queue = []; film = false; clearMarks(); clearTimeout(rest); clearInterval(tick);
    agents.forEach(a => { a.busy = false; a.working = false; a.tok++; a.e.classList.remove('dr'); });
    layers.forEach(el => { if (!el.classList.contains('built')) el.classList.add('built', 'now'); seen.add(el); });
    secs.forEach(s => { s.st = 2; });
    io.disconnect();
    running = false; layer.classList.add('rest');
    ui();
  }
  function start(withFilm) {
    makeAgents();
    gen++; queue = []; clearMarks(); clearTimeout(rest);
    agents.forEach(a => { a.busy = false; a.working = false; a.tok++; a.e.classList.remove('dr'); });
    seen.clear();
    H.classList.add('jb');
    layers.forEach(el => el.classList.remove('built', 'now'));
    secs.forEach(s => { s.st = 0; });
    film = !!withFilm;
    ui();
    io.disconnect();
    secs.forEach(s => io.observe(s.el));
  }
  D.addEventListener('focusin', e => {
    const l = e.target.closest && e.target.closest('[data-l]');
    if (l && !seen.has(l)) finishEl(l, true);
  });
  stopTour = stop;
  tourActive = () => running || queue.length > 0;

  // a person scrolling takes over from the film
  ['wheel', 'touchstart'].forEach(t => addEventListener(t, () => { film = false; }, { passive: true }));
  addEventListener('keydown', e => { if (/^(Arrow|Page|Home|End| )/.test(e.key)) film = false; });

  pMin.addEventListener('click', () => { openBar(true); collapseSoon(6000); });
  pill.addEventListener('pointerenter', () => { barHover = true; clearTimeout(minT); });
  pill.addEventListener('pointerleave', () => { barHover = false; if (pill.dataset.s === 'done') collapseSoon(3000); });
  pill.addEventListener('focusout', () => { setTimeout(() => { if (pill.dataset.s === 'done') collapseSoon(3000); }, 0); });
  $('#pAct').addEventListener('click', () => {
    if (pill.dataset.s === 'done') {
      // jump to the top at once (the page scrolls smoothly otherwise), then build from there
      H.style.scrollBehavior = 'auto';
      void getComputedStyle(H).scrollBehavior;
      scrollTo(0, 0);
      H.style.scrollBehavior = '';
      setTimeout(() => start(true), 60);
    } else stop();
  });
  $('#pSpd').addEventListener('click', () => {
    speed = speed === 1 ? 2 : 1;
    $('#pSpv').textContent = speed + '×';
  });
  let lw = 0;
  requestAnimationFrame(() => setTimeout(() => { lw = innerWidth; }, 0));
  addEventListener('resize', () => {
    if (innerWidth !== lw) { lw = innerWidth; if (tourActive()) stop(); }
  });
  // the privacy policy promises that only the language is saved, so nothing counts visits: a visitor who arrives from
  // another page of this site has already watched one build, and this one runs at 2×
  let fromSite = false;
  try { fromSite = !!D.referrer && new URL(D.referrer).origin === location.origin; } catch (e) {}
  if (fromSite) { speed = 2; $('#pSpv').textContent = '2×'; }
  start(false);
}
}
requestAnimationFrame(() => setTimeout(nasaqviaInit, 0));
