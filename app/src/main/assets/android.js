'use strict';
/* AIKI V14 – Android-Testversion (offline, ohne Server). Läuft nach room.html, v5.js und v14.js.
   - Lehreransicht nur mit PIN (wird beim ersten Öffnen festgelegt, gespeichert als SHA-256 im Gerät).
   - "Als Schüler testen" direkt aus den Zugängen der Lehrkraft. */
const banner = el('p', 'AIKI · Android-Testversion · offline. Bitte nur mit Beispieldaten testen.', 'muted');
banner.id = 'androidIntro';
const access = el('button', 'Lehreransicht öffnen');
access.id = 'teacherAccess';
access.type = 'button';
const pinBox = el('div');
pinBox.id = 'teacherPinBox';
pinBox.hidden = true;
const login = $('login');
login.querySelector('h1,h2')?.after(banner, access, pinBox);

const PIN_KEY = 'aiki_lehrer_pin_v14';
async function pinHash(pin) {
  const data = new TextEncoder().encode('AIKI-V14|' + pin);
  if (window.crypto?.subtle) {
    const buf = await crypto.subtle.digest('SHA-256', data);
    return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
  }
  let h = 0; for (const b of data) h = (h * 31 + b) >>> 0; return 'x' + h.toString(16);
}
function storedPin() { try { return localStorage.getItem(PIN_KEY); } catch (e) { return null; } }
function savePin(h) { try { localStorage.setItem(PIN_KEY, h); return true; } catch (e) { return false; } }

async function openTeacher() {
  $('role').value = 'teacher';
  $('token').value = window.Mathelogik.teacherToken();
  await $('enter').onclick();
}

access.onclick = () => {
  const has = !!storedPin();
  pinBox.replaceChildren();
  const label = el('label', has ? 'Lehrer-PIN' : 'Neue Lehrer-PIN festlegen (4 bis 8 Ziffern)');
  const pin = el('input'); pin.type = 'password'; pin.inputMode = 'numeric'; pin.autocomplete = 'off'; pin.maxLength = 8; pin.id = 'teacherPin';
  label.htmlFor = 'teacherPin';
  pinBox.append(label, pin);
  let pin2 = null;
  if (!has) {
    const l2 = el('label', 'PIN wiederholen'); pin2 = el('input'); pin2.type = 'password'; pin2.inputMode = 'numeric'; pin2.maxLength = 8; pin2.id = 'teacherPin2'; l2.htmlFor = 'teacherPin2';
    pinBox.append(l2, pin2);
  }
  const msg = el('p', '', 'muted'); msg.setAttribute('role', 'status');
  const ok = el('button', has ? 'Öffnen' : 'PIN speichern und öffnen'); ok.type = 'button';
  ok.onclick = async () => {
    const v = pin.value.trim();
    if (!/^\d{4,8}$/.test(v)) { msg.textContent = 'Bitte 4 bis 8 Ziffern eingeben.'; return; }
    if (!has) {
      if (v !== pin2.value.trim()) { msg.textContent = 'Die beiden PINs stimmen nicht überein.'; return; }
      if (!savePin(await pinHash(v))) { msg.textContent = 'PIN konnte nicht gespeichert werden.'; return; }
    } else if (await pinHash(v) !== storedPin()) {
      msg.textContent = 'PIN falsch.'; pin.value = ''; return;
    }
    pinBox.hidden = true;
    await openTeacher();
  };
  pinBox.append(ok, msg);
  pinBox.hidden = false;
  pin.focus();
};

credential = function (alias, key) {
  const row = el('p', null, 'note');
  const tryIt = el('button', 'Als Schüler testen', 'alt');
  tryIt.type = 'button';
  tryIt.onclick = async () => {
    if (busy) return;
    clearInterval(timer);
    if (polling) await polling;
    show('teacher', false);
    $('role').value = 'student';
    $('token').value = key;
    await $('enter').onclick();
    if (!$('login').hidden) return;
    window.scrollTo(0, 0);
  };
  row.append(el('strong', alias + ' '), tryIt);
  $('credentials').append(row);
};
