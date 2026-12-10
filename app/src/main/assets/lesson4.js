'use strict';
/* MATHELOGIK – Whiteboard: Mattia/Matteo schreibt und zeichnet an die Tafel (man sieht die Schrift entstehen),
   markiert, wischt. Beim Erklären schreibt nur die KI; der Schüler zeigt mit dem Finger auf Stellen. */
(() => {
  const $ = id => document.getElementById(id);
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const SVGNS = 'http://www.w3.org/2000/svg';
  const ROWS = 12;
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
      el('text', { x: 150, y: 290, 'text-anchor': 'middle', 'font-size': 26, fill: ink, 'font-family': 'Caveat, cursive' }, `${z}/${n}`);
    } else if (sk.art === 'bruch_balken') {
      const n = sk.nenner, z = sk.zaehler, rows = Math.max(1, Math.ceil(z / n)), w = 260 / n, h = Math.min(60, 200 / rows);
      for (let rI = 0; rI < rows; rI++) for (let k = 0; k < n; k++) el('rect', { x: 20 + k * w, y: 40 + rI * (h + 14), width: w, height: h, fill: rI * n + k < z ? '#D9CCF7' : '#fff', stroke: ink, 'stroke-width': 2.5 });
      el('text', { x: 150, y: 290, 'text-anchor': 'middle', 'font-size': 26, fill: ink, 'font-family': 'Caveat, cursive' }, `${z}/${n}`);
    } else if (sk.art === 'zahlenstrahl') {
      const lo = sk.von, hi = sk.bis, X = v => 20 + (v - lo) / (hi - lo) * 260;
      el('line', { x1: 10, y1: 150, x2: 292, y2: 150, stroke: '#1F2328', 'stroke-width': 2.5 });
      el('path', { d: 'M292 150 l-10 -6 M292 150 l-10 6', stroke: '#1F2328', 'stroke-width': 2.5, fill: 'none' });
      const span = hi - lo, step = span <= 12 ? 1 : span <= 30 ? 5 : 10;
      for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) { el('line', { x1: X(v), y1: 142, x2: X(v), y2: 158, stroke: '#1F2328', 'stroke-width': 2 }); el('text', { x: X(v), y: 182, 'text-anchor': 'middle', 'font-size': 16, fill: '#1F2328' }, String(+v.toFixed(2))); }
      for (const m of sk.marken || []) { if (m < lo || m > hi) continue; el('circle', { cx: X(m), cy: 150, r: 7, fill: ink }); el('text', { x: X(m), y: 128, 'text-anchor': 'middle', 'font-size': 20, fill: ink, 'font-family': 'Caveat, cursive' }, String(m)); }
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
        el('text', { x: 284, y: 300 - 6, 'text-anchor': 'end', 'font-size': 22, fill: ink, 'font-family': 'Caveat, cursive' }, 'f(x) = ' + sk.term);
      }
    }
    return svg;
  }

  const css = mk('style');
  css.textContent = `
  .ls-board { position: absolute; inset: 0; pointer-events: none; z-index: 2; }
  .ls-b-text { position: absolute; white-space: nowrap; font-family: Caveat, 'Segoe Print', cursive; color: #1F3A93; line-height: 1; font-weight: 600; }
  .ls-b-text.big { color: #6741D9; font-weight: 700; }
  .ls-b-sketch { position: absolute; }
  .ls-b-sketch svg { width: 100%; height: 100%; display: block; }
  .ls-b-mark { position: absolute; pointer-events: none; }
  .ls-b-kreis { border: 3px solid #D9480F; border-radius: 50%; }
  .ls-b-unterstreichen { border-bottom: 3px solid #D9480F; border-radius: 2px; }
  .ls-b-pfeil, .ls-b-haken { font-family: Caveat, cursive; color: #D9480F; font-weight: 700; line-height: 1; }
  .ls-write { animation: lsWrite var(--d, 1s) linear both; }
  @keyframes lsWrite { from { clip-path: inset(-20% 100% -20% 0); } to { clip-path: inset(-20% 0 -20% 0); } }
  .ls-draw { animation: lsDraw 1.4s ease-out both; }
  @keyframes lsDraw { from { clip-path: inset(0 0 100% 0); opacity: .3; } to { clip-path: inset(0 0 0 0); opacity: 1; } }
  .ls-pop { animation: lsPop .5s ease-out both; }
  @keyframes lsPop { from { transform: scale(.4); opacity: 0; } to { transform: scale(1); opacity: 1; } }
  .ls-pointer { position: absolute; inset: 0; z-index: 5; cursor: pointer; touch-action: none; }
  .ls-finger { position: absolute; width: 44px; height: 44px; margin: -22px 0 0 -22px; border-radius: 50%; background: rgba(232, 161, 58, .35); border: 3px solid #E8A13A; pointer-events: none; animation: lsFinger 1.6s ease-out forwards; z-index: 6; }
  @keyframes lsFinger { 0% { transform: scale(.3); opacity: 1; } 70% { transform: scale(1); opacity: 1; } 100% { transform: scale(1.3); opacity: 0; } }
  .ls-lockbar { margin: 4px 0; padding: 7px 12px; border-radius: 10px; background: #FFF8EE; border: 1px solid #E8C9A0; color: #7A4A08; font-size: 15px; }
  html body #k14BigTask, html body .k14-bigtask { font-family: Caveat, 'Segoe Print', cursive !important; font-size: 26px !important; line-height: 1.15; color: #1E2A4A; }
  .ls-locked .inktoolbar { opacity: .35; pointer-events: none; }
  `;
  document.head.append(css);

  function place(el, row, side, rowsTall) {
    const top = (row - 1) / ROWS * 100;
    el.style.top = top + '%';
    el.style.height = (rowsTall / ROWS * 100) + '%';
    if (side === 'rechts') { el.style.left = '52%'; el.style.width = '45%'; }
    else if (side === 'links') { el.style.left = '6%'; el.style.width = '44%'; }
    else { el.style.left = '6%'; el.style.width = '90%'; }
  }
  function renderBoard(wrap, board) {
    if (!wrap) return;
    if (getComputedStyle(wrap).position === 'static') wrap.style.position = 'relative';
    let layer = wrap.querySelector(':scope > .ls-board');
    const sig = JSON.stringify(board || []) + ':' + wrap.clientWidth;
    if (layer && layer.dataset.sig === sig) return;
    if (!layer) { layer = mk('div', 'ls-board'); wrap.append(layer); }
    layer.dataset.sig = sig;
    layer.replaceChildren();
    const H = Math.round((wrap.clientWidth || 480) * 1.25), rowH = H / ROWS;
    layer.style.bottom = 'auto'; layer.style.height = H + 'px'; layer.style.overflow = 'hidden';
    const texts = {};
    let delay = 0;
    for (const it of board || []) {
      const fresh = !seen.has(it.id) && !firstPaint; seen.add(it.id);
      if (it.kind === 'text') {
        const t = mk('div', 'ls-b-text' + (it.big ? ' big' : ''), it.text);
        place(t, it.row, it.side, 1);
        t.style.height = ''; t.style.width = '';
        t.style.fontSize = (rowH * (it.big ? 0.8 : 0.66)) + 'px';
        t.style.top = ((it.row - 1) * rowH + rowH * 0.18) + 'px';
        if (fresh) { t.classList.add('ls-write'); t.style.setProperty('--d', Math.max(0.6, it.text.length * 0.085) + 's'); t.style.animationDelay = delay + 's'; delay += Math.max(0.6, it.text.length * 0.085); }
        layer.append(t); texts[it.row] = t;
      } else if (it.kind === 'sketch') {
        const b = mk('div', 'ls-b-sketch');
        place(b, it.row, it.side, 4);
        b.append(sketchSvg(it.sketch));
        if (fresh) { b.classList.add('ls-draw'); b.style.animationDelay = delay + 's'; delay += 1.4; }
        layer.append(b);
      }
    }
    for (const it of board || []) {
      if (it.kind !== 'mark') continue;
      const fresh = !seen.has(it.id) && !firstPaint; seen.add(it.id);
      const t = texts[it.row];
      const left = t ? t.offsetLeft : wrap.clientWidth * 0.06, w = t ? t.offsetWidth : wrap.clientWidth * 0.4;
      const top = (it.row - 1) * rowH;
      let m;
      if (it.art === 'kreis') { m = mk('div', 'ls-b-mark ls-b-kreis'); Object.assign(m.style, { left: (left - 12) + 'px', top: (top + rowH * 0.05) + 'px', width: (w + 24) + 'px', height: (rowH * 0.9) + 'px' }); }
      else if (it.art === 'unterstreichen') { m = mk('div', 'ls-b-mark ls-b-unterstreichen'); Object.assign(m.style, { left: left + 'px', top: (top + rowH * 0.82) + 'px', width: w + 'px', height: '2px' }); }
      else if (it.art === 'pfeil') { m = mk('div', 'ls-b-mark ls-b-pfeil', '➜'); Object.assign(m.style, { left: Math.max(2, left - rowH * 0.75) + 'px', top: (top + rowH * 0.15) + 'px', fontSize: (rowH * 0.6) + 'px' }); }
      else { m = mk('div', 'ls-b-mark ls-b-haken', '✓'); Object.assign(m.style, { left: (left + w + 10) + 'px', top: (top + rowH * 0.1) + 'px', fontSize: (rowH * 0.7) + 'px' }); }
      if (fresh) { m.classList.add('ls-pop'); m.style.animationDelay = delay + 's'; }
      layer.append(m);
    }
    firstPaint = false;
  }

  /* ---------- Schüler: Erklär-Phase = nur zeigen ---------- */
  function locked(s) { return !!s.ai_allowed && !!s.step && (s.step.phase === 1 || s.step.phase === 2) && s.phase === 'active'; }
  function describe(board, row) {
    const t = (board || []).find(it => it.kind === 'text' && it.row === row);
    if (t) return 'Zeile ' + row + ': „' + t.text + '“';
    const sk = (board || []).find(it => it.kind === 'sketch' && row >= it.row && row < it.row + 4);
    if (sk) return 'die Zeichnung (' + sk.sketch.art.replace('_', ' ') + ', ' + sk.side + ')';
    return 'eine leere Stelle in Zeile ' + row;
  }
  function point(e, wrap) {
    const r = wrap.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    const f = mk('div', 'ls-finger'); f.style.left = x + 'px'; f.style.top = y + 'px'; wrap.append(f); setTimeout(() => f.remove(), 1700);
    const row = Math.min(ROWS, Math.max(1, Math.ceil(y / r.height * ROWS)));
    const what = describe(state && state.board, row);
    const dc = typeof aiChannel !== 'undefined' ? aiChannel : null;
    if (!dc || dc.readyState !== 'open') { const st = $('lsLockbar'); if (st) st.textContent = 'Mattia ist gerade nicht verbunden. Tippe auf „Mikro“.'; return; }
    try { dc.send(JSON.stringify({ type: 'response.cancel' })); } catch (err) { /* egal */ }
    dc.send(JSON.stringify({ type: 'conversation.item.create', item: { type: 'message', role: 'user', content: [{ type: 'input_text', text: 'Der Schüler zeigt mit dem Finger auf ' + what + '. Diesen Schritt versteht er noch nicht ganz. Erkläre genau diesen Schritt nochmal kurz und anders (gern mit der Tafel) und frag dann nach.' }] } }));
    dc.send(JSON.stringify({ type: 'response.create' }));
  }
  function studentBoard(s) {
    const wrap = document.querySelector('#inkpanel .paperwrap'); if (!wrap) return;
    renderBoard(wrap, s.board);
    const lock = locked(s);
    document.body.classList.toggle('ls-locked', lock);
    let p = wrap.querySelector(':scope > .ls-pointer');
    if (lock && !p) { p = mk('div', 'ls-pointer'); p.addEventListener('pointerdown', e => { e.preventDefault(); point(e, wrap); }); wrap.append(p); }
    if (!lock && p) p.remove();
    let bar = $('lsLockbar');
    const host = document.querySelector('.k14-bigbar');
    if (lock && !bar && host) { bar = mk('div', 'ls-lockbar'); bar.id = 'lsLockbar'; (document.getElementById('lsExplain') || host).after(bar); }
    if (bar) { bar.hidden = !lock; if (lock && !/verbunden/.test(bar.textContent)) bar.textContent = (s.ai_name || 'Mattia') + ' schreibt an die Tafel. Du musst nichts schreiben. Tippe auf eine Stelle, wenn du etwas nicht verstehst.'; }
  }
  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      old.apply(this, arguments);
      try { if (state && isStudent()) studentBoard(state); } catch (e) { console.error(e); }
    };
  }
  window.addEventListener('resize', () => { try { if (state && isStudent()) studentBoard(state); } catch (e) { /* egal */ } });

  /* ---------- Lehrkraft sieht die Tafel mit ---------- */
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try {
        for (const s of state.students || []) {
          const c = cards.get(s.id); if (!c || !s.lesson) continue;
          const wrap = c.wrap || (c.c && c.c.querySelector('.teacherpaper'));
          if (wrap) renderBoard(wrap, s.lesson.board);
        }
      } catch (e) { console.error(e); }
    };
  }

  /* ---------- Werkzeuge der KI im Gespräch ---------- */
  const handled = new Set();
  async function runOne(x) {
    const a = JSON.parse(x.arguments || '{}');
    if (x.name === 'tafel_schreiben') return api('board_write', { text: String(a.text || ''), zeile: a.zeile, seite: a.seite, gross: a.gross === true });
    if (x.name === 'tafel_zeichnen') return api('board_draw', { sketch: a, zeile: a.zeile, seite: a.seite });
    if (x.name === 'tafel_markieren') return api('board_mark', { art: a.art, zeile: a.zeile });
    if (x.name === 'tafel_loeschen') return api('board_erase', { was: a.was, zeile: a.zeile });
    if (x.name === 'phase_wechseln') return api('voice_phase', { phase: a.phase });
    return { fehler: 'unbekannt' };
  }
  async function toolCalls(dc, calls) {
    const todo = calls.filter(x => !handled.has(x.call_id));
    if (!todo.length) return;
    todo.forEach(x => handled.add(x.call_id));
    const outs = [];
    for (const x of todo) {
      let out;
      try { out = await runOne(x); } catch (e) { out = { fehler: e.message }; }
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
            const calls = (v.response?.output || []).filter(x => x.type === 'function_call' && x.status === 'completed' && /^(tafel_|phase_wechseln)/.test(x.name));
            if (calls.length) toolCalls(dc, calls);
          }
        });
      } catch (e) { /* egal */ }
      return dc;
    };
  }
})();
