// Motion layer: scroll reveals, background parallax, count-up numbers, page cross-fades.
(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 1. Scroll reveals: any [data-anim] element gets .in when it scrolls into view.
  //    The CSS decides what each animation looks like (cards rise, notes slide in, ...).
  const io = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      e.target.classList.add('in');
      e.target.querySelectorAll('.count').forEach(countUp);
      io.unobserve(e.target);
    });
  }, { threshold: 0.18, rootMargin: '0px 0px -40px 0px' });
  document.querySelectorAll('[data-anim]').forEach(el => io.observe(el));

  // 2. Parallax: background layers move slower than the page.
  const layers = [...document.querySelectorAll('[data-parallax]')];
  if (!reduce && layers.length) {
    let ticking = false;
    const update = () => {
      const y = window.scrollY;
      // cap the shift to the layer's extra height (45vh in CSS) so the background never runs out
      const cap = innerHeight * 0.45;
      layers.forEach(l => l.style.transform = `translate3d(0, ${-Math.min(y * parseFloat(l.dataset.parallax), cap)}px, 0)`);
      ticking = false;
    };
    addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
    update();
  }

  // 3. Count-up numbers.
  function countUp(el) {
    const raw = el.dataset.to, to = parseFloat(raw), decimals = (raw.split('.')[1] || '').length;
    if (reduce || isNaN(to)) { el.textContent = raw; return; }
    const t0 = performance.now(), dur = 1400;
    const step = now => {
      const p = Math.min((now - t0) / dur, 1), eased = 1 - Math.pow(1 - p, 3);
      el.textContent = (to * eased).toFixed(decimals);
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  // 4. Cross-fade between pages (like the prototype's dissolve transitions).
  if (!reduce) {
    document.addEventListener('click', e => {
      const a = e.target.closest('a');
      if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || a.target) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin) return;
      if (url.pathname === location.pathname && url.hash) return;  // in-page anchor: let smooth scroll handle it
      e.preventDefault();
      document.body.classList.add('leaving');
      // nav links wait for the sliding pill (see section below); other links just cross-fade
      setTimeout(() => location.href = url.href, a.closest('.pill-nav') ? 480 : 230);
    });
    // back/forward cache: make sure the page is visible again
    addEventListener('pageshow', () => document.body.classList.remove('leaving'));
  }

  // Nav pill: the same sliding orange pill as the sign-in / create-account tabs.
  // It sits under the current page's link; clicking another link slides it there,
  // then the page changes (the click handler above waits for it).
  const nav = document.querySelector('.pill-nav');
  const navPill = nav && nav.querySelector('.nav-pill');
  if (navPill) {
    const links = [...nav.querySelectorAll('a')];
    const place = (a, animate) => {
      if (!a) { navPill.style.opacity = 0; return; }
      navPill.style.transition = animate && !reduce ? '' : 'none';
      navPill.style.opacity = 1;
      navPill.style.width = a.offsetWidth + 'px';
      navPill.style.transform = `translateX(${a.offsetLeft}px)`;
    };
    const current = () => links.find(l => l.classList.contains('on'));
    const settle = () => place(current(), false);
    settle();
    addEventListener('resize', settle);
    document.fonts && document.fonts.ready.then(settle);
    links.forEach(a => a.addEventListener('click', e => {
      if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey) return;
      links.forEach(l => l.classList.toggle('on', l === a));
      place(a, true);
      try { sessionStorage.setItem('navSlide', '1'); } catch (err) {}
    }));
    addEventListener('pageshow', e => { if (e.persisted) settle(); });   // back/forward cache
  }

  // Tables marked .stack turn into label/value cards on phones (CSS); copy each column heading onto its cells.
  document.querySelectorAll('table.stack').forEach(t => {
    const heads = [...t.querySelectorAll('thead th')].map(th => th.textContent.trim());
    t.querySelectorAll('tbody tr').forEach(tr => [...tr.children].forEach((td, i) => { if (heads[i]) td.dataset.label = heads[i]; }));
  });
  // Sticky header: once the page scrolls, give it a dark backdrop so content (like the offer banner) doesn't show through the nav.
  const bar = document.querySelector('.topbar');
  if (bar) {
    const onScroll = () => bar.classList.toggle('scrolled', scrollY > 4);
    addEventListener('scroll', onScroll, { passive: true }); onScroll();
  }
})();
