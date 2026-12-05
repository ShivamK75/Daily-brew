/* Checkout page: read the cart from localStorage, ask the server to price it (/api/quote), show the summary,
   and send only ids + quantities when placing the order. The server never trusts the browser's prices. */
(() => {
  const KEY = 'dailybrew-cart';
  const $ = id => document.getElementById(id);
  const inr = n => '₹' + Number(n).toLocaleString('en-IN');
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
  const items = () => load().map(i => ({ id: i.id, qty: i.qty }));
  let code = '', busy = 0;

  async function refresh() {
    const ticket = ++busy;
    let q;
    try {
      const r = await fetch('/api/quote', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ items: items(), code }) });
      if (r.status === 401) { location.href = '/login?next=/checkout'; return; }
      q = await r.json();
    } catch (e) {
      $('co-lines').innerHTML = '<li class="co-loading">Could not load prices. Please refresh the page.</li>'; return;
    }
    if (ticket !== busy) return;              // a newer request is on its way
    render(q);
  }

  function render(q) {
    const list = $('co-lines');
    list.innerHTML = q.lines.map(l => `
      <li class="co-line">
        <img src="/static/${esc(l.img)}" alt="" loading="lazy">
        <span class="co-line-name"><b>${esc(l.name)}</b><small>${inr(l.price)} × ${l.qty}</small></span>
        <span class="co-line-total">${inr(l.total)}</span>
      </li>`).join('');
    $('co-empty').hidden = q.lines.length > 0;
    // items the server didn't recognise (old cart entries): drop them from the cart so it stays honest
    if (q.dropped.length) {
      localStorage.setItem(KEY, JSON.stringify(load().filter(i => !q.dropped.includes(i.id))));
      dispatchEvent(new CustomEvent('cart:change'));
      $('co-dropped').hidden = false;
      $('co-dropped').textContent = 'Some items in your cart are no longer sold and were removed.';
    }
    $('co-sub').textContent = inr(q.subtotal);
    $('co-ship').textContent = q.lines.length ? (q.shipping ? inr(q.shipping) : 'Free') : '–';
    $('co-cod').textContent = q.lines.length ? inr(q.cod_fee) : '–';
    $('co-total').textContent = inr(q.total);
    $('co-disc-row').hidden = !q.discount;
    $('co-disc').textContent = '−' + inr(q.discount);
    $('co-disc-code').textContent = q.code ? `(${q.code} applied)` : '';
    showCoupon(q);
    const msg = $('co-code-msg');
    msg.textContent = q.code_msg || (q.lines.length && q.shipping ? `Add ${inr(q.free_shipping_above + 1 - q.subtotal)} more for free shipping.` : '');
    msg.className = 'co-code-msg' + (q.code_msg ? (q.code_ok ? ' ok' : ' bad') : '');
    if (!q.code_ok && code) code = '';       // a rejected code isn't sent with the order
    $('co-items-json').value = JSON.stringify(items());
    $('co-code-final').value = q.code_ok ? q.code : '';
    const ready = q.lines.length > 0 && window.CHECKOUT_HAS_ADDRESS;
    $('co-place').disabled = !ready;
    $('co-place').textContent = q.lines.length ? `Place order · ${inr(q.total)}` : 'Place order';
    $('co-hint').textContent = !q.lines.length ? 'Your cart is empty.' : (!window.CHECKOUT_HAS_ADDRESS ? 'Add your delivery address to place the order.' : '');
  }

  // applied coupon: button turns into "Applied ✓" and a ticket shows the saving with the text moving through it
  let applied = '';
  function showCoupon(q) {
    const fresh = q.code_ok && q.code !== applied;     // just applied (not a re-price of an already applied code)
    applied = q.code_ok ? q.code : '';
    if (fresh) celebrate(q.code, q.discount);
    const btn = document.querySelector('.co-apply');
    btn.textContent = applied ? 'Applied ✓' : 'Apply';
    btn.classList.toggle('is-applied', !!applied);
    $('co-coupon').hidden = !applied;
    if (!applied) return;
    const bit = `<span>🎉 ${esc(applied)} applied</span><span>You save ${inr(q.discount)}</span><span>${esc(q.code_msg.replace(/^.*?:\s*/, ''))}</span>`;
    $('co-coupon-track').innerHTML = `<div>${bit}</div><div>${bit}</div>`;   // two copies loop seamlessly
  }
  // "coupon applied" celebration: a card pops up while ribbons and confetti fall. Closes by itself, on tap, or with Esc.
  function celebrate(codeName, saved) {
    document.querySelector('.cele')?.remove();
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const colors = ['#e0873a', '#f6c21c', '#7d9a6f', '#efdfcc', '#e0674a', '#c8660f', '#ffd27f'];
    let bits = '';
    if (!reduce) for (let i = 0; i < 70; i++) {
      const ribbon = i % 3 === 0, r = Math.random;
      bits += `<i class="${ribbon ? 'rib' : 'conf'}" style="--x:${(r() * 100).toFixed(1)}vw;--c:${colors[i % colors.length]};` +
              `--d:${(r() * .5).toFixed(2)}s;--t:${(2.2 + r() * 1.6).toFixed(2)}s;--s:${(r() * 160 - 80).toFixed(0)}px;--r:${(r() * 720 - 360).toFixed(0)}deg"></i>`;
    }
    const el = document.createElement('div');
    el.className = 'cele';
    el.innerHTML = `<div class="cele-fall" aria-hidden="true">${bits}</div>
      <div class="cele-card" role="status">
        <span class="cele-ribbon" aria-hidden="true"><span>${esc(codeName)}</span></span>
        <span class="cele-emoji" aria-hidden="true">🎉</span>
        <p class="cele-small">'${esc(codeName)}' applied</p>
        <p class="cele-big">You saved ${inr(saved)}</p>
        <p class="cele-small">on this order with this coupon</p>
        <button type="button" class="cele-ok">Woohoo! Thanks</button>
      </div>`;
    document.body.appendChild(el);
    const close = () => { if (!el.isConnected || el.classList.contains('out')) return; el.classList.add('out'); setTimeout(() => el.remove(), 350); removeEventListener('keydown', onKey); };
    const onKey = e => { if (e.key === 'Escape') close(); };
    el.addEventListener('click', close); addEventListener('keydown', onKey);
    el.querySelector('.cele-ok').focus({ preventScroll: true });
    setTimeout(close, 3800);
  }
  $('co-code').addEventListener('input', () => {      // editing the code means it isn't the applied one any more
    const btn = document.querySelector('.co-apply');
    const same = applied && $('co-code').value.trim().toUpperCase() === applied;
    btn.textContent = same ? 'Applied ✓' : 'Apply'; btn.classList.toggle('is-applied', !!same);
  });
  $('co-code-form').addEventListener('submit', e => { e.preventDefault(); code = $('co-code').value.trim(); refresh(); });
  $('co-place-form').addEventListener('submit', () => {
    $('co-items-json').value = JSON.stringify(items());
    $('co-place').disabled = true; $('co-place').textContent = 'Placing your order…';
  });
  const edit = $('co-addr-edit');
  if (edit) edit.addEventListener('click', () => { $('co-addr-form').hidden = false; $('co-addr-card').hidden = true; edit.hidden = true;
    $('co-addr-form').querySelector('input:not([type=hidden])').focus(); });

  addEventListener('cart:change', refresh);                     // cart drawer edits on this page
  addEventListener('storage', e => { if (e.key === KEY) refresh(); });   // other tabs
  refresh();
})();
