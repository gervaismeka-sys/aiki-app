'use strict';
/* AIKI V17 – Unterricht wie mit einer Lehrkraft.
   Schüler: schlichte Tafel (Blatt, Werkzeuge, Hinweis in Stufen, Lehrer rufen, Ton, AIKI nur wenn erlaubt).
   Lehrkraft: Planen (Inhalte + Reihenfolge), Stunde vorbereiten, Lernschritt steuern, AIKI freigeben,
   Co-Pilot (liest mit, hört auf Wunsch zu, schreibt Hinweise), Stundenabschluss als Notiz. */
(() => {
  const $ = id => document.getElementById(id);
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const btn = (text, cls, onclick, label) => { const b = mk('button', cls, text); b.type = 'button'; if (label) b.setAttribute('aria-label', label); b.onclick = onclick; return b; };
  const SVGNS = 'http://www.w3.org/2000/svg';
  const isStudent = () => typeof role !== 'undefined' && role === 'student';
  const isTeacher = () => typeof role !== 'undefined' && role === 'teacher';
  const STEP = { 0: 'Vorwissen', 1: 'Erklären', 2: 'Erklären', 3: 'Üben', 4: 'Probe', 5: 'Probe', 6: 'Geschafft' };
  document.body.classList.add('ls-on');

  /* ================= Skizzen (von AIKI gezeichnet) ================= */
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
  function renderSketches(wrap, sketches) {
    if (!wrap) return;
    let layer = wrap.querySelector(':scope > .ls-sketches');
    const sig = JSON.stringify(sketches || []);
    if (layer && layer.dataset.sig === sig) return;
    if (!layer) { layer = mk('div', 'ls-sketches'); wrap.append(layer); }
    layer.dataset.sig = sig; layer.replaceChildren();
    for (const sk of sketches || []) { const box = mk('div', 'ls-sketch-box ls-' + sk.ort); box.append(sketchSvg(sk)); layer.append(box); }
  }

  /* ================= Mathe-Werkzeuge auf dem Blatt ================= */
  let tool = '';
  function setupTools() {
    const tb = document.querySelector('#inkpanel .inktoolbar'), wrap = document.querySelector('#inkpanel .paperwrap');
    if (!tb || !wrap || tb.dataset.ls || typeof canvas === 'undefined' || typeof ctx === 'undefined') return;
    tb.dataset.ls = '1';
    const over = mk('canvas', 'ls-shape'); over.width = canvas.width; over.height = canvas.height; wrap.append(over);
    const oc = over.getContext('2d');
    const ICON = {
      line: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 20L20 4"/><circle cx="4" cy="20" r="1.6"/><circle cx="20" cy="4" r="1.6"/></svg>',
      circle: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/></svg>',
      axes: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M3 13h18M11 21V3M18 10l3 3-3 3M8 6l3-3 3 3"/></svg>'
    };
    const LABEL = { line: 'Lineal: gerade Linie', circle: 'Zirkel: Kreis (Mitte antippen, dann ziehen)', axes: 'Koordinatensystem (an die Stelle tippen)' };
    const BOX = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21L21 3"/><path d="M6 18l2 2M9 15l2 2M12 12l2 2M15 9l2 2"/><circle cx="17" cy="17" r="4"/></svg>';
    const NAME = { line: 'Lineal', circle: 'Zirkel', axes: 'Koordinatensystem' };
    const wrapT = mk('div', 'ls-toolwrap');
    const main = btn('', 'alt ls-tool ls-toolmain', () => menu.hidden = !menu.hidden, 'Werkzeuge'); main.innerHTML = BOX; main.title = 'Werkzeuge';
    const menu = mk('div', 'ls-toolmenu'); menu.hidden = true; menu.setAttribute('role', 'menu');
    const tools = Object.keys(ICON).map(k => { const b = btn('', 'ls-toolitem', () => { pick(tool === k ? '' : k); menu.hidden = true; }, LABEL[k]); b.innerHTML = ICON[k] + '<span>' + NAME[k] + '</span>'; b.dataset.tool = k; b.setAttribute('role', 'menuitem'); return b; });
    menu.append(mk('div', 'ls-toolhead', 'Werkzeuge'), ...tools);
    wrapT.append(main, menu);
    const erase = $('erase'); (erase || tb.lastChild).after(wrapT);
    document.addEventListener('pointerdown', e => { if (!menu.hidden && !wrapT.contains(e.target)) menu.hidden = true; });
    function pick(k) {
      tool = k;
      over.style.pointerEvents = k ? 'auto' : 'none';
      for (const b of tools) b.setAttribute('aria-pressed', String(b.dataset.tool === k));
      main.innerHTML = k ? ICON[k] : BOX; main.setAttribute('aria-pressed', String(!!k)); main.title = k ? NAME[k] + ' aktiv' : 'Werkzeuge';
      const ps = $('paperstatus'); if (ps && k) ps.textContent = LABEL[k];
    }
    for (const id of ['pen', 'erase']) $(id)?.addEventListener('click', () => pick(''));
    document.addEventListener('click', e => { if (e.target.closest?.('.k14-pen')) pick(''); });
    const pt = e => { const r = over.getBoundingClientRect(); return [(e.clientX - r.left) * over.width / r.width, (e.clientY - r.top) * over.height / r.height]; };
    const color = () => document.querySelector('.k14-pen[aria-pressed="true"]')?.dataset.color || '#2B44A8';
    function drawShape(c, k, a, b, preview) {
      c.save(); c.lineWidth = 3.2; c.lineCap = 'round'; c.strokeStyle = preview ? '#6B7FCF' : color(); c.fillStyle = c.strokeStyle;
      if (preview) c.setLineDash([10, 8]);
      if (k === 'line') { c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke(); }
      if (k === 'circle') { const r = Math.hypot(b[0] - a[0], b[1] - a[1]); c.beginPath(); c.arc(a[0], a[1], r, 0, 2 * Math.PI); c.stroke(); c.beginPath(); c.arc(a[0], a[1], 3, 0, 2 * Math.PI); c.fill(); }
      if (k === 'axes') {
        const u = 32, n = 5, [x, y] = a; c.lineWidth = 2.4;
        c.beginPath(); c.moveTo(x - n * u - 10, y); c.lineTo(x + n * u + 14, y); c.moveTo(x, y + n * u + 10); c.lineTo(x, y - n * u - 14); c.stroke();
        c.beginPath(); c.moveTo(x + n * u + 14, y); c.lineTo(x + n * u + 4, y - 6); c.moveTo(x + n * u + 14, y); c.lineTo(x + n * u + 4, y + 6);
        c.moveTo(x, y - n * u - 14); c.lineTo(x - 6, y - n * u - 4); c.moveTo(x, y - n * u - 14); c.lineTo(x + 6, y - n * u - 4); c.stroke();
        c.font = '15px sans-serif'; c.textAlign = 'center'; c.lineWidth = 1.6;
        for (let k2 = -n; k2 <= n; k2++) { if (!k2) continue; c.beginPath(); c.moveTo(x + k2 * u, y - 5); c.lineTo(x + k2 * u, y + 5); c.moveTo(x - 5, y - k2 * u); c.lineTo(x + 5, y - k2 * u); c.stroke(); if (!preview) { c.fillText(String(k2), x + k2 * u, y + 20); c.textAlign = 'right'; c.fillText(String(k2), x - 8, y - k2 * u + 5); c.textAlign = 'center'; } }
        if (!preview) { c.font = '18px sans-serif'; c.fillText('x', x + n * u + 12, y - 10); c.fillText('y', x + 14, y - n * u - 8); }
      }
      c.restore();
    }
    let start = null, pid = null;
    over.addEventListener('pointerdown', e => {
      if (!tool || (typeof paperActive === 'function' && !paperActive())) return;
      e.preventDefault(); pid = e.pointerId; over.setPointerCapture(pid); start = pt(e);
      if (tool === 'axes') { oc.clearRect(0, 0, over.width, over.height); drawShape(oc, 'axes', start, start, true); }
    });
    over.addEventListener('pointermove', e => { if (e.pointerId !== pid || !start) return; oc.clearRect(0, 0, over.width, over.height); drawShape(oc, tool, tool === 'axes' ? pt(e) : start, pt(e), true); });
    const end = e => {
      if (e.pointerId !== pid || !start) return;
      const p = pt(e), a = tool === 'axes' ? p : start;
      oc.clearRect(0, 0, over.width, over.height); pid = null;
      if (tool !== 'axes' && Math.hypot(p[0] - start[0], p[1] - start[1]) < 8) { start = null; return; }
      if (typeof pushUndo === 'function') pushUndo();
      drawShape(ctx, tool, a, p, false); start = null;
      if (typeof changed === 'function') changed();
    };
    over.addEventListener('pointerup', end); over.addEventListener('pointercancel', () => { oc.clearRect(0, 0, over.width, over.height); start = null; pid = null; });
  }

  /* ================= Schüler: schlichte Tafel ================= */
  let hintBusy = false, muted = false, lastSummary = '', explainBusy = false;
  function overlay(title, text, cls, onclose) {
    document.querySelector('.ls-card-back')?.remove();
    const back = mk('div', 'ls-card-back'), card = mk('div', 'ls-card ' + (cls || ''));
    card.setAttribute('role', 'dialog');
    card.append(mk('h2', null, title));
    if (Array.isArray(text)) { const ul = mk('ul'); text.forEach(t => ul.append(mk('li', null, t))); card.append(ul); } else card.append(mk('p', null, text));
    const ok = btn('Okay', null, () => { back.remove(); onclose && onclose(); }); card.append(ok); back.append(card);
    document.body.append(back); ok.focus();
  }
  async function hintStep() {
    if (hintBusy) return; hintBusy = true;
    const b = $('lsHint'); if (b) { b.disabled = true; b.textContent = '…'; }
    try {
      const d = await api('hint_step'); state = d; render();
      const h = d.hint_card;
      if (h) overlay(h.titel, h.text, 'stufe' + h.stufe);
    } catch (e) { overlay('Hinweis', e.message, 'locked'); }
    finally { hintBusy = false; renderStudentBar(); }
  }
  function setMute(on) {
    muted = on;
    for (const id of ['voiceaudio', 'teacheraudio']) { const a = $(id); if (a) a.muted = on; }
    const b = $('lsMute'); if (b) { b.setAttribute('aria-pressed', String(on)); b.innerHTML = on ? ICON_MUTE : ICON_SOUND; b.title = on ? 'Ton aus' : 'Ton an'; }
  }
  const ICON_SOUND = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/></svg>';
  const ICON_MUTE = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M17 9l5 6M22 9l-5 6"/></svg>';
  function renderStudentBar() {
    const s = state; if (!s || !isStudent()) return;
    if (!document.body.classList.contains('k14-big') && s.phase === 'active' && s.task) window.AIKI14?.setBig(true);
    const bar = document.querySelector('.k14-bigbar'); if (!bar) return;
    for (const b of bar.querySelectorAll(':scope > button')) if (/Verkleinern/.test(b.textContent)) b.classList.add('ls-hide');
    if (!$('lsHint')) {
      const hint = btn('Hinweis', 'alt ls-hint', hintStep); hint.id = 'lsHint';
      const call = btn('Lehrer rufen', 'alt ls-call', async () => {
        try { const q = $('question'); if (q && !q.value.trim()) q.value = 'Ich komme nicht weiter.'; $('request')?.click(); overlay('Lehrer gerufen', 'Dein Lehrer weiß Bescheid und kommt gleich.', ''); } catch (e) { error(e.message); }
      }); call.id = 'lsCall';
      const mute = btn('', 'alt ls-mute', () => setMute(!muted), 'Ton an oder aus'); mute.id = 'lsMute';
      const help = $('k14Help'); (help || bar.lastChild).before(hint, call, mute);
      setMute(false);
    }
    const hint = $('lsHint');
    if (hint && !hintBusy) { hint.disabled = !!s.locked; hint.textContent = s.locked ? 'Probe – allein' : 'Hinweis'; hint.title = s.locked ? 'In der Probe gibt es keine Hinweise.' : 'Erst deine Notiz aus der Stunde, dann erklärt es dir jemand nochmal.'; }
    document.body.classList.toggle('ls-ai-off', !s.ai_allowed);
    const bt = $('k14BigTask'); if (bt && s.ai_task) bt.textContent = 'AIKI: ' + s.ai_task + (s.task ? '   ·   ' + s.task.prompt : '');
    // Lernschritt: Erklären -> kurzer Hinweis + Verständnisfrage statt Leseseite
    let ex = $('lsExplain');
    if (s.explain && s.phase === 'active') {
      if (!ex) { ex = mk('div', 'ls-explain'); ex.id = 'lsExplain'; bar.after(ex); }
      const key = s.explain.kc + ':' + s.explain.question;
      if (ex.dataset.key !== key) {
        ex.dataset.key = key; ex.replaceChildren();
        ex.append(mk('b', null, 'Neu: ' + s.explain.title), mk('span', null, s.ai_allowed ? ' – AIKI oder dein Lehrer erklärt es dir. Hör gut zu.' : ' – dein Lehrer erklärt es dir. Hör gut zu.'));
        const q = mk('div', 'ls-q'); q.append(mk('span', null, 'Stimmt das? ' + s.explain.question));
        const ans = v => async () => {
          if (explainBusy) return; explainBusy = true;
          try { const d = await api('explain_check', { answer: v }); state = d; render(); const r = d.explain_result; if (r && r.ok) window.AIKI14?.bubble('correct', 'Verstanden! Jetzt übst du.'); else if (r) overlay('Noch nicht ganz', r.feedback, 'stufe1'); } catch (e) { error(e.message); } finally { explainBusy = false; }
        };
        q.append(btn('Stimmt', 'ls-yes', ans(true)), btn('Stimmt nicht', 'ls-no', ans(false)));
        ex.append(q);
      }
    } else if (ex) ex.remove();
    // Stundenabschluss
    if (s.summary && s.summary.id !== lastSummary) {
      lastSummary = s.summary.id;
      overlay('Was wir heute gelernt haben', s.summary.notes.map(n => n.text), 'summary', () => api('summary_seen', { sid: s.summary.id }).catch(() => {}));
    }
    renderSketches(document.querySelector('#inkpanel .paperwrap'), s.paper && s.paper.sketches);
    setupTools();
  }
  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      try { sessionStorage.setItem('k14start:' + (state && state.id), '1'); } catch (e) { /* egal */ }
      old.apply(this, arguments);
      try { renderStudentBar(); } catch (e) { console.error(e); }
    };
  }
  if (window.AIKI14) window.AIKI14.showStart = () => {};

  /* ================= AIKI-Werkzeuge im Sprachgespräch ================= */
  const handled = new Set();
  async function toolCall(dc, x) {
    if (handled.has(x.call_id)) return; handled.add(x.call_id);
    let out;
    try {
      const a = JSON.parse(x.arguments || '{}');
      if (x.name === 'zeichnen') { await api('voice_sketch', { sketch: a }); out = { gezeichnet: true }; }
      else if (x.name === 'aufgabe_stellen') { await api('voice_task', { text: String(a.text || '') }); out = { gestellt: true }; }
      else if (x.name === 'stunden_notiz') { await api('voice_lesson_note', { text: String(a.text || '') }); out = { gespeichert: true }; }
      else return;
      if (typeof poll === 'function') await poll();
    } catch (e) { out = { fehler: e.message }; }
    if (dc.readyState === 'open') {
      dc.send(JSON.stringify({ type: 'conversation.item.create', item: { type: 'function_call_output', call_id: x.call_id, output: JSON.stringify(out) } }));
      dc.send(JSON.stringify({ type: 'response.create' }));
    }
  }
  if (window.RTCPeerConnection) {
    const proto = window.RTCPeerConnection.prototype, orig = proto.createDataChannel;
    proto.createDataChannel = function () {
      const dc = orig.apply(this, arguments);
      try {
        dc.addEventListener('message', e => {
          let v; try { v = JSON.parse(e.data); } catch (err) { return; }
          if (v.type === 'response.done') for (const x of v.response?.output || []) if (x.type === 'function_call' && x.status === 'completed' && ['zeichnen', 'aufgabe_stellen', 'stunden_notiz'].includes(x.name)) toolCall(dc, x);
        });
      } catch (e) { /* egal */ }
      return dc;
    };
  }

  /* ================= Lehrkraft: Unterricht steuern ================= */
  const panels = new Map();
  let listenFor = null, recorder = null, recStream = null;
  const lastCopilot = new Map();
  async function tAct(action, extra, busyBtn) {
    if (busyBtn) { busyBtn.disabled = true; busyBtn.dataset.t = busyBtn.textContent; busyBtn.textContent = '…'; }
    try { state = await api(action, extra); render(); return true; }
    catch (e) { error(e.message); return false; }
    finally { if (busyBtn) { busyBtn.disabled = false; busyBtn.textContent = busyBtn.dataset.t; } }
  }
  function sw(label, on, onchange) {
    const l = mk('label', 'ls-switch'); const i = mk('input'); i.type = 'checkbox'; i.checked = !!on; i.onchange = () => onchange(i.checked, i);
    l.append(i, mk('span', null, label)); return l;
  }
  function buildPanel(s, root) {
    const P = { root: mk('section', 'ls-panel'), sig: {} };
    P.root.append(mk('h3', 'ls-title', 'Unterricht'));
    // 1 Planen
    const plan = mk('details', 'ls-sec'); plan.append(mk('summary', null, 'Planen: Inhalte und Reihenfolge'));
    P.topic = mk('select'); if (typeof topics === 'object') for (const [k, v] of Object.entries(topics)) { const o = mk('option', null, v); o.value = k; P.topic.append(o); }
    P.list = mk('ol', 'ls-kcs');
    P.topic.onchange = () => { P.draft = null; P.sig.kcs = ''; drawKcs(P, P.cur, true); };
    const save = btn('Plan speichern', null, async () => {
      const kcs = [...P.list.querySelectorAll('li')].filter(li => li.querySelector('input').checked).map(li => li.dataset.kc);
      await tAct('lesson_set', { id: P.id, topic: P.topic.value, kcs }, save);
    });
    plan.append(mk('p', 'muted', 'Haken = kommt dran. Mit ↑ ↓ die Reihenfolge ändern. Der Schüler kann nichts auswählen.'), P.topic, P.list, save);
    // 2 Vorbereitung
    const prep = mk('details', 'ls-sec'); prep.append(mk('summary', null, 'Stunde vorbereiten'));
    P.prepBtn = btn('Vorbereitung erstellen', null, () => tAct('lesson_prep', { id: P.id }, P.prepBtn));
    P.prepBody = mk('div', 'ls-prep'); prep.append(P.prepBtn, P.prepBody);
    // 3 Lernschritt
    P.step = mk('div', 'ls-step');
    // 4 Schalter
    P.switches = mk('div', 'ls-switches');
    // 5 Spickzettel
    P.pilot = mk('div', 'ls-pilot');
    // 6 Abschluss
    const end = mk('div', 'ls-end');
    P.endBtn = btn('Stunde abschließen: „Was wir heute gelernt haben“', 'alt', () => tAct('lesson_summary', { id: P.id }, P.endBtn));
    P.notes = mk('ul', 'ls-notes'); end.append(P.endBtn, P.notes);
    P.root.append(P.step, P.switches, P.pilot, plan, prep, end);
    root.prepend(P.root);
    return P;
  }
  function drawKcs(P, s, force) {
    const L = s.lesson; const topicChanged = P.topic.value !== s.topic;
    const sig = P.topic.value + '|' + JSON.stringify(L.order) + '|' + JSON.stringify(L.kcs_all);
    if (!force && P.sig.kcs === sig) return; P.sig.kcs = sig;
    let items;
    if (topicChanged) {
      const t = (window.__lsKcs || {})[P.topic.value];
      items = t ? t.map(x => ({ ...x, on: true })) : [];
      if (!t) { P.list.replaceChildren(mk('li', 'muted', 'Keine Lernschritte gefunden.')); return; }
    } else {
      const byKc = Object.fromEntries(L.kcs_all.map(x => [x.kc, x]));
      items = [...L.order.filter(k => byKc[k]).map(k => ({ ...byKc[k], on: true })), ...L.kcs_all.filter(x => !L.order.includes(x.kc)).map(x => ({ ...x, on: false }))];
    }
    P.list.replaceChildren(...items.map(x => {
      const li = mk('li'); li.dataset.kc = x.kc;
      const c = mk('input'); c.type = 'checkbox'; c.checked = x.on;
      const up = btn('↑', 'alt ls-mini', () => { li.previousElementSibling?.before(li); }, 'nach oben');
      const dn = btn('↓', 'alt ls-mini', () => { li.nextElementSibling?.after(li); }, 'nach unten');
      li.append(c, mk('span', null, x.title + (x.kc === L.current && !topicChanged ? '  ← jetzt' : '')), up, dn); return li;
    }));
  }
  function renderPanel(s) {
    const c = cards.get(s.id); if (!c || !s.lesson) return;
    const root = c.c; if (!root) return;
    let P = panels.get(s.id);
    if (!P || !root.contains(P.root)) { P = buildPanel(s, root); panels.set(s.id, P); P.topic.value = s.topic; }
    P.id = s.id; P.cur = s;
    const L = s.lesson;
    window.__lsKcs = state.lesson_kcs || window.__lsKcs || {};
    if (P.sig.topic !== s.topic) { P.sig.topic = s.topic; P.topic.value = s.topic; }
    drawKcs(P, s, false);
    // Lernschritt
    const stepSig = JSON.stringify([L.current, L.phase, L.completed, L.order]);
    if (P.sig.step !== stepSig) {
      P.sig.step = stepSig; P.step.replaceChildren();
      const title = (L.kcs_all.find(x => x.kc === L.current) || {}).title;
      P.step.append(mk('div', 'ls-now', L.completed ? 'Alle geplanten Lernschritte geschafft.' : title ? 'Jetzt: ' + title : 'Noch kein Plan – unten „Planen“.'));
      if (L.phase != null && !L.completed) {
        const row = mk('div', 'ls-phases');
        [[0, 'Vorwissen'], [1, 'Erklären'], [3, 'Üben'], [4, 'Probe']].forEach(([ph, name]) => {
          const on = STEP[L.phase] === name;
          const b = btn(name, on ? 'ls-ph on' : 'alt ls-ph', () => tAct('step_set', { id: s.id, phase: ph }, b)); b.setAttribute('aria-pressed', String(on)); row.append(b);
        });
        P.step.append(row, mk('p', 'muted ls-small', L.locked ? 'Probe: Der Schüler bekommt keine Hinweise. Geschafft erst, wenn er zwei Aufgaben allein löst.' : 'Tippe auf einen Schritt, um ihn zu setzen.'));
      }
    }
    // Schalter
    const swSig = JSON.stringify([L.ai_allowed, L.copilot_on, L.listen_on, L.detail, L.detail_now, listenFor === s.id]);
    if (P.sig.sw !== swSig) {
      P.sig.sw = swSig; P.switches.replaceChildren();
      P.switches.append(
        sw('AIKI darf mit dem Schüler reden (unterrichtet dann allein)', L.ai_allowed, (v, i) => {
          if (v && !confirm('AIKI spricht dann selbst mit dem Schüler. Stimme und Blatt gehen an OpenAI – nur Testdaten. Einschalten?')) { i.checked = false; return; }
          tAct('ai_allow', { id: s.id, on: v });
        }),
        sw('AIKI liest mit (Hinweise für dich)', L.copilot_on, (v, i) => {
          if (v && !confirm('AIKI schaut auf das Blatt des Schülers und schreibt dir Hinweise. Das Blatt geht an OpenAI – nur Testdaten. Einschalten?')) { i.checked = false; return; }
          tAct('copilot_set', { id: s.id, copilot_on: v });
        }),
        sw('AIKI hört zu (Mikrofon an deinem Gerät)', L.listen_on, async (v, i) => {
          if (v && !confirm('AIKI hört über dein Mikrofon mit, was ihr sagt, und schreibt dir Hinweise. Ton geht an OpenAI, kostet Guthaben. Einschalten?')) { i.checked = false; return; }
          if (await tAct('copilot_set', { id: s.id, listen_on: v, copilot_on: v ? true : undefined })) { if (v) startListen(s.id); else stopListen(); }
        }));
      const det = mk('select', 'ls-detail'); [['auto', 'Hinweise: automatisch'], ['ausführlich', 'Hinweise: ausführlich'], ['kurz', 'Hinweise: kurz']].forEach(([k, t]) => { const o = mk('option', null, t); o.value = k; det.append(o); }); det.value = L.detail;
      det.onchange = () => tAct('copilot_set', { id: s.id, detail: det.value });
      P.switches.append(det);
      if (L.listen_on && listenFor !== s.id) P.switches.append(btn('Zuhören hier starten', 'alt', () => startListen(s.id)));
    }
    // Spickzettel
    const pSig = JSON.stringify([L.copilot, L.stand, L.copilot_on]);
    if (P.sig.pilot !== pSig) {
      P.sig.pilot = pSig; P.pilot.replaceChildren();
      const head = mk('div', 'ls-pilot-head'); head.append(mk('b', null, 'Spickzettel von AIKI'));
      const now = btn('Jetzt prüfen', 'alt ls-mini2', () => tAct('copilot', { id: s.id }, now));
      head.append(now); P.pilot.append(head);
      if (L.stand) P.pilot.append(mk('p', 'ls-stand', L.stand));
      const ul = mk('ul'); [...L.copilot].reverse().forEach(h => ul.append(mk('li', null, h.text)));
      P.pilot.append(L.copilot.length ? ul : mk('p', 'muted ls-small', L.copilot_on ? 'AIKI schaut mit. Hinweise erscheinen hier, sobald der Schüler schreibt.' : 'Schalte „AIKI liest mit“ ein oder tippe „Jetzt prüfen“.'));
    }
    // Vorbereitung
    const prSig = JSON.stringify(L.prep);
    if (P.sig.prep !== prSig) {
      P.sig.prep = prSig; P.prepBody.replaceChildren();
      const pr = L.prep;
      P.prepBtn.textContent = pr ? 'Neu erstellen' : 'Vorbereitung erstellen';
      if (pr) {
        const sec = (t, nodes) => { const d = mk('div', 'ls-prep-sec'); d.append(mk('h4', null, t), ...nodes); P.prepBody.append(d); };
        if (pr.hinweis) P.prepBody.append(mk('p', 'muted ls-small', pr.hinweis));
        sec('Ziel', [mk('p', null, pr.ziel)]);
        sec('Ablauf', pr.ablauf.map(a => { const d = mk('div', 'ls-ab'); d.append(mk('b', null, a.phase + ': '), document.createTextNode(a.was)); if (a.fragen.length) { const ul = mk('ul'); a.fragen.forEach(q => ul.append(mk('li', null, q))); d.append(ul); } return d; }));
        sec('So erklärst du es ihm', pr.erklaerung.split('\n').map(t => mk('p', null, t)));
        sec('Tafelbild', [(() => { const ul = mk('ul', 'ls-tafel'); pr.tafel.forEach(t => ul.append(mk('li', null, t))); return ul; })()]);
        sec('Aufgaben', [(() => { const ol = mk('ol'); pr.aufgaben.forEach(t => ol.append(mk('li', null, t))); return ol; })()]);
        sec('Darauf achten', [(() => { const ul = mk('ul'); pr.achtung.forEach(t => ul.append(mk('li', null, t))); return ul; })()]);
      }
    }
    const nSig = JSON.stringify(L.notes);
    if (P.sig.notes !== nSig) { P.sig.notes = nSig; P.notes.replaceChildren(...L.notes.map(n => mk('li', null, n.text))); }
    // Skizzen auch auf dem Lehrer-Blatt zeigen
    const wrap = c.wrap || root.querySelector('.teacherpaper,.paperwrap');
    if (wrap) renderSketches(wrap, L.sketches);
    // Automatisch mitlesen: wenn sich das Blatt ändert
    if (L.copilot_on && s.paper && s.paper.rev) {
      const last = lastCopilot.get(s.id) || { rev: -1, at: 0, busy: false };
      if (!last.busy && s.paper.rev !== last.rev && Date.now() - last.at > 15000) {
        last.busy = true; last.rev = s.paper.rev; last.at = Date.now(); lastCopilot.set(s.id, last);
        api('copilot', { id: s.id }).then(d => { state = d; render(); }).catch(() => {}).finally(() => { last.busy = false; });
      }
    }
    if (!L.listen_on && listenFor === s.id) stopListen();
  }
  async function startListen(id) {
    stopListen();
    if (!window.MediaRecorder || !navigator.mediaDevices) { error('Zuhören geht auf diesem Gerät nicht.'); return; }
    try { recStream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (e) { error('Mikrofon nicht erlaubt.'); return; }
    listenFor = id;
    const mime = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg', 'audio/mp4'].find(m => MediaRecorder.isTypeSupported?.(m)) || '';
    const cycle = () => {
      if (listenFor !== id || !recStream) return;
      const rec = recorder = new MediaRecorder(recStream, mime ? { mimeType: mime } : undefined);
      const parts = [];
      rec.ondataavailable = e => { if (e.data && e.data.size) parts.push(e.data); };
      rec.onstop = () => {
        if (parts.length) {
          const blob = new Blob(parts, { type: rec.mimeType || 'audio/webm' });
          const fr = new FileReader();
          fr.onload = () => api('listen_chunk', { id, audio: String(fr.result), mime: blob.type }).then(r => { if (r && r.text) { const last = lastCopilot.get(id) || {}; last.rev = -1; lastCopilot.set(id, last); } }).catch(e => error(e.message));
          fr.readAsDataURL(blob);
        }
        if (listenFor === id) cycle();
      };
      rec.start(); setTimeout(() => { if (rec.state === 'recording') rec.stop(); }, 20000);
    };
    cycle();
  }
  function stopListen() {
    const id = listenFor; listenFor = null;
    try { if (recorder && recorder.state === 'recording') recorder.stop(); } catch (e) { /* egal */ }
    recStream?.getTracks().forEach(t => t.stop()); recStream = null; recorder = null;
    if (id && panels.get(id)) panels.get(id).sig.sw = '';
  }
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try { for (const s of state.students || []) renderPanel(s); } catch (e) { console.error(e); }
    };
  }
})();
