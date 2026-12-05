/* Profile page: photo editor (pick -> drag/zoom inside a circle -> upload a 400x400 JPEG),
   the saved-message toast, and a little highlight on the section you jumped to. */
(() => {
  const $ = id => document.getElementById(id);
  const file = $('pf-file'), dlg = $('pf-editor'), canvas = $('pf-canvas'), zoom = $('pf-zoom'), err = $('pf-photo-error');
  const save = $('pf-save-photo'), ctx = canvas.getContext('2d');
  const S = canvas.width;                    // canvas is square
  let img = null, scale = 1, base = 1, x = 0, y = 0;   // x, y: image centre offset from canvas centre (canvas px)

  // ---------- open ----------
  const pick = () => { file.value = ''; file.click(); };
  $('pf-pick').addEventListener('click', pick);
  $('pf-choose').addEventListener('click', pick);
  file.addEventListener('change', () => {
    const f = file.files[0];
    if (!f) return;
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) return showError('Please choose a JPG, PNG or WebP photo.', true);
    if (f.size > 15 * 1024 * 1024) return showError('That photo is very large. Please pick one under 15 MB.', true);
    const url = URL.createObjectURL(f), im = new Image();
    im.onload = () => {
      img = im; base = S / Math.min(im.width, im.height);   // "cover" the circle at zoom 1
      scale = 1; x = y = 0; zoom.value = 1; err.hidden = true;
      draw();
      if (!dlg.open) { dlg.classList.remove('closing'); dlg.showModal(); document.documentElement.classList.add('dialog-open'); }
    };
    im.onerror = () => showError("We couldn't read that photo. Try another one.", true);
    im.src = url;
  });
  function showError(msg, openIfClosed) {
    err.textContent = msg; err.hidden = false;
    if (openIfClosed && !dlg.open) {           // no image to edit: show the message in a toast instead
      err.hidden = true; toast(msg, true);
    }
  }

  // ---------- draw ----------
  function clamp() {                          // keep the circle covered by the image
    const w = img.width * base * scale, h = img.height * base * scale;
    x = Math.max(Math.min(x, (w - S) / 2), -(w - S) / 2);
    y = Math.max(Math.min(y, (h - S) / 2), -(h - S) / 2);
  }
  function draw() {
    if (!img) return;
    clamp();
    const w = img.width * base * scale, h = img.height * base * scale;
    ctx.clearRect(0, 0, S, S);
    ctx.drawImage(img, S / 2 - w / 2 + x, S / 2 - h / 2 + y, w, h);
  }
  zoom.addEventListener('input', () => { scale = +zoom.value; draw(); });

  // drag (mouse + touch via pointer events); positions are converted from CSS px to canvas px
  let drag = null;
  canvas.addEventListener('pointerdown', e => { drag = { px: e.clientX, py: e.clientY, x, y }; canvas.setPointerCapture(e.pointerId); canvas.classList.add('grab'); });
  canvas.addEventListener('pointermove', e => {
    if (!drag) return;
    const k = S / canvas.getBoundingClientRect().width;
    x = drag.x + (e.clientX - drag.px) * k; y = drag.y + (e.clientY - drag.py) * k; draw();
  });
  const end = () => { drag = null; canvas.classList.remove('grab'); };
  canvas.addEventListener('pointerup', end); canvas.addEventListener('pointercancel', end);
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    scale = Math.min(4, Math.max(1, scale - e.deltaY * 0.0015)); zoom.value = scale; draw();
  }, { passive: false });
  canvas.tabIndex = 0;                        // arrow keys nudge the photo
  canvas.addEventListener('keydown', e => {
    const d = { ArrowLeft: [8, 0], ArrowRight: [-8, 0], ArrowUp: [0, 8], ArrowDown: [0, -8] }[e.key];
    if (d) { e.preventDefault(); x += d[0]; y += d[1]; draw(); }
  });

  // ---------- save ----------
  save.addEventListener('click', () => {
    if (!img) return;
    const out = document.createElement('canvas'); out.width = out.height = 400;
    const o = out.getContext('2d'); o.fillStyle = '#2a1608'; o.fillRect(0, 0, 400, 400);
    o.drawImage(canvas, 0, 0, 400, 400);
    save.disabled = true; save.textContent = 'Saving…'; err.hidden = true;
    out.toBlob(async blob => {
      const body = new FormData(); body.append('photo', blob, 'photo.jpg');
      try {
        const r = await fetch('/profile/photo', { method: 'POST', body });
        const data = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
        sessionStorage.setItem('pfNotice', 'Your photo is updated.');
        location.reload();                    // header avatar + page both pick up the new photo
      } catch (e) {
        showError(e.message); save.disabled = false; save.textContent = 'Save photo';
      }
    }, 'image/jpeg', 0.88);
  });

  // ---------- close ----------
  function close() {
    if (!dlg.open || dlg.classList.contains('closing')) return;
    dlg.classList.add('closing');
    setTimeout(() => { dlg.classList.remove('closing'); dlg.close(); document.documentElement.classList.remove('dialog-open'); }, 260);
  }
  dlg.addEventListener('cancel', e => { e.preventDefault(); close(); });
  dlg.addEventListener('click', e => { if (e.target === dlg || e.target.closest('[data-close]')) close(); });

  // ---------- toast + section highlight ----------
  function toast(msg, bad) {
    let t = $('pf-toast');
    if (!t) { t = document.createElement('div'); t.id = 'pf-toast'; t.className = 'pf-toast'; t.setAttribute('role', 'status'); document.body.append(t); }
    t.textContent = msg; t.classList.toggle('bad', !!bad);
    t.classList.remove('bye'); void t.offsetWidth; t.classList.add('show');
    clearTimeout(t._h); t._h = setTimeout(() => t.classList.add('bye'), 3500);
  }
  const stored = sessionStorage.getItem('pfNotice');
  if (stored) { sessionStorage.removeItem('pfNotice'); toast(stored); }
  else if ($('pf-toast')) toast($('pf-toast').textContent);

  // ---------- sections: the left menu shows one section at a time ----------
  const panel = document.querySelector('.pf-panel'), links = [...document.querySelectorAll('.pf-nav a[data-pane]')];
  const panes = [...document.querySelectorAll('.pf-pane')];
  function show(name, scroll) {
    if (!panes.some(p => p.dataset.pane === name)) name = panel.dataset.active;
    panes.forEach(p => p.classList.toggle('on', p.dataset.pane === name));
    links.forEach(a => { a.classList.toggle('on', a.dataset.pane === name); a.toggleAttribute('aria-current', a.dataset.pane === name); });
    if (scroll && innerWidth < 760) document.querySelector('.pf-main').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  panel.classList.add('js');
  const fromHash = () => location.hash.slice(1);
  // an error on the page wins over the link you came in on
  show(document.querySelector('.pf-pane .pf-error') ? panel.dataset.active : (fromHash() === 'photo' ? 'details' : fromHash()));
  if (fromHash() === 'photo') document.querySelector('.pf-cam').classList.add('ping');   // came from "Edit photo": point at the camera
  links.forEach(a => a.addEventListener('click', e => {
    e.preventDefault(); history.replaceState(null, '', '#' + a.dataset.pane); show(a.dataset.pane, true);
  }));
  addEventListener('hashchange', () => fromHash() === 'photo' ? pick() : show(fromHash()));   // header menu while already here

  // close: go back to the page you came from (same site), else home
  $('pf-close').addEventListener('click', e => {
    let from = null; try { from = document.referrer && new URL(document.referrer); } catch {}
    if (from && from.origin === location.origin && !from.pathname.startsWith('/profile') && !from.pathname.startsWith('/login')) {
      e.preventDefault(); e.stopPropagation(); location.href = from.href;
    }
  });

  // a form with an error: put the cursor in it
  const bad = document.querySelector('.pf-pane .pf-error');
  if (bad) bad.closest('.pf-pane').querySelector('input:not([type=hidden]):not([disabled])').focus({ preventScroll: true });
})();
