const $ = s => document.querySelector(s), say = t => { $('#msg').textContent = t; };
const enc = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const dec = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
async function post(path, data) {
  let r;
  try { r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data || {})}); }
  catch { throw new Error('The homelab does not answer. Are you at home, or is Tailscale on?'); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof j.detail == 'string' ? j.detail : 'That did not work.');
  return j;
}
const human = e => e.name == 'NotAllowedError' ? 'Face ID was cancelled.' : e.name == 'InvalidStateError' ? 'This device already has it turned on.' : e.message;
const busy = (b, f) => async ev => { ev?.preventDefault(); b.disabled = true; say(''); try { await f(ev); } catch (e) { say(human(e)); } b.disabled = false; };

const face = busy($('#face'), async () => { $('#pw').open = true;
  const o = await post('/api/passkey/options');
  o.challenge = dec(o.challenge); o.allowCredentials = (o.allowCredentials || []).map(c => ({...c, id: dec(c.id)}));
  const c = await navigator.credentials.get({publicKey: o}), r = c.response;
  await post('/api/passkey/verify', {credential: {id: c.id, rawId: enc(c.rawId), type: c.type, clientExtensionResults: {},
    response: {clientDataJSON: enc(r.clientDataJSON), authenticatorData: enc(r.authenticatorData), signature: enc(r.signature), userHandle: r.userHandle ? enc(r.userHandle) : null}}});
  localStorage.atlasFace = 1; location.replace('/' + location.hash);
});
$('#face').onclick = face;
$('#form').onsubmit = busy($('#form button'), async () => {
  await post('/api/password', {username: $('[name=username]').value, password: $('[name=password]').value});
  location.replace(window.PublicKeyCredential && !localStorage.atlasFace ? '/account' : '/' + location.hash);
});
$('#add').onclick = busy($('#add'), async () => {
  const o = await post('/api/passkey/new');
  o.challenge = dec(o.challenge); o.user.id = dec(o.user.id); o.excludeCredentials = (o.excludeCredentials || []).map(c => ({...c, id: dec(c.id)}));
  const c = await navigator.credentials.create({publicKey: o}), r = c.response;
  const name = /iPhone/.test(navigator.userAgent) ? 'iPhone' : /Android/.test(navigator.userAgent) ? 'Android phone' : /Mac/.test(navigator.userAgent) ? 'Mac or iPad' : 'Computer';
  await post('/api/passkey/add', {name, credential: {id: c.id, rawId: enc(c.rawId), type: c.type, clientExtensionResults: {},
    response: {clientDataJSON: enc(r.clientDataJSON), attestationObject: enc(r.attestationObject)}}});
  localStorage.atlasFace = 1; await keys(); say('Face ID is on. Next time, one look is enough.');
});
$('#lock').onclick = busy($('#lock'), async () => { await post('/api/lock'); location.replace('/'); });
$('#lockall').onclick = busy($('#lockall'), async () => { await post('/api/lock', {all: true}); location.replace('/'); });
async function keys() {
  const r = await fetch('/api/me'); if (r.status == 401) return location.replace('/');
  const day = t => new Date(t * 1000).toLocaleDateString(), list = (await r.json()).passkeys, ul = $('#keys');
  ul.replaceChildren(...list.map(k => { const li = document.createElement('li'), d = document.createElement('div'), s = document.createElement('small'), b = document.createElement('button');
    d.textContent = k.name; s.textContent = 'Added ' + day(k.created) + (k.used ? ', last used ' + day(k.used) : ''); d.append(s); b.textContent = 'Remove';
    b.onclick = busy(b, async () => { await post('/api/passkey/remove', {id: k.id}); await keys(); say(k.name + ' was removed.'); }); li.append(d, b); return li; }));
}
if (location.pathname == '/account') { $('#account').hidden = false; keys().catch(e => say(e.message)); }
else {
  $('#signin').hidden = false; if (!window.PublicKeyCredential) $('#face').hidden = true;
  if (localStorage.atlasFace) face(); else { $('#pw').open = true; }
}
