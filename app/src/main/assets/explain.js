'use strict';
/* AIKI V16 – Erklären wie eine Lehrkraft.
   Ablauf je Lernschritt: Vorwissen prüfen -> Erklärung (anschaulich, Regel, vorgerechnet, Verständnisfrage)
   -> gemeinsam üben mit Merkregel -> allein lösen -> geschafft.
   Dazu: Schülerprofil für die Lehrkraft (Stärken, Schwächen, was hilft, Notizen). */
(() => {
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const btn = (text, cls, onclick) => { const b = mk('button', cls, text); b.type = 'button'; b.onclick = onclick; return b; };
  const online = () => document.body.classList.contains('k-online');
  const STEP_LABEL = { 0: 'Vorwissen prüfen', 1: 'Neu: Erklärung', 2: 'Neu: Erklärung', 3: 'Üben mit Merkregel', 4: 'Allein lösen', 5: 'Fast geschafft', 6: 'Geschafft' };

  /* ---------- Erklär-Seite ---------- */
  let box = null, shownKey = '', result = null, busy = false, lastCelebrate = '';
  function close() { if (box) { box.remove(); box = null; } shownKey = ''; result = null; }
  function section(title, ...nodes) { const s = mk('section', 'kx-sec'); s.append(mk('h3', null, title), ...nodes); return s; }

  function draw(e) {
    const key = e.kc + ':' + e.variant + ':' + (e.ai ? 'ai' : '') + ':' + (result ? (result.ok ? 'ok' : 'no') : '');
    if (box && shownKey === key) return;
    shownKey = key;
    if (!box) { box = mk('div', 'kx-explain'); box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Erklärung'); document.body.append(box); }
    const card = mk('div', 'kx-card');
    const head = mk('div', 'kx-head');
    head.append(mk('span', 'kx-badge', 'Neu für dich'), mk('h2', null, e.title));
    card.append(head);
    if (e.ai) {
      card.append(section('Stell dir vor …', mk('p', null, e.ai.einstieg)));
      const ol = mk('ol', 'kx-steps'); e.ai.schritte.forEach(t => ol.append(mk('li', null, t)));
      card.append(section('So geht’s', ol));
      card.append(section('Vorgerechnet', mk('p', 'kx-math', e.ai.beispiel)));
      card.append(mk('p', 'kx-rule', 'Merksatz: ' + e.ai.merksatz));
    } else {
      card.append(section('Stell dir vor …', mk('p', null, e.example)));
      card.append(section('So geht’s', mk('p', 'kx-rule', e.rule)));
      if (e.worked) {
        const w = mk('div', 'kx-worked');
        w.append(mk('p', 'kx-task', e.worked.aufgabe));
        const ol = mk('ol', 'kx-steps'); e.worked.schritte.forEach(t => ol.append(mk('li', 'kx-math', t)));
        w.append(ol);
        if (e.worked.tipp) w.append(mk('p', 'kx-tip', 'Tipp: ' + e.worked.tipp));
        card.append(section(e.variant ? 'Noch ein Beispiel, vorgerechnet' : 'Vorgerechnet', w));
      }
    }
    const more = mk('div', 'kx-row');
    if (online()) {
      const ai = btn(e.ai ? 'AIKI nochmal anders erklären lassen' : 'AIKI erklären lassen (passend zu dir)', 'kx-ai', async () => {
        if (busy) return; busy = true; ai.disabled = true; ai.textContent = 'AIKI schreibt eine Erklärung …';
        try { state = await api('explain_ai'); result = null; render(); } catch (err) { error(err.message); ai.disabled = false; ai.textContent = 'Nochmal versuchen'; } finally { busy = false; }
      });
      more.append(ai);
    }
    more.append(btn('Anderes Beispiel', 'alt', async () => { try { state = await api('explain_again'); result = null; render(); } catch (err) { error(err.message); } }));
    card.append(more);
    const check = mk('section', 'kx-check');
    check.append(mk('h3', null, 'Hast du es verstanden? Stimmt diese Aussage?'), mk('p', 'kx-math kx-q', e.question));
    const row = mk('div', 'kx-row');
    const answer = v => async () => {
      if (busy) return; busy = true;
      try {
        const d = await api('explain_check', { answer: v });
        result = d.explain_result; state = d;
        if (result.ok) {
          close();
          window.AIKI14?.bubble('correct', 'Verstanden! Jetzt übst du – die Merkregel steht oben.');
          window.AIKI14?.setBig(true);
        }
        render();
      } catch (err) { error(err.message); } finally { busy = false; }
    };
    row.append(btn('Stimmt', 'kx-yes', answer(true)), btn('Stimmt nicht', 'kx-no', answer(false)));
    check.append(row);
    if (result && !result.ok) {
      const fb = mk('div', 'kx-feedback');
      fb.append(mk('b', null, 'Noch nicht ganz. '), document.createTextNode(result.feedback + ' Lies die Erklärung nochmal oder lass sie dir anders erklären.'));
      check.append(fb);
    }
    card.append(check);
    box.replaceChildren(card);
    box.scrollTop = 0;
  }

  /* ---------- Merkregel und Lernschritt auf dem Blatt ---------- */
  function stepBar(s) {
    const bar = document.querySelector('.k14-bigbar');
    let chip = $('kxStep'), rule = $('kxRule');
    if (bar && !chip) {
      chip = mk('span', 'kx-chip'); chip.id = 'kxStep';
      bar.prepend(chip);
      rule = mk('div', 'kx-rulebar'); rule.id = 'kxRule';
      bar.after(rule);
    }
    if (!chip) return;
    const st = s.step;
    chip.hidden = !st;
    if (st) chip.textContent = STEP_LABEL[st.phase] || st.name;
    rule.hidden = !(st && st.rule);
    if (st && st.rule) rule.textContent = 'Merkregel: ' + st.rule;
  }

  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      old.apply(this, arguments);
      try {
        const s = state;
        if (!s || role !== 'student') return;
        stepBar(s);
        if (s.explain && s.phase === 'active') draw(s.explain); else close();
        if (s.celebrate && s.celebrate.id !== lastCelebrate) {
          lastCelebrate = s.celebrate.id;
          window.AIKI14?.bubble('correct', 'Geschafft: „' + s.celebrate.name + '“! Du kannst es jetzt allein. Weiter mit dem nächsten Schritt.');
        }
      } catch (err) { console.error(err); }
    };
  }

  /* ---------- Schülerprofil für die Lehrkraft ---------- */
  function learnerPanel(s, c) {
    const root = c && (c.c || c.card || c.el);
    if (!root || !s.learner) return;
    let d = root.querySelector(':scope > .kx-learner');
    if (!d) {
      d = mk('details', 'kx-learner');
      d.append(mk('summary', null, 'Schülerprofil'));
      const body = mk('div', 'kx-lbody'); d.append(body);
      const row = mk('div', 'kx-row');
      const inp = mk('input'); inp.placeholder = 'Notiz: Interessen, was hilft (z. B. „mag Fußball, versteht Geld-Beispiele“)'; inp.maxLength = 300;
      const save = btn('Notiz speichern', 'alt', async () => {
        if (!inp.value.trim()) return;
        try { state = await api('learner_note', { id: s.id, text: inp.value.trim() }); inp.value = ''; render(); } catch (err) { error(err.message); }
      });
      row.append(inp, save); d.append(row);
      root.append(d);
    }
    const L = s.learner, body = d.querySelector('.kx-lbody');
    const sig = JSON.stringify(L);
    if (body.dataset.sig === sig) return;
    body.dataset.sig = sig;
    const line = (label, arr, empty) => { const p = mk('p'); p.append(mk('b', null, label + ': '), document.createTextNode(arr.length ? arr.join(', ') : empty)); return p; };
    body.replaceChildren(
      line('Kann schon', L.stark, 'noch nichts nachgewiesen'),
      line('Schwierigkeiten', L.schwach, 'keine festgestellt'),
      line('Typische Fehler', L.fehler, 'noch keine'),
      line('Hilft beim Erklären', L.hilft, 'noch keine Beobachtung'),
      line('Notizen', L.notizen, 'noch keine'),
      mk('p', 'muted', 'AIKI nutzt dieses Profil beim Erklären und im Gespräch.'));
  }
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try { for (const s of state.students || []) learnerPanel(s, cards.get(s.id)); } catch (err) { console.error(err); }
    };
  }
})();
/* V17: Unterricht wie mit einer Lehrkraft */
(() => {
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = '/lesson.css'; document.head.append(l);
  for (const src of ['/lesson.js', '/lesson2.js']) { const x = document.createElement('script'); x.src = src; x.async = false; document.body.append(x); }
})();
