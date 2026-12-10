'use strict';
/* AIKI V18 – einfach und klar.
   - Fehlerbehebung: Die Sprachverbindung brach nach ~10 s ab, weil die schnelle Android-Brücke
     den „letzten erfolgreichen Abruf“ nicht mehr meldete. Das wird hier nachgeholt.
   - Lehrkraft: ein Hauptschalter „KI-Tutor“, eine Mikro-Taste, eine farbige Statuszeile; Rest unter „Mehr“.
   - Schüler: gut sichtbare Mikro-Taste, Zurück-Taste; KI-Tutor startet die Stimme selbst und beginnt zu sprechen.
   - Bildschirm passt quer und hoch genau aufs Handy. */
(() => {
  const $ = id => document.getElementById(id);
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const STEP = { 0: 'Vorwissen', 1: 'Erklären', 2: 'Erklären', 3: 'Üben', 4: 'Probe', 5: 'Probe' };
  const isStudent = () => typeof role !== 'undefined' && role === 'student';
  const MIC = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>';

  /* ---------- 1. Fehlerbehebung: Verbindung nicht mehr nach 10 s trennen ---------- */
  if (typeof api === 'function') {
    const base = api;
    api = async function (action, extra) {
      const d = await base(action, extra);
      try { lastSuccessfulPoll = Date.now(); } catch (e) { /* egal */ }
      return d;
    };
  }

  /* ---------- 2. Passt genau aufs Handy, auch nach dem Drehen ---------- */
  function fit() {
    const a = screen.width, b = screen.height; if (!a || !b) return;
    const land = window.matchMedia ? window.matchMedia('(orientation: landscape)').matches : a > b;
    const sw = land ? Math.max(a, b) : Math.min(a, b), sh = land ? Math.min(a, b) : Math.max(a, b);
    const scale = land ? Math.min(1, sh / 540) : Math.min(1, sw / 600);
    const z = scale.toFixed(3);
    const content = scale < 1 ? `width=${Math.round(sw / scale)}, initial-scale=${z}, minimum-scale=${z}, maximum-scale=${z}, user-scalable=no` : 'width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no';
    const meta = document.querySelector('meta[name=viewport]');
    if (meta && meta.content !== content) meta.content = content;
  }
  fit();
  for (const ev of ['resize', 'orientationchange']) window.addEventListener(ev, () => { setTimeout(fit, 200); setTimeout(fit, 700); });
  screen.orientation?.addEventListener?.('change', () => { setTimeout(fit, 200); setTimeout(fit, 700); });

  /* ---------- Stil ---------- */
  const css = mk('style');
  css.textContent = `
  html, body { max-width: 100vw; overflow-x: hidden; }
  html body.ls-on .k14-bigbar .k-aiki-talk, html body.ls-on .k14-bigbar .k-aiki-check, html body.ls-on .k14-bigbar button.k-aiki-check { display: none !important; }
  .ls-on .k14-bigbar { flex-wrap: wrap !important; row-gap: 6px; }
  html body .k14-bigbar button.ls-back, html body .k14-bigbar button.ls-mic { min-height: 40px; padding: 6px 14px; border-radius: 20px; font-size: 15px; white-space: nowrap; display: inline-flex; align-items: center; gap: 6px; box-shadow: none !important; }
  html body .k14-bigbar button.ls-back { background: #fff !important; color: #1E2A4A !important; border: 2px solid #E7DCCB !important; }
  html body .k14-bigbar button.ls-mic { background: #EEF1F5 !important; color: #3D4654 !important; border: 2px solid #CBD3DE !important; font-weight: 700; }
  html body .k14-bigbar button.ls-mic.on { background: #1E7A46 !important; color: #fff !important; border-color: #1E7A46 !important; }
  html body .k14-bigbar button.ls-mic.wait { background: #FFF4D6 !important; color: #7A5200 !important; border-color: #E8C46A !important; }
  html body .k14-bigbar button.ls-mic[hidden] { display: none !important; }
  .ls-panel .ls-switches { display: none !important; }
  .ls-panel:not(.ls-more) .ls-sec, .ls-panel:not(.ls-more) .ls-end { display: none; }
  .ls-main { display: flex; flex-wrap: wrap; gap: 8px; align-items: stretch; }
  .ls-main button { flex: 1 1 180px; min-height: 52px; border-radius: 14px; font-size: 16px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 6px 12px; }
  html body .ls-main button { box-shadow: none !important; }
  html body .ls-main button.ls-tutor { background: #fff !important; color: #4B2FA6 !important; border: 2px solid #B8A6EE !important; }
  html body .ls-main button.ls-tutor.on { background: #6741D9 !important; color: #fff !important; border-color: #6741D9 !important; }
  html body .ls-main button.ls-tmic { background: #fff !important; color: #3D4654 !important; border: 2px solid #CBD3DE !important; }
  html body .ls-main button.ls-tmic.on { background: #1E7A46 !important; color: #fff !important; border-color: #1E7A46 !important; }
  .ls-state { margin: 0; padding: 8px 10px; border-radius: 10px; font-size: 14px; line-height: 1.35; }
  .ls-state.ok { background: #E6F6EC; color: #145A32; }
  .ls-state.bad { background: #FDECEA; color: #8A1C12; }
  .ls-state.info { background: #F3EFFD; color: #3B2A80; }
  .ls-morebtn { align-self: flex-start; min-height: 36px; font-size: 14px; }
  .ls-pilot li { white-space: pre-line; }
  .ls-vs { display: none !important; }
  .ls-voicerow { display: flex; align-items: center; gap: 8px; font-size: 14px; color: #3B2A80; }
  .ls-voicerow select { min-height: 38px; font-size: 15px; flex: 1; max-width: 260px; }
  `;
  document.head.append(css);

  /* ---------- 3. Schüler ---------- */
  const V = { userStop: false, tries: 0, last: 0, startedAt: 0, wasLive: false, sent: '', sentAt: 0, allowed: false };
  const live = () => typeof aiPeer !== 'undefined' && !!aiPeer;
  const connecting = () => typeof voiceConnecting !== 'undefined' && !!voiceConnecting;
  function kickoff(s) {
    const st = s.step ? STEP[s.step.phase] || '' : '';
    const ctx = 'Der Lehrer hat dir die Stunde übergeben. Fang jetzt selbst an: begrüße ' + (s.alias || 'den Schüler') + ' in einem kurzen Satz' +
      (st ? ' und starte mit dem Schritt „' + st + '“' : '') + (s.step && s.step.title ? ' zum Thema „' + s.step.title + '“' : '') +
      '. Stell eine kurze Frage und warte auf die Antwort.';
    try { if (typeof paperKey !== 'undefined') pendingMethodVoice = { key: paperKey, context: ctx }; } catch (e) { /* egal */ }
  }
  function micClick() {
    const t = document.querySelector('.k-aiki-talk');
    if (live() || connecting()) { V.userStop = true; if (t) t.click(); else if (typeof stopAI === 'function') stopAI(true); return; }
    V.userStop = false; V.tries = 0;
    if (state && state.ai_allowed) kickoff(state);
    if (t) t.click(); else if (typeof startAI === 'function') startAI();
  }
  function autoVoice(s) {
    if (!s.ai_allowed) { V.allowed = false; V.userStop = false; V.tries = 0; return; }
    if (!V.allowed) { V.allowed = true; V.userStop = false; V.tries = 0; }
    const p = s.paper || {};
    const isLive = live() || connecting();
    if (isLive && !V.wasLive) V.startedAt = Date.now();
    if (!isLive && V.wasLive && Date.now() - V.startedAt > 60000) V.tries = 0;
    V.wasLive = isLive;
    if (isLive || V.userStop || s.phase !== 'active' || !s.task || !p.voice_available || p.takeover || s.request) return;
    if (!document.body.classList.contains('k-online') || typeof startAI !== 'function') return;
    if (V.tries >= 3 || Date.now() - V.last < 6000) return;
    V.tries++; V.last = Date.now();
    const c = $('externalConsent'); if (c && !c.checked && p.consent) c.checked = true;
    kickoff(s);
    startAI();
  }
  function voiceText() {
    const toast = document.querySelector('.k-voice-toast');
    return ((toast && !toast.hidden && toast.textContent) || ($('voiceStatus') && $('voiceStatus').textContent) || '').trim();
  }
  function reportVoice(s) {
    if (!s.ai_allowed) return;
    let t = voiceText();
    if (live()) t = 'AIKI spricht mit dem Schüler. Mikro an.';
    else if (connecting()) t = 'AIKI verbindet sich …';
    else if (!(s.paper || {}).voice_available) t = 'Stimme nicht verfügbar: ' + (t || 'AIKI ist auf diesem Gerät nicht online.');
    else if (V.tries >= 3 && !V.userStop) t = 'Stimme klappt nicht. ' + t;
    else if (V.userStop) t = 'Schüler hat das Mikro ausgeschaltet.';
    t = t.slice(0, 240);
    if (!t || (t === V.sent && Date.now() - V.sentAt < 60000)) return;
    V.sent = t; V.sentAt = Date.now();
    api('voice_status', { text: t }).catch(() => {});
  }
  function studentButtons(s) {
    const bar = document.querySelector('.k14-bigbar'); if (!bar) return;
    if (!$('lsBack')) {
      const back = mk('button', 'ls-back', '← Zurück'); back.type = 'button'; back.id = 'lsBack';
      back.onclick = () => { try { if (typeof stopAI === 'function') stopAI(true); } catch (e) { /* egal */ } location.reload(); };
      bar.prepend(back);
    }
    let mic = $('lsMic');
    if (!mic) { mic = mk('button', 'ls-mic'); mic.type = 'button'; mic.id = 'lsMic'; mic.onclick = micClick; const hint = $('lsHint'); (hint || bar.lastChild).before(mic); }
    mic.hidden = !s.ai_allowed;
    const on = live(), wait = connecting();
    const key = (on ? 'on' : wait ? 'wait' : 'off') + (s.paper && s.paper.voice_available ? '' : 'x');
    if (mic.dataset.k !== key) {
      mic.dataset.k = key;
      mic.className = 'ls-mic' + (on ? ' on' : wait ? ' wait' : '');
      mic.innerHTML = MIC + '<span>' + (on ? 'Mikro an' : wait ? 'Verbinde …' : 'Mikro aus') + '</span>';
      mic.title = on ? 'AIKI hört dich. Antippen zum Ausschalten.' : 'Antippen, um mit AIKI zu sprechen.';
    }
  }
  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      old.apply(this, arguments);
      try { if (state && isStudent()) { studentButtons(state); autoVoice(state); reportVoice(state); } } catch (e) { console.error(e); }
    };
    setInterval(() => { try { if (state && isStudent()) studentButtons(state); } catch (e) { /* egal */ } }, 700);
  }
  if (window.RTCPeerConnection) {
    const proto = window.RTCPeerConnection.prototype, orig = proto.createDataChannel;
    proto.createDataChannel = function () {
      const dc = orig.apply(this, arguments);
      try {
        dc.addEventListener('open', () => {
          let n = 0;
          const iv = setInterval(() => {
            n++;
            try { if (typeof pendingMethodVoice !== 'undefined' && pendingMethodVoice && typeof sendMethodVoice === 'function') sendMethodVoice(); } catch (e) { /* egal */ }
            if (n > 15 || typeof pendingMethodVoice === 'undefined' || !pendingMethodVoice || dc.readyState !== 'open') clearInterval(iv);
          }, 1000);
        });
      } catch (e) { /* egal */ }
      return dc;
    };
  }

  /* ---------- 4. Lehrkraft: KI-Tutor, Mikro, Status, Mehr ---------- */
  function hidden(card, i) { return card.querySelectorAll('.ls-switches .ls-switch input')[i]; }
  function teacherBar(s) {
    const c = cards.get(s.id), L = s.lesson; if (!c || !c.c || !L) return;
    const panel = c.c.querySelector('.ls-panel'); if (!panel) return;
    let bar = panel.querySelector('.ls-main');
    if (!bar) {
      bar = mk('div', 'ls-main');
      const tutor = mk('button', 'ls-tutor'); tutor.type = 'button';
      tutor.onclick = () => { const i = hidden(panel, 0); if (i) i.click(); };
      const tmic = mk('button', 'ls-tmic'); tmic.type = 'button';
      tmic.onclick = () => { const i = hidden(panel, 2); if (i) i.click(); };
      const st = mk('p', 'ls-state');
      const more = mk('button', 'alt ls-morebtn', 'Mehr: Planen, Vorbereitung, Abschluss ▾'); more.type = 'button';
      more.onclick = () => { panel.classList.toggle('ls-more'); more.textContent = panel.classList.contains('ls-more') ? 'Weniger ▴' : 'Mehr: Planen, Vorbereitung, Abschluss ▾'; };
      bar.append(tutor, tmic);
      panel.querySelector('.ls-title').after(bar, st);
      panel.querySelector('.ls-pilot')?.after(more);
    }
    const [tutor, tmic] = bar.children, st = panel.querySelector('.ls-state');
    tutor.className = 'ls-tutor' + (L.ai_allowed ? ' on' : '');
    tutor.textContent = L.ai_allowed ? 'KI-Tutor AN · AIKI unterrichtet' : 'KI-Tutor AUS · antippen zum Übergeben';
    tmic.className = 'ls-tmic' + (L.listen_on ? ' on' : '');
    tmic.innerHTML = MIC + '<span>' + (L.listen_on ? 'Mein Mikro AN · AIKI hört zu' : 'Mein Mikro AUS') + '</span>';
    const online = document.body.classList.contains('k-online');
    let text, cls;
    if (!online) { text = 'KI ist offline. Oben bei „AIKI online“ den Schlüssel speichern.'; cls = 'bad'; }
    else if (L.ai_allowed) {
      const v = L.voice_status || 'Warte auf das Schüler-Gerät …';
      cls = /spricht mit|verbindet/i.test(v) ? 'ok' : /nicht|Fehler|klappt|abgebrochen|unterbrochen|Limit/i.test(v) ? 'bad' : 'info';
      text = 'KI-Tutor: ' + v;
    } else { const nm = L.ai_name || 'Mattia'; text = nm + ' sagt nichts zum Schüler. ' + (nm === 'Matteo' ? 'Er' : 'Sie') + ' liest mit und schreibt dir unten Hinweise.'; cls = 'info'; }
    if (st.textContent !== text) st.textContent = text;
    st.className = 'ls-state ' + cls;
    let vs = panel.querySelector('.ls-voice');
    if (!vs && state.voices) {
      const row = mk('label', 'ls-voicerow'); row.append(mk('span', null, 'Stimme: '));
      vs = mk('select', 'ls-voice');
      for (const [k, v] of Object.entries(state.voices)) { const o = mk('option', null, v); o.value = k; vs.append(o); }
      vs.onchange = async () => { try { state = await api('voice_set', { id: s.id, voice: vs.value }); render(); } catch (e) { error(e.message); } };
      row.append(vs); st.after(row);
    }
    if (vs && document.activeElement !== vs && vs.value !== L.voice) vs.value = L.voice || 'marin';
  }
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try { for (const s of state.students || []) teacherBar(s); } catch (e) { console.error(e); }
    };
  }
})();
/* Gesichter: Mattia/Matteo und Foto der Lehrkraft */
{ const x = document.createElement('script'); x.src = '/lesson3.js'; x.async = false; document.body.append(x); }
