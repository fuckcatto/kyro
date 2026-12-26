/* Kyro's two viewport-sized gradients share a continuous seeded motion timeline. */
(() => {
  const background = document.querySelector('.bg');
  const wave = background?.querySelector('.wave');
  if (!wave) return;

  const trail = background.querySelector('.wave-trail');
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

  // Move the layers themselves instead of scaling a rasterized SVG blur.
  let frame = 0;
  let lastPaint = -Infinity;
  const fixed = value => value.toFixed(3);

  function render() {
    const t = Math.max(0, (Date.now() - state.epoch) / 1000);
    const p = state.phase, q = state.phase2;
    const x = 5.2 * Math.sin(t * .23 + p) + 1.6 * Math.sin(t * .12 + q);
    const y = 5.1 * Math.cos(t * .19 + q);
    const angle = -12 + 6 * Math.sin(t * .16 + p);
    wave.style.transform = 'translate(' + fixed(x) + '%, ' + fixed(y) + '%) rotate(' + fixed(angle) + 'deg) scaleY(' + fixed(1 + .09*Math.sin(t*.26+p+q)) + ')';
    if (trail) {
      const u = 7 * Math.cos(t * .18 + q), v = 4.5 * Math.sin(t * .21 + p);
      trail.style.transform = 'translate(' + fixed(u) + '%, ' + fixed(v) + '%) rotate(' + fixed(-14 + 8*Math.sin(t*.17+q)) + 'deg)';
    }
  }

  function reset() {
    wave.style.transform = '';
    if (trail) trail.style.transform = '';
  }

  function tick(now) {
    if (reduced.matches || document.hidden) return;
    // Limit animation work to 30fps and stop while the page is hidden.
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
