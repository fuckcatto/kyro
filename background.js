/* Kyro's original soft violet SVG glow, with a continuous seeded motion timeline. */
(() => {
  const background = document.querySelector('.bg');
  const wave = background?.querySelector('.wave');
  if (!wave) return;

  const path = wave.querySelector('path');
  const ellipse = wave.querySelector('ellipse');
  const originalPath = path?.getAttribute('d');
  const originalEllipse = ['cx', 'cy', 'ry'].map(name => ellipse?.getAttribute(name));
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const key = 'kyro.motion.v2';
  let state;

  try {
    const nav = performance.getEntriesByType('navigation')[0];
    const internal = document.referrer && new URL(document.referrer).origin === location.origin;
    if (internal || nav?.type === 'reload' || nav?.type === 'back_forward') {
      state = JSON.parse(sessionStorage.getItem(key) || 'null');
    }
  } catch {}
  if (!state || !Number.isFinite(state.epoch) || !Number.isFinite(state.phase) || !Number.isFinite(state.phase2)) {
    state = { epoch: Date.now(), phase: Math.random() * Math.PI * 2, phase2: Math.random() * Math.PI * 2 };
  }
  try { sessionStorage.setItem(key, JSON.stringify(state)); } catch {}

  // Keep the original SVG, colors, blur and layout. Only the geometry moves.
  wave.style.animation = 'none';
  let frame = 0;
  let lastPaint = -Infinity;
  const fixed = value => value.toFixed(2);

  function render() {
    const t = Math.max(0, (Date.now() - state.epoch) / 1000);
    const p = state.phase, q = state.phase2;
    const x = 47 * Math.sin(t * .23 + p) + 13 * Math.sin(t * .12 + q);
    const y = 29 * Math.cos(t * .19 + q);
    const angle = 7 * Math.sin(t * .16 + p);
    wave.setAttribute('transform', 'translate(' + fixed(x) + ' ' + fixed(y) + ') rotate(' + fixed(angle) + ' 300 180)');
    if (path && originalPath) {
      const a = 100 + 35 * Math.sin(t * .29 + q);
      const b = 230 + 23 * Math.sin(t * .21 + p + 1.2);
      const c = 120 + 28 * Math.cos(t * .24 + q + .8);
      path.setAttribute('d', 'M-60 310 Q130 ' + fixed(a) + ' 320 ' + fixed(b) + ' T680 ' + fixed(c));
    }
    if (ellipse) {
      ellipse.setAttribute('cx', fixed(340 + 20 * Math.sin(t * .2 + q)));
      ellipse.setAttribute('cy', fixed(285 + 14 * Math.cos(t * .17 + p)));
      ellipse.setAttribute('ry', fixed(105 + 12 * Math.sin(t * .26 + p + q)));
    }
  }

  function reset() {
    wave.removeAttribute('transform');
    if (path && originalPath) path.setAttribute('d', originalPath);
    ['cx', 'cy', 'ry'].forEach((name, index) => {
      if (ellipse && originalEllipse[index] !== null) ellipse.setAttribute(name, originalEllipse[index]);
    });
  }

  function tick(now) {
    if (reduced.matches || document.hidden) return;
    // The heavy SVG blur is smooth at 30fps and does not need 120-Hz repaints.
    if (now - lastPaint >= 1000 / 30) {
      render();
      lastPaint = now;
    }
    frame = requestAnimationFrame(tick);
  }

  function stop() { cancelAnimationFrame(frame); }
  function start() {
    stop();
    if (reduced.matches) { reset(); return; }
    if (document.hidden) return;
    lastPaint = -Infinity;
    render();
    frame = requestAnimationFrame(tick);
  }

  reduced.addEventListener('change', start);
  addEventListener('pageshow', start);
  addEventListener('pagehide', stop);
  document.addEventListener('visibilitychange', start);
  start();
})();
