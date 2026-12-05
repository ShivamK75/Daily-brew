/* Shop page: one grid with bottles + café drinks. Live search + category chips.
   Search is forgiving: every word must match the start of a word in the item (name, description,
   category, diet, tags), and words of 4+ letters may be 1-2 letters off ("coffe", "expresso").
   The search and chip are kept in the URL (?q=, ?cat=) so a view can be shared.
   Clicking a card opens its page (/product/<id>); the "Add" button adds to the cart instead. */
(() => {
  const $ = id => document.getElementById(id);
  const q = $('menu-q'), qClear = $('menu-q-clear'), count = $('menu-count'), empty = $('menu-empty');
  const cards = [...document.querySelectorAll('.menu-card')];
  const chips = [...document.querySelectorAll('.shop-chip')];
  if (!q || !cards.length) return;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let cat = '';

  // ---------- search ----------
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const words = s => norm(s).split(/[^a-z0-9]+/).filter(Boolean);
  cards.forEach(c => { c._words = words(c.dataset.search); });

  function lev(a, b) {                       // edit distance for short words
    if (Math.abs(a.length - b.length) > 2) return 3;
    let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i];
      for (let j = 1; j <= b.length; j++)
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = cur;
    }
    return prev[b.length];
  }
  const tokenMatches = (tok, list) => {
    const slack = tok.length >= 7 ? 2 : tok.length >= 4 ? 1 : 0;
    return list.some(w => w.startsWith(tok) || (slack && lev(tok, w) <= slack));
  };
  const esc = s => s.replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
  function highlight(el, toks) {
    const text = el.dataset.text;
    const parts = toks.filter(t => t.length >= 2).map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    if (!parts.length) { el.textContent = text; return; }
    el.innerHTML = esc(text).replace(new RegExp('\\b(' + parts.join('|') + ')', 'gi'), '<mark>$1</mark>');
  }

  function apply() {
    const term = q.value.trim(), toks = words(term);
    let shown = 0, k = 0;
    cards.forEach(c => {
      const ok = (!cat || c.dataset.cat === cat) && toks.every(t => tokenMatches(t, c._words));
      const was = !c.hidden;
      c.hidden = !ok;
      if (!ok) return;
      shown++;
      highlight(c.querySelector('.mc-open'), toks);
      highlight(c.querySelector('.mc-desc'), toks);
      if (!was && !reduce) { c.classList.remove('pop'); void c.offsetWidth; c.style.setProperty('--k', Math.min(k++, 10)); c.classList.add('pop'); }
    });
    empty.hidden = shown > 0;
    const label = chips.find(ch => ch.dataset.filter === cat).textContent.toLowerCase();
    count.textContent = term ? `${shown} item${shown === 1 ? '' : 's'} match “${term}”${cat ? ' in ' + label : ''}`
                             : `${shown} item${shown === 1 ? '' : 's'}${cat ? ' · ' + label : ''}`;
    qClear.hidden = !term;
    const u = new URL(location);
    term ? u.searchParams.set('q', term) : u.searchParams.delete('q');
    cat ? u.searchParams.set('cat', cat) : u.searchParams.delete('cat');
    history.replaceState(null, '', u);
  }
  function setCat(c) {
    cat = chips.some(ch => ch.dataset.filter === c) ? c : '';
    chips.forEach(ch => { const on = ch.dataset.filter === cat; ch.classList.toggle('on', on); ch.setAttribute('aria-pressed', on); });
  }
  chips.forEach(ch => ch.addEventListener('click', () => { setCat(ch.dataset.filter); apply(); }));

  let t;
  q.addEventListener('input', () => { clearTimeout(t); t = setTimeout(apply, 120); });
  q.addEventListener('keydown', e => { if (e.key === 'Escape') { q.value = ''; apply(); } });
  const clear = () => { q.value = ''; setCat(''); apply(); q.focus(); };
  qClear.addEventListener('click', () => { q.value = ''; apply(); q.focus(); });
  $('menu-empty-reset').addEventListener('click', clear);
  document.addEventListener('keydown', e => {
    if (e.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); }
  });

  // the whole card opens the item's page (the name is a real link for keyboard / screen readers)
  cards.forEach(c => c.addEventListener('click', e => {
    if (e.target.closest('.mc-add, a')) return;
    location.href = c.dataset.href;
  }));

  // ---------- start ----------
  const params = new URLSearchParams(location.search);
  q.value = params.get('q') || '';
  setCat(params.get('cat') || '');
  apply();
})();
