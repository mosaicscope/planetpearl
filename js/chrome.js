/* Live lighting for the chrome surfaces: a key light that follows the pointer (or drifts on touch)
   and a sheen that slides with scroll. Pure CSS variables, no layout work per frame. */
(function () {
  var root = document.documentElement, S = '.btn,.plate.dark,.foot,.chrome';
  var mx = 0.5, my = 0.3, tx = 0.5, ty = 0.3, sc = 0, raf = 0, reduce = matchMedia('(prefers-reduced-motion:reduce)').matches;
  function surfaces() { return document.querySelectorAll(S); }
  function frame(t) {
    raf = 0;
    mx += (tx - mx) * 0.12; my += (ty - my) * 0.12;
    root.style.setProperty('--mx', (mx * 100).toFixed(1) + '%');
    root.style.setProperty('--my', (my * 100).toFixed(1) + '%');
    root.style.setProperty('--px', ((0.5 - mx) * 22).toFixed(1) + 'px');
    root.style.setProperty('--py', ((0.5 - my) * 16 - sc * 0.02).toFixed(1) + 'px');
    var sheen = ((sc * 0.06) % 260);
    root.style.setProperty('--sheen', (130 - sheen).toFixed(1) + '%');
    var vh = innerHeight;
    surfaces().forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (r.bottom < -50 || r.top > vh + 50) return;
      el.style.setProperty('--lx', Math.max(-20, Math.min(120, ((mx * innerWidth - r.left) / r.width) * 100)).toFixed(1) + '%');
      el.style.setProperty('--ly', Math.max(-20, Math.min(120, ((my * vh - r.top) / r.height) * 100)).toFixed(1) + '%');
    });
    if (Math.abs(tx - mx) > 0.002 || Math.abs(ty - my) > 0.002) raf = requestAnimationFrame(frame);
  }
  function kick() { if (!raf) raf = requestAnimationFrame(frame); }
  addEventListener('pointermove', function (e) { tx = e.clientX / innerWidth; ty = e.clientY / innerHeight; kick(); }, { passive: true });
  addEventListener('scroll', function () { sc = scrollY; if (!reduce && !('ontouchstart' in window)) { /* keep light steady */ } else { tx = 0.5 + 0.3 * Math.sin(sc / 500); ty = 0.3 + 0.2 * Math.cos(sc / 700); } kick(); }, { passive: true });
  kick();
})();
