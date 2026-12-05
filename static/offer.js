/* Offer banner: the server only renders it while the offer is live (config/offer.json). This re-checks the same
   start/end in the browser, so a page left open hides the banner by itself the moment the offer ends.
   Also: "copy code" button. */
(() => {
  const el = document.getElementById('offer');
  if (!el) return;
  const start = Date.parse(el.dataset.start), end = Date.parse(el.dataset.end);
  const now = () => el.dataset.now ? Date.parse(el.dataset.now) : Date.now();   // ?preview=YYYY-MM-DD pins the date
  const live = () => now() >= start && now() <= end;
  const hide = () => { el.classList.add('bye'); setTimeout(() => el.remove(), 400); };
  if (!live()) { el.remove(); return; }
  if (!el.dataset.now) {
    const left = end - Date.now();
    if (left < 2 ** 31 - 1) setTimeout(hide, left + 1000);   // setTimeout can't wait longer than ~24.8 days
  }

  const btn = el.querySelector('.offer-code');
  if (btn) btn.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(btn.dataset.code); } catch (e) { /* clipboard blocked: the code is still visible */ }
    btn.classList.add('done'); clearTimeout(btn._t); btn._t = setTimeout(() => btn.classList.remove('done'), 1600);
  });
})();
