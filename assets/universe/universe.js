/*!
 * NASAQVIA — The Digital Intelligence Universe
 * Visual layer only. It reads the page to position effects and never changes
 * any text, link, form or integration. Raw WebGL + custom shaders (no library),
 * with a CSS fallback for devices without WebGL, slow connections and
 * reduced-motion preferences.
 */
(function () {
  'use strict';
  window.__nqv = true;
  var root = document.documentElement;
  var mm = function (q) { return window.matchMedia ? window.matchMedia(q).matches : false; };
  var reduce = mm('(prefers-reduced-motion: reduce)');
  var fine = mm('(hover: hover) and (pointer: fine)');
  var conn = navigator.connection || {};
  var slowNet = !!conn.saveData || /(^|-)2g$/.test(conn.effectiveType || '');
  var cores = navigator.hardwareConcurrency || 4, mem = navigator.deviceMemory || 4;
  var phone = Math.min(screen.width, screen.height) < 600;
  var tier = (phone || cores <= 4 || mem <= 2) ? 0 : ((cores >= 8 && mem >= 8) ? 2 : 1);
  root.classList.add('tier-' + tier);
  if (tier === 0) root.classList.add('lite');
  if (!reduce) root.classList.add('motion');

  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smooth(a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }

  var vw = innerWidth, vh = innerHeight, sy = scrollY;
  var mouse = { x: vw * 0.5, y: vh * 0.42, tx: vw * 0.5, ty: vh * 0.42, nx: 0, ny: 0 };
  var clickT = -10, mouseOn = false;

  requestAnimationFrame(function () { requestAnimationFrame(function () { root.classList.add('ready'); }); });

  /* ---------------- reveals ---------------- */
  var measureSoon = (function () { var tm; return function (ms) { clearTimeout(tm); tm = setTimeout(measure, ms || 120); }; })();
  var reveals = document.querySelectorAll('[data-reveal]');
  var sections = document.querySelectorAll('section');
  if ('IntersectionObserver' in window && !reduce) {
    /* titles are clipped to nothing until revealed, and a fully clipped element never
       reports an intersection, so a title is watched through its parent */
    var watch = [];
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        watch.forEach(function (w) { if (w[0] === e.target) w[1].classList.add('in'); });
        io.unobserve(e.target); measureSoon(1500);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
    reveals.forEach(function (el) {
      var tg = el.getAttribute('data-reveal') === 'title' ? el.parentElement : el;
      watch.push([tg, el]); io.observe(tg);
    });
    var io2 = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in-view'); io2.unobserve(e.target); } });
    }, { threshold: 0.02 });
    sections.forEach(function (s) { io2.observe(s); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
    sections.forEach(function (s) { s.classList.add('in-view'); });
  }

  /* ---------------- docks: where the core lives as you scroll ---------------- */
  var dockEls = [].slice.call(document.querySelectorAll('[data-dock]'));
  var docks = [];
  function num(cs, n, d) { var v = parseFloat(cs.getPropertyValue(n)); return isNaN(v) ? d : v; }

  var pipe = document.getElementById('pipeline');
  var pipeItems = pipe ? [].slice.call(pipe.children) : [];
  var pipeY = [];
  var holo = document.getElementById('holo');
  var topBar = document.querySelector('.top');
  var prin = document.querySelector('.principles');
  var net = prin && prin.querySelector('.net');
  var hub = prin && prin.querySelector('.hub');
  var mods = prin ? [].slice.call(prin.querySelectorAll('.mod')) : [];

  function measure() {
    vw = innerWidth; vh = innerHeight; sy = scrollY;
    docks = [];
    dockEls.forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      var cs = getComputedStyle(el);
      if (cs.display === 'none') return;
      docks.push({
        x: r.left + r.width / 2, y: r.top + sy + r.height / 2,
        s: Math.min(r.width, r.height) * num(cs, '--dock-size', 1),
        g: num(cs, '--dock-glow', 1), r: num(cs, '--dock-rings', 1), f: num(cs, '--dock-floor', 0)
      });
    });
    docks.sort(function (a, b) { return a.y - b.y; });
    var lr = document.querySelector('.launch .radar'), lb = document.querySelector('.launch .btn');
    if (lr && lb) {
      var L = lr.parentNode.getBoundingClientRect(), Bt = lb.getBoundingClientRect();
      lr.style.left = (Bt.left - L.left + Bt.width / 2) + 'px'; lr.style.top = (Bt.top - L.top + Bt.height / 2) + 'px';
    }
    pipeY = pipeItems.map(function (li) {
      var s = li.querySelector('.step').getBoundingClientRect();
      return s.top + sy + s.height / 2;
    });
    drawNet();
    domDirty = true;
  }

  function coreTarget() {
    var n = docks.length; if (!n) return null;
    var cy = sy + vh * 0.5, i = 0;
    while (i < n - 1 && docks[i + 1].y <= cy) i++;
    var a = docks[i], b = docks[Math.min(i + 1, n - 1)];
    var t = (a === b || cy <= a.y) ? 0 : (cy - a.y) / (b.y - a.y);
    t = smooth(0.16, 0.84, t);
    return {
      x: lerp(a.x, b.x, t), y: lerp(a.y, b.y, t) - sy, s: lerp(a.s, b.s, t),
      g: lerp(a.g, b.g, t), r: lerp(a.r, b.r, t), f: lerp(a.f, b.f, t),
      tr: a === b ? 0 : 4 * t * (1 - t) /* 1 halfway between two docks: the core dives back into depth */
    };
  }

  function drawNet() {
    if (!net || !hub || getComputedStyle(net).display === 'none') return;
    var pr = prin.getBoundingClientRect(), hr = hub.getBoundingClientRect();
    var hx = hr.left + hr.width / 2 - pr.left, hy = hr.top + hr.height / 2 - pr.top;
    var ns = 'http://www.w3.org/2000/svg';
    [].slice.call(net.querySelectorAll('line')).forEach(function (l) { l.parentNode.removeChild(l); });
    mods.forEach(function (m) {
      var r = m.getBoundingClientRect();
      var x2 = clamp(hx, r.left - pr.left + 18, r.right - pr.left - 18);
      var y2 = clamp(hy, r.top - pr.top + 18, r.bottom - pr.top - 18);
      ['base', 'flow'].forEach(function (c) {
        var l = document.createElementNS(ns, 'line');
        l.setAttribute('x1', hx.toFixed(1)); l.setAttribute('y1', hy.toFixed(1));
        l.setAttribute('x2', x2.toFixed(1)); l.setAttribute('y2', y2.toFixed(1));
        l.setAttribute('class', c);
        net.appendChild(l);
      });
    });
  }

  var domDirty = true, lastSy = -1;
  function updateDom() {
    if (sy === lastSy && !domDirty) return;
    lastSy = sy; domDirty = false;
    if (topBar) topBar.classList.toggle('scrolled', sy > 10);
    if (pipeY.length) {
      var cy = sy + vh * 0.5;
      for (var i = 0; i < pipeItems.length; i++) pipeItems[i].classList.toggle('on', pipeY[i] <= cy + 8);
      var r = pipe.getBoundingClientRect();
      pipe.style.setProperty('--p', reduce ? 1 : clamp((vh * 0.5 - r.top) / r.height, 0, 1).toFixed(4));
    }
    if (holo) {
      var hr = holo.getBoundingClientRect();
      holo.style.setProperty('--t', reduce ? 1 : clamp(1 - (hr.top - vh * 0.18) / (vh * 0.62), 0, 1).toFixed(3));
    }
  }

  /* ---------------- pointer: light, tilt, magnetic buttons ---------------- */
  var tiltEl = null, magEl = null, glowEl = document.querySelector('.cursor-light');
  if (fine && !reduce) {
    root.classList.add('pointer');
    addEventListener('pointermove', function (e) {
      mouse.tx = e.clientX; mouse.ty = e.clientY; mouseOn = true;
      var tgt = e.target && e.target.closest ? e.target : null;
      var g = tgt && tgt.closest('.glass');
      if (g) {
        var rg = g.getBoundingClientRect();
        g.style.setProperty('--px', (e.clientX - rg.left).toFixed(0) + 'px');
        g.style.setProperty('--py', (e.clientY - rg.top).toFixed(0) + 'px');
      }
      var t = tgt && tgt.closest('[data-tilt]');
      if (t !== tiltEl) { if (tiltEl) { tiltEl.style.setProperty('--rx', '0deg'); tiltEl.style.setProperty('--ry', '0deg'); } tiltEl = t; }
      if (t) {
        var rt = t.getBoundingClientRect();
        var px = (e.clientX - rt.left) / rt.width - 0.5, py = (e.clientY - rt.top) / rt.height - 0.5;
        t.style.setProperty('--rx', (-py * 6).toFixed(2) + 'deg');
        t.style.setProperty('--ry', (px * 8).toFixed(2) + 'deg');
      }
      var b = tgt && tgt.closest('.btn, .lang, .wa-float');
      if (b !== magEl) { if (magEl) { magEl.style.setProperty('--bx', '0px'); magEl.style.setProperty('--by', '0px'); } magEl = b; }
      if (b) {
        var rb = b.getBoundingClientRect();
        b.style.setProperty('--bx', ((e.clientX - rb.left - rb.width / 2) * 0.22).toFixed(1) + 'px');
        b.style.setProperty('--by', ((e.clientY - rb.top - rb.height / 2) * 0.32).toFixed(1) + 'px');
      }
    }, { passive: true });
    document.documentElement.addEventListener('pointerleave', function () {
      if (tiltEl) { tiltEl.style.setProperty('--rx', '0deg'); tiltEl.style.setProperty('--ry', '0deg'); tiltEl = null; }
      if (magEl) { magEl.style.setProperty('--bx', '0px'); magEl.style.setProperty('--by', '0px'); magEl = null; }
    });
  }
  addEventListener('pointerdown', function () { clickT = now() / 1000; }, { passive: true });

  /* ---------------- layout listeners ---------------- */
  addEventListener('resize', function () { measureSoon(150); if (gl) resizeGL(); }, { passive: true });
  addEventListener('scroll', function () { if (reduce) requestDraw(); }, { passive: true });
  if ('ResizeObserver' in window) { new ResizeObserver(function () { measureSoon(200); }).observe(document.body); }
  new MutationObserver(function () { measureSoon(60); }).observe(root, { attributes: true, attributeFilter: ['lang'] });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { measureSoon(50); });
  addEventListener('load', function () { measureSoon(30); });
  measure();

  /* ================= WebGL universe ================= */
  var now = function () { return (window.performance && performance.now) ? performance.now() : Date.now(); };
  var canvas = document.getElementById('universe');
  var gl = null, P = {}, B = {}, dpr = 1, W = 1, H = 1, t0 = now(), glT0 = 0, lastFrame = now(), raf = 0, running = true;
  var st = null; // smoothed core state
  var perf = { n: 0, sum: 0, done: false, frame: 0 };
  var R = 1.55, CAMZ = 10, FOV = 35 * Math.PI / 180, TANH = Math.tan(FOV / 2), HALFH = CAMZ * TANH;
  var counts = [
    { shell: 3200, lattice: 70, ring: 520, streams: 6, sp: 46, path: 70, dust: 700, clusters: 5, bands: 12, bandPts: 150, tail: 600 },
    { shell: 7000, lattice: 120, ring: 900, streams: 8, sp: 70, path: 90, dust: 1500, clusters: 8, bands: 18, bandPts: 220, tail: 1200 },
    { shell: 11000, lattice: 160, ring: 1400, streams: 10, sp: 90, path: 110, dust: 2400, clusters: 10, bands: 24, bandPts: 280, tail: 1800 }
  ][tier];
  var shellDraw = counts.shell;
  var dens = clamp(Math.sqrt(11000 / counts.shell), 1, 1.9);
  var spin = 0, lastGLsy = 0, scrollVel = 0;

  var GOLD = [0.831, 0.686, 0.216], PLAT = [0.945, 0.894, 0.733], WGOLD = [1.0, 0.96, 0.86];

  var HDR = 'precision highp float;\n';
  var VS = {
    bg: 'attribute vec2 aP;varying vec2 vUv;void main(){vUv=aP*0.5+0.5;gl_Position=vec4(aP,0.0,1.0);}',
    shell: [
      'attribute vec3 aPos;attribute vec3 aChaos;attribute vec4 aR;',
      'uniform mat4 uVP;uniform mat4 uM;uniform float uTime;uniform float uIntro;uniform float uSize;uniform float uPR;uniform float uAlpha;uniform vec2 uMouse;uniform float uAspect;uniform float uRep;',
      'varying float vA;varying float vL;',
      'void main(){',
      ' float k=clamp((uIntro-aR.z*0.5)/0.5,0.0,1.0);k=k*k*(3.0-2.0*k);',
      ' vec3 n=normalize(aPos);',
      ' float th=atan(n.z,n.x);float la=asin(clamp(n.y,-1.0,1.0));',
      ' float mo=1.0+0.075*sin(2.0*th+uTime*0.4)*cos(3.0*la-uTime*0.3)+0.03*sin(5.0*la+uTime*0.7);',
      ' vec3 p=aPos*mo*(1.0+0.018*sin(uTime*0.9+aR.x*12.0));',
      ' float an=(1.0-k)*2.6;float ca=cos(an),sa=sin(an);',
      ' vec3 c=vec3(ca*aChaos.x-sa*aChaos.z,aChaos.y,sa*aChaos.x+ca*aChaos.z);',
      ' p=mix(c,p,k);',
      ' vec4 cl=uVP*(uM*vec4(p,1.0));',
      ' vec3 wn=normalize((uM*vec4(n,0.0)).xyz);',
      ' float li=clamp(dot(wn,normalize(vec3(-0.2,1.0,0.35))),0.0,1.0);',
      ' float rim=pow(1.0-abs(wn.z),2.5);float fa=wn.z*0.5+0.5;',
      ' vec2 d=cl.xy/cl.w-uMouse;d.x*=uAspect;',
      ' float m=smoothstep(uRep,0.0,length(d))*k;',
      ' cl.xy+=normalize(d+0.0001)*m*0.17*uRep*cl.w;',
      ' gl_Position=cl;',
      ' float tw=0.65+0.35*sin(uTime*1.7+aR.x*40.0);',
      ' vA=uAlpha*aR.w*tw*(0.10+0.9*pow(li,1.4)+0.55*rim)*(0.45+0.55*fa)*mix(0.55,1.0,k)+m*0.5*uAlpha;',
      ' vL=li;',
      ' gl_PointSize=max(1.0,uSize*aR.y*uPR*(1.0+m*1.5)/cl.w);',
      '}'].join('\n'),
    band: [
      'attribute vec4 aB;',
      'uniform mat4 uVP;uniform mat4 uM;uniform float uTime;uniform float uIntro;uniform float uSize;uniform float uPR;uniform float uAlpha;uniform vec2 uMouse;uniform float uAspect;uniform float uRep;',
      'varying float vA;varying float vL;',
      'void main(){',
      ' float th=aB.x+uTime*0.05*(0.5+aB.w);',
      ' float la=aB.y+0.16*sin(3.0*aB.x+uTime*0.55+aB.z*6.2831)+0.05*sin(5.0*aB.x-uTime*0.8);',
      ' vec3 n=vec3(cos(th)*cos(la),sin(la),sin(th)*cos(la));',
      ' float mo=1.0+0.075*sin(2.0*th+uTime*0.4)*cos(3.0*la-uTime*0.3)+0.03*sin(5.0*la+uTime*0.7);',
      ' float k=smoothstep(0.25,1.0,uIntro);',
      ' vec3 p=n*1.56*mo*mix(0.25,1.0,k);',
      ' vec4 cl=uVP*(uM*vec4(p,1.0));',
      ' vec3 wn=normalize((uM*vec4(n,0.0)).xyz);',
      ' float li=clamp(dot(wn,normalize(vec3(-0.2,1.0,0.35))),0.0,1.0);',
      ' float rim=pow(1.0-abs(wn.z),2.5);float fa=wn.z*0.5+0.5;',
      ' vec2 d=cl.xy/cl.w-uMouse;d.x*=uAspect;float m=smoothstep(uRep,0.0,length(d))*k;',
      ' cl.xy+=normalize(d+0.0001)*m*0.14*uRep*cl.w;gl_Position=cl;',
      ' vA=uAlpha*k*(0.14+0.86*pow(li,1.2)+0.6*rim)*(0.3+0.7*fa)*(0.6+0.4*aB.w)+m*0.4*uAlpha;vL=0.35+0.65*li;',
      ' gl_PointSize=max(1.0,uSize*(0.7+0.6*aB.w)*uPR/cl.w);',
      '}'].join('\n'),
    tail: [
      'attribute vec4 aT;',
      'uniform mat4 uVP;uniform mat4 uMT;uniform float uTime;uniform float uAlpha;uniform float uSize;uniform float uPR;uniform float uIntro;uniform vec3 uDir;',
      'varying float vA;varying float vL;',
      'void main(){',
      ' float t=fract(aT.x+uTime*0.045);',
      ' vec3 dir=normalize(uDir);vec3 sd=normalize(cross(dir,vec3(0.0,1.0,0.0)));vec3 up=cross(sd,dir);',
      ' float spr=t*t*2.4+0.22;',
      ' vec3 p=dir*(1.35+t*7.5)+sd*aT.y*spr+up*aT.z*spr*0.8;',
      ' p+=up*sin(t*6.0+aT.y*3.0+uTime*0.5)*0.45*t+sd*cos(t*5.0+aT.z*3.0+uTime*0.3)*0.35*t;',
      ' vec4 cl=uVP*(uMT*vec4(p,1.0));gl_Position=cl;',
      ' vA=uAlpha*uIntro*smoothstep(0.0,0.08,t)*pow(1.0-t,1.7);vL=1.0-t;',
      ' gl_PointSize=max(1.0,uSize*aT.w*uPR/cl.w);',
      '}'].join('\n'),
    node: [
      'attribute vec3 aPos;attribute vec2 aR;',
      'uniform mat4 uVP;uniform mat4 uM;uniform float uTime;uniform float uAlpha;uniform float uSize;uniform float uPR;',
      'varying float vA;varying float vL;',
      'void main(){vec4 cl=uVP*(uM*vec4(aPos,1.0));gl_Position=cl;',
      ' float tw=0.5+0.5*sin(uTime*2.0+aR.x*20.0);vA=uAlpha*(0.35+0.65*tw);vL=1.0;',
      ' gl_PointSize=max(1.0,uSize*aR.y*uPR/cl.w);}'].join('\n'),
    lattice: [
      'attribute vec3 aPos;attribute vec2 aE;',
      'uniform mat4 uVP;uniform mat4 uM;uniform float uAlpha;',
      'varying float vA;varying float vT;varying float vS;',
      'void main(){gl_Position=uVP*(uM*vec4(aPos,1.0));vA=uAlpha;vT=aE.x;vS=aE.y;}'].join('\n'),
    ring: [
      'attribute vec4 aR;',
      'uniform mat4 uVP;uniform mat4 uM;uniform mat4 uTilt;uniform float uTime;uniform float uRad;uniform float uSpeed;uniform float uHead;uniform float uAlpha;uniform float uIntro;uniform float uSize;uniform float uPR;',
      'varying float vA;varying float vL;',
      'void main(){',
      ' float a=aR.x+uTime*uSpeed*(0.92+0.16*aR.w);',
      ' float r=uRad*(0.4+0.6*uIntro)+aR.y;',
      ' vec4 cl=uVP*(uM*(uTilt*vec4(cos(a)*r,aR.z,sin(a)*r,1.0)));',
      ' gl_Position=cl;',
      ' float h=fract(a/6.2831853-uTime*uHead);float hh=uHead>0.0?h:1.0-h;',
      ' float st=pow(hh,14.0)*1.8+pow(hh,4.0)*0.35;',
      ' vA=uAlpha*uIntro*(0.09+st)*(0.55+0.45*aR.w);vL=clamp(st,0.0,1.0);',
      ' gl_PointSize=max(1.0,uSize*(0.5+0.8*aR.w)*uPR/cl.w);',
      '}'].join('\n'),
    stream: [
      'attribute vec3 aA;attribute vec3 aB;attribute vec3 aC;attribute vec2 aR;',
      'uniform mat4 uVP;uniform mat4 uM;uniform float uTime;uniform float uFlow;uniform float uAlpha;uniform float uSize;uniform float uPR;uniform float uIntro;',
      'varying float vA;varying float vL;',
      'void main(){',
      ' float t=fract(aR.x+uTime*uFlow);',
      ' vec3 p=mix(mix(aA,aB,t),mix(aB,aC,t),t);',
      ' vec4 cl=uVP*(uM*vec4(p,1.0));gl_Position=cl;',
      ' float fd=smoothstep(0.0,0.18,t)*smoothstep(1.0,0.94,t);',
      ' vA=uAlpha*uIntro*fd*(0.25+0.95*t*t);vL=t;',
      ' gl_PointSize=max(1.0,uSize*aR.y*(0.6+0.9*t)*uPR/cl.w);',
      '}'].join('\n'),
    shock: [
      'attribute float aA;',
      'uniform mat4 uVP;uniform mat4 uM;uniform mat4 uTilt;uniform float uW;uniform float uAlpha;uniform float uSize;uniform float uPR;',
      'varying float vA;varying float vL;',
      'void main(){float r=1.62*(1.05+uW*2.6);',
      ' vec4 cl=uVP*(uM*(uTilt*vec4(cos(aA)*r,0.0,sin(aA)*r,1.0)));gl_Position=cl;',
      ' vA=uAlpha*pow(1.0-uW,2.0)*step(0.001,uW);vL=1.0-uW;',
      ' gl_PointSize=max(1.0,uSize*uPR/cl.w);}'].join('\n'),
    dust: [
      'attribute vec3 aPos;attribute vec3 aR;',
      'uniform mat4 uVP;uniform float uTime;uniform float uScroll;uniform float uSpan;uniform float uAlpha;uniform float uSize;uniform float uPR;uniform vec2 uMW;uniform vec2 uMouse;uniform float uAspect;',
      'varying float vA;varying float vL;',
      'void main(){vec3 p=aPos;float dp=clamp((p.z+14.0)/16.0,0.0,1.0);',
      ' p.y=mod(p.y+uScroll*(0.2+0.8*dp)+uTime*0.02,uSpan)-uSpan*0.5;',
      ' p.xy+=uMW*(0.1+0.5*dp);',
      ' vec4 cl=uVP*vec4(p,1.0);vec2 d=cl.xy/cl.w-uMouse;d.x*=uAspect;',
      ' float m=smoothstep(0.4,0.0,length(d));gl_Position=cl;',
      ' float tw=0.5+0.5*sin(uTime*(0.5+aR.y)+aR.x*50.0);',
      ' vA=uAlpha*tw*(0.25+0.75*dp)*(1.0+m*2.0);vL=aR.z;',
      ' gl_PointSize=max(1.0,uSize*(0.4+aR.y)*uPR/cl.w);}'].join('\n'),
    cline: [
      'attribute vec3 aC;attribute vec3 aO;attribute vec3 aE;',
      'uniform mat4 uVP;uniform float uTime;uniform float uScroll;uniform float uSpan;uniform float uAlpha;uniform vec2 uMW;',
      'varying float vA;varying float vT;varying float vS;',
      'void main(){vec3 c=aC;float dp=clamp((c.z+12.0)/10.0,0.0,1.0);',
      ' c.y=mod(c.y+uScroll*(0.25+0.5*dp),uSpan)-uSpan*0.5;c.xy+=uMW*(0.15+0.35*dp);',
      ' gl_Position=uVP*vec4(c+aO,1.0);',
      ' float cy=0.5+0.5*sin(uTime*0.13+aE.z*6.2831);',
      ' vA=uAlpha*smoothstep(0.3,1.0,cy)*(0.4+0.6*dp);vT=aE.x;vS=aE.y;}'].join('\n'),
    cnode: [
      'attribute vec3 aC;attribute vec3 aO;attribute vec3 aR;',
      'uniform mat4 uVP;uniform float uTime;uniform float uScroll;uniform float uSpan;uniform float uAlpha;uniform vec2 uMW;uniform float uSize;uniform float uPR;',
      'varying float vA;varying float vL;',
      'void main(){vec3 c=aC;float dp=clamp((c.z+12.0)/10.0,0.0,1.0);',
      ' c.y=mod(c.y+uScroll*(0.25+0.5*dp),uSpan)-uSpan*0.5;c.xy+=uMW*(0.15+0.35*dp);',
      ' vec4 cl=uVP*vec4(c+aO,1.0);gl_Position=cl;',
      ' float cy=0.5+0.5*sin(uTime*0.13+aR.z*6.2831);',
      ' vA=uAlpha*smoothstep(0.3,1.0,cy)*(0.5+0.5*sin(uTime*1.6+aR.x*30.0));vL=0.8;',
      ' gl_PointSize=max(1.0,uSize*aR.y*uPR/cl.w);}'].join('\n'),
    floor: [
      'attribute vec3 aPos;',
      'uniform mat4 uVP;uniform mat4 uF;uniform float uAlpha;',
      'varying float vA;varying float vT;varying float vS;',
      'void main(){gl_Position=uVP*(uF*vec4(aPos,1.0));float r=length(aPos.xz);',
      ' vA=uAlpha*exp(-r*r/26.0)*(0.3+0.9*exp(-pow((r-2.3)*2.4,2.0)));vT=r/9.0;vS=0.0;}'].join('\n'),
    logo: [
      'attribute vec2 aQ;uniform mat4 uVP;uniform vec3 uCenter;uniform vec2 uHalf;varying vec2 vUv;',
      'void main(){vec4 c=uVP*vec4(uCenter,1.0);c.xy+=aQ*uHalf;gl_Position=c;vUv=aQ*0.5+0.5;}'].join('\n')
  };
  var FS = {
    bg: [
      'varying vec2 vUv;',
      'uniform vec2 uRes;uniform float uTime;uniform vec2 uCore;uniform float uCoreR;uniform float uGlow;uniform float uScroll;uniform vec2 uMouse;',
      'float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}',
      'float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.0-2.0*f);',
      ' return mix(mix(hash(i),hash(i+vec2(1.0,0.0)),u.x),mix(hash(i+vec2(0.0,1.0)),hash(i+vec2(1.0,1.0)),u.x),u.y);}',
      'void main(){vec2 uv=vUv;float asp=uRes.x/uRes.y;vec2 p=vec2(uv.x*asp,uv.y);',
      ' vec3 col=vec3(0.031,0.043,0.063);',
      ' vec2 q=p*1.4+vec2(uTime*0.008,-uScroll*0.06);',
      ' float n=noise(q)*0.55+noise(q*2.3+7.1)*0.3+noise(q*5.1-3.3)*0.15;',
      ' col+=vec3(0.063,0.114,0.188)*smoothstep(0.38,0.92,n)*0.95;',
      ' float y=1.0-uv.y;float ct=1.0-uCore.y;float dx=abs(uv.x-uCore.x)*asp;float w=0.03+y*0.3;',
      ' float cone=smoothstep(w,w*0.1,dx)*smoothstep(ct+0.08,0.0,y);',
      ' col+=vec3(0.83,0.66,0.25)*0.11*cone*uGlow*(0.8+0.2*sin(uTime*0.7));',
      ' vec2 dc=vec2((uv.x-uCore.x)*asp,uv.y-uCore.y);float r=length(dc);',
      ' float cr=min(uCoreR,0.17);',
      ' col+=vec3(0.83,0.62,0.22)*0.17*uGlow*exp(-r*r/(cr*cr*4.0));',
      ' col+=vec3(1.0,0.86,0.55)*0.07*uGlow*exp(-r/(cr*0.8));',
      ' vec2 dm=vec2((uv.x-(uMouse.x*0.5+0.5))*asp,uv.y-(uMouse.y*0.5+0.5));',
      ' col+=vec3(0.83,0.69,0.22)*0.035*exp(-dot(dm,dm)*9.0);',
      ' col*=1.0-0.5*smoothstep(0.45,1.3,length((uv-0.5)*vec2(asp,1.0)*0.9));',
      ' col+=(hash(uv*uRes+fract(uTime*7.0)*100.0)-0.5)*0.02;',
      ' gl_FragColor=vec4(col,1.0);}'].join('\n'),
    point: [
      'varying float vA;varying float vL;uniform vec3 uC1;uniform vec3 uC2;',
      'void main(){vec2 q=gl_PointCoord-0.5;float d=dot(q,q)*4.0;if(d>1.0)discard;',
      ' float a=exp(-d*3.5);gl_FragColor=vec4(mix(uC1,uC2,vL)*a*vA,1.0);}'].join('\n'),
    line: [
      'varying float vA;varying float vT;varying float vS;uniform float uTime;uniform vec3 uC1;uniform float uPulse;',
      'void main(){float ph=fract(uTime*0.32+vS);float pu=exp(-pow((vT-ph)*9.0,2.0))*uPulse;',
      ' gl_FragColor=vec4(uC1*vA*(1.0+pu*6.0),1.0);}'].join('\n'),
    logo: [
      'varying vec2 vUv;uniform sampler2D uTex;uniform float uTime;uniform float uAlpha;',
      'void main(){vec4 t=texture2D(uTex,vUv);float sc=0.8+0.2*sin(vUv.y*140.0-uTime*8.0);',
      ' float fl=0.9+0.1*sin(uTime*31.0)*sin(uTime*7.3);gl_FragColor=vec4(t.rgb*t.a*sc*fl*uAlpha,1.0);}'].join('\n')
  };

  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function gauss(r) { return (r() + r() + r() - 1.5) / 1.5; }

  function compile(type, src) {
    var s = gl.createShader(type); gl.shaderSource(s, HDR + src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { throw new Error(gl.getShaderInfoLog(s)); }
    return s;
  }
  function program(vs, fs) {
    var p = gl.createProgram();
    gl.attachShader(p, compile(gl.VERTEX_SHADER, vs)); gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return { p: p, u: {}, a: {} };
  }
  function geo(attrs, count, mode) {
    var g = { attrs: [], count: count, mode: mode };
    for (var name in attrs) {
      var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(attrs[name][1]), gl.STATIC_DRAW);
      g.attrs.push({ name: name, size: attrs[name][0], buf: b });
    }
    return g;
  }
  function draw(pr, g, uni, count) {
    gl.useProgram(pr.p);
    var used = [];
    for (var i = 0; i < g.attrs.length; i++) {
      var at = g.attrs[i];
      var loc = pr.a[at.name]; if (loc === undefined) loc = pr.a[at.name] = gl.getAttribLocation(pr.p, at.name);
      if (loc < 0) continue;
      gl.bindBuffer(gl.ARRAY_BUFFER, at.buf); gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, at.size, gl.FLOAT, false, 0, 0); used.push(loc);
    }
    for (var k in uni) {
      var ul = pr.u[k]; if (ul === undefined) ul = pr.u[k] = gl.getUniformLocation(pr.p, k);
      if (!ul) continue;
      var v = uni[k];
      if (k === 'uTex') gl.uniform1i(ul, v);
      else if (typeof v === 'number') gl.uniform1f(ul, v);
      else if (v.length === 16) gl.uniformMatrix4fv(ul, false, v);
      else if (v.length === 2) gl.uniform2fv(ul, v);
      else if (v.length === 3) gl.uniform3fv(ul, v);
      else if (v.length === 4) gl.uniform4fv(ul, v);
    }
    gl.drawArrays(g.mode, 0, count === undefined ? g.count : count);
    for (var j = 0; j < used.length; j++) gl.disableVertexAttribArray(used[j]);
  }

  /* ---- matrices (column-major) ---- */
  function ident() { return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); }
  function mul(a, b) { var o = new Float32Array(16); for (var i = 0; i < 4; i++) for (var j = 0; j < 4; j++) { var s = 0; for (var k = 0; k < 4; k++) s += a[k * 4 + j] * b[i * 4 + k]; o[i * 4 + j] = s; } return o; }
  function tr(x, y, z) { var m = ident(); m[12] = x; m[13] = y; m[14] = z; return m; }
  function sc(s) { var m = ident(); m[0] = m[5] = m[10] = s; return m; }
  function rx(a) { var c = Math.cos(a), s = Math.sin(a); return new Float32Array([1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]); }
  function ry(a) { var c = Math.cos(a), s = Math.sin(a); return new Float32Array([c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]); }
  function rz(a) { var c = Math.cos(a), s = Math.sin(a); return new Float32Array([c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]); }
  function persp(fy, asp, n, f) { var t = 1 / Math.tan(fy / 2), nf = 1 / (n - f); return new Float32Array([t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) * nf, -1, 0, 0, 2 * f * n * nf, 0]); }

  var RINGS = [
    { rad: 2.25, tilt: mul(rz(0.42), rx(1.18)), speed: 0.22, head: 0.16, alpha: 1.0, size: 15, jit: 0.05 },
    { rad: 2.75, tilt: mul(rz(-0.55), rx(1.32)), speed: -0.15, head: -0.11, alpha: 0.62, size: 13, jit: 0.035 },
    { rad: 3.25, tilt: mul(rz(0.12), rx(0.9)), speed: 0.09, head: 0.07, alpha: 0.38, size: 12, jit: 0.03 }
  ];
  var SPAN = 26;

  function build() {
    var r = rng(20261214);
    /* shell */
    var N = counts.shell, pos = [], chaos = [], ar = [], order = [], i;
    for (i = 0; i < N; i++) order.push(i);
    for (i = N - 1; i > 0; i--) { var j = Math.floor(r() * (i + 1)); var tmp = order[i]; order[i] = order[j]; order[j] = tmp; }
    for (var oi = 0; oi < N; oi++) {
      i = order[oi];
      var y = 1 - 2 * (i + 0.5) / N, rr = Math.sqrt(1 - y * y), th = i * 2.399963229728653;
      var dx = Math.cos(th) * rr + gauss(r) * 0.012, dy = y + gauss(r) * 0.012, dz = Math.sin(th) * rr + gauss(r) * 0.012;
      var l = Math.sqrt(dx * dx + dy * dy + dz * dz); dx /= l; dy /= l; dz /= l;
      var interior = r() < 0.08, rad = interior ? R * Math.pow(r(), 0.45) * 0.92 : R * (1 + (r() < 0.12 ? r() * 0.2 : (r() - 0.5) * 0.03));
      pos.push(dx * rad, dy * rad, dz * rad);
      var cdx = gauss(r), cdy = gauss(r) * 0.6, cdz = gauss(r), cl = Math.sqrt(cdx * cdx + cdy * cdy + cdz * cdz) + 1e-3, cr = 4 + r() * 8;
      chaos.push(cdx / cl * cr, cdy / cl * cr * 0.6, cdz / cl * cr - 1.5);
      ar.push(r(), 0.55 + Math.pow(r(), 2) * 1.5, r(), interior ? 0.35 : 0.55 + r() * 0.45);
    }
    B.shell = geo({ aPos: [3, pos], aChaos: [3, chaos], aR: [4, ar] }, N, gl.POINTS);

    /* neural lattice */
    var M = counts.lattice, nodes = [], np = [], nr = [];
    while (nodes.length < M) {
      var x = r() * 2 - 1, yy = r() * 2 - 1, z = r() * 2 - 1;
      if (x * x + yy * yy + z * z > 1) continue;
      var s = R * 0.93; nodes.push([x * s, yy * s, z * s]);
    }
    nodes.forEach(function (n) { np.push(n[0], n[1], n[2]); nr.push(r(), 0.8 + r() * 1.4); });
    B.nodes = geo({ aPos: [3, np], aR: [2, nr] }, M, gl.POINTS);
    var lp = [], le = [], seen = {};
    for (i = 0; i < M; i++) {
      var ds = [];
      for (var jj = 0; jj < M; jj++) if (jj !== i) {
        var ex = nodes[i][0] - nodes[jj][0], ey = nodes[i][1] - nodes[jj][1], ez = nodes[i][2] - nodes[jj][2];
        ds.push([ex * ex + ey * ey + ez * ez, jj]);
      }
      ds.sort(function (a, b) { return a[0] - b[0]; });
      for (var q = 0; q < 3; q++) {
        var jn = ds[q][1], key = i < jn ? i + '_' + jn : jn + '_' + i;
        if (seen[key]) continue; seen[key] = 1;
        var sd = r();
        lp.push(nodes[i][0], nodes[i][1], nodes[i][2], nodes[jn][0], nodes[jn][1], nodes[jn][2]);
        le.push(0, sd, 1, sd);
      }
    }
    B.lattice = geo({ aPos: [3, lp], aE: [2, le] }, lp.length / 3, gl.LINES);

    /* orbital rings */
    B.rings = RINGS.map(function (cfg) {
      var a = [];
      for (var k = 0; k < counts.ring; k++) a.push(r() * Math.PI * 2, gauss(r) * cfg.jit, gauss(r) * cfg.jit * 0.5, r());
      return geo({ aR: [4, a] }, counts.ring, gl.POINTS);
    });

    /* energy streams: inquiries flowing into the core */
    var A = [], Bb = [], C = [], SR = [], PA = [], PB = [], PC = [], PR = [];
    for (var sI = 0; sI < counts.streams; sI++) {
      var ang = (sI / counts.streams) * Math.PI * 2 + r() * 0.5;
      var el = (r() - 0.5) * 1.1;
      var dir = [Math.cos(ang) * Math.cos(el), Math.sin(el) * 0.8, Math.sin(ang) * Math.cos(el) * 0.6 - 0.25];
      var far = 7 + r() * 3;
      var p0 = [dir[0] * far, dir[1] * far, dir[2] * far];
      var e2 = [dir[0] + gauss(r) * 0.3, dir[1] + gauss(r) * 0.3, dir[2] + gauss(r) * 0.3];
      var el2 = Math.sqrt(e2[0] * e2[0] + e2[1] * e2[1] + e2[2] * e2[2]);
      var p2 = [e2[0] / el2 * R * 1.02, e2[1] / el2 * R * 1.02, e2[2] / el2 * R * 1.02];
      var mid = [(p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2, (p0[2] + p2[2]) / 2];
      var p1 = [mid[0] + gauss(r) * 2.2, mid[1] + (r() - 0.5) * 3.2, mid[2] + gauss(r) * 1.5];
      for (var pp = 0; pp < counts.sp; pp++) {
        A.push(p0[0], p0[1], p0[2]); Bb.push(p1[0], p1[1], p1[2]); C.push(p2[0], p2[1], p2[2]);
        SR.push(pp / counts.sp + r() * 0.012, 0.7 + r() * 0.9);
      }
      for (var qq = 0; qq < counts.path; qq++) {
        PA.push(p0[0], p0[1], p0[2]); PB.push(p1[0], p1[1], p1[2]); PC.push(p2[0], p2[1], p2[2]);
        PR.push(qq / counts.path, 0.55);
      }
    }
    B.streams = geo({ aA: [3, A], aB: [3, Bb], aC: [3, C], aR: [2, SR] }, A.length / 3, gl.POINTS);
    B.paths = geo({ aA: [3, PA], aB: [3, PB], aC: [3, PC], aR: [2, PR] }, PA.length / 3, gl.POINTS);

    /* flowing contour bands (the living surface) */
    var bb = [];
    for (var bi = 0; bi < counts.bands; bi++) {
      var lat0 = -1.32 + 2.64 * (bi + 0.5) / counts.bands, ph0 = r();
      for (var bp = 0; bp < counts.bandPts; bp++) bb.push(bp / counts.bandPts * Math.PI * 2 + r() * 0.01, lat0, ph0, r());
    }
    B.bands = geo({ aB: [4, bb] }, bb.length / 4, gl.POINTS);
    /* the trail: ordered knowledge leaving the core */
    var tl = [];
    for (i = 0; i < counts.tail; i++) tl.push(r(), gauss(r), gauss(r), 0.5 + Math.pow(r(), 2) * 1.6);
    B.tail = geo({ aT: [4, tl] }, counts.tail, gl.POINTS);

    /* shockwave ring */
    var sa = []; for (i = 0; i < 420; i++) sa.push(i / 420 * Math.PI * 2);
    B.shock = geo({ aA: [1, sa] }, 420, gl.POINTS);

    /* dust */
    var dp = [], dr = [];
    for (i = 0; i < counts.dust; i++) {
      dp.push((r() - 0.5) * 34, (r() - 0.5) * SPAN, -14 + r() * 15.5);
      dr.push(r(), Math.pow(r(), 3) * 1.6, r() < 0.18 ? 0.0 : 0.55 + r() * 0.45);
    }
    B.dust = geo({ aPos: [3, dp], aR: [3, dr] }, counts.dust, gl.POINTS);

    /* background constellations (neural nets that come and go) */
    var cc = [], co = [], ce = [], nc = [], no = [], nrr = [];
    for (var c = 0; c < counts.clusters; c++) {
      var cen = [(r() - 0.5) * 22, (r() - 0.5) * SPAN, -10 + r() * 6], ph = r();
      var k2 = 6 + Math.floor(r() * 6), pts = [];
      for (i = 0; i < k2; i++) pts.push([gauss(r) * 1.6, gauss(r) * 1.1, gauss(r) * 0.5]);
      pts.forEach(function (p) { nc.push(cen[0], cen[1], cen[2]); no.push(p[0], p[1], p[2]); nrr.push(r(), 0.9 + r() * 1.3, ph); });
      for (i = 0; i < k2; i++) {
        var best = [];
        for (var j2 = 0; j2 < k2; j2++) if (j2 !== i) {
          var ax = pts[i][0] - pts[j2][0], ay = pts[i][1] - pts[j2][1], az = pts[i][2] - pts[j2][2];
          best.push([ax * ax + ay * ay + az * az, j2]);
        }
        best.sort(function (a, b) { return a[0] - b[0]; });
        for (var b2 = 0; b2 < 2; b2++) {
          var t2 = pts[best[b2][1]], sd2 = r();
          cc.push(cen[0], cen[1], cen[2], cen[0], cen[1], cen[2]);
          co.push(pts[i][0], pts[i][1], pts[i][2], t2[0], t2[1], t2[2]);
          ce.push(0, sd2, ph, 1, sd2, ph);
        }
      }
    }
    B.clines = geo({ aC: [3, cc], aO: [3, co], aE: [3, ce] }, cc.length / 3, gl.LINES);
    B.cnodes = geo({ aC: [3, nc], aO: [3, no], aR: [3, nrr] }, nc.length / 3, gl.POINTS);

    /* floor grid + pedestal circles */
    var fl = [], g;
    for (g = -9; g <= 9.01; g += 0.6) { fl.push(g, 0, -9, g, 0, 3); fl.push(-9, 0, g * 0.66 - 3, 9, 0, g * 0.66 - 3); }
    [1.7, 2.3, 2.38, 3.4].forEach(function (cr2) {
      for (var a2 = 0; a2 < 96; a2++) {
        var u0 = a2 / 96 * Math.PI * 2, u1 = (a2 + 1) / 96 * Math.PI * 2;
        fl.push(Math.cos(u0) * cr2, 0, Math.sin(u0) * cr2, Math.cos(u1) * cr2, 0, Math.sin(u1) * cr2);
      }
    });
    B.floor = geo({ aPos: [3, fl] }, fl.length / 3, gl.LINES);

    B.logo = geo({ aQ: [2, [-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]] }, 6, gl.TRIANGLES);
    B.bg = geo({ aP: [2, [-1, -1, 3, -1, -1, 3]] }, 3, gl.TRIANGLES);
    B.logoTex = logoTexture();
  }

  function logoTexture() {
    var c = document.createElement('canvas'); c.width = c.height = 256;
    var x = c.getContext('2d'); x.translate(0, 0); x.scale(4, 4);
    x.lineCap = 'round';
    var path = function () { x.beginPath(); x.moveTo(10, 9); x.lineTo(10, 55); x.moveTo(22, 9); x.lineTo(22, 55); x.moveTo(10, 9); x.lineTo(42, 55); x.moveTo(22, 9); x.lineTo(54, 55); x.moveTo(42, 9); x.lineTo(42, 55); x.moveTo(54, 9); x.lineTo(54, 55); };
    x.shadowColor = 'rgba(212,175,55,0.9)'; x.shadowBlur = 4; x.strokeStyle = 'rgba(212,175,55,0.75)'; x.lineWidth = 2.8; path(); x.stroke();
    x.shadowBlur = 2; x.strokeStyle = '#fff3cf'; x.lineWidth = 1.6; path(); x.stroke();
    x.fillStyle = '#fffaf0'; x.shadowBlur = 5; x.shadowColor = 'rgba(241,228,187,1)';
    [[10, 9], [22, 9], [42, 55], [54, 55]].forEach(function (d) { x.beginPath(); x.arc(d[0], d[1], 2.6, 0, Math.PI * 2); x.fill(); });
    var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }

  function resizeGL() {
    if (!gl) return;
    var cap = [1.25, 1.5, 1.75][tier];
    dpr = Math.min(window.devicePixelRatio || 1, perf.lowRes ? 1 : cap);
    W = canvas.clientWidth || innerWidth; H = canvas.clientHeight || innerHeight;
    canvas.width = Math.max(1, Math.round(W * dpr)); canvas.height = Math.max(1, Math.round(H * dpr));
    gl.viewport(0, 0, canvas.width, canvas.height);
    requestDraw();
  }

  function startGL() {
    if (!canvas || slowNet) return;
    try {
      gl = canvas.getContext('webgl', { alpha: false, antialias: false, depth: false, stencil: false, premultipliedAlpha: false, powerPreference: 'high-performance' }) ||
           canvas.getContext('experimental-webgl', { alpha: false, antialias: false, depth: false });
    } catch (e) { gl = null; }
    if (!gl) { root.classList.add('no-gl'); return; }
    try {
      P.bg = program(VS.bg, FS.bg);
      P.shell = program(VS.shell, FS.point);
      P.node = program(VS.node, FS.point);
      P.band = program(VS.band, FS.point);
      P.tail = program(VS.tail, FS.point);
      P.lattice = program(VS.lattice, FS.line);
      P.ring = program(VS.ring, FS.point);
      P.stream = program(VS.stream, FS.point);
      P.shock = program(VS.shock, FS.point);
      P.dust = program(VS.dust, FS.point);
      P.cline = program(VS.cline, FS.line);
      P.cnode = program(VS.cnode, FS.point);
      P.floor = program(VS.floor, FS.line);
      P.logo = program(VS.logo, FS.logo);
      build();
    } catch (err) {
      gl = null; root.classList.add('no-gl');
      if (window.console && console.warn) console.warn('[nasaqvia] WebGL disabled:', err && err.message);
      return;
    }
    canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); gl = null; root.classList.remove('gl-on'); root.classList.add('no-gl'); }, false);
    glT0 = now() / 1000;
    resizeGL();
    requestDraw();
  }

  function requestDraw() { if (!raf) raf = requestAnimationFrame(frame); }

  function frame(ts) {
    raf = 0;
    var tNow = now() / 1000, dt = Math.min(0.05, Math.max(0.001, tNow - lastFrame / 1000));
    lastFrame = tNow * 1000;
    sy = scrollY;
    updateDom();

    /* smooth pointer */
    var km = 1 - Math.exp(-dt * 7);
    mouse.x += (mouse.tx - mouse.x) * km; mouse.y += (mouse.ty - mouse.y) * km;
    mouse.nx = mouse.x / vw * 2 - 1; mouse.ny = -(mouse.y / vh * 2 - 1);
    if (glowEl && fine && !reduce) glowEl.style.transform = 'translate3d(' + mouse.x.toFixed(1) + 'px,' + mouse.y.toFixed(1) + 'px,0)';

    if (gl) {
      if (tier === 0 && !reduce && (perf.frame++ & 1)) { requestDraw(); return; }
      render(tNow, dt);
      if (!root.classList.contains('gl-on')) root.classList.add('gl-on');
      if (!perf.done && tNow - glT0 > 3.2 && !reduce) {
        perf.sum += dt; perf.n++;
        if (perf.n >= 90) {
          var avg = perf.sum / perf.n;
          if (avg > 0.026 && !perf.lowRes && dpr > 1) { perf.lowRes = true; resizeGL(); perf.n = 0; perf.sum = 0; }
          else { if (avg > 0.03) shellDraw = Math.floor(counts.shell * 0.5); perf.done = true; }
        }
      }
    }
    if (!reduce && running) requestDraw();
  }

  function render(tNow, dt) {
    var t = reduce ? 14.0 : tNow - glT0 + 6.0;
    var intro = reduce ? 1 : clamp((tNow - glT0 - 0.15) / 2.6, 0, 1);
    var tg = coreTarget() || { x: W / 2, y: H * 0.4, s: Math.min(W, H) * 0.4, g: 1, r: 1, f: 0, tr: 0 };
    if (!st || reduce) st = { x: tg.x, y: tg.y, s: tg.s, g: tg.g, r: tg.r, f: tg.f, tr: tg.tr };
    else {
      var k = 1 - Math.exp(-dt * 6);
      for (var key in tg) st[key] += (tg[key] - st[key]) * k;
    }
    var kpx = 2 * HALFH / H, asp = W / H;
    var cx = (st.x - W / 2) * kpx, cy = -(st.y - H / 2) * kpx;
    var dive = clamp(st.tr, 0, 1);
    var s = Math.max(0.05, (st.s / 2) * kpx / R) * (1 - 0.3 * dive);
    var spx = st.s * (1 - 0.3 * dive);
    var sizeF = clamp(Math.sqrt(spx / 480), 0.3, 1.3), small = clamp(spx / 340, 0.42, 1);
    var rep = clamp(spx / H * 0.9, 0.06, 0.34);

    var V = tr(0, 0, -CAMZ), Pm = persp(FOV, asp, 0.1, 60), VP = mul(Pm, V);
    var v = (sy - lastGLsy) / Math.max(dt, 0.001); lastGLsy = sy;
    scrollVel += (clamp(v, -4000, 4000) - scrollVel) * (1 - Math.exp(-dt * 4));
    spin += dt * (0.08 + Math.min(1.6, Math.abs(scrollVel) * 0.0009)) * (reduce ? 0 : 1);
    var yaw = (reduce ? 0.6 : spin) + mouse.nx * 0.45, tilt = 0.18 - mouse.ny * 0.22 + clamp(scrollVel * 0.00012, -0.25, 0.25);
    var M = mul(tr(cx, cy, 0), mul(sc(s), mul(rx(tilt), ry(yaw))));
    var mN = mouseOn ? [mouse.nx, mouse.ny] : [9, 9], mW = [mouse.nx * 0.35, mouse.ny * 0.25];
    var scrollW = sy * kpx;

    gl.disable(gl.BLEND);
    draw(P.bg, B.bg, { uRes: [W, H], uTime: t, uCore: [st.x / W, 1 - st.y / H], uCoreR: Math.max(0.02, spx / 2 / H), uGlow: st.g * (0.35 + 0.65 * intro), uScroll: scrollW * 0.05, uMouse: mN });
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);

    /* background world */
    draw(P.cline, B.clines, { uVP: VP, uTime: t, uScroll: scrollW, uSpan: SPAN, uAlpha: 0.16, uMW: mW, uC1: GOLD, uPulse: 1.0 });
    draw(P.cnode, B.cnodes, { uVP: VP, uTime: t, uScroll: scrollW, uSpan: SPAN, uAlpha: 0.5, uMW: mW, uSize: 30, uPR: dpr, uC1: GOLD, uC2: PLAT });
    draw(P.dust, B.dust, { uVP: VP, uTime: t, uScroll: scrollW, uSpan: SPAN, uAlpha: 0.34, uSize: 20, uPR: dpr, uMW: mW, uMouse: mN, uAspect: asp, uC1: [0.55, 0.65, 0.85], uC2: PLAT });

    /* floor under the core */
    if (st.f > 0.02) {
      var F = mul(tr(cx, cy - s * R * 1.75, 0), mul(sc(s), ry(t * 0.02)));
      draw(P.floor, B.floor, { uVP: VP, uF: F, uAlpha: 0.26 * st.f * intro, uTime: t * 0.6, uC1: GOLD, uPulse: 0.8 });
    }

    var g = st.g * (1 - 0.5 * dive);
    /* energy streams */
    draw(P.stream, B.paths, { uVP: VP, uM: M, uTime: t, uFlow: 0, uAlpha: 0.1 * g, uSize: 18 * sizeF, uPR: dpr, uIntro: intro, uC1: GOLD, uC2: PLAT });
    draw(P.stream, B.streams, { uVP: VP, uM: M, uTime: t, uFlow: 0.11, uAlpha: 0.75 * g, uSize: 26 * sizeF, uPR: dpr, uIntro: intro, uC1: GOLD, uC2: WGOLD });

    /* orbits */
    for (var i = 0; i < RINGS.length; i++) {
      var rc = RINGS[i];
      draw(P.ring, B.rings[i], { uVP: VP, uM: M, uTilt: rc.tilt, uTime: t, uRad: rc.rad, uSpeed: rc.speed, uHead: rc.head, uAlpha: rc.alpha * st.r * g, uIntro: intro, uSize: rc.size * sizeF, uPR: dpr, uC1: GOLD, uC2: WGOLD });
    }
    /* shockwaves: one breathing, one on click */
    var w1 = (t % 6.5) / 6.5;
    draw(P.shock, B.shock, { uVP: VP, uM: M, uTilt: RINGS[0].tilt, uW: w1, uAlpha: 0.55 * g * intro, uSize: 16 * sizeF, uPR: dpr, uC1: GOLD, uC2: WGOLD });
    var w2 = clamp((tNow - clickT) / 1.6, 0, 1);
    if (w2 > 0 && w2 < 1) draw(P.shock, B.shock, { uVP: VP, uM: M, uTilt: RINGS[1].tilt, uW: w2, uAlpha: 0.9 * g, uSize: 20 * sizeF, uPR: dpr, uC1: GOLD, uC2: WGOLD });

    /* neural lattice inside the core */
    var li = smooth(0.45, 1.0, intro);
    draw(P.lattice, B.lattice, { uVP: VP, uM: M, uAlpha: 0.11 * g * li, uTime: t, uC1: GOLD, uPulse: 1.0 });
    draw(P.node, B.nodes, { uVP: VP, uM: M, uTime: t, uAlpha: 0.7 * g * li, uSize: 26 * sizeF, uPR: dpr, uC1: GOLD, uC2: WGOLD });

    /* the trail */
    var MT = mul(tr(cx, cy, 0), sc(s));
    draw(P.tail, B.tail, { uVP: VP, uMT: MT, uTime: t, uAlpha: 0.55 * g * dens, uSize: 20 * sizeF, uPR: dpr, uIntro: intro, uDir: [root.dir === 'rtl' ? 1 : -1, -0.32, -0.25], uC1: GOLD, uC2: PLAT });
    /* the particle shell + flowing contour bands */
    draw(P.shell, B.shell, { uVP: VP, uM: M, uTime: t, uIntro: intro, uSize: 24 * sizeF, uPR: dpr, uAlpha: 1.05 * dens * small * (0.55 + 0.45 * g), uMouse: mN, uRep: rep, uAspect: asp, uC1: GOLD, uC2: WGOLD }, shellDraw);
    draw(P.band, B.bands, { uVP: VP, uM: M, uTime: t, uIntro: intro, uSize: 21 * sizeF, uPR: dpr, uAlpha: 0.95 * dens * small * (0.55 + 0.45 * g), uMouse: mN, uRep: rep, uAspect: asp, uC1: GOLD, uC2: WGOLD });

    /* the logo hologram */
    var lh = s * 0.44, la = smooth(0.7, 1.0, intro) * (0.45 + 0.4 * g);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, B.logoTex);
    draw(P.logo, B.logo, { uVP: VP, uCenter: [cx, cy, 0], uHalf: [lh / (TANH * asp), lh / TANH], uTex: 0, uTime: t, uAlpha: la * 0.95 });
  }

  function boot() {
    if (reduce) { startGL(); return; }
    var go = function () { startGL(); };
    if ('requestIdleCallback' in window) requestIdleCallback(go, { timeout: 900 }); else setTimeout(go, 200);
  }
  if (document.readyState === 'complete') boot(); else addEventListener('load', boot);
  document.addEventListener('visibilitychange', function () {
    running = !document.hidden;
    if (running) { lastFrame = now(); requestDraw(); }
  });
  requestDraw();
})();
