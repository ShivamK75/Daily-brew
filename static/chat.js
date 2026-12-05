// Brew Buddy chat widget (floating button, bottom-right, on every page).
// Always uses the cheaper "Mine" pipeline; the baseline comparison lives on the Results page.
(() => {
  const fab = document.getElementById('chat-fab'), panel = document.getElementById('chat-panel');
  const log = document.getElementById('chat-log'), form = document.getElementById('chat-form'), input = document.getElementById('chat-q');
  if (!fab) return;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  // ---- open / close ----
  function open() {
    panel.hidden = false;
    requestAnimationFrame(() => panel.classList.add('open'));
    fab.setAttribute('aria-expanded', 'true');
    setTimeout(() => input.focus(), 300);
  }
  function close() {
    panel.classList.remove('open');
    fab.setAttribute('aria-expanded', 'false');
    setTimeout(() => { if (!panel.classList.contains('open')) panel.hidden = true; }, 600);
  }
  const isOpen = () => fab.getAttribute('aria-expanded') === 'true';
  fab.addEventListener('click', () => isOpen() ? close() : open());
  addEventListener('keydown', e => { if (e.key === 'Escape' && isOpen()) close(); });

  // ---- messages ----
  function add(cls, html) {
    const d = document.createElement('div');
    d.className = 'msg ' + cls; d.innerHTML = html;
    log.appendChild(d); log.scrollTop = log.scrollHeight;
    return d;
  }

  async function send(question) {
    if (!isOpen()) open();
    const btn = form.querySelector('.send');
    btn.classList.remove('fly'); void btn.offsetWidth; btn.classList.add('fly');
    add('me', `<p>${esc(question)}</p>`);
    const pending = add('bot typing', '<span></span><span></span><span></span>');
    try {
      const res = await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                            body: JSON.stringify({ question, version: 'mine' }) });
      const r = await res.json();
      pending.remove();
      if (r.error) { add('bot err', `<p>⚠ ${esc(r.error)}</p>`); return; }
      const route = r.route === 'llm' ? 'answered from KB' : r.route;
      add('bot', `<p>${esc(r.answer).replace(/\n/g, '<br>')}</p>
        <div class="meta"><span>${route}</span>
        ${r.kb_ids && r.kb_ids.length ? `<span>KB: ${r.kb_ids.join(', ')}</span>` : ''}
        <span>${r.input_tokens} in / ${r.output_tokens} out</span>
        <span>₹${Number(r.cost_inr).toFixed(4)}</span><span>${r.latency_s}s</span></div>`);
    } catch (e) {
      pending.remove();
      add('bot err', `<p>⚠ ${esc(e)}</p>`);
    }
  }

  form.addEventListener('submit', e => {
    e.preventDefault();
    const q = input.value.trim();
    if (q) { input.value = ''; send(q); }
  });
  panel.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => send(c.textContent.trim())));
  // "Ask Brew Buddy" buttons on product cards, and the footer link
  document.querySelectorAll('[data-ask]').forEach(b => b.addEventListener('click', () => send(b.dataset.ask)));
  document.querySelectorAll('[data-open-chat]').forEach(a => a.addEventListener('click', e => { e.preventDefault(); open(); }));
  // /chat redirects to /?chat=open
  if (new URLSearchParams(location.search).get('chat') === 'open') open();
})();
