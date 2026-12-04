/* Wildbark playbook: search, copy, tabs, logo stage, contrast, type tester, grid tool, gallery. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const INDEX = /*SEARCH*/[];
  const V = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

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

  // the dock menu shows once the page header has scrolled away; the bar along the top shows how far down the page you are
  const nav = window.WBNav, hdr = $('.ch-open, .lhero'), prog = $('.pbprog i');
  const onScroll = () => {
    if (nav && !nav.isOpen()) nav.show(!hdr || scrollY > hdr.offsetHeight * 0.8);
    if (prog) { const h = document.documentElement.scrollHeight - innerHeight; prog.style.transform = `scaleX(${h > 0 ? Math.min(scrollY / h, 1) : 0})`; }
  };
  if (nav || prog) { addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', onScroll); onScroll(); }
  // the Index closes on Escape and when a link in it is followed
  const closeSide = () => { if (side && side.classList.contains('open')) { side.classList.remove('open'); if (sb) { sb.setAttribute('aria-expanded', false); sb.focus(); } } };
  document.addEventListener('keydown', ev => { if (ev.key === 'Escape') closeSide(); });
  if (side) side.addEventListener('click', ev => { if (ev.target.closest('a')) closeSide(); });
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
      art.style.background = bg === 'photo' ? V('--photo') + ' center/cover' : bg;
      art.style.color = b.dataset.fg;
    }));
  }

  // contrast
  const cx = $('[data-contrast]');
  if (cx) {
    const L = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
    let fg = cx.dataset.fg, bg = cx.dataset.bg;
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

  // type tester: face and size only; line height and tracking come from the saved style
  const tst = $('[data-tester]');
  if (tst) {
    const D = JSON.parse($('[data-styles]', tst).textContent), STY = D.styles, out = $('[data-out]', tst), sizes = $('[data-sizes]', tst);
    let face = 'serif', cur = null;
    const apply = st => {
      cur = st;
      out.style.fontFamily = st.face === 'serif' ? 'var(--serif)' : 'var(--sans)';
      out.style.fontWeight = st.w;
      out.style.fontSize = `clamp(14px, ${(st.size / 14).toFixed(2)}vw, ${st.size}px)`;
      out.style.lineHeight = st.lh / 100; out.style.letterSpacing = st.tr / 100 + 'em';
      out.style.textTransform = st.caps ? 'uppercase' : 'none';
      $('[data-spec]', tst).innerHTML = `<b>${st.n}</b> ${st.size} / ${st.lh}% / ${st.tr > 0 ? '+' : ''}${st.tr}%<span>${st.use}</span>`;
      $$('[data-face]', tst).forEach(b => b.setAttribute('aria-pressed', b.dataset.face === st.face));
      $$('button', sizes).forEach(b => b.setAttribute('aria-pressed', b.dataset.n === st.n));
    };
    const build = f => {
      face = f;
      const list = STY.filter(s => s.face === f).sort((a, b) => b.size - a.size);
      sizes.innerHTML = list.map(s => `<button type="button" data-n="${s.n}"><b>${s.size}</b><small>${s.n.split('/')[1]}</small></button>`).join('');
      $$('button', sizes).forEach(b => b.addEventListener('click', () => apply(STY.find(s => s.n === b.dataset.n))));
      return list;
    };
    $$('[data-face]', tst).forEach(b => b.addEventListener('click', () => { const l = build(b.dataset.face); apply(l.find(s => s.n === (b.dataset.face === 'sans' ? D.start_sans : D.start)) || l.find(s => s.size <= 96) || l[0]); }));
    const first = build('serif'); apply(first.find(s => s.n === D.start) || first[0]);
    $$('tr[data-style]').forEach(r => r.addEventListener('click', () => {
      const st = STY.find(s => s.n === r.dataset.style); if (!st) return;
      if (st.face !== face) build(st.face); apply(st);
      tst.scrollIntoView({ behavior: 'smooth', block: 'center' }); say('Loaded ' + st.n);
    }));
  }

  // grid tool
  const gt = $('[data-gridtool]');
  if (gt) {
    const svg = $('[data-gsvg]', gt), NS = 'http://www.w3.org/2000/svg';
    const P = gt.dataset; const COLS = +P.cols, ROWS = +P.rows, MARG = +P.margin, GUT = +P.gutter, MROWS = +P.markRows;
    const ink = V('--ink'), page = V('--page'), red = V('--danger');
    const on = gt.querySelector('[data-w][aria-pressed=true]'); let W = +on.dataset.w, H = +on.dataset.h;
    const wm = document.querySelector('.brand .wm');
    const draw = () => {
      const m = Math.round(Math.min(W, H) * MARG), g = m * GUT, cw = (W - 2 * m - (COLS - 1) * g) / COLS, rh = (H - 2 * m - (ROWS - 1) * g) / ROWS;
      svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
      let s = `<rect width="${W}" height="${H}" fill="${page}"/>`;
      if ($('[data-show=cols]', gt).checked) {
        for (let i = 0; i < COLS; i++) s += `<rect x="${m + i * (cw + g)}" y="${m}" width="${cw}" height="${H - 2 * m}" fill="${ink}" opacity=".06"/>`;
        for (let j = 0; j < ROWS; j++) s += `<rect x="${m}" y="${m + j * (rh + g)}" width="${W - 2 * m}" height="${rh}" fill="none" stroke="${red}" stroke-opacity=".35" stroke-width="${Math.max(1, W / 900)}"/>`;
        s += `<rect x="${m}" y="${m}" width="${W - 2 * m}" height="${H - 2 * m}" fill="none" stroke="${ink}" stroke-width="${Math.max(1.5, W / 500)}"/>`;
      }
      if ($('[data-show=mark]', gt).checked && wm) {
        const len = MROWS * rh + (MROWS - 1) * g, vb = wm.viewBox.baseVal, sc = len / vb.width, ht = vb.height * sc;
        const portrait = H > W * 1.05;
        if (portrait) s += `<g transform="translate(${m + ht} ${H - m}) rotate(-90) scale(${sc})" fill="${ink}">${wm.innerHTML}</g>`;
        else { const w4 = (COLS / 3) * cw + (COLS / 3 - 1) * g, s4 = w4 / vb.width; s += `<g transform="translate(${m} ${H - m - vb.height * s4}) scale(${s4})" fill="${ink}">${wm.innerHTML}</g>`; }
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

/* Digital chapter: flavour list hover and the ease demo */
(() => {
  const sel = document.querySelector('.dg-selt');
  if (sel) {
    const lis = [...sel.querySelectorAll('li')], bgs = [...sel.querySelectorAll('.dbg')];
    const hot = li => {
      lis.forEach(l => l.classList.toggle('hot', l === li));
      bgs.forEach(b => b.classList.toggle('on', !!li && b.dataset.bg === li.dataset.can));
      sel.classList.toggle('hovering', !!li);
    };
    lis.forEach(li => {
      li.querySelector('.dname').addEventListener('mouseenter', () => hot(li));
      li.querySelector('.dname').addEventListener('focus', () => hot(li));
      li.querySelector('.dname').addEventListener('click', () => hot(li));
    });
    sel.querySelector('ul').addEventListener('mouseleave', () => hot(null));
  }
  const ez = document.querySelector('[data-ease]');
  if (ez) ez.querySelector('[data-play]').addEventListener('click', () => {
    ez.classList.remove('go'); void ez.offsetWidth; ez.classList.add('go');
  });
})();
