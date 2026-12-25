// Bildungsmanufaktur – Download-Auslieferung (Cloudflare Worker mit R2-Bucket "BUCKET")
// Secret: STRIPE_SECRET_KEY. Links: /d/<checkout_session_id>  und  /f/<session>/<datei-key>
const MANIFEST = __MANIFEST__; // { dateien: {eduki: [key,...]}, pakete: {eduki: [eduki,...]}, titel: {eduki: titel}, slug: {slug: eduki}, gratis: [eduki] }
const TAGE = 36500; // Kauf-Links bleiben dauerhaft gültig
const SHOP = 'https://bildungsmanufaktur.shop';

const anzeige = (k) => { const d = k.split('/').pop().replace(/^(?:v20261213_\d+_[0-9a-f]{8,64}_|\d+_)/, ''); const m = d.match(/^(.*)\.([A-Za-z0-9]+)$/); const n = (m ? m[1] : d).replace(/[_-]+/g, ' ').replace(/\s+/g, ' ').trim(); return `<span>${esc(n)}</span>` + (m ? `<i>${esc(m[2].toUpperCase())}</i>` : ''); };
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const seite = (titel, inhalt, status = 200) => new Response(`<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${esc(titel)} | Bildungsmanufaktur</title>
<style>body{font-family:system-ui,sans-serif;background:#FFF8EC;color:#262830;margin:0;padding:32px 16px}main{max-width:720px;margin:auto;background:#fff;border:2.5px solid #262830;border-radius:18px;box-shadow:4px 4px 0 #262830;padding:28px}h1{margin-top:0;font-size:28px}ul{padding:0;list-style:none}li{margin:14px 0;padding:14px;border:2px solid #262830;border-radius:12px}a.btn{display:flex;justify-content:space-between;align-items:center;gap:10px;box-sizing:border-box;max-width:100%;margin-top:8px;background:#E07A2E;color:#fff;text-decoration:none;font-weight:700;font-size:15px;line-height:1.3;padding:10px 16px;border-radius:14px;border:2px solid #262830;overflow-wrap:anywhere}a.btn i{font-style:normal;font-size:12px;background:#fff;color:#262830;border-radius:6px;padding:2px 7px;flex-shrink:0}small{color:#666}</style></head><body><main>${inhalt}<p><small><a href="${SHOP}">Zurück zum Shop</a> · Fragen? kontakt@bildungsmanufaktur.shop</small></p></main></body></html>`, { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });

