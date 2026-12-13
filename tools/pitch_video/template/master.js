// Master timeline for the 30-second pitch. renderAll(T) draws the frame at T seconds.
window.MASTER = true;
(function () {
  const Q = (s, r = document) => r.querySelector(s), QA = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const eo = x => 1 - Math.pow(1 - x, 3);
  const eio = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  const lerp = (a, b, x) => a + (b - a) * x;

  // ---- beat table (seconds) — cut points follow the voiceover lines
  const B = {
    intro: 2.5, coverEnd: 6.3, glanceEnd: 10.1, adEnd: 14.7, choicesEnd: 16.2,
    gridEnd: 18.85, roadmapEnd: 20.0, annex: [20.0, 20.4, 20.8, 21.2], annexEnd: 21.6, end: 30.0,
    vo: { b1a: 0.55, b1b: 2.65, b2: 6.45, b3: 10.25, b4: 14.8, b5: 20.05, b6: 21.85 },
  };
  window.BEATS = B;

  const layers = QA('.layer');
  const show = id => layers.forEach(l => l.style.display = (l.id === 'L-' + id) ? 'block' : 'none');
  const R = {};   // element rects in slide coordinates, measured once with the camera at rest
  function rect(el) {
    const cam = el.closest('.cam2') || Q('#cam'); const c = cam.getBoundingClientRect(), r = el.getBoundingClientRect();
    return { x: r.left - c.left, y: r.top - c.top, w: r.width, h: r.height, cx: r.left - c.left + r.width / 2, cy: r.top - c.top + r.height / 2 };
  }
  function measureAll() {
    layers.forEach(l => l.style.display = 'block');
    R.coverHead = rect(Q('#answer .hero-text'));
    R.cards = rect(Q('#glance .cards5')); R.bigs = QA('#glance .c5 .big').map(rect); R.sowhat = rect(Q('#glance .sowhat'));
    R.adimg = rect(Q('#ad .adwrap')); R.note4 = rect(QA('#ad .note')[3]); R.notes = rect(Q('#ad .notes'));
    R.band = rect(Q('#offer .contact')); R.name = rect(Q('#offer .contact .cn'));
    const btn = Q('#offer .contact .cr > p'), qr = Q('#offer .contact .qr');
    const b = rect(btn), q = rect(qr), qt = rect(Q('#offer .contact .qt')); R.cta = { cx: (b.x + qt.x + qt.w) / 2, cy: (Math.min(b.y, q.y) + Math.max(b.y + b.h, q.y + q.h)) / 2 };
    layers.forEach(l => l.style.display = 'none');
  }
  // camera: show slide point (fx, fy) at screen centre, scaled s
  function cam(el, s, fx, fy) {
    const tx = clamp(960 - fx * s, 1920 - 1920 * s, 0), ty = clamp(540 - fy * s, 1080 - 1080 * s, 0);
    el.style.transform = `translate(${tx}px, ${ty}px) scale(${s})`;
  }
  const camLerp = (el, a, b, x) => cam(el, lerp(a[0], b[0], x), lerp(a[1], b[1], x), lerp(a[2], b[2], x));
  const WIDE = [1, 960, 540];
  const reveal = (el, p, dy = 24) => { el.style.opacity = p; el.style.transform = `translateY(${lerp(dy, 0, p)}px)`; };

  window.renderAll = function (T) {
    const C = Object.assign({ grid: [16.28, 17.52, 18.04, 18.54], road: 18.85, pins: 11.7, pulse: 12.15, cta: 25.2, annex: [20.0, 20.4, 20.8, 21.2], annexEnd: 21.6, v6: 21.85, gridStart: 16.2, endStart: 99 }, window.CUES || {});
    // ---------- 1 · intro + cover (0 → 6.3)
    if (T < B.coverEnd) {
      Q('#intro').style.display = 'block'; show(null);
      render3(Math.min(T, B.intro));
      const p = eio(seg(T, 2.6, 6.2));
      Q('#cam').style.transformOrigin = '0 0';
      camLerp(Q('#cam'), WIDE, [1.14, R.coverHead.cx, R.coverHead.cy], p);
      return;
    }
    Q('#intro').style.display = 'none';

    // ---------- 2 · at a glance (6.3 → 10.1)
    if (T < B.glanceEnd) {
      show('glance'); const c = Q('#L-glance .cam2');
      QA('#glance .c5').forEach((el, i) => reveal(el, eo(seg(T, 6.45 + i * 0.22, 6.8 + i * 0.22))));
      Q('#glance .sowhat').style.opacity = eo(seg(T, 8.9, 9.25));
      const nums = { cx: R.cards.cx, cy: R.bigs[0].cy + 40 };
      if (T < 7.85) cam(c, ...WIDE);
      else if (T < 8.95) camLerp(c, WIDE, [1.28, nums.cx, nums.cy], eio(seg(T, 7.85, 8.75)));
      else camLerp(c, [1.28, nums.cx, nums.cy], [1.18, R.sowhat.cx, R.sowhat.cy - 120], eio(seg(T, 8.95, 9.9)));
      return;
    }

    // ---------- 3 · annotated ad (10.1 → 14.7)
    if (T < B.adEnd) {
      show('ad'); const c = Q('#L-ad .cam2');
      const pins = QA('#ad .pin').sort((a, b) => +a.textContent - +b.textContent);
      pins.forEach((el, i) => {
        const p = eo(seg(T, C.pins + i * 0.22, C.pins + 0.25 + i * 0.22));
        const pulse = i === 1 ? 1 + 0.35 * Math.sin(Math.PI * seg(T, C.pulse, C.pulse + 0.55)) : 1;
        el.style.opacity = p; el.style.transform = `scale(${lerp(1.8, 1, p) * pulse})`;
      });
      QA('#ad .note').forEach((el, i) => reveal(el, eo(seg(T, 12.75 + i * 0.1, 13.05 + i * 0.1)), 16));
      Q('#ad .means').style.opacity = eo(seg(T, 13.6, 13.9));
      const AD = [1.75, R.adimg.cx, R.adimg.cy], N4 = [1.45, R.note4.cx, R.note4.cy];
      if (T < 10.5) cam(c, ...WIDE);
      else if (T < 12.75) camLerp(c, WIDE, AD, eio(seg(T, 10.5, 11.5)));
      else if (T < 14.05) camLerp(c, AD, N4, eio(seg(T, 12.75, 13.5)));
      else camLerp(c, N4, WIDE, eio(seg(T, 14.05, 14.6)));
      return;
    }

    // ---------- 4 · strategic choices, whip in (14.7 → 16.2)
    if (T < C.gridStart) {
      show('choices'); const c = Q('#L-choices .cam2');
      const w = eo(seg(T, 14.7, 14.95));
      c.style.transform = `translateX(${lerp(1920 * 0.35, 0, w)}px)`; Q('#L-choices').style.opacity = w;
      QA('#choices .c6').forEach((el, i) => reveal(el, eo(seg(T, 14.85 + i * 0.08, 15.1 + i * 0.08)), 18));
      return;
    }

    // ---------- 5 · double down / fix / test / stop (16.2 → 18.85)
    if (T < C.road) {
      show('grid'); cam(Q('#L-grid .cam2'), ...WIDE);
      C.grid.forEach((t0, i) => {
        const el = QA('#grid .q2')[i], p = eo(seg(T, t0, t0 + 0.22));
        el.style.opacity = lerp(0.12, 1, p); el.style.transform = `scale(${lerp(0.96, 1, p)})`;
      });
      return;
    }

    // ---------- 6 · roadmap, bars draw in one sweep (18.85 → 20.0)
    if (T < B.roadmapEnd) {
      show('roadmap'); cam(Q('#L-roadmap .cam2'), ...WIDE);
      QA('#roadmap .bar').forEach((el, i) => {
        const p = eio(seg(T, C.road + 0.07 + i * 0.04, C.road + 0.7 + i * 0.04));
        el.style.clipPath = `inset(0 ${100 - p * 100}% 0 0 round 6px)`;
      });
      return;
    }

    // ---------- 7 · annex flick (20.0 → 21.6)
    if (T < C.annexEnd) {
      const ids = ['a-scorecard', 'a-flags', window.PROFILE || 'ad-c014', 'rivals'];
      const k = C.annex.filter(t => T >= t).length - 1; show(ids[Math.max(0, k)]);
      cam(Q(`#L-${ids[Math.max(0, k)]} .cam2`), ...WIDE);
      return;
    }

    // ---------- 9 · end card: large Calendly QR with Pinaka branding (from endStart to the end)
    const ec = Q('#endcard');
    if (T >= C.endStart) {
      show(null); ec.style.display = 'block';
      const e = eo(seg(T, C.endStart, C.endStart + 0.35)), q = seg(T, C.endStart + 0.15, C.endStart + 0.6);
      ec.style.opacity = e;
      Q('#endcard .l').style.transform = `translateY(${lerp(30, 0, e)}px)`;
      const qs = (x => { const c = 1.6, d = c + 1; return 1 + d * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); })(q);
      Q('#endcard .qrbox').style.transform = `scale(${lerp(0.8, 1, q <= 0 ? 0 : qs)})`; Q('#endcard .qrbox').style.opacity = eo(q);
      const r = seg(T, C.endStart + 0.6, C.endStart + 1.5);
      Q('#endcard .ring2').style.opacity = r > 0 && r < 1 ? 0.8 * (1 - r) : 0;
      Q('#endcard .ring2').style.transform = `scale(${lerp(1, 1.08, eo(r))})`;
      return;
    }
    ec.style.display = 'none';
    // ---------- 8 · offer (21.6 → end card)
    show('offer'); const c = Q('#L-offer .cam2');
    const BAND = [1.3, R.band.cx, R.band.cy - 60], NAME = [1.4, R.band.cx - 160, R.band.cy - 40], CTA = [1.5, R.cta.cx, R.cta.cy];
    const o = C.v6;
    if (T < o + 1.05) cam(c, ...WIDE);
    else if (T < o + 1.6) camLerp(c, WIDE, BAND, eio(seg(T, o + 1.05, o + 1.55)));
    else if (T < C.cta) camLerp(c, BAND, NAME, eio(seg(T, o + 1.6, o + 2.35)));
    else camLerp(c, NAME, CTA, eio(seg(T, C.cta, C.cta + 0.7)));
  };

  document.fonts.ready.then(() => {
    const go = () => { measureAll(); window.__masterReady = true; };
    const wait = () => window.__ready ? go() : setTimeout(wait, 50); wait();
    if (!/film/.test(location.search)) {
      const t0 = performance.now();
      const loop = () => { if (window.__masterReady) renderAll(((performance.now() - t0) / 1000) % 30); requestAnimationFrame(loop); };
      loop();
    }
  });
})();
