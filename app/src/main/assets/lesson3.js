'use strict';
/* MATHELOGIK – Gesichter: KI-Tutor Mattia (Frau) / Matteo (Mann) als Bild, Foto der Lehrkraft.
   Das Foto der Lehrkraft bleibt nur auf dem Lehrer-Handy gespeichert (nicht im Internet, nicht im Code). */
(() => {
  const $ = id => document.getElementById(id);
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const isStudent = () => typeof role !== 'undefined' && role === 'student';
  const isTeacher = () => typeof role !== 'undefined' && role === 'teacher';
  const FEMALE = ['marin', 'coral', 'sage'];
  const female = v => FEMALE.includes(v || 'marin');
  const nameOf = v => female(v) ? 'Mattia' : 'Matteo';

  const MATTIA = '<svg viewBox="0 0 120 120" aria-hidden="true"><defs><clipPath id="lsCf"><circle cx="60" cy="60" r="60"/></clipPath><linearGradient id="lsBf" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#EDE7FF"/><stop offset="1" stop-color="#D9CCF7"/></linearGradient></defs><g clip-path="url(#lsCf)"><rect width="120" height="120" fill="url(#lsBf)"/><circle cx="18" cy="26" r="2" fill="#8C6FE6"/><circle cx="100" cy="20" r="1.6" fill="#8C6FE6"/><circle cx="104" cy="44" r="2.2" fill="#B8A6EE"/><path d="M60 22c-20 0-30 14-30 32 0 14 4 30 2 44h56c-2-14 2-30 2-44 0-18-10-32-30-32z" fill="#3A2418"/><path d="M20 120c2-22 18-32 40-32s38 10 40 32z" fill="#6741D9"/><path d="M50 84h20v10c0 4-20 4-20 0z" fill="#E8B48F"/><ellipse cx="60" cy="58" rx="20" ry="24" fill="#F2C3A0"/><path d="M40 54c2-16 12-22 22-22 10 0 18 8 18 20-8-2-16-8-20-14-4 8-12 14-20 16z" fill="#3A2418"/><circle cx="52" cy="60" r="2.4" fill="#2A1A10"/><circle cx="68" cy="60" r="2.4" fill="#2A1A10"/><path d="M53 71q7 6 14 0" fill="none" stroke="#B5553C" stroke-width="2.2" stroke-linecap="round"/><circle cx="47" cy="67" r="3" fill="#F29B85" opacity=".45"/><circle cx="73" cy="67" r="3" fill="#F29B85" opacity=".45"/><path d="M38 58a22 22 0 0 1 44 0" fill="none" stroke="#2E2459" stroke-width="3"/><rect x="34" y="54" width="7" height="12" rx="3" fill="#2E2459"/><rect x="79" y="54" width="7" height="12" rx="3" fill="#2E2459"/><path d="M37 66q2 12 14 12" fill="none" stroke="#2E2459" stroke-width="2"/><circle cx="52" cy="78" r="2.4" fill="#C99A2E"/></g></svg>';
  const MATTEO = '<svg viewBox="0 0 120 120" aria-hidden="true"><defs><clipPath id="lsCm"><circle cx="60" cy="60" r="60"/></clipPath><linearGradient id="lsBm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E6EEFF"/><stop offset="1" stop-color="#C9D6F7"/></linearGradient></defs><g clip-path="url(#lsCm)"><rect width="120" height="120" fill="url(#lsBm)"/><circle cx="18" cy="26" r="2" fill="#5C7CE6"/><circle cx="100" cy="20" r="1.6" fill="#5C7CE6"/><circle cx="104" cy="44" r="2.2" fill="#9DB2EE"/><path d="M20 120c2-22 18-32 40-32s38 10 40 32z" fill="#3B5BDB"/><path d="M48 88l12 10 12-10" fill="#fff"/><path d="M50 82h20v10c0 4-20 4-20 0z" fill="#C98B5E"/><ellipse cx="60" cy="58" rx="19" ry="23" fill="#D9A077"/><path d="M41 52c0-14 9-20 19-20s19 6 19 20c-4-6-10-9-19-9s-15 3-19 9z" fill="#1E1410"/><path d="M44 70c2 10 8 14 16 14s14-4 16-14c-4 5-10 6-16 6s-12-1-16-6z" fill="#1E1410"/><circle cx="52" cy="59" r="2.4" fill="#1A120C"/><circle cx="68" cy="59" r="2.4" fill="#1A120C"/><path d="M49 53h7M64 53h7" stroke="#1E1410" stroke-width="2.2" stroke-linecap="round"/><path d="M54 71q6 4 12 0" fill="none" stroke="#7A3A26" stroke-width="2.2" stroke-linecap="round"/><path d="M38 57a22 22 0 0 1 44 0" fill="none" stroke="#1E2A4A" stroke-width="3"/><rect x="34" y="53" width="7" height="12" rx="3" fill="#1E2A4A"/><rect x="79" y="53" width="7" height="12" rx="3" fill="#1E2A4A"/><path d="M37 65q2 12 14 12" fill="none" stroke="#1E2A4A" stroke-width="2"/><circle cx="52" cy="77" r="2.4" fill="#C99A2E"/></g></svg>';
  const face = v => female(v) ? MATTIA : MATTEO;

  const css = mk('style');
  css.textContent = `
  .ls-ava { width: 34px; height: 34px; border-radius: 50%; flex: none; display: inline-block; overflow: hidden; box-shadow: 0 0 0 2px #fff; background: #EEE; }
  .ls-ava svg, .ls-ava img { width: 100%; height: 100%; display: block; object-fit: cover; }
  html body .ls-main button.ls-tutor { justify-content: flex-start !important; text-align: left; }
  .ls-talker { position: fixed; right: 12px; bottom: 86px; z-index: 9999; display: flex; align-items: center; gap: 10px; background: #fff; border: 2px solid #D9CCF7; border-radius: 40px; padding: 5px 14px 5px 5px; box-shadow: 0 6px 20px rgba(46, 36, 89, .18); font-weight: 700; color: #2E2459; font-size: 15px; }
  .ls-talker .ls-ava { width: 46px; height: 46px; }
  .ls-talker.speaking .ls-ava { animation: lsPulse 1.2s ease-in-out infinite; }
  @keyframes lsPulse { 0%, 100% { box-shadow: 0 0 0 2px #fff, 0 0 0 4px rgba(103, 65, 217, .25); } 50% { box-shadow: 0 0 0 2px #fff, 0 0 0 9px rgba(103, 65, 217, .12); } }
  .ls-photo-card { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border: 1px solid #E7DCCB; border-radius: 14px; background: #fff; margin: 0 0 10px; }
  .ls-photo-card .ls-ava { width: 56px; height: 56px; }
  .ls-photo-card small { color: #5B6470; display: block; }
  html body .k14-bigbar button.ls-call { display: inline-flex !important; align-items: center; gap: 6px; }
  html body .k14-bigbar button.ls-call .ls-ava { width: 26px; height: 26px; }
  `;
  document.head.append(css);

  /* ---------- Foto der Lehrkraft (bleibt auf dem Gerät) ---------- */
  let photo = '', photoRev = -1, photoBusy = false;
  async function loadPhoto(rev) {
    if (rev === photoRev || photoBusy) return; photoBusy = true;
    try { const d = await api('teacher_photo_get'); photo = d.image || ''; photoRev = rev; paintPhotos(); } catch (e) { /* egal */ } finally { photoBusy = false; }
  }
  function photoNode() {
    const a = mk('span', 'ls-ava');
    if (photo) { const i = mk('img'); i.src = photo; i.alt = 'Lehrer'; a.append(i); }
    else a.innerHTML = '<svg viewBox="0 0 24 24" fill="#8A94A6"><rect width="24" height="24" fill="#E3E8F0"/><circle cx="12" cy="9" r="4.5"/><path d="M3 24c0-5 4-8 9-8s9 3 9 8z"/></svg>';
    return a;
  }
  function paintPhotos() {
    for (const n of document.querySelectorAll('.ls-teacher-photo')) n.replaceChildren(photoNode());
  }
  function shrink(file) {
    return new Promise((res, rej) => {
      const img = new Image(); const url = URL.createObjectURL(file);
      img.onload = () => {
        const S = 320, c = document.createElement('canvas'); c.width = S; c.height = S;
        const m = Math.min(img.width, img.height), sx = (img.width - m) / 2, sy = Math.max(0, (img.height - m) / 3);
        c.getContext('2d').drawImage(img, sx, sy, m, m, 0, 0, S, S);
        URL.revokeObjectURL(url); res(c.toDataURL('image/jpeg', 0.85));
      };
      img.onerror = () => { URL.revokeObjectURL(url); rej(Error('Das Bild konnte nicht geöffnet werden.')); };
      img.src = url;
    });
  }
  function teacherPhotoCard() {
    const host = document.querySelector('#teacher'); if (!host || $('lsPhotoCard')) return;
    const card = mk('div', 'ls-photo-card'); card.id = 'lsPhotoCard';
    const pic = mk('span', 'ls-teacher-photo'); pic.append(photoNode());
    const txt = mk('div'); txt.append(mk('b', null, 'Dein Foto als Lehrer'), mk('small', null, 'Der Schüler sieht es bei „Lehrer rufen“. Es bleibt nur auf diesem Handy.'));
    const inp = mk('input'); inp.type = 'file'; inp.accept = 'image/*'; inp.hidden = true;
    const pick = mk('button', 'alt', 'Foto wählen'); pick.type = 'button'; pick.onclick = () => inp.click();
    inp.onchange = async () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      try { const img = await shrink(f); state = await api('teacher_photo_set', { image: img }); photo = img; photoRev = state.teacher_photo_rev; paintPhotos(); render(); }
      catch (e) { error(e.message); } finally { inp.value = ''; }
    };
    card.append(pic, txt, pick, inp);
    host.prepend(card);
  }

  /* ---------- Lehrkraft: Gesicht von Mattia/Matteo am KI-Tutor-Knopf ---------- */
  function teacherFaces() {
    teacherPhotoCard();
    if (typeof state === 'object' && state && state.teacher_photo_rev != null) loadPhoto(state.teacher_photo_rev);
    for (const s of state.students || []) {
      const c = cards.get(s.id), L = s.lesson; if (!c || !c.c || !L) continue;
      const tutor = c.c.querySelector('.ls-tutor'); if (!tutor) continue;
      const nm = nameOf(L.voice), key = (L.voice || 'marin') + ':' + L.ai_allowed;
      if (tutor.dataset.face === key && tutor.querySelector('.ls-ava')) continue;
      tutor.dataset.face = key;
      const av = mk('span', 'ls-ava'); av.innerHTML = face(L.voice);
      tutor.replaceChildren(av, mk('span', null, L.ai_allowed ? 'KI-Tutor AN · ' + nm + ' unterrichtet' : 'KI-Tutor AUS · ' + nm + ' übergeben'));
    }
  }
  if (typeof renderTeacher === 'function') {
    const oldT = renderTeacher;
    renderTeacher = function () {
      oldT.apply(this, arguments);
      try { teacherFaces(); } catch (e) { console.error(e); }
    };
  }

  /* ---------- Schüler: wer spricht gerade? ---------- */
  const live = () => typeof aiPeer !== 'undefined' && !!aiPeer;
  function studentFaces(s) {
    if (s.teacher_photo_rev != null) loadPhoto(s.teacher_photo_rev);
    const call = $('lsCall');
    if (call && !call.querySelector('.ls-teacher-photo')) { const p = mk('span', 'ls-teacher-photo'); p.append(photoNode()); call.prepend(p); }
    let t = $('lsTalker');
    const show = !!s.ai_allowed && s.phase === 'active';
    if (!show) { if (t) t.remove(); return; }
    if (!t) { t = mk('div', 'ls-talker'); t.id = 'lsTalker'; document.body.append(t); }
    const key = (s.ai_voice || 'marin') + ':' + live();
    if (t.dataset.k !== key) {
      t.dataset.k = key;
      const av = mk('span', 'ls-ava'); av.innerHTML = face(s.ai_voice);
      t.replaceChildren(av, mk('span', null, live() ? (s.ai_name || nameOf(s.ai_voice)) + ' spricht mit dir' : (s.ai_name || nameOf(s.ai_voice)) + ' ist da'));
      t.classList.toggle('speaking', live());
    }
  }
  /* Die KI sieht das Blatt: neues Bild schicken, sobald sich etwas ändert (alle 2 Sekunden prüfen). */
  setInterval(() => {
    try {
      if (!isStudent() || typeof aiChannel === 'undefined' || !aiChannel || aiChannel.readyState !== 'open') return;
      if (typeof voiceContext === 'function') voiceContext();
    } catch (e) { /* egal */ }
  }, 2000);

  /* Zurück-Taste vom Handy */
  window.__aikiBack = () => {
    const card = document.querySelector('.ls-card-back'); if (card) { card.remove(); return true; }
    if (isStudent()) { try { if (typeof stopAI === 'function') stopAI(true); } catch (e) { /* egal */ } location.reload(); return true; }
    if (isTeacher()) {
      const back = [...document.querySelectorAll('#teacher button')].find(b => /Übersicht/.test(b.textContent) && b.offsetParent);
      if (back) { back.click(); return true; }
      if (confirm('App schließen?')) return false;
      return true;
    }
    return false;
  };

  if (typeof renderStudent === 'function') {
    const old = renderStudent;
    renderStudent = function () {
      old.apply(this, arguments);
      try { if (state && isStudent()) studentFaces(state); } catch (e) { console.error(e); }
    };
    setInterval(() => { try { if (typeof state === 'object' && state && isStudent()) studentFaces(state); } catch (e) { /* egal */ } }, 800);
  }
})();
/* Whiteboard: KI schreibt an die Tafel */
for (const src of ['/lesson4.js', '/lesson5.js']) { const x = document.createElement('script'); x.src = src; x.async = false; document.body.append(x); }
