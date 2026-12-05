/* Header account menu: opens on hover (desktop, via CSS) and on click / tap / keyboard (here).
   Closes on outside click, Esc, or when focus leaves it. */
(() => {
  const box = document.querySelector('.account');
  if (!box) return;
  const btn = box.querySelector('.avatar'), menu = box.querySelector('.account-menu');
  const set = open => { box.classList.toggle('open', open); btn.setAttribute('aria-expanded', open); };
  btn.addEventListener('click', e => { e.stopPropagation(); set(!box.classList.contains('open')); });
  document.addEventListener('click', e => { if (!box.contains(e.target)) set(false); });
  box.addEventListener('keydown', e => { if (e.key === 'Escape') { set(false); btn.focus(); } });
  box.addEventListener('focusout', e => { if (!box.contains(e.relatedTarget)) set(false); });
  menu.querySelectorAll('a').forEach(a => a.addEventListener('click', () => set(false)));
})();
