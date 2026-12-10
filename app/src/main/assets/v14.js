'use strict';
/* AIKI V14 – Oberfläche: Startbereich, Rückmeldungs-Blase, Blatt groß, Hilfe-Leiste,
   AIKI-Notizen auf dem Blatt. Baut auf room.html + v5.js auf (globale Funktionen
   renderStudent, renderTeacher, api, poll, state, token, role, cards). */
(() => {
  const SVGNS = 'http://www.w3.org/2000/svg';
  const memory = new Map();
  const store = {
    get(k) { if (memory.has(k)) return memory.get(k); try { return sessionStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { memory.set(k, v); try { sessionStorage.setItem(k, v); } catch (e) { /* privat/nicht verfügbar */ } }
  };
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const btn = (text, cls, onclick, label) => { const b = mk('button', cls, text); b.type = 'button'; if (label) b.setAttribute('aria-label', label); b.onclick = onclick; return b; };

  /* ---------- Startbereich (wie Entwurf „AIKI Start“) ---------- */
  const MAIN = ['linear', 'fractions', 'percent', 'quadratic', 'geometry', 'powers', 'probability', 'economics'];
  const LOOK = {
    linear: { name: 'Lineare Gleichungen', bg: '#E9EEFF', ink: '#3B5BDB', tip: 'Umformen wie mit einer Waage: Was links passiert, passiert auch rechts.' },
    fractions: { name: 'Bruchrechnung', bg: '#FCEDE4', ink: '#C2410C', tip: 'Erst gleiche Nenner, dann die Zähler addieren.' },
    percent: { name: 'Prozente', bg: '#E6F5E8', ink: '#237032', tip: 'Prozent heißt „von hundert“: 30 % = 30/100.' },
    quadratic: { name: 'Parabeln', bg: '#EFEAFB', ink: '#6741D9', tip: 'Der Scheitelpunkt ist der höchste oder tiefste Punkt der Parabel.' },
    geometry: { name: 'Geometrie', bg: '#FFF5D9', ink: '#8A6100', tip: 'a² + b² = c² gilt nur im rechtwinkligen Dreieck.' },
    powers: { name: 'Potenzen', bg: '#FBEAF1', ink: '#B4235F', tip: 'Gleiche Basis multiplizieren: Exponenten addieren.' },
    probability: { name: 'Stochastik', bg: '#E5F1FB', ink: '#1864AB', tip: 'Wahrscheinlichkeit = günstige durch mögliche Fälle.' },
    economics: { name: 'Wirtschaft', bg: '#E7F6F1', ink: '#0B7154', tip: 'Gewinn = Erlös − Kosten.' },
    analysis: { name: 'Analysis', bg: '#EEF1F6', ink: '#3D4766', tip: 'Die Ableitung ist die Steigung der Tangente.' },
    systems: { name: 'Gleichungssysteme', bg: '#EEF1F6', ink: '#3D4766', tip: 'Eine Variable auflösen und in die andere Gleichung einsetzen.' },
    integrals: { name: 'Integrale', bg: '#EEF1F6', ink: '#3D4766', tip: 'Das Integral misst die orientierte Fläche unter dem Graphen.' },
    vectors: { name: 'Vektoren', bg: '#EEF1F6', ink: '#3D4766', tip: 'Vektoren addiert man Komponente für Komponente.' },
    sequences: { name: 'Folgen und Beweise', bg: '#EEF1F6', ink: '#3D4766', tip: 'Ein Gegenbeispiel genügt, um eine Allaussage zu widerlegen.' }
  };
  const SYMBOL = { linear: 'x', fractions: '¾', percent: '%', quadratic: 'x²', powers: 'aⁿ', geometry: '△', systems: '{ }', probability: '⚄', integrals: '∫', vectors: '→', sequences: 'aₙ', economics: '€', analysis: 'f′' };
  const STEPS = ['Vorwissen prüfen', 'Methode verstehen', 'Gemeinsam üben', 'Allein anwenden'];
  const stepOf = i => (i <= 0 ? 0 : i <= 2 ? 1 : i === 3 ? 2 : 3);
  let startEl = null, openTopic = null, openFor = '';
  function closeStart() { if (startEl) { startEl.remove(); startEl = null; } }
  async function goPractice(topic) {
    try {
      if (topic && state && topic !== state.topic) { state = await api('student_topic', { topic }); render(); }
      closeStart(); setBig(true);
    } catch (e) { error(e.message); }
  }
  function showStart() {
    const s = state; if (!s || !s.alias) return;
    closeStart();
    if (openTopic === null || openFor !== s.id) { openTopic = s.topic; openFor = s.id; }
    startEl = mk('div', 'k14-start'); startEl.setAttribute('role', 'dialog'); startEl.setAttribute('aria-label', 'Übersicht');
    const wrap = mk('div', 'k14-wrap');
    const hero = mk('div', 'k14-hero');
    const main = mk('div', 'k14-hero-main');
    const lp = s.learning_plan;
    const step = stepOf(lp ? lp.phase_index : 0);
    main.append(mk('div', 'k14-hello', 'Hallo ' + s.alias + '!'));
    main.append(mk('h1', null, 'Heute knacken wir ' + (LOOK[s.topic]?.name || s.topic_label || 'Mathe') + '.'));
    const row = mk('div', 'k14-go-row');
    row.append(btn('Los geht’s  →', 'k14-go', () => goPractice(null)), mk('span', null, s.mode === 'practice' ? 'Schritt ' + (step + 1) + ' von 4 · ' + STEPS[step] : 'Lernkontrolle'));
    main.append(row);
    const way = mk('div', 'k14-way');
    way.append(mk('strong', null, 'Dein Weg heute'));
    STEPS.forEach((label, i) => {
      const st = mk('div', 'k14-step' + (i < step ? ' done' : '') + (i === step ? ' cur' : ''));
      st.append(mk('span', 'k14-dot', i < step ? '✓' : String(i + 1)), mk('span', null, label));
      way.append(st);
    });
    hero.append(main, way);
    const head = mk('div', 'k14-tiles-head');
    head.append(mk('h2', null, 'Deine Themen'), mk('span', 'k14-hand', 'Tippen zum Reinschauen'));
    const overview = s.topic_overview || [];
    const info = Object.fromEntries(overview.map(x => [x.key, x.info]));
    const tile = key => {
      const look = LOOK[key] || { name: key, bg: '#EEF1F6', ink: '#3D4766', tip: '' };
      const t = mk('button', 'k14-tile'); t.type = 'button'; t.style.background = look.bg;
      t.setAttribute('aria-expanded', String(openTopic === key));
      const sym = mk('span', 'k14-tile-sym', SYMBOL[key] || '∑'); sym.style.color = look.ink;
      t.append(sym, mk('span', 'k14-tile-name', look.name), mk('span', 'k14-tile-info', info[key] || (key === s.topic ? 'Aktueller Lernauftrag' : 'Noch nicht geprüft')));
      t.onclick = () => { openTopic = key; showStart(); };
      return t;
    };
    const tiles = mk('div', 'k14-tiles');
    MAIN.forEach(k => tiles.append(tile(k)));
    const rest = Object.keys(LOOK).filter(k => !MAIN.includes(k) && (!overview.length || overview.some(x => x.key === k)));
    const more = mk('details', 'k14-more'); more.append(mk('summary', null, 'Weitere Themen'));
    const tiles2 = mk('div', 'k14-tiles'); rest.forEach(k => tiles2.append(tile(k))); more.append(tiles2);
    if (rest.includes(openTopic)) more.open = true;
    wrap.append(hero, head, tiles, more);
    if (openTopic && LOOK[openTopic]) {
      const bar = mk('div', 'k14-tipbar');
      bar.append(mk('span', 'k14-hand k14-tip-title', LOOK[openTopic].name + ':'), mk('span', 'k14-tip-text', LOOK[openTopic].tip));
      const speakTip = btn('', 'alt k14-speak', () => speak(LOOK[openTopic].name + '. ' + LOOK[openTopic].tip), 'Vorlesen'); speakTip.innerHTML = SPEAKER;
      const can = s.mode === 'practice' || openTopic === s.topic;
      const go = btn(openTopic === s.topic ? 'Üben' : 'Dieses Thema üben', 'k14-tip-go', () => goPractice(openTopic));
      go.disabled = !can || !s.task && openTopic === s.topic;
      bar.append(speakTip, go);
      wrap.append(bar);
    }
    startEl.append(wrap);
    document.body.append(startEl);
  }

  /* ---------- Vorlesen ---------- */
  const SPEAKER = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></svg>';
  function speak(text) {
    text = String(text || '').replace(/·/g, ',').trim(); if (!text) return;
    try { if (window.Mathelogik && window.Mathelogik.speak) { window.Mathelogik.speak(text); return; } } catch (e) { /* weiter mit Browser */ }
    if (window.speechSynthesis) { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.lang = 'de-DE'; u.rate = 0.95; speechSynthesis.speak(u); }
  }
  const speakBtn = (getText, label) => { const b = btn('', 'alt k14-speak', () => speak(getText()), label || 'Vorlesen'); b.innerHTML = SPEAKER; b.title = label || 'Vorlesen'; return b; };

  /* ---------- Rückmeldungs-Blase ---------- */
  let lastCount = null, lastToken = '';
  function bubble(kind, text) {
    document.querySelector('.k14-bubble-back')?.remove();
    const ok = kind === 'correct';
    const back = mk('div', 'k14-bubble-back');
    const b = mk('div', 'k14-bubble ' + (ok ? 'ok' : 'hint'));
    b.setAttribute('role', 'alertdialog'); b.setAttribute('aria-live', 'assertive');
    if (ok) {
      const svg = document.createElementNS(SVGNS, 'svg'); svg.setAttribute('viewBox', '0 0 48 48'); svg.setAttribute('class', 'k14-check'); svg.setAttribute('aria-hidden', 'true');
      const path = document.createElementNS(SVGNS, 'path'); path.setAttribute('d', 'M10 25l9 9 19-20'); path.setAttribute('fill', 'none'); path.setAttribute('stroke', '#237032'); path.setAttribute('stroke-width', '6'); path.setAttribute('stroke-linecap', 'round'); path.setAttribute('stroke-linejoin', 'round');
      svg.append(path); b.append(svg);
    }
    b.append(mk('span', 'k14-bubble-title', ok ? 'Super!' : (kind === 'incorrect' ? 'Fast!' : 'Schau mal')));
    b.append(mk('span', 'k14-bubble-text', text || (ok ? 'Richtig!' : 'Probier es nochmal.')));
    const next = btn(ok ? 'Weiter' : 'Okay, weiter', null, () => { back.remove(); document.getElementById('answer')?.focus(); });
    b.append(speakBtn(() => (ok ? 'Super! ' : '') + (text || ''), 'Rückmeldung vorlesen'), next); back.append(b);
    back.onclick = e => { if (e.target === back) back.remove(); };
    document.body.append(back);
    next.focus();
    if (!ok) { const a = document.getElementById('answer'); a?.classList.add('k14-shake'); setTimeout(() => a?.classList.remove('k14-shake'), 400); }
  }
  function checkAnswerFeedback(s) {
    if (lastToken !== token) { lastToken = token; lastCount = s.count; return; }
    if (lastCount != null && s.count > lastCount && s.feedback && ['correct', 'incorrect', 'unknown', 'hint'].includes(s.feedback_kind)) bubble(s.feedback_kind, s.feedback);
    lastCount = s.count;
  }

  /* ---------- AIKI-Notizen ---------- */
  function renderNotes(wrap, paper, visible, compact) {
    if (!wrap) return;
    if (getComputedStyle(wrap).position === 'static') wrap.style.position = 'relative';
    let layer = wrap.querySelector(':scope > .k14-notes');
    const notes = (paper && paper.ai_notes) || [];
    const sig = (paper ? paper.key + ':' + paper.ai_notes_rev : '') + ':' + visible + ':' + !!compact + ':' + Math.round(wrap.clientWidth / 20) + 'x' + Math.round(wrap.clientHeight / 20);
    if (layer && layer.dataset.sig === sig) return;
    if (!layer) { layer = mk('div', 'k14-notes'); layer.setAttribute('aria-label', 'AIKI-Notizen'); wrap.append(layer); }
    layer.dataset.sig = sig; layer.replaceChildren();
    if (!visible || !notes.length) return;
    const svg = document.createElementNS(SVGNS, 'svg'); svg.setAttribute('viewBox', '0 0 800 1000'); svg.setAttribute('preserveAspectRatio', 'none'); svg.setAttribute('aria-hidden', 'true');
    const fs = compact ? Math.max(10, Math.min(16, wrap.clientHeight * 0.05)) : Math.max(13, Math.min(30, wrap.clientWidth * 0.034, wrap.clientHeight * 0.03));
    const stroke = (el) => { el.setAttribute('fill', 'none'); el.setAttribute('stroke', '#6741D9'); el.setAttribute('stroke-width', '5'); el.setAttribute('stroke-linecap', 'round'); el.setAttribute('vector-effect', 'non-scaling-stroke'); return el; };
    for (const n of notes) {
      const x1 = n.left * 800, y1 = n.top * 1000, x2 = n.right * 800, y2 = n.bottom * 1000;
      if (n.kind === 'kreis') {
        const e = stroke(document.createElementNS(SVGNS, 'ellipse'));
        e.setAttribute('cx', (x1 + x2) / 2); e.setAttribute('cy', (y1 + y2) / 2); e.setAttribute('rx', Math.max(12, (x2 - x1) / 2 + 10)); e.setAttribute('ry', Math.max(12, (y2 - y1) / 2 + 8));
        e.setAttribute('stroke-dasharray', '900 40'); svg.append(e);
      } else if (n.kind === 'unterstreichen') {
        const p = stroke(document.createElementNS(SVGNS, 'path')); let d = 'M' + x1 + ' ' + (y2 + 6);
        for (let x = x1 + 16; x <= x2; x += 16) d += ' Q' + (x - 8) + ' ' + (y2 + ((x / 16) % 2 ? 14 : -2)) + ' ' + x + ' ' + (y2 + 6);
        p.setAttribute('d', d); svg.append(p);
      } else if (n.kind === 'haken') {
        const p = stroke(document.createElementNS(SVGNS, 'path')); const h = Math.max(20, y2 - y1);
        p.setAttribute('d', `M${x1} ${y1 + h * .55} L${x1 + h * .35} ${y1 + h * .9} L${x1 + h * .95} ${y1 + h * .05}`); p.setAttribute('stroke', '#237032'); svg.append(p);
      } else if (n.kind === 'pfeil') {
        const p = stroke(document.createElementNS(SVGNS, 'path'));
        p.setAttribute('d', `M${x2} ${y2} Q${(x1 + x2) / 2} ${y1 - 20} ${x1} ${y1} M${x1} ${y1} l14 -10 M${x1} ${y1} l16 8`); svg.append(p);
      }
      if (n.text || n.kind === 'text') {
        const t = mk('div', 'k14-note-text');
        t.style.left = (n.left * 100) + '%'; t.style.top = (n.top * 100) + '%'; t.style.width = Math.max(10, (n.right - n.left) * 100) + '%'; t.style.fontSize = fs + 'px';
        if (n.kind !== 'text') { t.style.top = (n.bottom * 100 + 1) + '%'; }
        if (!compact) t.append(mk('span', 'k14-badge', 'AIKI')); t.append(document.createTextNode(n.text));
        layer.append(t);
      } else if (!compact) {
        const t = mk('div', 'k14-note-text'); t.style.left = (n.left * 100) + '%'; t.style.top = Math.max(0, n.top * 100 - 3) + '%';
        t.append(mk('span', 'k14-badge', 'AIKI')); layer.append(t);
      }
    }
    layer.prepend(svg);
  }

  /* ---------- Blatt-Leiste, Blatt groß, Hilfe ---------- */
  let notesVisible = true, drawer = null, panelHome = null, penColor = '#2B44A8';
  function setupSheet() {
    const panel = document.getElementById('inkpanel'); if (!panel || panel.dataset.k14) return;
    panel.dataset.k14 = '1';
    const scroll = panel.querySelector('.v8sheet-scroll');
    const bar = mk('div', 'k14-sheetbar');
    const big = btn('⤢  Blatt groß', 'alt', () => setBig(true));
    const notesBtn = btn('AIKI-Notizen an', 'k14-notes-btn', () => { notesVisible = !notesVisible; renderStudentExtras(); });
    notesBtn.id = 'k14Notes';
    const clear = btn('Notizen löschen', 'alt', async () => { try { await api('notes_clear', { key: state.paper.key }); await poll(); } catch (e) { error(e.message); } });
    clear.id = 'k14NotesClear';
    const home = btn('Übersicht', 'alt', showStart);
    const read = speakBtn(() => state?.task?.prompt, 'Aufgabe vorlesen');
    bar.append(big, read, notesBtn, clear, home);
    scroll?.before(bar);
    const bigbar = mk('div', 'k14-bigbar');
    const small = btn('⤡  Verkleinern', 'alt', () => setBig(false));
    const task = mk('div', 'k14-bigtask'); task.id = 'k14BigTask';
    const notes2 = btn('AIKI-Notizen an', 'k14-notes-btn', () => { notesVisible = !notesVisible; renderStudentExtras(); }); notes2.id = 'k14Notes2';
    const help = btn('Hilfe', 'k14-help-btn', () => setHelp(!document.body.classList.contains('k14-help')));
    help.id = 'k14Help';
    const spacer = mk('span'); spacer.style.flex = '1';
    const slot = mk('div', 'k14-biganswer'); slot.id = 'k14BigAnswer';
    bigbar.append(small, task, speakBtn(() => state?.task?.prompt, 'Aufgabe vorlesen'), spacer, slot, notes2, help);
    /* Farbstifte */
    const tb = panel.querySelector('.inktoolbar'), erase = document.getElementById('erase');
    if (tb && erase && typeof ctx !== 'undefined') {
      const proto = Object.getOwnPropertyDescriptor(CanvasRenderingContext2D.prototype, 'strokeStyle');
      try { Object.defineProperty(ctx, 'strokeStyle', { configurable: true, get() { return proto.get.call(this); }, set(v) { proto.set.call(this, v === '#273d61' ? penColor : v); } }); } catch (e) { /* Standardfarbe bleibt */ }
      const pens = [['#2B44A8', 'Blau'], ['#C2410C', 'Orange'], ['#237032', 'Grün']];
      const dots = pens.map(([c, n]) => { const b = btn('', 'k14-pen', () => { penColor = c; document.getElementById('pen')?.click(); mark(); }, 'Stift ' + n); b.style.setProperty('--pen', c); b.dataset.color = c; return b; });
      const mark = () => { for (const d of dots) d.setAttribute('aria-pressed', String(inkMode === 'pen' && d.dataset.color === penColor)); };
      erase.before(...dots);
      erase.addEventListener('click', () => setTimeout(mark));
      mark();
    }
    panel.prepend(bigbar);
    drawer = mk('aside', 'k14-drawer'); drawer.setAttribute('aria-label', 'Hilfe');
    const dh = mk('div', 'k14-drawer-head'); dh.append(mk('h2', null, 'Hilfe'), btn('✕', 'alt', () => setHelp(false), 'Hilfe schließen'));
    const actions = mk('div'); actions.style.cssText = 'display:flex;flex-direction:column;gap:10px';
    const proxy = (label, id, cls) => { const b = btn(label, cls, () => document.getElementById(id)?.click()); b.dataset.for = id; return b; };
    const allow = proxy('AIKI erlauben (Blatt und Stimme)', 'externalConsent', 'alt');
    allow.onclick = () => { document.getElementById('externalConsent')?.click(); setTimeout(refreshDrawer, 600); };
    actions.append(allow, proxy('Mit AIKI sprechen', 'voiceStart', 'k14-help-btn'), proxy('Gespräch beenden', 'voiceStop', 'alt'), proxy('Hinweis zeigen', 'hint', 'alt'), proxy('Lehrer rufen', 'request', 'alt'));
    drawer.append(dh, actions);
    document.body.append(drawer);
  }
  function setBig(on) {
    document.body.classList.toggle('k14-big', on);
    const slot = document.getElementById('k14BigAnswer'), home = document.querySelector('.v8answer'), a = document.getElementById('answer'), sub = document.getElementById('submit');
    if (slot && home && a && sub) { if (on) slot.append(a, sub); else home.prepend(a, sub); }
    if (!on) setHelp(false);
    window.dispatchEvent(new Event('resize'));
    renderStudentExtras();
  }
  function setHelp(on) {
    const mp = document.getElementById('methodPanel');
    document.body.classList.toggle('k14-help', on);
    if (on && mp && drawer && mp.parentElement !== drawer) { panelHome = mp.parentElement; drawer.append(mp); }
    if (!on && mp && panelHome && mp.parentElement === drawer) { panelHome.append(mp); }
    const h = document.getElementById('k14Help'); if (h) h.textContent = on ? 'Zurück zum Blatt' : 'Hilfe';
    refreshDrawer();
  }
  function refreshDrawer() {
    for (const b of drawer?.querySelectorAll('[data-for]') || []) { const src = document.getElementById(b.dataset.for); b.hidden = !src || src.hidden || src.disabled || getComputedStyle(src).display === 'none' || (src.type === 'checkbox' && src.checked); }
  }

  function renderStudentExtras() {
    const s = state; if (!s || role !== 'student') return;
    setupSheet();
    const p = s.paper || {};
    const notes = p.ai_notes || [];
    for (const id of ['k14Notes', 'k14Notes2']) { const b = document.getElementById(id); if (!b) continue; b.hidden = !notes.length; b.setAttribute('aria-pressed', String(notesVisible)); b.textContent = notesVisible ? 'AIKI-Notizen an' : 'AIKI-Notizen aus'; }
    const c = document.getElementById('k14NotesClear'); if (c) c.hidden = !notes.length;
    if (document.body.classList.contains('k14-help')) refreshDrawer();
    const bt = document.getElementById('k14BigTask'); if (bt) bt.textContent = s.task ? s.task.prompt : '';
    renderNotes(document.querySelector('#inkpanel .paperwrap'), p, notesVisible);
    for (const body of document.querySelectorAll('#methodPanel .method-body')) {
      if (body.dataset.k14speak) continue;
      body.dataset.k14speak = '1';
      const card = body.closest('details');
      const b = speakBtn(() => [card?.querySelector('summary')?.textContent, ...[...body.querySelectorAll('.note,.method-model')].map(n => n.textContent)].filter(Boolean).join('. '), 'Spickzettel vorlesen');
      b.classList.add('k14-speak-card'); b.insertAdjacentText('beforeend', ' Vorlesen');
      body.prepend(b);
    }
  }

  /* ---------- Einhängen in die bestehende Oberfläche ---------- */
  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      old.apply(this, arguments);
      try {
        const s = state;
        renderStudentExtras();
        checkAnswerFeedback(s);
        if (s && s.alias && store.get('k14start:' + s.id) !== '1') { store.set('k14start:' + s.id, '1'); showStart(); }
      } catch (e) { console.error(e); }
    };
  }
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try {
        for (const s of state.students || []) {
          const c = cards.get(s.id);
          const wrap = c && (c.wrap || c.c?.querySelector('.paperwrap,.teacherpaper'));
          if (wrap) renderNotes(wrap, s.paper, true, !c.wrap?.classList?.contains('expanded'));
        }
      } catch (e) { console.error(e); }
    };
  }
  window.addEventListener('resize', () => { if (role === 'student') renderStudentExtras(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { if (document.querySelector('.k14-bubble-back')) document.querySelector('.k14-bubble-back').remove(); else if (startEl) closeStart(); else if (document.body.classList.contains('k14-help')) setHelp(false); else if (document.body.classList.contains('k14-big')) setBig(false); } });
  window.AIKI14 = { showStart, bubble, setBig, setHelp, renderNotes, speak };
})();
