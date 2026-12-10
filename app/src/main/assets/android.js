'use strict';
/* AIKI V15 – Android-App. Läuft nach room.html, v5.js und v14.js.
   Startseite: Schüler tippen ihren Namen an, die Lehrkraft öffnet mit PIN. */
(() => {
  const PIN_KEY = 'aiki_lehrer_pin_v14';
  const COLORS = ['#FF8787', '#4C6EF5', '#40C057', '#FAB005', '#BE4BDB', '#15AABF', '#FD7E14'];
  const TILE = ['#FFE3E3', '#DBE4FF', '#D3F9D8', '#FFF3BF', '#F3D9FA', '#C5F6FA', '#FFE8CC'];
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const button = (cls, onclick) => { const b = mk('button', cls); b.type = 'button'; b.onclick = onclick; return b; };

  async function pinHash(pin) {
    const data = new TextEncoder().encode('AIKI-V14|' + pin);
    if (window.crypto?.subtle) {
      const buf = await crypto.subtle.digest('SHA-256', data);
      return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
    }
    let h = 0; for (const b of data) h = (h * 31 + b) >>> 0; return 'x' + h.toString(16);
  }
  const storedPin = () => { try { return localStorage.getItem(PIN_KEY); } catch (e) { return null; } };
  const savePin = h => { try { localStorage.setItem(PIN_KEY, h); return true; } catch (e) { return false; } };

  const icon = svg => { const s = mk('span', 'kh-emo'); s.innerHTML = svg; s.setAttribute('aria-hidden', 'true'); return s; };
  async function enter(roleName, key, remote) {
    window.__aikiRemote = !!remote;
    if (roleName === 'teacher') applyOnline(onlineState());
    $('role').value = roleName;
    $('token').value = key;
    await $('enter').onclick();
  }

  /* ---------- Bildschirm anpassen: Handy zeigt dasselbe Bild wie das Tablet, nur kleiner ---------- */
  function fitScreen() {
    const sw = screen.width, sh = screen.height;
    if (!sw || !sh) return;
    const scale = sw > sh ? Math.min(1, sh / 540) : Math.min(1, sw / 600);
    const w = Math.round(sw / scale), z = scale.toFixed(3);
    const content = scale < 1 ? `width=${w}, initial-scale=${z}, minimum-scale=${z}, maximum-scale=${z}, user-scalable=no` : 'width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no';
    let meta = document.querySelector('meta[name=viewport]');
    if (!meta) { meta = document.createElement('meta'); meta.name = 'viewport'; document.head.append(meta); }
    if (meta.content !== content) meta.content = content;
  }
  fitScreen();
  { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = '/android2.css'; document.head.append(l); }
  { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = '/explain.css'; document.head.append(l); }
  { const x = document.createElement('script'); x.src = '/explain.js'; document.body.append(x); }
  window.addEventListener('orientationchange', () => setTimeout(fitScreen, 150));
  screen.orientation?.addEventListener?.('change', () => setTimeout(fitScreen, 150));

  /* ---------- WebRTC: immer mit STUN-Server, damit AIKI auch über Mobilfunk erreichbar ist ---------- */
  if (window.RTCPeerConnection) {
    const RPC = window.RTCPeerConnection;
    const Wrapped = function (cfg) {
      const c = Object.assign({}, cfg || {});
      if (!c.iceServers || !c.iceServers.length) c.iceServers = [{ urls: 'stun:stun.l.google.com:19302' }, { urls: 'stun:stun.cloudflare.com:3478' }];
      const pc = new RPC(c);
      const t0 = Date.now(); window.__aikiLog = [];
      const log = msg => { window.__aikiLog = (window.__aikiLog || []).concat(Math.round((Date.now() - t0) / 100) / 10 + ' s: ' + msg).slice(-12); };
      // Kurze Aussetzer im Mobilfunk/WLAN nicht sofort als Abbruch werten.
      let handler = null;
      Object.defineProperty(pc, 'onconnectionstatechange', { configurable: true, get() { return handler; }, set(fn) { handler = fn; } });
      pc.addEventListener('connectionstatechange', () => {
        log('Verbindung ' + pc.connectionState);
        if (!handler) return;
        if (pc.connectionState === 'disconnected') {
          setTimeout(() => { if (pc.connectionState === 'disconnected' || pc.connectionState === 'failed') handler.call(pc); }, 8000);
        } else handler.call(pc);
      });
      pc.addEventListener('iceconnectionstatechange', () => log('Netz ' + pc.iceConnectionState));
      const mkChannel = pc.createDataChannel.bind(pc);
      pc.createDataChannel = function () {
        const dc = mkChannel(...arguments);
        dc.addEventListener('open', () => log('AIKI-Kanal offen'));
        dc.addEventListener('close', () => log('AIKI-Kanal zu'));
        dc.addEventListener('message', e => {
          try {
            const ev = JSON.parse(e.data);
            if (ev.type === 'error') { log('AIKI-Fehler: ' + (ev.error && ev.error.message || '')); window.__aikiError = 'AIKI meldet: ' + (ev.error && ev.error.message || 'Fehler'); }
            if (ev.type === 'session.created' || ev.type === 'session.updated') log(ev.type);
            if (ev.type === 'response.done' && ev.response && ev.response.status === 'failed') { const d = ev.response.status_details; const m = d && d.error && d.error.message || 'Antwort fehlgeschlagen'; log('Antwort: ' + m); window.__aikiError = 'AIKI meldet: ' + m; }
          } catch (err) { /* kein JSON */ }
        });
        return dc;
      };
      return pc;
    };
    Wrapped.prototype = RPC.prototype;
    if (RPC.generateCertificate) Wrapped.generateCertificate = RPC.generateCertificate.bind(RPC);
    window.RTCPeerConnection = Wrapped;
  }

  /* ---------- Schnelle Brücke: Anfragen laufen im Hintergrund ---------- */
  if (window.Mathelogik && window.Mathelogik.requestAsync) {
    const wait = new Map(); let next = 0;
    window.__aikiDone = (id, txt) => { const f = wait.get(id); wait.delete(id); if (f) f(txt); };
    api = async function (action, extra = {}) {
      const body = JSON.stringify(window.__aikiRemote ? { action, token, ...extra, _remote: 1 } : { action, token, ...extra });
      const txt = await new Promise(r => { const id = ++next; wait.set(id, r); window.Mathelogik.requestAsync(id, body); });
      const result = JSON.parse(txt);
      if (!result.ok) throw Error(result.error || 'Anfrage fehlgeschlagen');
      return result.data;
    };
  }

  /* ---------- Startseite ---------- */
  const home = mk('div'); home.id = 'kHome';
  const mascot = mk('div', 'kh-mascot');
  mascot.innerHTML = '<svg viewBox="0 0 120 120" width="118" height="118" aria-hidden="true"><line x1="60" y1="18" x2="60" y2="4" stroke="#1E2A4A" stroke-width="4" stroke-linecap="round"/><circle cx="60" cy="5" r="6" fill="#FF8787"/><circle cx="60" cy="66" r="48" fill="#FFD43B"/><path d="M14 74a48 48 0 0 0 92 0" fill="#FAB005" opacity=".5"/><circle cx="43" cy="60" r="7" fill="#1E2A4A"/><circle cx="77" cy="60" r="7" fill="#1E2A4A"/><circle cx="45" cy="58" r="2.4" fill="#fff"/><circle cx="79" cy="58" r="2.4" fill="#fff"/><path d="M42 80q18 16 36 0" fill="none" stroke="#1E2A4A" stroke-width="5" stroke-linecap="round"/><circle cx="30" cy="78" r="7" fill="#FF8787" opacity=".6"/><circle cx="90" cy="78" r="7" fill="#FF8787" opacity=".6"/></svg>';
  const hello = mk('div', 'kh-hello', 'Hallo!');
  const title = mk('h1', null, 'Wer ist heute dabei?');
  const choices = mk('div', 'kh-choices');
  const studentBtn = button('kh-card kh-student', () => showStudents());
  studentBtn.append(icon('<svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="#1E2A4A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20l4-1 11-11-3-3L5 16z"/><path d="M14 6l3 3"/></svg>'), mk('b', null, 'Ich bin Schüler:in'), mk('small', null, 'Namen antippen und loslegen'));
  const teacherBtn = button('kh-card kh-teacher', () => showPin());
  teacherBtn.append(icon('<svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="#3B5BDB" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="10" width="14" height="10" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>'), mk('b', null, 'Ich bin Lehrkraft'), mk('small', null, 'mit deiner PIN'));
  choices.append(studentBtn, teacherBtn);
  const panel = mk('div'); panel.id = 'kPanel'; panel.setAttribute('aria-live', 'polite');
  const foot = mk('p', 'kh-foot', 'Testphase · bitte nur Beispieldaten verwenden');
  home.append(mascot, hello, title, choices, panel, foot);
  $('login').prepend(home);

  function pressed(which) {
    studentBtn.setAttribute('aria-pressed', String(which === 'student'));
    teacherBtn.setAttribute('aria-pressed', String(which === 'teacher'));
  }

  /* ---------- Schüler: Namen antippen (dieses Gerät oder Lehrer-Gerät im WLAN) ---------- */
  function nameGrid(info, remote) {
    const grid = mk('div', 'kh-names');
    info.students.forEach((s, i) => {
      const b = button('kh-name', async () => {
        if (remote) applyOnline({ online: !!info.online });
        await enter('student', s.token, remote);
      });
      b.style.background = TILE[i % TILE.length];
      b.style.boxShadow = '0 5px 0 rgba(30,42,74,.14)';
      const ava = mk('span', 'kh-ava', (s.alias.trim()[0] || '?').toUpperCase());
      ava.style.background = COLORS[i % COLORS.length];
      b.append(ava, mk('span', null, s.alias), mk('small', null, s.topic));
      b.disabled = !info.active;
      grid.append(b);
    });
    return grid;
  }
  function showStudents() {
    pressed('student');
    panel.replaceChildren(mk('h2', null, 'Tipp auf deinen Namen'));
    let local = { active: false, students: [] };
    try { local = JSON.parse(window.Mathelogik.students()); } catch (e) { /* alte App-Hülle */ }
    let remote = { connected: false };
    try { if (window.Mathelogik.remoteHello) remote = JSON.parse(window.Mathelogik.remoteHello()); } catch (e) { /* kein WLAN-Teil */ }
    if (remote.connected) {
      panel.append(mk('p', 'kh-sub', 'Lehrer-Gerät ' + remote.host + (remote.online ? ' · AIKI online' : '')));
      if (!remote.students.length) panel.append(mk('p', 'kh-note', 'Auf dem Lehrer-Gerät ist noch niemand angelegt.'));
      else {
        if (!remote.active) panel.append(mk('p', 'kh-note', 'Der Termin hat noch nicht begonnen. Sag deiner Lehrkraft Bescheid.'));
        panel.append(nameGrid(remote, true));
      }
    }
    if (local.students.length) {
      if (remote.connected) panel.append(mk('p', 'kh-sub', 'Auf diesem Gerät'));
      if (!local.active) panel.append(mk('p', 'kh-note', 'Der Termin auf diesem Gerät hat noch nicht begonnen.'));
      panel.append(nameGrid(local, false));
    }
    if (!remote.connected && !local.students.length) panel.append(mk('p', 'kh-note', 'Verbinde dich mit dem Gerät deiner Lehrkraft. Adresse und Code stehen dort in der Lehreransicht.'));
    if (remote.error) panel.append(mk('p', 'kh-msg', remote.error));
    panel.append(connectForm(remote));
  }
  function connectForm(remote) {
    const box = mk('details', 'kh-connect');
    box.open = !remote.connected && !remote.saved;
    box.append(mk('summary', null, remote.connected || remote.saved ? 'Anderes Lehrer-Gerät' : 'Mit Lehrer-Gerät verbinden'));
    const row = mk('div', 'kh-connect-row');
    const host = mk('input'); host.placeholder = 'Adresse, z. B. 192.168.178.23'; host.inputMode = 'decimal'; host.autocomplete = 'off'; host.value = remote.host || '';
    const code = mk('input'); code.placeholder = 'Code'; code.inputMode = 'numeric'; code.maxLength = 4; code.autocomplete = 'off';
    const msg = mk('p', 'kh-msg');
    const go = button('', () => {
      msg.textContent = 'Verbinde …';
      setTimeout(() => {
        let r;
        try { r = JSON.parse(window.Mathelogik.connect(JSON.stringify({ host: host.value, code: code.value }))); } catch (e) { r = { error: 'Verbinden geht in dieser App-Version nicht.' }; }
        if (r.error) { msg.textContent = r.error; return; }
        showStudents();
      }, 30);
    }); go.textContent = 'Verbinden';
    row.append(host, code, go);
    box.append(row, msg);
    return box;
  }

  /* ---------- Lehrkraft: PIN-Tastatur ---------- */
  function showPin() {
    pressed('teacher');
    const has = !!storedPin();
    let first = null, value = '';
    const head = mk('h2', null, has ? 'Deine PIN' : 'Neue PIN festlegen');
    const sub = mk('p', 'kh-foot', has ? '' : '4 bis 8 Ziffern. Merk sie dir gut!');
    const dots = mk('div', 'kh-dots');
    const msg = mk('p', 'kh-msg'); msg.setAttribute('role', 'status');
    const draw = () => { dots.replaceChildren(...Array.from({ length: Math.max(4, value.length) }, (_, i) => mk('span', i < value.length ? 'on' : ''))); };
    const pad = mk('div', 'kh-pad');
    const shake = () => { dots.classList.remove('kh-shake'); void dots.offsetWidth; dots.classList.add('kh-shake'); };
    async function ok() {
      if (!/^\d{4,8}$/.test(value)) { msg.textContent = 'Bitte 4 bis 8 Ziffern.'; shake(); return; }
      if (!has && first === null) { first = value; value = ''; head.textContent = 'Nochmal zur Kontrolle'; msg.textContent = ''; draw(); return; }
      if (!has) {
        if (value !== first) { first = null; value = ''; head.textContent = 'Neue PIN festlegen'; msg.textContent = 'Die PINs waren nicht gleich. Nochmal!'; draw(); shake(); return; }
        if (!savePin(await pinHash(value))) { msg.textContent = 'PIN konnte nicht gespeichert werden.'; return; }
      } else if (await pinHash(value) !== storedPin()) { value = ''; draw(); msg.textContent = 'Falsche PIN.'; shake(); return; }
      await enter('teacher', window.Mathelogik.teacherToken());
    }
    for (const k of ['1', '2', '3', '4', '5', '6', '7', '8', '9', '⌫', '0', 'OK']) {
      const b = button('kh-key' + (k === 'OK' ? ' kh-ok' : k === '⌫' ? ' kh-del' : ''), () => {
        msg.textContent = '';
        if (k === 'OK') return ok();
        if (k === '⌫') value = value.slice(0, -1); else if (value.length < 8) value += k;
        draw();
      });
      b.textContent = k; if (k === '⌫') b.setAttribute('aria-label', 'Löschen');
      pad.append(b);
    }
    draw();
    panel.replaceChildren(head, sub, dots, pad, msg);
  }

  /* ---------- Online-Modus (OpenAI) ---------- */
  function onlineState() { try { return JSON.parse(window.Mathelogik.onlineStatus()); } catch (e) { return { online: false }; } }
  function applyOnline(st) { document.body.classList.toggle('k-online', !!st.online); }
  applyOnline(onlineState());
  const box = mk('details', 'card'); box.id = 'kOnline';
  box.append(mk('summary', null, 'AIKI online: Sprechen und Blattprüfung'));
  const stateLine = mk('p', 'k-state');
  const note = mk('p', 'muted', 'Mit deinem OpenAI-Schlüssel kann AIKI mit den Schülern sprechen, das Blatt prüfen und Notizen schreiben. Dafür gehen Blatt und Stimme an OpenAI – nur nach Freigabe durch den Schüler. Kosten: wenige Cent pro Minute Gespräch.');
  const row = mk('div', 'k-row');
  const keyIn = mk('input'); keyIn.type = 'password'; keyIn.placeholder = 'API-Schlüssel (sk-…)'; keyIn.autocomplete = 'off'; keyIn.spellcheck = false;
  const model = mk('input'); model.placeholder = 'Modell für Blattprüfung';
  const rt = mk('input'); rt.placeholder = 'Modell für Sprechen';
  const lab = (t, n) => { const l = mk('label', null, t); return [l, n]; };
  const btns = mk('div', 'k-btns');
  const save = button('', async () => {
    const r = JSON.parse(window.Mathelogik.setOnline(JSON.stringify({ key: keyIn.value.trim(), model: model.value.trim(), realtime: rt.value.trim() })));
    if (r.error) { stateLine.textContent = r.error; stateLine.className = 'k-state'; return; }
    keyIn.value = ''; draw(r); try { await poll(); } catch (e) { /* egal */ }
    if (r.online) runTest();
  }); save.textContent = 'Speichern';
  const off = button('alt', async () => { if (!confirm('Schlüssel von diesem Gerät löschen?')) return; draw(JSON.parse(window.Mathelogik.setOnline(JSON.stringify({ remove: true })))); try { await poll(); } catch (e) { /* egal */ } }); off.textContent = 'Schlüssel löschen';
  const testBtn = button('alt', () => runTest()); testBtn.textContent = 'Verbindung testen';
  const testOut = mk('div', 'k-test');
  function runTest() {
    testOut.replaceChildren(mk('p', null, 'Teste die Verbindung zu OpenAI … (bis zu 30 Sekunden)'));
    setTimeout(() => {
      let r;
      try { r = JSON.parse(window.Mathelogik.testOnline()); } catch (e) { r = { ok: false, lines: ['Test geht in dieser App-Version nicht.'] }; }
      testOut.replaceChildren(...r.lines.map(t => mk('p', t.startsWith('✓') ? 'ok' : 'bad', t)));
      draw(onlineState());
    }, 50);
  }
  btns.append(save, testBtn, off);
  row.append(...lab('OpenAI-API-Schlüssel', keyIn), ...lab('Modell Blattprüfung', model), ...lab('Modell Sprechen', rt), btns);
  box.append(stateLine, note, row, testOut);
  function draw(st) {
    applyOnline(st);
    stateLine.textContent = st.online ? 'Online aktiv · Schlüssel ' + st.hint : 'Aus · App läuft komplett offline';
    stateLine.className = 'k-state' + (st.online ? ' on' : '');
    model.value = st.model || ''; rt.value = st.realtime || '';
    off.hidden = !st.online;
  }
  draw(onlineState());
  $('teacher').append(box);

  /* ---------- Lehrkraft: So verbinden sich die Schüler ---------- */
  const lanCard = mk('div', 'card k-lan'); lanCard.id = 'kLan';
  function drawLan() {
    let info = { ips: [] };
    try { info = JSON.parse(window.Mathelogik.lanInfo()); } catch (e) { /* alte App */ }
    const ips = (info.ips || []).filter(ip => !ip.startsWith('127.'));
    lanCard.replaceChildren(mk('h2', null, 'Schüler verbinden'));
    if (!info.port) { lanCard.append(mk('p', 'muted', 'Der WLAN-Teil konnte nicht starten. Starte die App neu.')); return; }
    const row = mk('div', 'k-lan-row');
    const a = mk('div', 'k-lan-box'); a.append(mk('small', null, 'Adresse'), mk('b', null, ips.length ? ips.join('  oder  ') + (info.port !== 8765 ? ':' + info.port : '') : 'kein WLAN'));
    const c = mk('div', 'k-lan-box'); c.append(mk('small', null, 'Code'), mk('b', null, info.code));
    row.append(a, c);
    lanCard.append(row, mk('p', 'muted', 'Schüler öffnen die AIKI-App auf ihrem Gerät, tippen „Ich bin Schüler:in“ und geben Adresse und Code ein. Beide Geräte im selben WLAN (oder Schüler im Hotspot von diesem Handy). Diese App muss offen bleiben.'));
  }
  drawLan();
  $('teacher').prepend(lanCard);
  window.addEventListener('focus', drawLan);

  /* ---------- AIKI-Knöpfe auf dem großen Blatt ---------- */
  const wait = ms => new Promise(r => setTimeout(r, ms));
  async function talk() {
    const stop = $('voiceStop'), start = $('voiceStart'), ok = $('externalConsent');
    if (stop && !stop.hidden && !stop.disabled) { stop.click(); return; }
    if (ok && !ok.checked) {
      if (!confirm('AIKI hört dir zu und sieht dein Rechenblatt. Dafür gehen Stimme und Blatt an OpenAI. Einverstanden?')) return;
      ok.click(); await wait(900);
      if (!ok.checked) return;
    }
    if (start && !start.disabled) start.click(); else error($('voiceStatus')?.textContent || 'AIKI kann gerade nicht sprechen.');
  }
  function addAikiButtons() {
    const bar = document.querySelector('.k14-bigbar'); if (!bar || bar.querySelector('.k-aiki-talk')) return !!bar;
    const help = $('k14Help');
    const t = button('k-aiki-talk', talk); t.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg><span>Mit AIKI sprechen</span>';
    const c = button('k-aiki-check alt', async () => {
      const ok = $('externalConsent');
      if (ok && !ok.checked) { if (!confirm('AIKI schaut sich dein Rechenblatt an. Dafür geht das Blatt an OpenAI. Einverstanden?')) return; ok.click(); await wait(900); }
      $('checkInk')?.click();
    }); c.textContent = 'Blatt prüfen';
    help.before(c, t);
    setInterval(() => {
      const stop = $('voiceStop');
      const p = (typeof state !== 'undefined' && state && state.paper) || null;
      const live = stop && !stop.hidden && !stop.disabled;
      let block = '';
      if (p && p.takeover) block = 'Der Lehrer hat übernommen. AIKI ist aus, bis der Lehrer „Zurück an AIKI“ tippt.';
      else if (state && state.request) block = 'Der Lehrer wurde gerufen. AIKI wartet, bis der Lehrer antwortet.';
      else if (p && p.voice_available === false) block = 'AIKI-Stimme ist aus. Lehrer: Schlüssel unter „AIKI online“ prüfen.';
      t.disabled = !!block && !live;
      t.classList.toggle('live', !!live);
      t.querySelector('span').textContent = live ? 'Gespräch beenden' : 'Mit AIKI sprechen';
      voiceBlock = block;
    }, 500);
    return true;
  }
  const aikiTimer = setInterval(() => { if (addAikiButtons()) clearInterval(aikiTimer); }, 500);

  /* ---------- Hinweis, warum AIKI nicht spricht – überall sichtbar ---------- */
  let voiceBlock = '', lastText = '', shownAt = 0, stopReason = '';
  const toast = mk('div', 'k-voice-toast'); toast.setAttribute('role', 'status'); toast.hidden = true;
  document.body.append(toast);
  if (typeof stopAI === 'function') {
    const origStop = stopAI;
    stopAI = function (notify) {
      try {
        const st = aiPeer && aiPeer.connectionState;
        if (window.__aikiError) { stopReason = window.__aikiError; window.__aikiError = ''; }
        else if (st === 'failed' || st === 'disconnected') stopReason = 'Verbindung zu AIKI abgebrochen. Ablauf: ' + (window.__aikiLog || []).join(' · ');
        else if (aiPeer && state && state.paper && !state.paper.voice_open) stopReason = 'AIKI wurde vom Lernraum beendet (Lehrer, Hilfe-Ruf oder neue Aufgabe).';
        if (stopReason) { lastText = stopReason; shownAt = Date.now(); stopReason = ''; }
      } catch (e) { /* egal */ }
      return origStop.apply(this, arguments);
    };
  }
  setInterval(() => {
    const stop = $('voiceStop'), live = stop && !stop.hidden && !stop.disabled;
    let said = ($('voiceStatus')?.textContent || '').trim();
    if (/device not found|NotFound/i.test(said)) said = 'Kein Mikrofon gefunden.';
    else if (/denied|NotAllowed|Permission/i.test(said)) said = 'Mikrofon nicht erlaubt. In den Handy-Einstellungen bei der AIKI-App das Mikrofon erlauben.';
    else if (said === 'AIKI-Mikrofon aus.' && Date.now() - shownAt < 12000) said = lastText;
    if (said && said !== lastText) { lastText = said; shownAt = Date.now(); }
    if (window.__aikiError && live) { lastText = window.__aikiError; shownAt = Date.now(); window.__aikiError = ''; }
    const text = voiceBlock || (Date.now() - shownAt < 30000 || live ? lastText : '');
    toast.textContent = text;
    toast.hidden = !text || role !== 'student' || !document.body.classList.contains('k-online') || $('student').hidden;
  }, 500);

  /* ---------- Lehreransicht: Zugänge ---------- */
  credential = function (alias, key) {
    const row = el('p', null, 'note');
    const tryIt = el('button', 'Als Schüler testen', 'alt');
    tryIt.type = 'button';
    tryIt.onclick = async () => {
      if (busy) return;
      clearInterval(timer);
      if (polling) await polling;
      show('teacher', false);
      await enter('student', key);
      if (!$('login').hidden) return;
      window.scrollTo(0, 0);
    };
    row.append(el('strong', alias + ' '), tryIt);
    $('credentials').append(row);
    if (!$('kAddHint')) { const h = mk('p', null, 'Schüler können sich jetzt auf der Startseite mit ihrem Namen anmelden, sobald der Termin läuft.'); h.id = 'kAddHint'; $('credentials').after(h); }
  };
})();
