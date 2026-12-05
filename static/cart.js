/* Daily Brew cart: header button + slide-in drawer.
   Items are kept in localStorage so the cart survives page changes (and sign-in). Checkout (/checkout) needs
   sign-in and re-prices everything on the server.
   Shipping rule matches the knowledge base: free above ₹499, otherwise ₹49. */
(() => {
  const KEY = 'dailybrew-cart';
  const FREE_ABOVE = 499, SHIP_FEE = 49;
  const $ = id => document.getElementById(id);
  const btn = $('cart-btn'), drawer = $('cart-drawer'), scrim = $('cart-scrim');
  const list = $('cart-items'), count = $('cart-count'), empty = $('cart-empty'), foot = $('cart-foot');
  if (!btn || !drawer) return;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
  let cart = load();
  const save = () => localStorage.setItem(KEY, JSON.stringify(cart));
  const inr = n => '₹' + n.toLocaleString('en-IN');

  function render() {
    const qty = cart.reduce((s, i) => s + i.qty, 0);
    const sub = cart.reduce((s, i) => s + i.qty * i.price, 0);
    count.textContent = qty;
    count.hidden = qty === 0;
    btn.setAttribute('aria-label', qty ? `Open cart, ${qty} item${qty > 1 ? 's' : ''}` : 'Open cart');
    empty.hidden = cart.length > 0;
    foot.hidden = cart.length === 0;
    list.innerHTML = '';
    cart.forEach((it, idx) => {
      const li = document.createElement('li');
      li.className = 'cart-item';
      li.style.setProperty('--i', idx);
      li.innerHTML = `
        <img src="${it.img}" alt="">
        <div class="ci-info"><b></b><span>${inr(it.price)}</span></div>
        <div class="ci-qty">
          <button type="button" data-dec aria-label="One less">−</button>
          <output>${it.qty}</output>
          <button type="button" data-inc aria-label="One more">+</button>
        </div>
        <button type="button" class="ci-remove" data-rm aria-label="Remove">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>
        </button>`;
      li.querySelector('b').textContent = it.name;   // name set as text, never as HTML
      li.querySelector('[data-inc]').onclick = () => change(it.id, +1);
      li.querySelector('[data-dec]').onclick = () => change(it.id, -1);
      li.querySelector('[data-rm]').onclick = () => change(it.id, -it.qty);
      list.appendChild(li);
    });
    const ship = sub === 0 || sub > FREE_ABOVE ? 0 : SHIP_FEE;
    $('cart-total').innerHTML = '';
    $('cart-total').append(inr(sub + ship));
    let note = foot.querySelector('.cart-ship');
    if (!note) { note = document.createElement('div'); note.className = 'cart-ship'; foot.insertBefore(note, foot.firstChild); }
    note.innerHTML = `<span>Items</span><span>${inr(sub)}</span><span>Shipping</span><span>${ship ? inr(ship) : 'Free'}</span>`;
    foot.querySelector('.cart-total span').textContent = 'Total';
    foot.querySelector('small').textContent = ship
      ? `Add ${inr(FREE_ABOVE + 1 - sub)} more for free shipping.`
      : `You get free shipping.`;
  }

  function change(id, d) {
    const it = cart.find(i => i.id === id);
    if (!it) return;
    it.qty += d;
    if (it.qty <= 0) cart = cart.filter(i => i.id !== id);
    save(); render();
  }

  function add(b) {
    const id = b.dataset.id;
    const it = cart.find(i => i.id === id);
    if (it) it.qty += 1;
    else cart.push({ id, name: b.dataset.name, price: Number(b.dataset.price), img: b.dataset.img, qty: 1 });
    save(); render();
    // button feedback
    b.classList.add('done');
    clearTimeout(b._t); b._t = setTimeout(() => b.classList.remove('done'), 1400);
    // a thumbnail flies from the product photo to the cart button, then the badge bumps
    const photo = b.closest('.product, .menu-card, .id-card')?.querySelector('.product-img img, .mc-img img, .id-img img');
    if (!photo || reduce) return bump();
    const from = photo.getBoundingClientRect(), to = btn.getBoundingClientRect();
    const fly = document.createElement('img');
    fly.src = photo.currentSrc || photo.src;
    fly.className = 'cart-fly';
    const size = 70;
    Object.assign(fly.style, { left: from.left + from.width / 2 - size / 2 + 'px', top: from.top + from.height / 2 - size / 2 + 'px', width: size + 'px', height: size + 'px' });
    document.body.appendChild(fly);
    const dx = to.left + to.width / 2 - (from.left + from.width / 2), dy = to.top + to.height / 2 - (from.top + from.height / 2);
    fly.animate([
      { transform: 'translate(0,0) scale(1)', opacity: 1 },
      { transform: `translate(${dx * .5}px, ${dy * .5 - 80}px) scale(.7)`, opacity: 1, offset: .55 },
      { transform: `translate(${dx}px, ${dy}px) scale(.18)`, opacity: .4 },
    ], { duration: 750, easing: 'cubic-bezier(.5,0,.3,1)' }).onfinish = () => { fly.remove(); bump(); };
  }

  function bump() {
    btn.classList.remove('bump'); void btn.offsetWidth; btn.classList.add('bump');
  }

  function open() {
    drawer.hidden = false; scrim.hidden = false;
    requestAnimationFrame(() => { drawer.classList.add('open'); scrim.classList.add('open'); });
    btn.setAttribute('aria-expanded', 'true');
    $('cart-close').focus();
  }
  function close() {
    drawer.classList.remove('open'); scrim.classList.remove('open');
    btn.setAttribute('aria-expanded', 'false');
    setTimeout(() => { if (!drawer.classList.contains('open')) { drawer.hidden = true; scrim.hidden = true; } }, reduce ? 0 : 450);
  }

  btn.addEventListener('click', () => drawer.classList.contains('open') ? close() : open());
  $('cart-close').addEventListener('click', close);
  scrim.addEventListener('click', close);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && drawer.classList.contains('open')) close(); });
  drawer.querySelectorAll('[data-close-cart]').forEach(a => a.addEventListener('click', close));
  document.querySelectorAll('.add-cart').forEach(b => b.addEventListener('click', () => add(b)));
  // keep tabs in sync
  addEventListener('storage', e => { if (e.key === KEY) { cart = load(); render(); } });
  render();
})();
