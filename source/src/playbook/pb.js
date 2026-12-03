/* Wildbark playbook: search, copy, tabs, logo stage, contrast, type tester, grid tool, gallery. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const INDEX = /*SEARCH*/[];

  // toast + copy
  const toast = $('[data-toast]'); let tt;
  const say = m => { toast.textContent = m; toast.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => toast.classList.remove('on'), 1600); };
  document.addEventListener('click', ev => {
    const b = ev.target.closest('[data-copy]'); if (!b) return;
    const v = b.dataset.copy;
    (navigator.clipboard ? navigator.clipboard.writeText(v) : Promise.reject()).then(() => say('Copied ' + (v.length > 40 ? 'to clipboard' : v)), () => say(v));
  });

  // sidebar (mobile) + active section
  const side = $('[data-side]'), sb = $('[data-side-toggle]');
  if (sb && side) sb.addEventListener('click', () => { const o = side.classList.toggle('open'); sb.setAttribute('aria-expanded', o); });
  const secLinks = $$('.side .secs a');
  if (secLinks.length && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) secLinks.forEach(a => a.classList.toggle('on', a.hash === '#' + en.target.id)); }), { rootMargin: '-30% 0px -60% 0px' });
    $$('.sec').forEach(s => io.observe(s));
  }

  // search
  const box = $('[data-search]'), inp = $('[data-search-input]'), list = $('[data-search-results]');
  let sel = 0, hits = [];
  const render = () => {
    const q = inp.value.trim().toLowerCase();
    const words = q.split(/\s+/).filter(Boolean);
    hits = !q ? INDEX.filter(i => i.c === 'Chapter') : INDEX.map(i => {
      const h = (i.t + ' ' + i.c).toLowerCase(), x = i.x.toLowerCase();
      let s = 0; for (const w of words) { if (h.includes(w)) s += 3; else if (x.includes(w)) s += 1; else return null; }
      return [s, i];
    }).filter(Boolean).sort((a, b) => b[0] - a[0]).map(a => a[1]).slice(0, 12);
    sel = 0;
    list.innerHTML = hits.length ? hits.map((h, k) => `<li><a href="${h.u}" aria-selected="${k === 0}"><b>${h.n}</b><strong>${h.t}</strong><span>${h.c === 'Chapter' ? h.x : h.c + ' · ' + h.x}</span></a></li>`).join('') : '<li class="empty">Nothing found. Try colour, misuse or tasting note.</li>';
  };
  const open = () => { box.hidden = false; inp.value = ''; render(); inp.focus(); document.body.style.overflow = 'hidden'; };
  const close = () => { box.hidden = true; document.body.style.overflow = ''; };
  $$('[data-search-open]').forEach(b => b.addEventListener('click', open));
  box.addEventListener('click', e => { if (e.target === box) close(); });
  inp.addEventListener('input', render);
  inp.addEventListener('keydown', e => {
    const as = $$('a', list);
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + as.length) % as.length; as.forEach((a, k) => a.setAttribute('aria-selected', k === sel)); as[sel]?.scrollIntoView({ block: 'nearest' }); }
    if (e.key === 'Enter' && as[sel]) { location.href = as[sel].href; close(); }
  });
  list.addEventListener('click', e => { if (e.target.closest('a')) close(); });
  document.addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); box.hidden ? open() : close(); }
    else if (e.key === '/' && box.hidden && !e.target.closest('input,textarea,[contenteditable]')) { e.preventDefault(); open(); }
    else if (e.key === 'Escape') { if (!box.hidden) close(); const lb = $('.lb'); if (lb) lb.remove(); }
  });

  // tabs (tasting note, cans)
  const tabs = (btnAttr, paneAttr) => $$(`[${btnAttr}]`).forEach(b => b.addEventListener('click', () => {
    const v = b.getAttribute(btnAttr), wrap = b.closest('.tn,.cans');
    $$(`[${btnAttr}]`, wrap).forEach(x => x.setAttribute('aria-selected', x === b));
    $$(`[${paneAttr}]`, wrap).forEach(p => p.hidden = p.getAttribute(paneAttr) !== v);
  }));
  tabs('data-tn', 'data-tn-pane'); tabs('data-can', 'data-can-pane');

  // logo stage
  const stage = $('[data-stage]');
  if (stage) {
    const art = $('.stage-art', stage);
    $$('[data-bg]', stage).forEach(b => b.addEventListener('click', () => {
      $$('[data-bg]', stage).forEach(x => x.setAttribute('aria-pressed', x === b));
      const bg = b.dataset.bg;
      art.style.background = bg === 'photo' ? 'url(../img/dusk-fl-2.jpg) center/cover' : bg;
      art.style.color = b.dataset.fg;
    }));
  }

  // contrast
  const cx = $('[data-contrast]');
  if (cx) {
    const L = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
    let fg = '#f0eddd', bg = '#322222';
    const upd = () => {
      const a = L(fg), b = L(bg), r = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
      const pv = $('.cx-prev', cx); pv.style.background = bg; pv.style.color = fg;
      $('[data-cx-ratio]', cx).textContent = r.toFixed(1) + ' : 1';
      $('[data-cx-verdict]', cx).textContent = fg === bg ? 'Same colour.' : r >= 7 ? 'Passes for all type.' : r >= 4.5 ? 'Passes for small type.' : r >= 3 ? 'Large type only (24 px and up).' : 'Fails. Don\'t use this pair.';
      $$('[data-fg]', cx).forEach(x => x.setAttribute('aria-pressed', x.dataset.fg === fg));
      $$('[data-bg]', cx).forEach(x => x.setAttribute('aria-pressed', x.dataset.bg === bg));
    };
    cx.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.fg) fg = b.dataset.fg; if (b.dataset.bg) bg = b.dataset.bg; upd(); });
    upd();
  }

  // type tester
  const tst = $('[data-tester]');
  if (tst) {
    const out = $('[data-out]', tst), st = { face: 'serif', size: 96, lh: 98, tr: -3 }, def = { ...st };
    const apply = () => {
      out.style.fontFamily = st.face === 'serif' ? 'var(--serif)' : 'var(--sans)';
      out.style.fontWeight = st.face === 'serif' ? 400 : 500;
      out.style.fontSize = `clamp(14px, ${st.size / 14}vw, ${st.size}px)`;
      out.style.lineHeight = st.lh / 100; out.style.letterSpacing = st.tr / 100 + 'em';
      ['size', 'lh', 'tr'].forEach(k => { $(`[data-k=${k}]`, tst).value = st[k]; $(`[data-o=${k}]`, tst).textContent = st[k]; });
      $$('[data-face]', tst).forEach(b => b.setAttribute('aria-pressed', b.dataset.face === st.face));
    };
    $$('[data-k]', tst).forEach(r => r.addEventListener('input', () => { st[r.dataset.k] = +r.value; apply(); }));
    $$('[data-face]', tst).forEach(b => b.addEventListener('click', () => { st.face = b.dataset.face; apply(); }));
    $('[data-reset]', tst).addEventListener('click', () => { Object.assign(st, def); out.textContent = 'For the second half of the brainstorm.'; apply(); });
    $$('tr[data-style]').forEach(r => r.addEventListener('click', () => {
      Object.assign(st, { face: r.dataset.face, size: +r.dataset.size, lh: +r.dataset.lh, tr: +r.dataset.tr }); apply();
      tst.scrollIntoView({ behavior: 'smooth', block: 'center' }); say('Loaded ' + r.querySelector('th').textContent);
    }));
    apply();
  }

  // grid tool
  const gt = $('[data-gridtool]');
  if (gt) {
    const svg = $('[data-gsvg]', gt), NS = 'http://www.w3.org/2000/svg';
    let W = 1080, H = 1350;
    const wm = document.querySelector('.brand .wm');
    const draw = () => {
      const m = Math.round(Math.min(W, H) * .055), g = m / 4, cw = (W - 2 * m - 11 * g) / 12, rh = (H - 2 * m - 11 * g) / 12;
      svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
      let s = `<rect width="${W}" height="${H}" fill="#f0eddd"/>`;
      if ($('[data-show=cols]', gt).checked) {
        for (let i = 0; i < 12; i++) s += `<rect x="${m + i * (cw + g)}" y="${m}" width="${cw}" height="${H - 2 * m}" fill="#322222" opacity=".06"/>`;
        for (let j = 0; j < 12; j++) s += `<rect x="${m}" y="${m + j * (rh + g)}" width="${W - 2 * m}" height="${rh}" fill="none" stroke="#b3322a" stroke-opacity=".35" stroke-width="${Math.max(1, W / 900)}"/>`;
        s += `<rect x="${m}" y="${m}" width="${W - 2 * m}" height="${H - 2 * m}" fill="none" stroke="#322222" stroke-width="${Math.max(1.5, W / 500)}"/>`;
      }
      if ($('[data-show=mark]', gt).checked && wm) {
        const len = 6 * rh + 5 * g, vb = wm.viewBox.baseVal, sc = len / vb.width, ht = vb.height * sc;
        const portrait = H > W * 1.05;
        if (portrait) s += `<g transform="translate(${m + ht} ${H - m}) rotate(-90) scale(${sc})" fill="#322222">${wm.innerHTML}</g>`;
        else { const w4 = 4 * cw + 3 * g, s4 = w4 / vb.width; s += `<g transform="translate(${m} ${H - m - vb.height * s4}) scale(${s4})" fill="#322222">${wm.innerHTML}</g>`; }
      }
      svg.innerHTML = s;
      $('[data-g=m]', gt).textContent = m + ' px'; $('[data-g=g]', gt).textContent = Math.round(g) + ' px';
      $('[data-g=mod]', gt).textContent = Math.round(cw) + ' × ' + Math.round(rh) + ' px';
    };
    $$('[data-w]', gt).forEach(b => b.addEventListener('click', () => { W = +b.dataset.w; H = +b.dataset.h; $$('[data-w]', gt).forEach(x => x.setAttribute('aria-pressed', x === b)); draw(); }));
    $$('[data-show]', gt).forEach(c => c.addEventListener('change', draw));
    draw();
  }

  // gallery filter + lightbox
  $$('[data-filter]').forEach(b => b.addEventListener('click', () => {
    $$('[data-filter]').forEach(x => x.setAttribute('aria-pressed', x === b));
    $$('.gallery li').forEach(li => li.hidden = b.dataset.filter !== 'all' && li.dataset.series !== b.dataset.filter);
  }));
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-lb]'); if (!b) return;
    const d = document.createElement('div'); d.className = 'lb'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', b.dataset.cap);
    d.innerHTML = `<button class="lb-x" type="button">Close</button><figure><img src="${b.dataset.lb}" alt=""><p>${b.dataset.cap} · <a href="${b.dataset.lb}" download>Download</a></p></figure>`;
    d.addEventListener('click', ev => { if (ev.target === d || ev.target.closest('.lb-x')) d.remove(); });
    document.body.appendChild(d); $('.lb-x', d).focus();
  });
})();
