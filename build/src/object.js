/*!
 * NASAQVIA — the engineered N (visual layer only; no data, no network).
 * The Nasaqvia mark built as a physical assembly: titanium posts, black-glass
 * diagonals and machined gold connectors on a black-glass plinth with a mirror top.
 * It assembles once, then a lazaward signal traces the N and each connector answers.
 *
 * Host element: <div data-nqv-object>. Classes/attributes this script sets on it:
 *   .gl-ready              WebGL is drawing
 *   .no-webgl              WebGL unavailable or its context was lost → CSS shows the still image
 *   data-nqv-quality=low   frames were slow, so resolution was lowered and the mirror pass dropped
 */
import {
  WebGLRenderer, Scene, PerspectiveCamera, Group, Mesh, Color,
  MeshPhysicalMaterial, MeshBasicMaterial,
  CylinderGeometry, PlaneGeometry, BoxGeometry,
  PMREMGenerator, DirectionalLight, ACESFilmicToneMapping,
  SRGBColorSpace, Vector2, Vector3
} from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { Reflector } from 'three/addons/objects/Reflector.js';

const GOLD = 0xc5a66b, TITANIUM = 0x767d85, OBSIDIAN = 0x07090c;

/* the mark, in units: posts at the logo's x positions, height 2 (y -1..1) */
const POSTS = [-0.957, -0.435, 0.435, 0.957];
const NODES = [[-0.957, 1], [-0.435, 1], [0.435, -1], [0.957, -1]];
const DIAG_LEN = Math.hypot(1.392, 2), DIAG_ROT = Math.asin(1.392 / DIAG_LEN);

const ease3 = (u) => 1 - Math.pow(1 - u, 3);
const easeBack = (u) => { const c = 1.5; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); };
const clamp01 = (u) => Math.min(1, Math.max(0, u));

function materials() {
  return {
    ti: new MeshPhysicalMaterial({ color: TITANIUM, metalness: 1, roughness: 0.27, clearcoat: 0.35, clearcoatRoughness: 0.2, envMapIntensity: 0.9 }),
    glass: new MeshPhysicalMaterial({ color: OBSIDIAN, metalness: 0, roughness: 0.04, clearcoat: 1, clearcoatRoughness: 0.02, ior: 1.5, reflectivity: 0.3, specularIntensity: 0.45, envMapIntensity: 0.22 }),
    gold: new MeshPhysicalMaterial({ color: GOLD, metalness: 1, roughness: 0.22, clearcoat: 0.2 }),
    graphite: new MeshPhysicalMaterial({ color: 0x2c3036, metalness: 1, roughness: 0.38, envMapIntensity: 0.8 })
  };
}

/* a straight conduit made of a thin box, from a to b on a plane */
function trace(a, b, w, h, mat) {
  const d = new Vector3().subVectors(b, a), len = d.length();
  const m = new Mesh(new BoxGeometry(len, h, w), mat);
  m.position.copy(a).addScaledVector(d, 0.5);
  m.rotation.y = -Math.atan2(d.z, d.x);
  return m;
}

