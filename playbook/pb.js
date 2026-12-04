/* Wildbark playbook: search, copy, tabs, logo stage, contrast, type tester, grid tool, gallery. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const INDEX = [{"t": "Opening statement", "c": "Foundation", "u": "foundation.html#opening", "x": "", "n": "0.1"}, {"t": "About Wildbark", "c": "Foundation", "u": "foundation.html#about", "x": "Wildbark makes Ideas Seltzer: a non-alcoholic sparkling stack for people who think for a living. Four cans, each called by its lead flavour. This playbook is how the brand gets made: the words, the look and the rules a p", "n": "0.2"}, {"t": "Keywords", "c": "Foundation", "u": "foundation.html#keywords", "x": "", "n": "0.3"}, {"t": "Brand mechanics", "c": "Foundation", "u": "foundation.html#mechanics", "x": "Four mechanics, each a short brief for anyone making something: a photographer, an illustrator, a writer or an agent. Pick one, read its words, then make the piece. Every image in the library belongs to at least one.", "n": "0.4"}, {"t": "Foundation", "c": "Chapter", "u": "foundation.html", "x": "The opening statement, who we are, five words and four briefs.", "n": "00"}, {"t": "Vision and mission", "c": "Brand", "u": "brand.html#vision", "x": "", "n": "1.1"}, {"t": "The idea", "c": "Brand", "u": "brand.html#idea", "x": "The single thought every piece comes back to.", "n": "1.2"}, {"t": "Pillars", "c": "Brand", "u": "brand.html#pillars", "x": "Four things that hold the brand up. Every piece should stand on at least one.", "n": "1.3"}, {"t": "Values", "c": "Brand", "u": "brand.html#values", "x": "What we won't compromise on, even when it would be easier.", "n": "1.4"}, {"t": "Personality", "c": "Brand", "u": "brand.html#personality", "x": "If Wildbark walked into the studio, this is who it would be.", "n": "1.5"}, {"t": "Brand", "c": "Chapter", "u": "brand.html", "x": "Why Wildbark exists, what it stands on, and how it should feel.", "n": "01"}, {"t": "Overview", "c": "Audiences", "u": "audiences.html#overview", "x": "Who we talk to, in order. When a piece can only speak to one, it speaks to the person with the blank page. Five people. The first two are who every public piece is written for. All are invented for the demo; no research ", "n": "2.1"}, {"t": "The fit", "c": "Audiences", "u": "audiences.html#fit", "x": "Who we're built for, who we aren't, and the moment they go looking.", "n": "2.2"}, {"t": "Audiences", "c": "Chapter", "u": "audiences.html", "x": "Five people. The first two are who every public piece is written for.", "n": "02"}, {"t": "Tone principles", "c": "Voice", "u": "voice.html#tone", "x": "Four rules for every line. Full rules live in the kit, voice-and-tone.md.", "n": "3.1"}, {"t": "Say this, not that", "c": "Voice", "u": "voice.html#say-this", "x": "The category talks like a wellness app or a gym. We talk like the person at the next desk. The left column is the habit we avoid. Never use those lines.", "n": "3.2"}, {"t": "The one rule", "c": "Voice", "u": "voice.html#one-rule", "x": "Wildbark can say what the stack is built for: creative energy, flow, ideas. It never promises a result and never uses a medical word. A proof line is about the ingredient, not the drinker, hedged the way the evidence is:", "n": "3.3"}, {"t": "Messaging", "c": "Voice", "u": "voice.html#messaging", "x": "What each audience needs Wildbark to do. Lead with this, then the line.", "n": "3.4"}, {"t": "One-liners and hero statements", "c": "Voice", "u": "voice.html#one-liners", "x": "One-liners say what we are. Hero statements are written for one person at a time.", "n": "3.5"}, {"t": "Taglines", "c": "Voice", "u": "voice.html#taglines", "x": "Each keeps its full stop and appears once per piece. The can lines (front, seam, side) are locked in the pack chapter.", "n": "3.6"}, {"t": "Manifesto", "c": "Voice", "u": "voice.html#manifesto", "x": "Use it whole or not at all.", "n": "3.7"}, {"t": "The tasting note", "c": "Voice", "u": "voice.html#tasting-note", "x": "The loudest bit of the voice. One per can, on the side of the can and on every piece about that can. It describes the taste and claims nothing. Pattern: tastes like [the flavour as a character] did [two small things] and", "n": "3.8"}, {"t": "Voice", "c": "Chapter", "u": "voice.html", "x": "Short, flat, about the work, and honest about what's in the can.", "n": "03"}, {"t": "Wordmark", "c": "Logo", "u": "logo.html#wordmark", "x": "Wildbark is one drawn wordmark, a sharp serif with a trademark. It is the main sign-off on everything we make. Use the master files only. Never retype it in a font, outline it, or rebuild it.", "n": "4.1"}, {"t": "Wordmark, scale", "c": "Logo", "u": "logo.html#scale", "x": "The same mark from a billboard to a cap tag. Below 80 px on screen, use the badge instead.", "n": "4.2"}, {"t": "Tones and colour use", "c": "Logo", "u": "logo.html#tones", "x": "Four tones: ice, sapwood, charcoal and bark. Let the background choose the tone. The wordmark never takes a flavour colour, even on a flavour piece. Flavour lives on the can and behind it.", "n": "4.3"}, {"t": "Misuse", "c": "Logo", "u": "logo.html#misuse", "x": "The mark only works if it's left alone. Ten ways to break it, none of them allowed.", "n": "4.4"}, {"t": "Badge", "c": "Logo", "u": "logo.html#badge", "x": "The W over the bark texture. For the cap, the social avatar and anywhere under 80 px. One master component, Brand/Badge. Square for print and pack, clipped round for avatars.", "n": "4.5"}, {"t": "Bark texture", "c": "Logo", "u": "logo.html#bark", "x": "Four tonal layers of real bark, each at 35%, stacked so it softens toward the edges. One brand tone at a time, behind type or as a field. Master: Brand/Bark texture.", "n": "4.6"}, {"t": "The descriptor", "c": "Logo", "u": "logo.html#descriptor", "x": "The descriptor is one drawn device, Brand/Descriptor. It is never retyped.", "n": "4.7"}, {"t": "Space, size and placement", "c": "Logo", "u": "logo.html#space", "x": "Keep clear space equal to the height of the W. Smallest: 80 px wide on screen, 20 mm in print. On every format the mark sits on the grid margin, bottom left or top left. Never centred on a photo.", "n": "4.8"}, {"t": "Logo", "c": "Chapter", "u": "logo.html", "x": "The wordmark, the badge and the bark. Drawn, never typed.", "n": "04"}, {"t": "Core palette", "c": "Colour", "u": "colour.html#core", "x": "Backgrounds are bark, sapwood, or sapwood with grain. Nothing else goes big. Green is an accent only: the dot on the can and the Finger Lime band. Never a background.", "n": "5.1"}, {"t": "Brown tones", "c": "Colour", "u": "colour.html#browns", "x": "A suite between the ink and the cream, for backgrounds, rules and quiet type. Proposed in the kit; adjusted by eye in Figma before they become tokens.", "n": "5.2"}, {"t": "Flavour colours", "c": "Colour", "u": "colour.html#flavour", "x": "Each can owns one pair: a light top and a deep bottom. They live on the can and behind it. Never on the wordmark, never on body type.", "n": "5.3"}, {"t": "Flavour gradients and grain", "c": "Colour", "u": "colour.html#gradients", "x": "Light to deep, top to bottom, with grain over it. This is the field behind every can. Our pictures already carry film grain. Add Noise/Image only to a picture that feels too polished (D-040).", "n": "5.4"}, {"t": "Pairings", "c": "Colour", "u": "colour.html#pairings", "x": "Type and background pairs that pass. Contrast is worked out from the hex values. 4.5 : 1 or more is safe for small type.", "n": "5.5"}, {"t": "Colour", "c": "Chapter", "u": "colour.html", "x": "Bark and Sapwood carry the brand. Each can brings its own colour.", "n": "05"}, {"t": "Typefaces", "c": "Type", "u": "type.html#faces", "x": "Two faces, one job each. OVR Press, a sharp serif, does the talking. Host Grotesk, a plain sans, does the smalls. The can label, the wordmark and the descriptor are drawn in the ABC Synt faces and are never set as live t", "n": "6.1"}, {"t": "Try the type", "c": "Type", "u": "type.html#tester", "x": "Type a line, pick a face and a size. Line height and tracking come with the size, straight from the saved styles, so they can't be set by hand.", "n": "6.2"}, {"t": "The scale", "c": "Type", "u": "type.html#scale", "x": "Every text layer uses one of these saved styles. If a size isn't here, it's a mistake. A selection from the full scale in the kit's type.md. Click a row to try it above.", "n": "6.3"}, {"t": "Fixed rules", "c": "Type", "u": "type.html#rules", "x": "", "n": "6.4"}, {"t": "Type", "c": "Chapter", "u": "type.html", "x": "Two faces, one job each.", "n": "06"}, {"t": "The grid", "c": "Grid and formats", "u": "grid.html#grid", "x": "Every format runs the same 12 × 12 grid. The margin is 5.5% of the short edge, the gutter a quarter of the margin. Text, images and the wordmark start and stop on grid lines. A module is one column by one row.", "n": "7.1"}, {"t": "Formats", "c": "Grid and formats", "u": "grid.html#formats", "x": "Six sizes cover everything we make. Each has its own grid style with the margin worked out.", "n": "7.2"}, {"t": "Logo placement", "c": "Grid and formats", "u": "grid.html#placement", "x": "On portrait formats the wordmark runs up the edge, exactly six rows long: half the grid. It sits in one of four corners. Some layouts need the wordmark flat. It is then four columns wide and starts on column 1, 5 or 9.", "n": "7.3"}, {"t": "Formats in use", "c": "Grid and formats", "u": "grid.html#in-use", "x": "The same templates with real copy. One flavour per piece, and that flavour's line only. Change the copy in the template's properties. The layout holds.", "n": "7.4"}, {"t": "Grid and formats", "c": "Chapter", "u": "grid.html", "x": "One 12 × 12 grid, scaled to every format.", "n": "07"}, {"t": "Five series", "c": "Photography", "u": "photography.html#series", "x": "Every picture belongs to one of five series. Pick the series first, then the shot. All of them live as components on the Image library page, ready to drop in.", "n": "8.1"}, {"t": "The library", "c": "Photography", "u": "photography.html#library", "x": "Extreme macro, focus-stacked, hit with on-camera flash against a dusk sky. One ingredient, stem and all. Each ingredient gets its own sky and landscape. Never the same background twice.", "n": "8.2"}, {"t": "The pour", "c": "Photography", "u": "photography.html#pour", "x": "One textured tumbler per can, faint tint, the can's own freeze-dried fruit on the rim, a clean matt table, a plain wall, one hard beam of light, no props, tight crop (D-070).", "n": "8.3"}, {"t": "Grade and grain", "c": "Photography", "u": "photography.html#grade", "x": "Our pictures look shot on a compact film camera: hard flash, movement, natural colour. That gives them their grain. They get no noise on top. Add Noise/Image only to a picture that feels too polished, to grit it up. On a", "n": "8.4"}, {"t": "Photography", "c": "Chapter", "u": "photography.html", "x": "Ingredients lit like specimens, and thinking away from the desk.", "n": "08"}, {"t": "The cans", "c": "Packaging", "u": "packaging.html#cans", "x": "Show each can on its own flavour gradient with Noise/Image over it. Label straight on, light from the top left. Same master, four sets of values: band colour, tasting note, flavour line and barcode. Switch the Can mode a", "n": "9.1"}, {"t": "The label, panel by panel", "c": "Packaging", "u": "packaging.html#label", "x": "The 250ml label and the job of each panel. Proportions, faces and sizes hold for every can. A green dot marks a field that changes per flavour. Everything else is fixed.", "n": "9.2"}, {"t": "4-pack and carton", "c": "Packaging", "u": "packaging.html#packs", "x": "The 4-pack is a Bark wrap on its dieline, and the carton follows it (D-076, D-077). Both are proposed. Packs are only ever shown from designed artwork through their 3D views in Figma, never as a generated picture.", "n": "9.3"}, {"t": "Packaging", "c": "Chapter", "u": "packaging.html", "x": "One label, four cans. A new can is a new set of values.", "n": "09"}, {"t": "Social", "c": "Applications", "u": "applications.html#social", "x": "The feed alternates: an ingredient, a moment, a line of type. Never two of the same kind side by side. Each post is a template from the Social page, scaled down. One master per format and kind.", "n": "10.1"}, {"t": "Merch", "c": "Applications", "u": "applications.html#merch", "x": "Things worth keeping, each with one job. Wordmark, badge or a single line, never all three. Tones only: cream on brown, brown on cream, white on charcoal. Print sizes are starting points for the maker.", "n": "10.2"}, {"t": "The website", "c": "Applications", "u": "applications.html#site", "x": "wildbark.world is built from the same kit: every line on it is a kit line or marked as new, and the pictures come from the Image library.", "n": "10.3"}, {"t": "Applications", "c": "Chapter", "u": "applications.html", "x": "Posters, social and the things worth keeping.", "n": "10"}, {"t": "The menu", "c": "Digital", "u": "digital.html#dg-menu", "x": "A dock that hangs from the top. Closed, it is the wordmark and one button. Open, it grows down and turns from Sapwood to Bark, the links stagger in, and the rest dim while one is hovered. It folds itself away a second an", "n": "11.1"}, {"t": "The flavour list", "c": "Digital", "u": "digital.html#dg-flavours", "x": "The four cans as one big list. Hover a name and the page takes on that can's dusk picture, the other names step back, the name turns italic, an Explore button slides in, and the tasting note runs underneath. One flavour ", "n": "11.2"}, {"t": "Buttons and links", "c": "Digital", "u": "digital.html#dg-buttons", "x": "Square corners, caps in Host Grotesk Medium, one arrow. Bark on light grounds, Sapwood on dark ones. Hover darkens; it never changes colour family. Links in a menu slide right behind a short rule. Links in text keep thei", "n": "11.3"}, {"t": "Questions", "c": "Digital", "u": "digital.html#dg-questions", "x": "An accordion in the serif, one rule between each, a plus that turns into a cross. Answers are Host Grotesk at reading size.", "n": "11.4"}, {"t": "The running line", "c": "Digital", "u": "digital.html#dg-line", "x": "The tagline set huge and italic, running on a loop, with one button sat on top. Used once, at the end of a page.", "n": "11.5"}, {"t": "Motion", "c": "Digital", "u": "digital.html#dg-motion", "x": "One ease for almost everything: quick out, long settle. Moves are short and never bounce. Anyone who asks the system for less motion gets none. Ease cubic-bezier(.2, .7, .2, 1). Hover 300 to 500 ms. Panels 600 ms. Runnin", "n": "11.6"}, {"t": "Digital", "c": "Chapter", "u": "digital.html", "x": "The website's moving parts: the menu, the flavour list, buttons, questions and the running line.", "n": "11"}, {"t": "Kits", "c": "Downloads", "u": "downloads.html#kits", "x": "Everything here is built from the kit at the same time as this page, so it is always the current version. Fonts are never included. Each zip carries a README with the demo line and the checks before use.", "n": "12.1"}, {"t": "Downloads", "c": "Chapter", "u": "downloads.html", "x": "Logo kit, colour kit, can renders and the picture library.", "n": "12"}];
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
