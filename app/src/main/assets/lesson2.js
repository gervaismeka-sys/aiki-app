'use strict';
/* AIKI V18 – Wenn die Lehrkraft übergibt, startet AIKIs Stimme beim Schüler von selbst und AIKI fängt an zu sprechen.
   Die Lehrkraft sieht im Kasten „Unterricht“, was beim Schüler mit der Stimme los ist. */
(() => {
  const $ = id => document.getElementById(id);
  const STEP = { 0: 'Vorwissen', 1: 'Erklären', 2: 'Erklären', 3: 'Üben', 4: 'Probe', 5: 'Probe' };
  const isStudent = () => typeof role !== 'undefined' && role === 'student';
  const V = { userStop: false, tries: 0, last: 0, startedAt: 0, wasLive: false, sent: '', sentAt: 0, allowed: false };
  const live = () => (typeof aiPeer !== 'undefined' && !!aiPeer) || (typeof voiceConnecting !== 'undefined' && voiceConnecting);
  function kickoff(s) {
    const st = s.step ? STEP[s.step.phase] || '' : '';
    const ctx = 'Der Lehrer hat dir die Stunde übergeben. Fang jetzt selbst an: begrüße ' + (s.alias || 'den Schüler') + ' in einem kurzen Satz' +
      (st ? ' und starte mit dem Schritt „' + st + '“' : '') + (s.step && s.step.title ? ' zum Thema „' + s.step.title + '“' : '') +
      '. Stell eine kurze Frage und warte auf die Antwort.';
    try { if (typeof paperKey !== 'undefined') pendingMethodVoice = { key: paperKey, context: ctx }; } catch (e) { /* egal */ }
  }
  document.addEventListener('click', e => {
    if (!e.target.closest?.('.k-aiki-talk')) return;
    if (live()) V.userStop = true;
    else { V.userStop = false; V.tries = 0; if (typeof state !== 'undefined' && state && state.ai_allowed) kickoff(state); }
  }, true);
  function autoVoice(s) {
    if (!s.ai_allowed) { V.allowed = false; V.userStop = false; V.tries = 0; return; }
    if (!V.allowed) { V.allowed = true; V.userStop = false; V.tries = 0; }
    const p = s.paper || {};
    const isLive = live();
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
  function reportVoice(s) {
    if (!s.ai_allowed) return;
    const toast = document.querySelector('.k-voice-toast');
    let t = (toast && !toast.hidden && toast.textContent) || ($('voiceStatus') && $('voiceStatus').textContent) || '';
    if (live() && !/Fehler|abgebrochen|unterbrochen|nicht/i.test(t)) t = 'AIKI ist im Gespräch. ' + t;
    t = t.trim().slice(0, 240);
    if (!t || (t === V.sent && Date.now() - V.sentAt < 60000)) return;
    V.sent = t; V.sentAt = Date.now();
    api('voice_status', { text: t }).catch(() => {});
  }
  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      old.apply(this, arguments);
      try { if (state && isStudent()) { autoVoice(state); reportVoice(state); } } catch (e) { console.error(e); }
    };
  }
  /* Den Gesprächsanfang sicher losschicken, sobald der Kanal offen ist. */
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
  /* Lehrkraft: Stand der Stimme beim Schüler */
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try {
        for (const s of state.students || []) {
          const c = cards.get(s.id), L = s.lesson; if (!c || !c.c || !L) continue;
          const sw = c.c.querySelector('.ls-switches'); if (!sw) continue;
          let vs = c.c.querySelector('.ls-vs');
          if (!vs) { vs = document.createElement('p'); vs.className = 'ls-vs'; vs.style.cssText = 'margin:0;font-size:13px;color:#4B2FA6;background:#F3EFFD;border-radius:8px;padding:6px 8px'; sw.after(vs); }
          vs.hidden = !L.ai_allowed;
          vs.textContent = L.ai_allowed ? 'Stimme beim Schüler: ' + (L.voice_status || 'noch keine Rückmeldung vom Schüler-Gerät') : '';
        }
      } catch (e) { console.error(e); }
    };
  }
})();