function build(scene, M) {
  const root = new Group();
  const mark = new Group(); mark.position.y = 0.06; root.add(mark);
  const posts = POSTS.map((x) => {
    const m = new Mesh(new RoundedBoxGeometry(0.13, 2.0, 0.26, 3, 0.03), M.ti);
    m.position.set(x, 0, 0); mark.add(m);
    const collar = new Mesh(new RoundedBoxGeometry(0.19, 0.05, 0.32, 2, 0.012), M.graphite);
    collar.position.set(x, -0.985, 0); mark.add(collar);
    return { m, collar };
  });
  const diags = [-0.261, 0.261].map((cx) => {
    const m = new Mesh(new RoundedBoxGeometry(0.12, DIAG_LEN, 0.19, 3, 0.03), M.glass);
    m.position.set(cx, 0, 0); m.rotation.z = DIAG_ROT; mark.add(m); return m;
  });
  const nodes = NODES.map(([x, y]) => {
    const mat = M.gold.clone(); mat.emissive = new Color(0xf2e4c2); mat.emissiveIntensity = 0;
    const g = new Group(); g.position.set(x, y, 0);
    const c = new Mesh(new CylinderGeometry(0.105, 0.105, 0.36, 48), mat); c.rotation.x = Math.PI / 2; g.add(c);
    const cap = new Mesh(new CylinderGeometry(0.055, 0.055, 0.372, 32), M.glass); cap.rotation.x = Math.PI / 2; g.add(cap);
    mark.add(g); return { g, mat, x, y };
  });

  const plinth = new Mesh(new RoundedBoxGeometry(3.1, 0.16, 1.36, 4, 0.04), M.glass);
  plinth.position.y = -1.03; root.add(plinth);
  const base = new Mesh(new RoundedBoxGeometry(3.34, 0.05, 1.6, 4, 0.02), M.ti);
  base.position.y = -1.14; root.add(base);
  /* a measured edge: fine gold ticks along the plinth's front face */
  for (let i = 0; i <= 40; i++) {
    const major = i % 10 === 0;
    const t = new Mesh(new BoxGeometry(0.006, major ? 0.07 : 0.035, 0.004), M.gold);
    t.position.set(-1.4 + i * 0.07, -1.03 + (major ? 0 : 0.0175), 0.681); root.add(t);
  }
  /* the system bus on the plinth top */
  const y = -0.945, traces = new Group(); root.add(traces);
  POSTS.forEach((x) => traces.add(trace(new Vector3(x, y, 0.16), new Vector3(x, y, 0.5), 0.016, 0.006, M.gold)));
  traces.add(trace(new Vector3(-1.38, y, 0.5), new Vector3(1.38, y, 0.5), 0.016, 0.006, M.gold));
  [[-1.38, 0.5, -1.38, -0.5], [1.38, 0.5, 1.38, -0.5]].forEach(([x1, z1, x2, z2]) => {
    traces.add(trace(new Vector3(x1, y, z1), new Vector3(x2, y, z2), 0.016, 0.006, M.gold));
  });
  const pulses = [];
  const lazPulse = new MeshBasicMaterial({ color: 0x8c9dff });
  for (let i = 0; i < 5; i++) {
    const p = new Mesh(new BoxGeometry(0.09, 0.01, 0.026), lazPulse);
    traces.add(p); pulses.push({ m: p, o: i / 5 });
  }

  /* signals tracing the N: up a post, down the glass diagonal, up the next post */
  const sigMat = () => new MeshBasicMaterial({ color: 0x9fb0ff, transparent: true, opacity: 0 });
  const routes = [[[-0.957, -1], [-0.957, 1], [0.435, -1], [0.435, 1]], [[-0.435, -1], [-0.435, 1], [0.957, -1], [0.957, 1]]].map((pts, k) => {
    const segs = []; let len = 0;
    for (let i = 0; i < 3; i++) {
      const [ax, ay] = pts[i], [bx, by] = pts[i + 1], l = Math.hypot(bx - ax, by - ay);
      segs.push({ ax, ay, bx, by, l, s: len, z: i === 1 ? 0.102 : 0.137 }); len += l;
    }
    const m = new Mesh(new BoxGeometry(0.03, 0.28, 0.012), sigMat()); mark.add(m);
    return { segs, len, m, delay: k * 1.35, hits: k === 0 ? [0, 2] : [1, 3] };
  });

  /* the mirror top of the plinth */
  const mirror = new Reflector(new PlaneGeometry(3.04, 1.3), { color: 0x343434, clipBias: 0.003, textureWidth: 512, textureHeight: 512, multisample: 4 });
  mirror.rotation.x = -Math.PI / 2; mirror.position.y = -0.9495; root.add(mirror);

  scene.add(root);
  const INTRO = 2.5;
  function intro(t) {
    posts.forEach(({ m, collar }, i) => {
      const u = ease3(clamp01((t - 0.15 - i * 0.09) / 0.85));
      m.scale.y = Math.max(0.001, u); m.position.y = -1 + u;
      collar.scale.setScalar(Math.max(0.001, ease3(clamp01((t - i * 0.09) / 0.4))));
    });
    diags.forEach((m, j) => { m.scale.y = Math.max(0.001, ease3(clamp01((t - 0.8 - j * 0.14) / 0.8))); });
    nodes.forEach(({ g }, k) => {
      const u = clamp01((t - 1.35 - k * 0.09) / 0.6);
      g.scale.setScalar(Math.max(0.001, easeBack(u))); g.position.z = 0.4 * (1 - ease3(u));
    });
    traces.visible = t > 1.8;
  }
  return {
    root, mirror, INTRO, intro,
    tick(t, live) {
      pulses.forEach(({ m, o }) => { const u = (t * 0.09 + o) % 1; m.position.set(-1.38 + u * 2.76, y + 0.004, 0.5); });
      const glow = [0, 0, 0, 0];
      routes.forEach((r) => {
        const cyc = 5.6, run = 2.6, tt = live ? (t + cyc - r.delay) % cyc : -1;
        if (tt < 0 || tt > run) { r.m.material.opacity = 0; return; }
        const d = ease3(tt / run) * 0.15 + (tt / run) * 0.85, at = d * r.len;
        const sg = r.segs.find((q) => at <= q.s + q.l) || r.segs[2];
        const f = (at - sg.s) / sg.l;
        r.m.position.set(sg.ax + (sg.bx - sg.ax) * f, sg.ay + (sg.by - sg.ay) * f, sg.z);
        r.m.rotation.z = Math.atan2(sg.by - sg.ay, sg.bx - sg.ax) - Math.PI / 2;
        r.m.material.opacity = Math.min(1, tt / 0.25, (run - tt) / 0.35);
        r.hits.forEach((n) => {
          const nd = nodes[n], dd = Math.hypot(r.m.position.x - nd.x, r.m.position.y - nd.y);
          glow[n] = Math.max(glow[n], clamp01(1 - dd / 0.5));
        });
      });
      nodes.forEach((nd, i) => { nd.mat.emissiveIntensity += (glow[i] * 0.2 - nd.mat.emissiveIntensity) * 0.2; });
    }
  };
}

