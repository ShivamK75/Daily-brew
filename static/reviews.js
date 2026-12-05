/* Rotating reviews: the page shows 4 of the 12 reviews in #review-pool and swaps in the
   next 4 every INTERVAL ms. Pauses while the pointer is over a review or the tab is hidden.
   With prefers-reduced-motion it does not rotate on its own (the dots still work). */
(() => {
  const INTERVAL = 7000, OUT_MS = 420, STAGGER = 110;
  const section = document.querySelector('.reviews');
  const poolEl = document.getElementById('review-pool');
  if (!section || !poolEl) return;
  const pool = JSON.parse(poolEl.textContent);
  const slots = [...section.querySelectorAll('.review')];
  const dots = [...section.querySelectorAll('.review-dots button')];
  const groups = Math.floor(pool.length / slots.length);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let group = 0, timer = null, hovering = false, busy = false;

  function fill(slot, r) {
    slot.querySelector('.r-avatar').textContent = r.name[0];
    const name = slot.querySelector('.r-name');
    name.textContent = r.name + ' ';
    const city = document.createElement('small'); city.textContent = r.city; name.append(city);
    const stars = slot.querySelector('.stars');
    stars.setAttribute('aria-label', `${r.stars} out of 5`);
    stars.querySelectorAll('i').forEach((i, k) => i.classList.toggle('on', k < r.stars));
    slot.querySelector('blockquote').textContent = r.text;
  }

  function show(g) {
    if (busy || g === group) return;
    busy = true;
    group = g;
    dots.forEach((d, i) => d.classList.toggle('on', i === g));
    slots.forEach((slot, i) => {
      const inner = slot.querySelector('.review-inner');
      const r = pool[g * slots.length + i];
      if (reduce) { fill(slot, r); return; }
      setTimeout(() => {
        inner.classList.add('out');
        setTimeout(() => {
          fill(slot, r);
          inner.classList.remove('out');
          inner.classList.add('in-next');
          requestAnimationFrame(() => requestAnimationFrame(() => inner.classList.remove('in-next')));
        }, OUT_MS);
      }, i * STAGGER);
    });
    setTimeout(() => { busy = false; }, reduce ? 0 : OUT_MS + slots.length * STAGGER + 50);
  }

  const next = () => { if (!hovering && !document.hidden) show((group + 1) % groups); };
  const start = () => { if (!reduce) { clearInterval(timer); timer = setInterval(next, INTERVAL); } };

  dots.forEach((d, i) => d.addEventListener('click', () => { show(i); start(); }));
  slots.forEach(s => {
    s.addEventListener('mouseenter', () => { hovering = true; });
    s.addEventListener('mouseleave', () => { hovering = false; });
  });
  // start rotating only once the section has been seen
  new IntersectionObserver((entries, io) => {
    if (entries.some(e => e.isIntersecting)) { start(); io.disconnect(); }
  }, { threshold: 0.2 }).observe(section);
})();