const NL = `<div style="margin-top:22px;padding:16px;border:2px dashed #262830;border-radius:12px;background:#E3F4F1"><b>Lust auf mehr Gratis-Material?</b><br>Einmalig 20 % Rabatt zur Anmeldung, dazu neue Freebies und Saisonmaterial. <a href="${SHOP}/newsletter.html" style="font-weight:700;color:#1F6F78">Zum Newsletter anmelden →</a></div>`;
const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
async function tokenPruefen(env, t) {
  const [p, sig] = String(t).split('.');
  if (!p || !sig) return null;
  const roh = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('bm-konto:' + env.STRIPE_SECRET_KEY));
  const key = await crypto.subtle.importKey('raw', roh, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const soll = b64u(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(p))).slice(0, 32);
  if (soll !== sig) return null;
  let txt; try { txt = new TextDecoder().decode(Uint8Array.from(atob(p.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0))); } catch { return null; }
  const i = txt.lastIndexOf('|'); const email = txt.slice(0, i), bis = Number(txt.slice(i + 1));
  if (!email || !(bis > Date.now() / 1000)) return { abgelaufen: true };
  return { email };
}
async function kaeufe(env, email) {
  const r = await fetch('https://api.stripe.com/v1/checkout/sessions?limit=100&status=complete&customer_details[email]=' + encodeURIComponent(email), { headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}` } });
  if (!r.ok) return null;
  const d = await r.json();
  const ids = [], datum = {};
  d.data.filter((s) => s.payment_status === 'paid').sort((a, b) => b.created - a.created).forEach((s) => {
    const slugs = (s.metadata && s.metadata.positionen || '').split(',').filter(Boolean).map((x) => x.split(':')[0]);
    materialien(slugs.map((x) => MANIFEST.slug[x]).filter(Boolean)).forEach((id) => { if (!ids.includes(id)) { ids.push(id); datum[id] = s.created; } });
  });
  return { ids, datum };
}

function materialien(liste) {
  const out = new Set();
  const add = (id) => { if (MANIFEST.pakete[id]) MANIFEST.pakete[id].forEach(add); else out.add(id); };
  liste.forEach(add);
  return [...out];
}

async function sitzung(env, id) {
  if (!/^cs_(test|live)_[A-Za-z0-9]+$/.test(id)) return null;
  const r = await fetch(`https://api.stripe.com/v1/checkout/sessions/${id}`, { headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}` } });
  if (!r.ok) return null;
  const s = await r.json();
  if (s.payment_status !== 'paid') return null;
  if (Date.now() / 1000 - s.created > TAGE * 86400) return { abgelaufen: true };
  const pos = (s.metadata && s.metadata.positionen || '').split(',').filter(Boolean).map((p) => p.split(':')[0]);
  const ids = pos.map((slug) => MANIFEST.slug[slug]).filter(Boolean);
  return { ids: materialien(ids) };
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const teile = url.pathname.split('/').filter(Boolean);
    if (teile[0] === 'api' && teile[1]) return api(req, env, teile[1]);
    if (teile[0] === 'verwaltung' && (teile[1] === 'upload' || teile[1] === 'archivieren')) return hochladen(req, env, url, teile[1]);
    if (teile[0] === 'd' && teile[1]) {
      const s = await sitzung(env, teile[1]);
      if (!s) return seite('Nicht gefunden', '<h1>Dieser Download-Link ist ungültig.</h1><p>Bitte prüfe den Link aus deiner E-Mail oder schreib mir.</p>', 404);
      if (s.abgelaufen) return seite('Abgelaufen', `<h1>Dieser Download-Link ist abgelaufen.</h1><p>Links gelten ${TAGE} Tage. Schreib mir kurz, dann schicke ich dir einen neuen.</p>`, 410);
      const listen = await Promise.all(s.ids.map((id) => dateien(env, id)));
      const li = s.ids.map((id, n) => `<li><b>${esc(MANIFEST.titel[id] || id)}</b><br>${listen[n].map((k) => `<a class="btn" href="/f/${teile[1]}/${encodeURIComponent(k)}">${anzeige(k)}</a>`).join(' ') || '<small>Datei folgt per E-Mail.</small>'}</li>`).join('');
      return seite('Deine Downloads', `<h1>Deine Downloads</h1><p>Danke für deinen Kauf! Hier kannst du deine Materialien herunterladen. Der Link bleibt gültig – alle Käufe findest du außerdem jederzeit unter <a href="${SHOP}/meine-materialien.html">Meine Materialien</a>.</p>${NL}<ul>${li}</ul>`);
    }
    if (teile[0] === 'f' && teile[1] && teile[2]) {
      const key = decodeURIComponent(teile.slice(2).join('/'));
      const s = await sitzung(env, teile[1]);
      if (!s || s.abgelaufen) return seite('Kein Zugriff', '<h1>Kein Zugriff.</h1>', 403);
      const erlaubt = s.ids.some((id) => dateiErlaubt(id, key));
      if (!erlaubt) return seite('Kein Zugriff', '<h1>Kein Zugriff.</h1>', 403);
      return datei(env, key);
    }
    if ((teile[0] === 'k' || teile[0] === 'kf') && teile[1]) {
      const t = await tokenPruefen(env, teile[1]);
      if (!t) return seite('Ungültig', `<h1>Dieser Link ist ungültig.</h1><p><a href="${SHOP}/meine-materialien.html">Hier neuen Zugangslink anfordern</a></p>`, 404);
      if (t.abgelaufen) return seite('Abgelaufen', `<h1>Dieser Zugangslink ist abgelaufen.</h1><p>Aus Sicherheitsgründen gilt er 7 Tage. <a href="${SHOP}/meine-materialien.html">Hier bekommst du sofort einen neuen.</a></p>`, 410);
      const k = await kaeufe(env, t.email);
      if (!k) return seite('Fehler', '<h1>Gerade nicht erreichbar.</h1><p>Bitte versuch es in ein paar Minuten noch einmal.</p>', 502);
      if (teile[0] === 'kf' && teile[2]) {
        const key = decodeURIComponent(teile.slice(2).join('/'));
        if (!k.ids.some((id) => dateiErlaubt(id, key))) return seite('Kein Zugriff', '<h1>Kein Zugriff.</h1>', 403);
        return datei(env, key);
      }
      const listen = await Promise.all(k.ids.map((id) => dateien(env, id)));
      const dat = (x) => new Date(x * 1000).toLocaleDateString('de-DE');
      const li = k.ids.map((id, n) => `<li><b>${esc(MANIFEST.titel[id] || id)}</b><br><small>gekauft am ${dat(k.datum[id])}</small>${listen[n].map((f) => `<a class="btn" href="/kf/${teile[1]}/${encodeURIComponent(f)}">${anzeige(f)}</a>`).join('') || '<br><small>Datei folgt per E-Mail.</small>'}</li>`).join('');
      return seite('Meine Materialien', `<h1>Meine Materialien</h1><p>Angemeldet als <b>${esc(t.email)}</b>. Hier findest du alle deine Käufe – immer in der aktuellsten Version.</p>${k.ids.length ? `<ul>${li}</ul>` : '<p>Zu dieser Adresse habe ich keine Käufe gefunden.</p>'}${NL}`);
    }
    if (teile[0] === 'gratis' && teile[1]) {
      const id = teile[1];
      if (!MANIFEST.gratis.includes(id)) return seite('Nicht gefunden', '<h1>Nicht gefunden.</h1>', 404);
      if (teile[2]) {
        const key = decodeURIComponent(teile.slice(2).join('/'));
        if (!dateiErlaubt(id, key)) return seite('Nicht gefunden', '<h1>Nicht gefunden.</h1>', 404);
        return datei(env, key);
      }
      const links = (await dateien(env, id)).map((k) => `<a class="btn" href="/gratis/${id}/${encodeURIComponent(k)}">${anzeige(k)}</a>`).join(' ');
      return seite('Gratis-Download', `<h1>${esc(MANIFEST.titel[id] || 'Gratis-Download')}</h1><p>Viel Freude damit!</p><p>${links}</p>${NL}`);
    }
    if (env.ASSETS && url.hostname !== 'bm-downloads.lukas-jaskolka.workers.dev') {
      if (url.hostname === 'www.bildungsmanufaktur.shop') return Response.redirect(SHOP + url.pathname + url.search, 301);
      const paket = url.pathname.match(/^\/material\/notfallmappen-kl-(5-6|8-9)-32-vertretungsstunden/);
      if (paket) return Response.redirect(SHOP + '/material/notfallmappen-kl-' + (paket[1] === '5-6' ? '4-6' : '7-9') + '-vertretungsstunden-paket', 301);
      const nf = await env.ASSETS.fetch(new Request(url.origin + '/404.html'));
      return new Response(nf.body, { status: 404, headers: nf.headers });
    }
    return Response.redirect(SHOP, 302);
  },
};

