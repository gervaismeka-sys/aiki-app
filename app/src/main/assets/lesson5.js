'use strict';
/* MATHELOGIK V19 – Tafel nach Stundenplan: feste Bereiche (Überschrift, Beispiel links, Bild rechts, Merksatz, Aufgabe),
   Tafel-Seiten zum Zurückblättern, genaues Zeigen bis auf die einzelne Zahl, Mattia führt nach Plan (bewerten → nächster Schritt),
   Lehrkraft sieht und ändert den Plan. */
(() => {
  const $ = id => document.getElementById(id);
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const SVGNS = 'http://www.w3.org/2000/svg';
  const isStudent = () => typeof role !== 'undefined' && role === 'student';
  const live = () => typeof aiPeer !== 'undefined' && !!aiPeer;
  const seen = new Set();
  let firstPaint = true;

  function evalTerm(term, x) {
    // kleiner, sicherer Parser: + - * / ^ ( ) Zahlen, x; implizites Mal (2x, 3(x+1), x(x-1))
    let s = term.replace(/(\d|\))\s*(?=[x(])/g, '$1*').replace(/x\s*(?=[\d(x])/g, 'x*');
    let i = 0;
    const peek = () => s[i], eat = c => { if (s[i] === c) { i++; return true; } return false; };
    function num() { let st = i; while (/[0-9.]/.test(s[i] || '')) i++; return parseFloat(s.slice(st, i)); }
    function atom() {
      if (eat('(')) { const v = expr(); eat(')'); return v; }
      if (eat('x')) return x;
      if (eat('-')) return -pow();
      if (eat('+')) return pow();
      const n = num(); if (Number.isNaN(n)) throw Error('Term'); return n;
    }
    function pow() { let b = atom(); if (eat('^')) { const e = pow(); return Math.pow(b, e); } return b; }
    function term_() { let v = pow(); for (;;) { if (eat('*')) v *= pow(); else if (eat('/')) v /= pow(); else return v; } }
    function expr() { let v = term_(); for (;;) { if (eat('+')) v += term_(); else if (peek() === '-') { i++; v -= term_(); } else return v; } }
    const v = expr(); if (i !== s.length) throw Error('Term'); return v;
  }
  function sketchSvg(sk) {
    const svg = document.createElementNS(SVGNS, 'svg');
    svg.setAttribute('viewBox', '0 0 300 300'); svg.setAttribute('class', 'ls-sketch');
    const el = (tag, attrs, text) => { const n = document.createElementNS(SVGNS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); if (text != null) n.textContent = text; svg.append(n); return n; };
    const ink = '#6741D9';
    if (sk.art === 'bruch_kreis') {
      const n = sk.nenner, z = sk.zaehler, cx = 150, cy = 140, r = 110;
      const whole = Math.max(1, Math.ceil(z / n));
      const rr = whole > 1 ? 60 : r;
      for (let w = 0; w < whole; w++) {
        const ox = whole > 1 ? 75 + (w % 2) * 150 : cx, oy = whole > 1 ? 80 + Math.floor(w / 2) * 140 : cy;
        for (let k = 0; k < n; k++) {
          const a0 = -Math.PI / 2 + k * 2 * Math.PI / n, a1 = a0 + 2 * Math.PI / n;
          const filled = w * n + k < z;
          el('path', { d: `M${ox} ${oy} L${ox + rr * Math.cos(a0)} ${oy + rr * Math.sin(a0)} A${rr} ${rr} 0 0 1 ${ox + rr * Math.cos(a1)} ${oy + rr * Math.sin(a1)} Z`, fill: filled ? '#D9CCF7' : '#fff', stroke: ink, 'stroke-width': 2.5 });
        }
      }
      el('text', { x: 150, y: 290, 'text-anchor': 'middle', 'font-size': 26, fill: ink, 'font-family': 'PatrickHand, Andika, sans-serif' }, `${z}/${n}`);
    } else if (sk.art === 'bruch_balken') {
      const n = sk.nenner, z = sk.zaehler, rows = Math.max(1, Math.ceil(z / n)), w = 260 / n, h = Math.min(70, 200 / rows);
      const tot = rows * (h + 14) - 14, y0 = 125 - tot / 2;
      for (let rI = 0; rI < rows; rI++) for (let k = 0; k < n; k++) el('rect', { x: 20 + k * w, y: y0 + rI * (h + 14), width: w, height: h, fill: rI * n + k < z ? '#D9CCF7' : '#fff', stroke: ink, 'stroke-width': 2.5 });
      el('text', { x: 150, y: y0 + tot + 48, 'text-anchor': 'middle', 'font-size': 34, fill: ink, 'font-family': 'PatrickHand, Andika, sans-serif' }, `${z}/${n}`);
    } else if (sk.art === 'zahlenstrahl') {
      const lo = sk.von, hi = sk.bis, X = v => 20 + (v - lo) / (hi - lo) * 260;
      el('line', { x1: 10, y1: 150, x2: 292, y2: 150, stroke: '#1F2328', 'stroke-width': 2.5 });
      el('path', { d: 'M292 150 l-10 -6 M292 150 l-10 6', stroke: '#1F2328', 'stroke-width': 2.5, fill: 'none' });
      const span = hi - lo, step = span <= 12 ? 1 : span <= 30 ? 5 : 10;
      for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) { el('line', { x1: X(v), y1: 142, x2: X(v), y2: 158, stroke: '#1F2328', 'stroke-width': 2 }); el('text', { x: X(v), y: 182, 'text-anchor': 'middle', 'font-size': 16, fill: '#1F2328' }, String(+v.toFixed(2))); }
      for (const m of sk.marken || []) { if (m < lo || m > hi) continue; el('circle', { cx: X(m), cy: 150, r: 7, fill: ink }); el('text', { x: X(m), y: 128, 'text-anchor': 'middle', 'font-size': 20, fill: ink, 'font-family': 'PatrickHand, Andika, sans-serif' }, String(m)); }
    } else {
      const lo = sk.von ?? -5, hi = sk.bis ?? 5, X = v => 20 + (v - lo) / (hi - lo) * 260;
      let ylo = lo, yhi = hi, pts = [];
      if (sk.art === 'funktion') {
        for (let k = 0; k <= 120; k++) { const x = lo + (hi - lo) * k / 120; let y; try { y = evalTerm(sk.term, x); } catch (e) { y = NaN; } pts.push([x, y]); }
        const ys = pts.map(p => p[1]).filter(Number.isFinite);
        if (ys.length) { ylo = Math.min(lo, Math.floor(Math.min(...ys))); yhi = Math.max(hi, Math.ceil(Math.max(...ys))); if (yhi - ylo > 40) { ylo = Math.max(ylo, -20); yhi = Math.min(yhi, 20); } }
      }
      const Y = v => 280 - (v - ylo) / (yhi - ylo) * 260;
      const stepX = (hi - lo) <= 12 ? 1 : 5, stepY = (yhi - ylo) <= 12 ? 1 : 5;
      for (let v = Math.ceil(lo / stepX) * stepX; v <= hi; v += stepX) el('line', { x1: X(v), y1: 20, x2: X(v), y2: 280, stroke: '#E3E8F0', 'stroke-width': 1 });
      for (let v = Math.ceil(ylo / stepY) * stepY; v <= yhi; v += stepY) el('line', { x1: 20, y1: Y(v), x2: 280, y2: Y(v), stroke: '#E3E8F0', 'stroke-width': 1 });
      const x0 = X(Math.min(hi, Math.max(lo, 0))), y0 = Y(Math.min(yhi, Math.max(ylo, 0)));
      el('line', { x1: 14, y1: y0, x2: 290, y2: y0, stroke: '#1F2328', 'stroke-width': 2 }); el('line', { x1: x0, y1: 290, x2: x0, y2: 10, stroke: '#1F2328', 'stroke-width': 2 });
      el('text', { x: 286, y: y0 - 6, 'font-size': 16, 'text-anchor': 'end' }, 'x'); el('text', { x: x0 + 6, y: 20, 'font-size': 16 }, 'y');
      for (let v = Math.ceil(lo / stepX) * stepX; v <= hi; v += stepX) if (v) el('text', { x: X(v), y: y0 + 16, 'font-size': 11, 'text-anchor': 'middle', fill: '#5B6470' }, String(v));
      for (let v = Math.ceil(ylo / stepY) * stepY; v <= yhi; v += stepY) if (v) el('text', { x: x0 - 4, y: Y(v) + 4, 'font-size': 11, 'text-anchor': 'end', fill: '#5B6470' }, String(v));
      if (pts.length) {
        let d = '', pen = false;
        for (const [x, y] of pts) { if (!Number.isFinite(y) || y < ylo - 1 || y > yhi + 1) { pen = false; continue; } d += (pen ? ' L' : ' M') + X(x).toFixed(1) + ' ' + Y(y).toFixed(1); pen = true; }
        el('path', { d, stroke: ink, 'stroke-width': 3.5, fill: 'none', 'stroke-linecap': 'round' });
        el('text', { x: 284, y: 300 - 6, 'text-anchor': 'end', 'font-size': 22, fill: ink, 'font-family': 'PatrickHand, Andika, sans-serif' }, 'f(x) = ' + sk.term);
      }
    }
    return svg;
  }

  const css = mk('style');
  css.textContent = `
  @font-face { font-family: "PatrickHand"; src: url("/fonts/PatrickHand-Regular.ttf") format("truetype"); font-display: swap; }
  body:not(.ls-ai-off) #lsExplain { display: none !important; }
  body.ls-wbmode #prompt, body.ls-wbmode #k14BigTask { display: none !important; }
  /* Whiteboard: weiß, ohne Linien – Linien nur beim Üben */
  html body.ls-on #student #inkpanel .paperwrap.ls-wb, html body #inkpanel .paperwrap.ls-wb, html body .ls-wb {
    background: #FFFFFF !important; background-image: none !important;
    border: 1px solid #DDE2EA !important; border-radius: 16px !important;
    box-shadow: 0 0 0 5px #EEF1F5, 0 0 0 6px #D5DBE4, 0 10px 26px rgba(30, 41, 59, .12) !important; }
  html body #inkpanel .paperwrap.ls-wb::before { display: none !important; }
  .ls-board2 { position: absolute; left: 0; top: 0; right: 0; pointer-events: none; z-index: 2; overflow: hidden;
    font-family: "PatrickHand", "Andika", "Fredoka", sans-serif; color: #1E3A8A; }
  .lb-kopf { position: absolute; left: 6%; right: 6%; top: 2.6%; text-align: center; white-space: nowrap; overflow: hidden;
    font-family: "Fredoka", "Andika", sans-serif; font-weight: 600; color: #5B3CC4; letter-spacing: .01em; }
  .lb-kopf::after { content: ''; display: block; height: 3px; margin: 3px auto 0; width: 38%; background: linear-gradient(90deg, transparent, #C4B5FD, transparent); border-radius: 2px; }
  .lb-line { position: absolute; white-space: nowrap; overflow: hidden; line-height: 1.15; }
  .lb-line.lb-note { color: #C2410C; font-family: "Fredoka", "Andika", sans-serif; font-weight: 500; }
  .lb-notiz { position: absolute; white-space: nowrap; overflow: hidden; line-height: 1.15; color: #0F766E;
    background: #F0FDFA; border-left: 4px solid #2DD4BF; border-radius: 8px; padding: .08em .45em; box-sizing: border-box; }
  .lb-sep { position: absolute; width: 0; border-left: 2px dashed #E2E8F0; }
  .lb-bild { position: absolute; }
  .lb-bild svg { width: 100%; height: 100%; display: block; }
  .lb-merke { position: absolute; left: 5%; right: 5%; border-left: 6px solid #7C3AED; border-radius: 12px; padding: 1.2% 3%;
    color: #2E1065; background: #F5F3FF; line-height: 1.2; box-sizing: border-box; }
  .lb-merke b, .lb-task b { font-family: "Fredoka", "Andika", sans-serif; font-weight: 600; margin-right: .35em; }
  .lb-merke b { color: #6D28D9; }
  .lb-task { position: absolute; left: 5%; right: 5%; border-left: 6px solid #F59E0B; border-radius: 12px; padding: 1.2% 3%;
    color: #7C2D12; background: #FFF7ED; line-height: 1.2; box-sizing: border-box; }
  .lb-task b { color: #C2410C; }
  .ls-write2 { animation: lsWrite2 var(--d, 1s) linear both; }
  @keyframes lsWrite2 { from { clip-path: inset(-30% 100% -30% 0); } to { clip-path: inset(-30% 0 -30% 0); } }
  .ls-draw2 { animation: lsDraw2 1.4s ease-out both; }
  @keyframes lsDraw2 { from { clip-path: inset(0 0 100% 0); opacity: .3; } to { clip-path: inset(0 0 0 0); opacity: 1; } }
  .ls-pager { position: relative; margin: 0 0 6px auto; width: max-content; z-index: 8; display: flex; gap: 4px; align-items: center; background: rgba(255,255,255,.95); border: 1px solid #DDD6FE; border-radius: 18px; padding: 2px 6px; font-size: 13px; color: #3B2A80; pointer-events: auto; font-family: "Fredoka", "Andika", sans-serif; }
  .ls-pager button { min-height: 30px !important; min-width: 30px !important; padding: 0 6px !important; font-size: 15px !important; border-radius: 15px !important; box-shadow: none !important; background: #fff !important; color: #3B2A80 !important; border: 1px solid #DDD6FE !important; }
  .ls-pager .now { font-size: 12px !important; }
  .ls-oldpage .ls-board2 { background: rgba(255, 253, 246, .97); }
  .ls-pointer2 { position: absolute; inset: 0; z-index: 7; touch-action: none; }
  .ls-plan { font-size: 14px; }
  .ls-plan .ls-pstep { border: 1px solid #E3DCF7; border-radius: 10px; padding: 8px; margin: 6px 0; background: #fff; }
  .ls-plan .ls-pstep.cur { border-color: #6741D9; box-shadow: 0 0 0 2px #EDE7FF; }
  .ls-plan label { display: block; font-size: 12px; color: #5B6470; margin-top: 4px; }
  .ls-plan textarea, .ls-plan input { width: 100%; font-size: 14px; min-height: 34px; }
  .ls-plan textarea { min-height: 54px; }
  `;
  document.head.append(css);

  /* ---------- Whiteboard zeichnen: feste Plätze, nichts übereinander ---------- */
  const SLOT = 7.6, TOP = 13;
  const viewPage = new WeakMap();
  function renderPages(wrap, pages, opts) {
    if (!wrap || !pages) return;
    if (getComputedStyle(wrap).position === 'static') wrap.style.position = 'relative';
    const W = wrap.clientWidth || 480;
    const H = Math.round(Math.min(W * 1.6, Math.max(W * 1.15, wrap.clientHeight || W * 1.25)));
    const last = pages.length - 1;
    let want = viewPage.has(wrap) ? viewPage.get(wrap) : last;
    if (want > last || (opts && opts.follow)) want = last;
    if (wrap.dataset.lastCount !== String(pages.length)) { if (want === Number(wrap.dataset.lastCount || 1) - 1) want = last; wrap.dataset.lastCount = String(pages.length); }
    viewPage.set(wrap, want);
    const page = pages[want] || [];
    let layer = wrap.querySelector(':scope > .ls-board2');
    const sig = JSON.stringify(page) + ':' + W + ':' + H + ':' + want;
    if (!layer) { layer = mk('div', 'ls-board2'); wrap.append(layer); }
    wrap.classList.toggle('ls-oldpage', want !== last);
    if (layer.dataset.sig !== sig) {
      layer.dataset.sig = sig; layer.replaceChildren(); layer.style.height = H + 'px';
      const fs = H * 0.046;
      const hasBild = page.some(x => x.zone === 'bild'), hasNote = page.some(x => x.zone === 'notiz');
      const two = hasBild || hasNote;
      const L0 = 5, LW = two ? 44 : 90, R0 = 52, RW = 43;
      const noteTop = hasBild ? 48 : TOP;
      let delay = 0;
      const anim = (el, it, len) => {
        const fresh = !seen.has(it.id) && !firstPaint && want === last; seen.add(it.id);
        if (!fresh) return;
        if (it.zone === 'bild') { el.classList.add('ls-draw2'); el.style.animationDelay = delay + 's'; delay += 1.4; return; }
        const d = Math.max(0.4, len * 0.05);
        el.classList.add('ls-write2'); el.style.setProperty('--d', d + 's'); el.style.animationDelay = delay + 's'; delay += d;
      };
      const place = (el, l, w, t) => { el.style.left = l + '%'; el.style.width = w + '%'; el.style.top = t + '%'; };
      if (two) { const sep = mk('div', 'lb-sep'); sep.style.left = '50%'; sep.style.top = '12%'; sep.style.height = '57%'; layer.append(sep); }
      for (const it of page) {
        let el;
        if (it.zone === 'kopf') { el = mk('div', 'lb-kopf', it.text); el.style.fontSize = (fs * 1.2) + 'px'; }
        else if (it.zone === 'links') { el = mk('div', 'lb-line' + (it.note ? ' lb-note' : ''), it.text); el.style.fontSize = (it.note ? fs * 0.72 : fs) + 'px'; place(el, L0, LW, TOP + it.slot * SLOT); }
        else if (it.zone === 'notiz') { el = mk('div', 'lb-notiz', it.text); el.style.fontSize = (fs * 0.9) + 'px'; place(el, R0, RW, noteTop + it.slot * SLOT); }
        else if (it.zone === 'bild') { el = mk('div', 'lb-bild'); el.append(sketchSvg(it.sketch)); el.style.left = R0 + 4 + '%'; el.style.width = (RW - 8) + '%'; el.style.top = '12%'; el.style.height = '34%'; }
        else if (it.zone === 'merke') { el = mk('div', 'lb-merke'); el.append(mk('b', null, it.label || 'Merke:'), document.createTextNode(it.text)); el.style.fontSize = (fs * 0.85) + 'px'; el.style.top = '71.5%'; }
        else if (it.zone === 'aufgabe') { el = mk('div', 'lb-task'); el.append(mk('b', null, 'Aufgabe:'), document.createTextNode(it.text)); el.style.fontSize = (fs * 0.82) + 'px'; el.style.top = '84%'; }
        if (!el) continue;
        el.dataset.zone = it.zone; el.dataset.text = it.text || '';
        anim(el, it, (it.text || '').length);
        layer.append(el);
      }
      // passend machen: zu lange Zeilen verkleinern, Kästen untereinander ohne Überlappung
      const fit = el => { let f = parseFloat(el.style.fontSize), n = 0; while (el.scrollWidth > el.clientWidth + 1 && f > 10 && n++ < 30) { f *= 0.93; el.style.fontSize = f + 'px'; } return f; };
      for (const el of layer.querySelectorAll('.lb-kopf')) fit(el);
      for (const sel of ['.lb-line:not(.lb-note)', '.lb-notiz']) {   // gleiche Schriftgröße pro Bereich – ruhiges Bild
        const els = [...layer.querySelectorAll(sel)]; if (!els.length) continue;
        const f = Math.min(...els.map(fit)); els.forEach(el => { el.style.fontSize = f + 'px'; });
      }
      const mer = layer.querySelector('.lb-merke'), task = layer.querySelector('.lb-task');
      if (mer && task) task.style.top = Math.max(H * 0.84, mer.offsetTop + mer.offsetHeight + H * 0.015) + 'px';
      if (task && task.offsetTop + task.offsetHeight > H - 4) {
        let f = parseFloat(task.style.fontSize), n = 0;
        while (task.offsetTop + task.offsetHeight > H - 4 && f > 10 && n++ < 20) { f *= 0.92; task.style.fontSize = f + 'px'; }
      }
      firstPaint = false;
    }
    if (opts && opts.pager) {
      let pg = wrap.previousElementSibling && wrap.previousElementSibling.classList.contains('ls-pager') ? wrap.previousElementSibling : null;
      if (pages.length < 2) { if (pg) pg.remove(); return; }
      if (!pg) {
        pg = mk('div', 'ls-pager');
        const prev = mk('button', null, '◀'), next = mk('button', null, '▶'), lab = mk('span'), now = mk('button', 'now', 'Aktuell');
        for (const b of [prev, next, now]) b.type = 'button';
        prev.onclick = () => { viewPage.set(wrap, Math.max(0, viewPage.get(wrap) - 1)); opts.redraw(); };
        next.onclick = () => { viewPage.set(wrap, Math.min(pages.length - 1, viewPage.get(wrap) + 1)); opts.redraw(); };
        now.onclick = () => { viewPage.set(wrap, 1e9); opts.redraw(); };
        pg.append(prev, lab, next, now); wrap.before(pg);
      }
      pg.children[1].textContent = 'Tafel ' + (want + 1) + '/' + pages.length;
      pg.children[3].hidden = want === last;
    }
  }

  /* ---------- Zeigen: genaue Stelle + Zusammenhang ---------- */
  function tokenAt(el, x, y) {
    const node = [...el.childNodes].reverse().find(n => n.nodeType === 3) || el.firstChild;
    if (!node || node.nodeType !== 3) return '';
    const text = node.textContent, range = document.createRange();
    let hit = -1;
    for (let i = 0; i < text.length; i++) {
      range.setStart(node, i); range.setEnd(node, i + 1);
      const r = range.getBoundingClientRect();
      if (x >= r.left - 2 && x <= r.right + 2) { hit = i; break; }
    }
    if (hit < 0) return '';
    const isNum = c => /[0-9,.\/]/.test(c), isWord = c => /[A-Za-zÄÖÜäöüß]/.test(c);
    const test = isNum(text[hit]) ? isNum : isWord(text[hit]) ? isWord : null;
    if (!test) return text[hit].trim();
    let a = hit, b = hit;
    while (a > 0 && test(text[a - 1])) a--;
    while (b < text.length - 1 && test(text[b + 1])) b++;
    const tok = text.slice(a, b + 1);
    if (test === isNum && tok.includes('/') && /[0-9]/.test(text[hit])) {
      let c = hit, d = hit;
      while (c > a && /[0-9,.]/.test(text[c - 1])) c--;
      while (d < b && /[0-9,.]/.test(text[d + 1])) d++;
      const part = text.slice(c, d + 1), slash = tok.indexOf('/') + a;
      return tok + '“, genauer die ' + part + (c > slash ? ' (Nenner, unten)' : ' (Zähler, oben)') + ',„';
    }
    return tok;
  }
  const ZONE = { kopf: 'die Überschrift', links: 'die Tafelzeile links', notiz: 'deine Notiz rechts', bild: 'die Zeichnung rechts', merke: 'den Merksatz', aufgabe: 'die Aufgabe' };
  function pointAt(e, wrap) {
    const r = wrap.getBoundingClientRect();
    const f = mk('div', 'ls-finger'); f.style.left = (e.clientX - r.left) + 'px'; f.style.top = (e.clientY - r.top) + 'px'; wrap.append(f); setTimeout(() => f.remove(), 1700);
    const layer = wrap.querySelector(':scope > .ls-board2');
    const inside = (el, pad) => { const b = el.getBoundingClientRect(); return e.clientX >= b.left - pad && e.clientX <= b.right + pad && e.clientY >= b.top - pad && e.clientY <= b.bottom + pad; };
    const kids = layer ? [...layer.children].filter(n => n.dataset && n.dataset.zone) : [];
    const hits = kids.filter(n => inside(n, 0)).concat(kids.filter(n => !inside(n, 0) && inside(n, 14)));
    let what;
    if (hits.length) {
      const el = hits[0], z = el.dataset.zone;
      const tok = z === 'bild' ? '' : tokenAt(el, e.clientX, e.clientY);
      what = (tok ? '„' + tok + '“ in ' : '') + ZONE[z] + (el.dataset.text ? ' „' + el.dataset.text + '“' : '');
      what = what.replace(',„“ in', ' in');
    } else what = 'eine leere Stelle auf der Tafel';
    const frage = (state && state.plan_now && state.plan_now.frage) || '';
    const dc = typeof aiChannel !== 'undefined' ? aiChannel : null;
    if (!dc || dc.readyState !== 'open') { const st = $('lsLockbar'); if (st) st.textContent = 'Die Stimme ist gerade nicht verbunden. Tippe auf „Mikro“.'; return; }
    try { dc.send(JSON.stringify({ type: 'response.cancel' })); } catch (err) { /* egal */ }
    dc.send(JSON.stringify({ type: 'conversation.item.create', item: { type: 'message', role: 'user', content: [{ type: 'input_text', text: 'Der Schüler zeigt mit dem Finger auf ' + what + '.' + (frage ? ' Deine letzte Frage war: „' + frage + '“.' : ' Du hast gerade keine Frage gestellt.') + ' Entscheide nach dem Zusammenhang, ob das seine Antwort ist oder ob er dazu eine Frage hat.' }] } }));
    dc.send(JSON.stringify({ type: 'response.create' }));
  }

  /* ---------- Schüler ---------- */
  let planText = '', planKey = '', wasBusy = false;
  async function refreshPlan(s) {
    const pn = s.plan_now || {}; const key = [pn.ready, pn.busy, pn.i, pn.n, pn.art, pn.frage].join('|');
    if (key === planKey) return; planKey = key;
    try { planText = (await api('plan_now')).text || ''; } catch (e) { /* egal */ }
    const dc = typeof aiChannel !== 'undefined' ? aiChannel : null;
    if (wasBusy && pn.ready && !pn.busy && dc && dc.readyState === 'open' && planText) {
      dc.send(JSON.stringify({ type: 'conversation.item.create', item: { type: 'message', role: 'user', content: [{ type: 'input_text', text: 'Der Stundenplan ist jetzt fertig. Leg los. ' + planText }] } }));
      dc.send(JSON.stringify({ type: 'response.create' }));
    }
    wasBusy = !!pn.busy;
  }
  if (typeof sendMethodVoice === 'function') {
    const orig = sendMethodVoice;
    sendMethodVoice = function () {
      try { if (typeof pendingMethodVoice !== 'undefined' && pendingMethodVoice && planText && !pendingMethodVoice.lsPlan) { pendingMethodVoice.context = pendingMethodVoice.context + ' ' + planText; pendingMethodVoice.lsPlan = true; } } catch (e) { /* egal */ }
      return orig.apply(this, arguments);
    };
  }
  function studentPlan(s) {
    const wrap = document.querySelector('#inkpanel .paperwrap'); if (!wrap) return;
    const wb = !!s.ai_allowed && !(s.step && s.step.phase === 3);
    wrap.classList.toggle('ls-wb', wb); document.body.classList.toggle('ls-wbmode', wb);
    const redraw = () => renderPages(wrap, (state && state.pages) || [[]], { pager: true, redraw });
    redraw();
    const lock = !!s.ai_allowed && !!s.step && (s.step.phase === 1 || s.step.phase === 2) && s.phase === 'active';
    let p = wrap.querySelector(':scope > .ls-pointer2');
    if (lock && !p) { p = mk('div', 'ls-pointer2'); p.addEventListener('pointerdown', e => { if (e.target.closest('.ls-pager')) return; e.preventDefault(); pointAt(e, wrap); }); wrap.append(p); }
    if (!lock && p) p.remove();
    const bar = $('lsLockbar');
    if (bar && s.plan_now && s.plan_now.busy && !s.plan_now.ready) bar.textContent = (s.ai_name || 'Mattia') + ' bereitet die Stunde für dich vor …';
    if (s.ai_allowed) refreshPlan(s);
  }
  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      old.apply(this, arguments);
      try { if (state && isStudent()) studentPlan(state); } catch (e) { console.error(e); }
    };
  }
  window.addEventListener('resize', () => { try { if (state && isStudent()) studentPlan(state); } catch (e) { /* egal */ } });

  /* ---------- Stimme: bewerten → nächster Schritt ---------- */
  const handled = new Set();
  const TOOLS = {
    bewerten: a => api('plan_step', { ergebnis: a.ergebnis, beobachtung: String(a.beobachtung || '') }),
    anschreiben: a => api('board_note', { text: String(a.text || '') }),
    beispiel_zeigen: a => api('plan_example', { weg: Number.isInteger(a.weg) ? a.weg : 0, frage: String(a.frage || '') })
  };
  async function runTools(dc, calls) {
    const todo = calls.filter(x => !handled.has(x.call_id)); if (!todo.length) return;
    todo.forEach(x => handled.add(x.call_id));
    const outs = [];
    for (const x of todo) {
      let out;
      try { out = await TOOLS[x.name](JSON.parse(x.arguments || '{}')); if (out && out.naechster_schritt) planText = out.naechster_schritt; }
      catch (e) { out = { fehler: e.message }; }
      outs.push([x.call_id, out]);
    }
    if (typeof poll === 'function') poll().catch(() => {});
    if (dc.readyState !== 'open') return;
    for (const [id, out] of outs) dc.send(JSON.stringify({ type: 'conversation.item.create', item: { type: 'function_call_output', call_id: id, output: JSON.stringify(out) } }));
    dc.send(JSON.stringify({ type: 'response.create' }));
  }
  if (window.RTCPeerConnection) {
    const proto = window.RTCPeerConnection.prototype, orig = proto.createDataChannel;
    proto.createDataChannel = function () {
      const dc = orig.apply(this, arguments);
      try {
        dc.addEventListener('message', e => {
          let v; try { v = JSON.parse(e.data); } catch (err) { return; }
          if (v.type === 'response.done') {
            const calls = (v.response?.output || []).filter(x => x.type === 'function_call' && x.status === 'completed' && TOOLS[x.name]);
            if (calls.length) runTools(dc, calls);
          }
        });
      } catch (e) { /* egal */ }
      return dc;
    };
  }

  /* ---------- Lehrkraft: Tafel mitsehen, Stundenplan sehen und ändern ---------- */
  const planBoxes = new Map();
  function teacherPlan(s) {
    const c = cards.get(s.id), L = s.lesson; if (!c || !L) return;
    const wrap = c.wrap || (c.c && c.c.querySelector('.teacherpaper'));
    if (wrap) { wrap.classList.toggle('ls-wb', !!L.ai_allowed); renderPages(wrap, L.pages || [[]], { follow: true }); }
    const panel = c.c && c.c.querySelector('.ls-panel'); if (!panel) return;
    let box = planBoxes.get(s.id);
    if (!box || !panel.contains(box.root)) {
      const root = mk('details', 'ls-sec ls-plan'); root.append(mk('summary', null, 'Stundenplan (läuft automatisch)'));
      const body = mk('div'); root.append(body);
      const after = panel.querySelector('.ls-end') || panel.lastChild; panel.insertBefore(root, after);
      box = { root, body, sig: '' }; planBoxes.set(s.id, box);
    }
    const sc = L.script, run = L.run || {};
    const sig = JSON.stringify([sc && sc.id, sc && sc.schritte, run.i, run.var, L.script_busy]);
    if (box.sig === sig || box.root.contains(document.activeElement)) return;
    box.sig = sig; box.body.replaceChildren();
    if (L.script_busy && !sc) { box.body.append(mk('p', 'muted', 'Der Plan wird gerade erstellt …')); return; }
    if (!sc) { box.body.append(mk('p', 'muted', 'Noch kein Plan. Er entsteht automatisch, sobald der KI-Tutor an ist.')); return; }
    box.body.append(mk('p', 'muted ls-small', (sc.titel || '') + ' · Quelle: ' + (sc.quelle || '') + (sc.hinweis ? ' · ' + sc.hinweis : '')));
    sc.schritte.forEach((st, i) => {
      const d = mk('details', 'ls-pstep' + (i === run.i ? ' cur' : ''));
      d.open = i === run.i;
      d.append(mk('summary', null, (i + 1) + '. ' + st.art + ' – ' + (st.frage || '').slice(0, 50) + (i === run.i ? '  ← jetzt' + (run.var ? ' (Weg ' + (run.var + 1) + ')' : '') : '')));
      const field = (label, value, area) => { const l = mk('label', null, label); const inp = mk(area ? 'textarea' : 'input'); inp.value = value || ''; l.append(inp); d.append(l); return inp; };
      const f = { links: field('Tafel links (eine Zeile pro Zeile)', (st.links || []).join('\n'), true), sagen: field('Sagt dazu', st.sagen, true), frage: field('Frage', st.frage), erwartet: field('Erwartete Antwort', st.erwartet) };
      if (st.merke || st.art === 'regel') f.merke = field('Merksatz', st.merke);
      if (st.aufgabe || st.art === 'ueben' || st.art === 'pruefen') f.aufgabe = field('Aufgabe', st.aufgabe);
      d.append(mk('p', 'muted ls-small', (st.wege || []).map((w, k) => 'Weg ' + (k + 2) + ': ' + (w.weg || '')).join(' · ') || 'Keine weiteren Wege'));
      const save = mk('button', 'alt ls-mini2', 'Änderung speichern'); save.type = 'button';
      save.onclick = async () => {
        const body = { id: s.id, i, sagen: f.sagen.value, frage: f.frage.value, erwartet: f.erwartet.value, links: f.links.value.split('\n') };
        if (f.merke) body.merke = f.merke.value; if (f.aufgabe) body.aufgabe = f.aufgabe.value;
        try { state = await api('script_edit', body); box.sig = ''; render(); } catch (e) { error(e.message); }
      };
      d.append(save); box.body.append(d);
    });
    const again = mk('button', 'alt', 'Neuen Plan erstellen'); again.type = 'button';
    again.onclick = async () => { if (!confirm('Neuen Stundenplan erstellen? Die Tafel beginnt neu.')) return; try { state = await api('script_new', { id: s.id }); box.sig = ''; render(); } catch (e) { error(e.message); } };
    box.body.append(again);
  }
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try { for (const s of state.students || []) teacherPlan(s); } catch (e) { console.error(e); }
    };
  }
})();