export function mount(el) {
  const mq = (q) => !!(window.matchMedia && matchMedia(q).matches);
  const reduce = mq('(prefers-reduced-motion: reduce)');
  const fallback = () => { el.classList.remove('gl-ready'); el.classList.add('no-webgl'); };
  let renderer;
  try {
    renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'default' });
  } catch (e) { fallback(); return null; }
  if (!renderer.getContext()) { fallback(); return null; }
  const coarse = mq('(pointer: coarse)');
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, coarse ? 1.25 : 1.5));
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const canvas = renderer.domElement;
  canvas.setAttribute('aria-hidden', 'true');
  el.appendChild(canvas);

  const scene = new Scene();
  const pmrem = new PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.95;
  const key = new DirectionalLight(0xffffff, 2.2); key.position.set(-3, 5, 4); scene.add(key);
  const rim = new DirectionalLight(0xe8d9b5, 1.4); rim.position.set(4, 2, -3); scene.add(rim);
  const back = new DirectionalLight(0x4f6bff, 2.4); back.position.set(-4, 1.8, -3.5); scene.add(back); /* lazaward rim from the night side */
  const top = new DirectionalLight(0xffffff, 0.55); top.position.set(0, 6, 1); scene.add(top);

  const obj = build(scene, materials());
  const camera = new PerspectiveCamera(26, 1, 0.1, 50);
  camera.position.set(1.8, 0.62, 7.95);
  camera.lookAt(0, -0.2, 0);
  const baseYaw = -0.26;
  obj.root.rotation.y = baseYaw;

  function size() {
    const w = Math.max(1, el.clientWidth), h = Math.max(1, el.clientHeight), a = w / h;
    renderer.setSize(w, h, false);
    camera.aspect = a;
    const fit = a < 1 ? 1 / a : 1; /* narrow boxes need a step back */
    camera.zoom = 1 / Math.min(1.6, fit * 0.9 + 0.1);
    camera.updateProjectionMatrix();
    const d = renderer.getDrawingBufferSize(new Vector2());
    const k = coarse ? 0.4 : 0.5;
    obj.mirror.getRenderTarget().setSize(Math.max(256, Math.round(d.x * k)), Math.max(256, Math.round(d.y * k)));
  }
  size();

  let tx = 0, ty = 0, px = 0, py = 0, visible = true, raf = 0, lost = false;
  const t0 = performance.now();
  addEventListener('pointermove', (e) => {
    tx = (e.clientX / innerWidth - 0.5); ty = (e.clientY / innerHeight - 0.5);
  }, { passive: true });

  /* assembles once, then turns a little with the reader's scroll */
  const camZ = camera.position.z;
  let introT0 = -1, sy = 0, introDone = false;
  obj.intro(reduce ? 99 : 0);
  if (!reduce) addEventListener('scroll', () => { sy = Math.min(1, scrollY / Math.max(1, innerHeight)); }, { passive: true });

  let lastNow = 0, slow = 0, sampled = 0, lowered = false;
  /* audit WEB-06: the first frames decide whether this device can carry the object at all. If their median is slower
     than about 25 fps (18 fps under the touch cap), the canvas gives way to the still image for good. */
  const probe = [], PROBE = 27, LIMIT = coarse ? 55 : 40;
  let lastDraw = 0;
  function giveUp() {
    lost = true;
    if (raf) cancelAnimationFrame(raf);
    raf = 0;
    el.setAttribute('data-nqv-quality', 'still');
    fallback();
    try { renderer.dispose(); renderer.forceContextLoss(); } catch (e) { /* the still is already showing */ }
  }
  function frame(now) {
    raf = 0;
    if (lost) return;
    /* touch screens: at most 30 frames a second, to spare the battery */
    if (coarse && lastDraw && now - lastDraw < 30) { raf = requestAnimationFrame(frame); return; }
    lastDraw = now;
    if (lastNow && probe.length < PROBE && !document.hidden) {
      const gap = now - lastNow;
      if (gap < 1000) probe.push(gap);               /* longer gaps are pauses (hidden tab, scrolled away), not slowness */
      if (probe.length === PROBE) {
        const s = probe.slice(3).sort((a, b) => a - b), median = s[s.length >> 1]; /* the first frames compile shaders */
        el.setAttribute('data-nqv-frame', median.toFixed(1));
        /* window.NQV_KEEP_OBJECT: set only by the site's own browser tests, which run WebGL in software */
        if (median > LIMIT && !window.NQV_KEEP_OBJECT) { giveUp(); return; }
      }
    }
    const t = (now - t0) / 1000;
    /* adaptive quality: if frames run slow, drop resolution and the mirror pass */
    if (lastNow && !lowered && !document.hidden) {
      const dt = now - lastNow;
      if (dt < 250) { sampled++; if (dt > (coarse ? 45 : 24)) slow++; }
      if (sampled >= 90) {
        if (slow / sampled > 0.35) {
          lowered = true;
          el.setAttribute('data-nqv-quality', 'low');
          renderer.setPixelRatio(1);
          obj.mirror.visible = false;
          size();
        }
        sampled = 0; slow = 0;
      }
    }
    lastNow = now;
    px += (tx - px) * 0.05; py += (ty - py) * 0.05;
    if (introT0 < 0) introT0 = now;
    const it = reduce ? 99 : (now - introT0) / 1000;
    /* always land on the finished pose, even if the browser skipped frames (busy load, background tab) */
    if (!introDone) { obj.intro(it); if (it >= obj.INTRO + 0.2) introDone = true; }
    const k = reduce ? 1 : ease3(clamp01(it / obj.INTRO));
    camera.position.z = camZ + (1 - k) * 1.3;
    const live = reduce ? 0 : Math.max(0, it - obj.INTRO);
    obj.root.rotation.y = baseYaw + (reduce ? 0 : Math.sin(live * 0.22) * 0.1) + px * 0.3 + sy * 0.55;
    obj.root.rotation.x = py * 0.06;
    obj.tick(reduce ? 0 : t, !reduce && it > obj.INTRO);
    renderer.render(scene, camera);
    if (!reduce && visible && !document.hidden) raf = requestAnimationFrame(frame);
  }
  function kick() { if (!raf && !lost) raf = requestAnimationFrame(frame); }

  /* a lost GPU context (driver reset, memory pressure on phones) leaves a blank canvas: show the still instead */
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    lost = true;
    if (raf) cancelAnimationFrame(raf);
    raf = 0;
    fallback();
  });

  if ('ResizeObserver' in window) new ResizeObserver(() => { if (!lost) { size(); kick(); } }).observe(el);
  if ('IntersectionObserver' in window) new IntersectionObserver((es) => { visible = es[0].isIntersecting; if (visible) kick(); }).observe(el);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) kick(); });
  kick();
  el.classList.add('gl-ready');
  return { renderer, scene, camera, root: obj.root };
}

if (typeof window !== 'undefined') {
  window.NQVObject = { mount };
  document.querySelectorAll('[data-nqv-object]').forEach((el) => {
    try { mount(el); } catch (e) { el.classList.add('no-webgl'); }
  });
}