function dateiErlaubt(id, key) {
  if (Object.hasOwn(MANIFEST.dateien, id)) return MANIFEST.dateien[id].includes(key);
  return key.startsWith(id + '_');
}

async function dateien(env, id) {
  if (Object.hasOwn(MANIFEST.dateien, id)) return MANIFEST.dateien[id];
  const r = await env.BUCKET.list({ prefix: id + '_', limit: 100 });
  return r.objects.map((o) => o.key).sort();
}

async function datei(env, key) {
  const o = await env.BUCKET.get(key);
  if (!o) return seite('Fehlt', '<h1>Diese Datei wird gerade aktualisiert.</h1><p>Bitte schreib mir kurz, ich schicke sie dir direkt.</p>', 404);
  const h = new Headers();
  o.writeHttpMetadata(h);
  h.set('content-type', (ARTEN[endung(key)] || [])[0] || 'application/octet-stream');
  h.set('content-disposition', `attachment; filename="${key.split('/').pop().replace(/"/g, '')}"`);
  h.set('cache-control', 'private, no-store');
  return new Response(o.body, { headers: h });
}

// Kaufdateien tauschen (nur aktiv, solange das Secret UPLOAD_SECRET gesetzt ist).
// Nur Aufrufe von eduki.com (Lukas' eigene Materialien), nur Schlüssel "<eduki-id>_<name>.<endung>" für bekannte Materialien ohne feste Dateiliste.
// /verwaltung/upload: legt die Datei ab; eine vorhandene gleichen Namens wird vorher nach archiv/<datum>/<key> kopiert.
// /verwaltung/archivieren: kopiert eine alte Datei nach archiv/<datum>/<key> und nimmt sie erst danach (Größe geprüft) aus der Auslieferung. Gelöscht wird nie ohne Sicherung.
const UPLOAD_ORIGIN = 'https://eduki.com';
const corsUpload = { 'access-control-allow-origin': UPLOAD_ORIGIN, 'access-control-allow-methods': 'POST, OPTIONS', 'access-control-allow-headers': 'content-type, x-bm-upload, x-sha256', 'access-control-max-age': '600', vary: 'origin' };
const jsonUpload = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store', ...corsUpload } });
const hexU = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
// erlaubte Dateiarten: Endung -> [Inhaltstyp, Anfangsbytes]
const ARTEN = {
  pdf: ['application/pdf', [0x25, 0x50, 0x44, 0x46, 0x2d]],
  docx: ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', [0x50, 0x4b, 0x03, 0x04]],
  pptx: ['application/vnd.openxmlformats-officedocument.presentationml.presentation', [0x50, 0x4b, 0x03, 0x04]],
  xlsx: ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', [0x50, 0x4b, 0x03, 0x04]],
  zip: ['application/zip', [0x50, 0x4b, 0x03, 0x04]],
};
const endung = (k) => (k.match(/\.([A-Za-z0-9]+)$/) || [])[1]?.toLowerCase();
async function gleich(a, b) {
  const [x, y] = await Promise.all([a, b].map((v) => crypto.subtle.digest('SHA-256', new TextEncoder().encode(String(v)))));
  return crypto.subtle.timingSafeEqual ? crypto.subtle.timingSafeEqual(x, y) : hexU(x) === hexU(y);
}
async function hochladen(req, env, url, aktion) {
  if (!env.UPLOAD_SECRET || String(env.UPLOAD_SECRET).length < 32) return new Response('Nicht gefunden', { status: 404 });
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: corsUpload });
  if (req.method !== 'POST') return jsonUpload({ fehler: 'nur POST' }, 405);
  if (req.headers.get('origin') !== UPLOAD_ORIGIN) return jsonUpload({ fehler: 'Herkunft' }, 403);
  if (!(await gleich(req.headers.get('x-bm-upload') || '', env.UPLOAD_SECRET))) return jsonUpload({ fehler: 'Zugang' }, 403);
  const key = url.searchParams.get('key') || '';
  const m = key.match(/^(\d{5,9})_[^\/\\\x00-\x1f\x7f]{1,180}\.([A-Za-z0-9]{2,5})$/);
  if (!m || !ARTEN[endung(key)]) return jsonUpload({ fehler: 'Schlüssel' }, 400);
  const id = m[1];
  if (!Object.hasOwn(MANIFEST.titel, id)) return jsonUpload({ fehler: 'unbekanntes Material' }, 400);
  if (Object.hasOwn(MANIFEST.dateien, id)) return jsonUpload({ fehler: 'Material hat feste Dateiliste, braucht Veröffentlichung' }, 409);
  const archivKey = `archiv/${new Date().toISOString().slice(0, 10)}/${key}`;
  if (aktion === 'archivieren') {
    const alt = await env.BUCKET.get(key);
    if (!alt) return jsonUpload({ fehler: 'Datei nicht vorhanden' }, 404);
    const groesse = alt.size;
    if (!(await env.BUCKET.head(archivKey))) await env.BUCKET.put(archivKey, alt.body, { httpMetadata: alt.httpMetadata });
    else await alt.body.cancel();
    const kopie = await env.BUCKET.head(archivKey);
    if (!kopie || kopie.size !== groesse) return jsonUpload({ fehler: 'Sicherung unvollständig, nichts entfernt' }, 500);
    await env.BUCKET.delete(key);
    return jsonUpload({ key, archiviert: archivKey, groesse });
  }
  const daten = await req.arrayBuffer();
  if (daten.byteLength < 100 || daten.byteLength > 100 * 1024 * 1024) return jsonUpload({ fehler: 'Größe' }, 400);
  const kopf = new Uint8Array(daten, 0, 5);
  if (!ARTEN[endung(key)][1].every((b, i) => kopf[i] === b)) return jsonUpload({ fehler: 'Dateiinhalt passt nicht zur Endung' }, 400);
  const sha = hexU(await crypto.subtle.digest('SHA-256', daten));
  const soll = (req.headers.get('x-sha256') || '').toLowerCase();
  if (soll && soll !== sha) return jsonUpload({ fehler: 'Prüfsumme', sha }, 400);
  let archiviert = null;
  const alt = await env.BUCKET.get(key);
  if (alt) {
    archiviert = archivKey;
    if (!(await env.BUCKET.head(archivKey))) await env.BUCKET.put(archivKey, alt.body, { httpMetadata: alt.httpMetadata });
    else await alt.body.cancel();
  }
  const neu = await env.BUCKET.put(key, daten, { httpMetadata: { contentType: ARTEN[endung(key)][0] }, customMetadata: { sha256: sha, quelle: 'eduki' } });
  return jsonUpload({ key, groesse: neu.size, sha256: sha, archiviert });
}
