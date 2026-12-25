
// ======================= Shop-API (früher Netlify Functions) =======================
// Erreichbar über die Pages-Seite bildungsmanufaktur.shop/api/* (Service-Binding „API“) und direkt unter /api/*.
// Secrets im Worker: STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, BREVO_API_KEY
const DL_BASIS = 'https://bm-downloads.lukas-jaskolka.workers.dev';
const SHOP_URL = 'https://bildungsmanufaktur.shop';
const KONTO_TAGE = 7;
const MAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });

async function sendeMail(env, { an, name, betreff, html, text = '', kopieAnShop = false }) {
  if (!env.BREVO_API_KEY) throw new Error('BREVO_API_KEY fehlt');
  const body = {
    sender: { name: 'Bildungsmanufaktur', email: 'kontakt@bildungsmanufaktur.shop' },
    to: [{ email: an, name: name || an }],
    replyTo: { email: 'kontakt@bildungsmanufaktur.shop', name: 'Bildungsmanufaktur' },
    subject: betreff, htmlContent: html,
  };
  if (text) body.textContent = text;
  if (kopieAnShop) body.bcc = [{ email: 'kontakt@bildungsmanufaktur.shop' }];
  const r = await fetch('https://api.brevo.com/v3/smtp/email', { method: 'POST', headers: { 'api-key': env.BREVO_API_KEY, 'content-type': 'application/json', accept: 'application/json' }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error('Brevo ' + r.status + ' ' + (await r.text()).slice(0, 200));
}
const rahmen = (inhalt) => `<div style="font-family:Arial,sans-serif;background:#FFF8EC;padding:24px"><div style="max-width:560px;margin:auto;background:#fff;border:2px solid #262830;border-radius:14px;padding:24px;color:#262830;font-size:16px;line-height:1.5">${inhalt}<p style="font-size:13px;color:#666;margin-top:24px">Bildungsmanufaktur · Lukas Jaskolka · Paul-Klee-Straße 72 · 24539 Neumünster · kontakt@bildungsmanufaktur.shop</p></div></div>`;
const brevo = (env, pfad, opt = {}) => fetch('https://api.brevo.com/v3' + pfad, { ...opt, headers: { 'api-key': env.BREVO_API_KEY, 'content-type': 'application/json', accept: 'application/json' } });
const knopf = (href, text) => `<p style="text-align:center;margin:24px 0"><a href="${href}" style="background:#E07A2E;color:#fff;text-decoration:none;font-weight:bold;padding:12px 22px;border-radius:999px;border:2px solid #262830;display:inline-block">${text}</a></p>`;

async function api(req, env, pfad) {
  if (req.method !== 'POST') return json(405, { fehler: 'Nur POST erlaubt.' });
  try {
    if (pfad === 'checkout') return await apiCheckout(req, env);
    if (pfad === 'stripe-webhook') return await apiWebhook(req, env);
    if (pfad === 'newsletter') return await apiNewsletter(req, env);
    if (pfad === 'gutschein') return await apiGutschein(req, env);
    if (pfad === 'konto') return await apiKonto(req, env);
    if (pfad === 'widerruf') return await apiWiderruf(req, env);
  } catch (e) {
    console.error(pfad, e && e.message);
    return json(502, { fehler: 'Das hat gerade nicht geklappt. Bitte versuch es gleich noch einmal.' });
  }
  return json(404, { fehler: 'Unbekannt.' });
}

async function apiCheckout(req, env) {
  let d; try { d = await req.json(); } catch { return json(400, { fehler: 'Ungültige Anfrage.' }); }
  const { items = [], email = '', zustimmung = false } = d;
  if (!zustimmung) return json(400, { fehler: 'Bitte bestätige den Hinweis zum Widerrufsrecht.' });
  if (!MAIL_RE.test(email)) return json(400, { fehler: 'Bitte gib eine gültige E-Mail-Adresse ein.' });
  const katalog = MANIFEST.preise;
  const pos = (Array.isArray(items) ? items : []).filter((i) => i && katalog[i.id]).slice(0, 50);
  if (!pos.length) return json(400, { fehler: 'Dein Warenkorb ist leer.' });
  const origin = new URL(req.url).origin;
  const p = new URLSearchParams();
  p.set('mode', 'payment'); p.set('customer_email', email); p.set('locale', 'de');
  p.set('allow_promotion_codes', 'true');
  p.set('success_url', `${origin}/danke.html?session_id={CHECKOUT_SESSION_ID}`);
  p.set('cancel_url', `${origin}/warenkorb.html`);
  p.set('payment_intent_data[description]', 'Bildungsmanufaktur – digitale Unterrichtsmaterialien');
  p.set('metadata[zustimmung_download]', 'ja');
  p.set('metadata[positionen]', pos.map((i) => `${i.id}:${i.lizenz === 'Schullizenz' ? 'S' : 'E'}`).join(',').slice(0, 490));
  p.set('invoice_creation[enabled]', 'true');
  p.set('invoice_creation[invoice_data][footer]', 'Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.');
  pos.forEach((i, n) => {
    const m = katalog[i.id], schul = i.lizenz === 'Schullizenz';
    p.set(`line_items[${n}][quantity]`, '1');
    p.set(`line_items[${n}][price_data][currency]`, 'eur');
    p.set(`line_items[${n}][price_data][unit_amount]`, String(Math.round((schul ? m.schul : m.preis) * 100)));
    p.set(`line_items[${n}][price_data][product_data][name]`, `${m.titel} (${schul ? 'Schullizenz' : 'Einzellizenz'})`);
    p.set(`line_items[${n}][price_data][product_data][metadata][material]`, i.id);
  });
  const r = await fetch('https://api.stripe.com/v1/checkout/sessions', { method: 'POST', headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, 'Content-Type': 'application/x-www-form-urlencoded' }, body: p });
  const s = await r.json();
  if (!r.ok) { console.error('Stripe-Fehler', s.error && s.error.message); return json(502, { fehler: 'Die Bezahlung konnte nicht gestartet werden. Bitte versuch es gleich noch einmal.', code: (s.error && (s.error.code || s.error.type)) || String(r.status) }); }
  return json(200, { url: s.url });
}

const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
async function signaturOk(roh, kopf, geheim) {
  if (!kopf || !geheim) return false;
  const teile = Object.fromEntries(kopf.split(',').map((t) => t.split('=')));
  const t = teile.t;
  const sigs = kopf.split(',').filter((x) => x.startsWith('v1=')).map((x) => x.slice(3));
  if (!t || !sigs.length || Math.abs(Date.now() / 1000 - Number(t)) > 600) return false;
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(geheim), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const soll = hex(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(`${t}.${roh}`)));
  return sigs.includes(soll);
}

// ---------- Kaufmail: persönlich, mit Lampi, klarer Download-Knopf, Textversion für alle Postfächer ----------
const vorname = (name) => (String(name || '').trim().split(/\s+/).find((w) => w && !w.endsWith('.')) || '').slice(0, 40);
function kaufmail({ name, posListe, link }) {
  const vn = vorname(name);
  const anrede = vn ? `Hallo ${vn},` : 'Hallo,';
  const hatSchul = posListe.some((p) => p.schul);
  const hatEinzel = posListe.some((p) => !p.schul);
  const mehrere = posListe.length > 1;
  const betreff = mehrere ? 'Deine Materialien sind bereit – danke für deinen Einkauf' : 'Dein Material ist bereit – danke für deinen Einkauf';
  const F = 'Arial,Helvetica,sans-serif';
  const zeilen = posListe.map((p) => `<tr><td style="padding:10px 0;border-bottom:1px solid #EFE6D6;font-family:${F};font-size:16px;line-height:1.4;color:#262830"><b>${esc(p.titel)}</b><br><span style="font-size:14px;color:#5B5E66">${p.schul ? 'Schullizenz – für alle Lehrkräfte deiner Schule' : 'Einzellizenz – für deinen eigenen Unterricht'}</span></td></tr>`).join('');
  const lizenz = [
    hatEinzel ? '<b>Einzellizenz:</b> Du darfst das Material in deinem eigenen Unterricht nutzen und für deine Lerngruppen kopieren, auch digital auf der geschlossenen Lernplattform deiner Klassen.' : '',
    hatSchul ? '<b>Schullizenz:</b> Alle Lehrkräfte an deiner Schule (ein Standort) dürfen das Material genauso nutzen. Leite den Download-Link dafür gern im Kollegium weiter.' : '',
  ].filter(Boolean).map((t) => `<p style="margin:0 0 8px">${t}</p>`).join('');
  const html = `<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(betreff)}</title></head>
<body style="margin:0;padding:0;background:#FFF8EC">
<div style="display:none;max-height:0;overflow:hidden">Dein Download-Link ist da. Viel Freude im Unterricht!</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#FFF8EC"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border:2px solid #262830;border-radius:16px">
<tr><td style="padding:24px 24px 0">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
  <td valign="top" style="font-family:${F};color:#262830">
   <p style="margin:0 0 4px;font-size:14px;color:#E07A2E;font-weight:bold">Bildungsmanufaktur</p>
   <h1 style="margin:0 0 12px;font-size:24px;line-height:1.25">Danke für deinen Einkauf!</h1>
   <p style="margin:0;font-size:16px;line-height:1.5">${esc(anrede)}</p>
  </td>
  <td valign="top" align="right" width="96" style="padding-left:8px"><img src="${SHOP_URL}/assets/img/mail/lampi-daumen.png" width="88" height="123" alt="Lampi, die Glühbirne der Bildungsmanufaktur, zeigt den Daumen hoch" style="display:block;border:0;width:88px;height:auto"></td>
 </tr></table>
</td></tr>
<tr><td style="padding:8px 24px 0;font-family:${F};font-size:16px;line-height:1.55;color:#262830">
 <p style="margin:0 0 14px">schön, dass du dich für ${mehrere ? 'Materialien' : 'ein Material'} aus der Bildungsmanufaktur entschieden hast. Ich bin Lukas, selbst Lehrer, und stecke viel Zeit und Liebe in jedes Material. Umso mehr freue ich mich, dass ${mehrere ? 'sie' : 'es'} jetzt bei dir im Unterricht ${mehrere ? 'landen' : 'landet'}.</p>
 <p style="margin:0 0 6px">Deine Zahlung ist angekommen. Das liegt für dich bereit:</p>
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0">${zeilen}</table>
</td></tr>
<tr><td align="center" style="padding:24px">
 <table role="presentation" cellpadding="0" cellspacing="0"><tr><td align="center" style="background:#E07A2E;border:2px solid #262830;border-radius:999px">
  <a href="${link}" style="display:inline-block;padding:14px 28px;font-family:${F};font-size:17px;font-weight:bold;color:#ffffff;text-decoration:none">${mehrere ? 'Materialien' : 'Material'} herunterladen</a>
 </td></tr></table>
</td></tr>
<tr><td style="padding:0 24px;font-family:${F};font-size:15px;line-height:1.55;color:#262830">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#E3F4F1;border-radius:12px"><tr><td style="padding:14px 16px;font-family:${F};font-size:15px;line-height:1.55;color:#262830">
  <p style="margin:0 0 8px"><b>So klappt der Download</b></p>
  <p style="margin:0 0 8px">Der Knopf führt dich zu deiner persönlichen Download-Seite. Dort lädst du jede Datei als PDF herunter, am besten am Computer oder Tablet. Der Link bleibt dauerhaft gültig, du kannst ihn also jederzeit wieder öffnen.</p>
  <p style="margin:0">Alle deine Käufe findest du außerdem unter „Meine Materialien“ auf bildungsmanufaktur.shop. Wenn ich ein Material verbessere, bekommst du dort die neue Version kostenlos, und ich sage dir per E-Mail Bescheid.</p>
 </td></tr></table>
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:12px;background:#FFF1E0;border-radius:12px"><tr><td style="padding:14px 16px;font-family:${F};font-size:15px;line-height:1.55;color:#262830">
  <p style="margin:0 0 8px"><b>Was du mit deiner Lizenz darfst</b></p>
  ${lizenz}
  <p style="margin:0">Bitte gib die Dateien nicht öffentlich weiter, zum Beispiel nicht auf frei zugänglichen Webseiten. So kann ich weiter neue Materialien machen.</p>
 </td></tr></table>
</td></tr>
<tr><td style="padding:20px 24px 0;font-family:${F};font-size:16px;line-height:1.55;color:#262830">
 <p style="margin:0 0 14px">Hakt etwas beim Download, oder hast du eine Idee, was ich besser machen kann? Antworte einfach auf diese E-Mail. Ich lese jede Nachricht selbst und melde mich schnell.</p>
 <p style="margin:0 0 4px">Ich wünsche dir viel Freude damit und eine schöne Stunde!</p>
 <p style="margin:0 0 14px">Herzliche Grüße<br><b>Lukas</b> und Lampi</p>
 <p style="margin:0 0 14px;font-size:14px;color:#5B5E66">P.S. Die Rechnung kommt in einer eigenen E-Mail von unserem Zahlungsanbieter Stripe.</p>
</td></tr>
<tr><td style="padding:16px 24px 0;border-top:1px solid #EFE6D6;font-family:${F};font-size:13px;line-height:1.5;color:#4A4D55">
 <p style="margin:0 0 6px;font-size:15px;color:#262830"><b>Widerrufsbelehrung</b></p>
 ${MANIFEST.recht.widerruf.html}
 <p style="margin:18px 0 6px;font-size:15px;color:#262830"><b>Allgemeine Geschäftsbedingungen (AGB) und Nutzungsrechte</b></p>
 ${MANIFEST.recht.agb.html}
</td></tr>
<tr><td style="padding:14px 24px 22px;border-top:1px solid #EFE6D6;font-family:${F};font-size:12px;line-height:1.5;color:#6B6E76">
 <p style="margin:0 0 8px">Diese E-Mail ist zugleich deine Vertragsbestätigung. Du hast vor dem Kauf zugestimmt, dass der Download sofort beginnt, und bestätigt, dass dein Widerrufsrecht damit erlischt. Es gelten die <a href="${SHOP_URL}/agb" style="color:#6B6E76">AGB</a>; die <a href="${SHOP_URL}/widerrufsbelehrung" style="color:#6B6E76">Widerrufsbelehrung</a> steht oben vollständig.</p>
 <p style="margin:0">Bildungsmanufaktur · Lukas Jaskolka · Paul-Klee-Straße 72 · 24539 Neumünster · kontakt@bildungsmanufaktur.shop</p>
</td></tr>
</table>
</td></tr></table>
</body></html>`;
  const lizenzText = [
    hatEinzel ? 'Einzellizenz: Du darfst das Material in deinem eigenen Unterricht nutzen und für deine Lerngruppen kopieren, auch digital auf der geschlossenen Lernplattform deiner Klassen.' : '',
    hatSchul ? 'Schullizenz: Alle Lehrkräfte an deiner Schule (ein Standort) dürfen das Material genauso nutzen. Leite den Download-Link dafür gern im Kollegium weiter.' : '',
  ].filter(Boolean).join('\n');
  const text = `${anrede}

schön, dass du dich für ${mehrere ? 'Materialien' : 'ein Material'} aus der Bildungsmanufaktur entschieden hast. Ich bin Lukas, selbst Lehrer, und stecke viel Zeit und Liebe in jedes Material. Umso mehr freue ich mich, dass ${mehrere ? 'sie' : 'es'} jetzt bei dir im Unterricht ${mehrere ? 'landen' : 'landet'}.

Deine Zahlung ist angekommen. Das liegt für dich bereit:
${posListe.map((p) => `- ${p.titel} (${p.schul ? 'Schullizenz' : 'Einzellizenz'})`).join('\n')}

Hier geht es zum Download:
${link}

SO KLAPPT DER DOWNLOAD
Der Link führt dich zu deiner persönlichen Download-Seite. Dort lädst du jede Datei als PDF herunter, am besten am Computer oder Tablet. Der Link bleibt dauerhaft gültig. Alle deine Käufe findest du außerdem unter „Meine Materialien“ auf bildungsmanufaktur.shop. Wenn ich ein Material verbessere, bekommst du dort die neue Version kostenlos, und ich sage dir per E-Mail Bescheid.

WAS DU MIT DEINER LIZENZ DARFST
${lizenzText}
Bitte gib die Dateien nicht öffentlich weiter, zum Beispiel nicht auf frei zugänglichen Webseiten.

Hakt etwas beim Download, oder hast du eine Idee, was ich besser machen kann? Antworte einfach auf diese E-Mail. Ich lese jede Nachricht selbst.

Ich wünsche dir viel Freude damit und eine schöne Stunde!

Herzliche Grüße
Lukas und Lampi

P.S. Die Rechnung kommt in einer eigenen E-Mail von unserem Zahlungsanbieter Stripe.

--
WIDERRUFSBELEHRUNG
${MANIFEST.recht.widerruf.text}

--
ALLGEMEINE GESCHÄFTSBEDINGUNGEN (AGB) UND NUTZUNGSRECHTE
${MANIFEST.recht.agb.text}

--
Diese E-Mail ist zugleich deine Vertragsbestätigung. Du hast vor dem Kauf zugestimmt, dass der Download sofort beginnt, und bestätigt, dass dein Widerrufsrecht damit erlischt. Es gelten die AGB (${SHOP_URL}/agb). Die Widerrufsbelehrung steht oben vollständig (${SHOP_URL}/widerrufsbelehrung).
Bildungsmanufaktur · Lukas Jaskolka · Paul-Klee-Straße 72 · 24539 Neumünster · kontakt@bildungsmanufaktur.shop
`;
  return { betreff, html, text };
}

async function apiWebhook(req, env) {
  const roh = await req.text();
  if (!(await signaturOk(roh, req.headers.get('stripe-signature'), env.STRIPE_WEBHOOK_SECRET))) return new Response('Signatur ungültig', { status: 400 });
  const ev = JSON.parse(roh);
  if (ev.type !== 'checkout.session.completed' && ev.type !== 'checkout.session.async_payment_succeeded') return new Response('ignoriert');
  const s = ev.data.object;
  if (s.payment_status !== 'paid') return new Response('noch nicht bezahlt');
  const email = (s.customer_details && s.customer_details.email) || s.customer_email;
  const name = (s.customer_details && s.customer_details.name) || '';
  const positionen = (s.metadata && s.metadata.positionen) || '';
  const posListe = positionen.split(',').filter(Boolean).map((x) => {
    const [id, l] = x.split(':');
    const titel = (MANIFEST.preise[id] && MANIFEST.preise[id].titel) || MANIFEST.titel[MANIFEST.slug[id]] || id;
    return { titel, schul: l === 'S' };
  });
  const mail = kaufmail({ name, posListe, link: DL_BASIS + '/d/' + encodeURIComponent(s.id) });
  try {
    await sendeMail(env, { an: email, name, betreff: mail.betreff, html: mail.html, text: mail.text, kopieAnShop: true });
  } catch (e) {
    console.error(e.message);
    return new Response('Mail fehlgeschlagen', { status: 500 }); // Stripe versucht es später erneut
  }
  try { await kaeuferMerken(env, email, positionen); } catch (e) { console.error('Käuferliste', e.message); }
  return new Response('ok');
}

// Käufer:innen für Update-Hinweise merken (Brevo-Liste „Käufer – Updates“, Merkmal KAEUFE = gekaufte Materialien)
async function kaeuferMerken(env, email, positionen) {
  if (!env.BREVO_API_KEY || !email) return;
  const LISTE = 'Käufer – Updates';
  let liste = ((await (await brevo(env, '/contacts/lists?limit=50')).json()).lists || []).find((l) => l.name === LISTE);
  if (!liste) {
    const ordner = ((await (await brevo(env, '/contacts/folders?limit=10')).json()).folders || [])[0];
    liste = await (await brevo(env, '/contacts/lists', { method: 'POST', body: JSON.stringify({ name: LISTE, folderId: ordner ? ordner.id : 1 }) })).json();
  }
  await brevo(env, '/contacts/attributes/normal/KAEUFE', { method: 'POST', body: JSON.stringify({ type: 'text' }) });
  const neu = positionen.split(',').filter(Boolean).map((x) => x.split(':')[0]);
  let alt = [];
  const r = await brevo(env, '/contacts/' + encodeURIComponent(email));
  if (r.ok) alt = String(((await r.json()).attributes || {}).KAEUFE || '').split(' ').filter(Boolean);
  const res = await brevo(env, '/contacts', { method: 'POST', body: JSON.stringify({ email, attributes: { KAEUFE: [...new Set([...alt, ...neu])].join(' ').slice(0, 2000) }, listIds: [liste.id], updateEnabled: true }) });
  if (!res.ok) throw new Error('Brevo ' + res.status + ' ' + (await res.text()).slice(0, 150));
}

let nlListe = null;
async function apiNewsletter(req, env) {
  let d; try { d = await req.json(); } catch { return json(400, { fehler: 'Ungültige Anfrage.' }); }
  if (d.website) return json(200, { ok: true }); // Honigtopf für Bots
  const email = String(d.email || '').trim().toLowerCase().slice(0, 200);
  if (!MAIL_RE.test(email)) return json(400, { fehler: 'Bitte gib eine gültige E-Mail-Adresse ein.' });
  if (!nlListe) {
    const l = await brevo(env, '/contacts/lists?limit=50');
    if (!l.ok) throw new Error('Listen ' + l.status);
    const liste = ((await l.json()).lists || []).find((x) => x.name === 'Shop-Newsletter');
    if (!liste) throw new Error('Liste fehlt');
    nlListe = liste.id;
  }
  // Freiwillige Angabe: Schulform (Feld SCHULFORM in Brevo wird bei Bedarf angelegt)
  const stufe = { gs: 'Grundschule', sek: 'Sekundarstufe I', beides: 'Beides' }[String(d.stufe || '')] || '';
  const body = { email, includeListIds: [nlListe], templateId: 1, redirectionUrl: SHOP_URL + '/newsletter-bestaetigt.html?e=' + encodeURIComponent(email) + '&g=' + (await gutscheinSignatur(env, email)) };
  if (stufe) {
    await brevo(env, '/contacts/attributes/normal/SCHULFORM', { method: 'POST', body: JSON.stringify({ type: 'text' }) });
    body.attributes = { SCHULFORM: stufe };
  }
  const r = await brevo(env, '/contacts/doubleOptinConfirmation', { method: 'POST', body: JSON.stringify(body) });
  if (!r.ok && r.status !== 204) throw new Error('DOI ' + r.status + ' ' + (await r.text()).slice(0, 150));
  return json(200, { ok: true });
}

// ---------- Willkommensgutschein: 20 %, einmalig, persönlicher Code, 30 Tage ----------
const GUTSCHEIN_KUPFER = 'newsletter-20';
const GUTSCHEIN_TAGE = 30;
async function gutscheinSignatur(env, email) {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(env.STRIPE_WEBHOOK_SECRET || ''), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode('nl-gutschein|' + email))).slice(0, 40);
}
const stripe = (env, pfad, opt = {}) => fetch('https://api.stripe.com/v1' + pfad, { ...opt, headers: { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, 'Content-Type': 'application/x-www-form-urlencoded' } });
function zufallsCode() {
  const z = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', b = crypto.getRandomValues(new Uint8Array(6));
  return 'WILLKOMMEN-' + [...b].map((x) => z[x % z.length]).join('');
}
async function gutscheinErstellen(env) {
  let g = await stripe(env, '/coupons/' + GUTSCHEIN_KUPFER);
  if (g.status === 404) {
    g = await stripe(env, '/coupons', { method: 'POST', body: new URLSearchParams({ id: GUTSCHEIN_KUPFER, percent_off: '20', duration: 'once', name: 'Newsletter-Willkommensgutschein 20 %' }) });
  }
  if (!g.ok) throw new Error('Stripe-Gutschein ' + g.status + ' ' + (await g.text()).slice(0, 150));
  const code = zufallsCode();
  const basis = { code, max_redemptions: '1', expires_at: String(Math.floor(Date.now() / 1000) + GUTSCHEIN_TAGE * 86400) };
  let r = await stripe(env, '/promotion_codes', { method: 'POST', body: new URLSearchParams({ ...basis, coupon: GUTSCHEIN_KUPFER }) });
  if (!r.ok) {
    const t = await r.text();
    if (!/promotion/i.test(t)) throw new Error('Stripe-Code ' + r.status + ' ' + t.slice(0, 150));
    r = await stripe(env, '/promotion_codes', { method: 'POST', body: new URLSearchParams({ ...basis, 'promotion[type]': 'coupon', 'promotion[coupon]': GUTSCHEIN_KUPFER }) });
    if (!r.ok) throw new Error('Stripe-Code ' + r.status + ' ' + (await r.text()).slice(0, 150));
  }
  return code;
}
function gutscheinMail(code) {
  const betreff = 'Dein Gutschein: 20 % auf deine nächste Bestellung';
  const html = rahmen(`<h2 style="margin-top:0">Danke für deine Anmeldung!</h2><p>Als Willkommensgeschenk bekommst du <b>20 % Rabatt</b> auf deine nächste Bestellung im Shop.</p><p style="text-align:center;font-size:24px;letter-spacing:2px;font-weight:bold;background:#FFF0CC;border:2px dashed #262830;border-radius:12px;padding:14px">${code}</p><p>So löst du ihn ein: Leg Materialien in den Warenkorb und gib den Code im Bezahlfenster bei „Gutscheincode hinzufügen“ ein. Der Code gilt einmal und ${GUTSCHEIN_TAGE} Tage lang.</p>${knopf(SHOP_URL + '/materialien.html', 'Materialien ansehen')}`);
  const text = `Danke für deine Anmeldung!\n\nDein Willkommensgeschenk: 20 % Rabatt auf deine nächste Bestellung.\nCode: ${code}\n\nGib den Code im Bezahlfenster bei „Gutscheincode hinzufügen“ ein. Er gilt einmal und ${GUTSCHEIN_TAGE} Tage lang.\n${SHOP_URL}/materialien.html`;
  return { betreff, html, text };
}
async function apiGutschein(req, env) {
  let d; try { d = await req.json(); } catch { return json(400, { fehler: 'Ungültige Anfrage.' }); }
  const email = String(d.e || '').trim().toLowerCase().slice(0, 200);
  const g = String(d.g || '');
  if (!MAIL_RE.test(email) || !env.STRIPE_WEBHOOK_SECRET || g !== (await gutscheinSignatur(env, email))) return json(403, { fehler: 'Dieser Link ist ungültig.' });
  const c = await brevo(env, '/contacts/' + encodeURIComponent(email));
  if (!c.ok) return json(403, { fehler: 'Bitte bestätige zuerst deine Anmeldung.' });
  const kontakt = await c.json();
  if (!nlListe) {
    const l = await brevo(env, '/contacts/lists?limit=50');
    nlListe = (((await l.json()).lists || []).find((x) => x.name === 'Shop-Newsletter') || {}).id;
  }
  if (kontakt.emailBlacklisted || !(kontakt.listIds || []).includes(nlListe)) return json(403, { fehler: 'Bitte bestätige zuerst deine Anmeldung.' });
  const vorhanden = (kontakt.attributes || {}).GUTSCHEIN20;
  if (vorhanden) return json(200, { code: vorhanden, bekannt: true });
  const code = await gutscheinErstellen(env);
  await brevo(env, '/contacts/attributes/normal/GUTSCHEIN20', { method: 'POST', body: JSON.stringify({ type: 'text' }) });
  const u = await brevo(env, '/contacts', { method: 'POST', body: JSON.stringify({ email, updateEnabled: true, attributes: { GUTSCHEIN20: code } }) });
  if (!u.ok && u.status !== 204) throw new Error('Brevo-Gutschein ' + u.status);
  try {
    const m = gutscheinMail(code);
    await sendeMail(env, { an: email, betreff: m.betreff, html: m.html, text: m.text });
  } catch (e) { console.error('Gutschein-Mail', e.message); }
  return json(200, { code });
}

async function kontoToken(env, email) {
  const p = b64u(new TextEncoder().encode(email + '|' + (Math.floor(Date.now() / 1000) + KONTO_TAGE * 86400)));
  const roh = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('bm-konto:' + env.STRIPE_SECRET_KEY));
  const key = await crypto.subtle.importKey('raw', roh, { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return p + '.' + b64u(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(p))).slice(0, 32);
}

async function apiKonto(req, env) {
  let email = ''; try { email = String((await req.json()).email || '').trim(); } catch { /* leer */ }
  if (!MAIL_RE.test(email) || email.length > 200) return json(400, { fehler: 'Bitte gib eine gültige E-Mail-Adresse ein.' });
  let k = await kaeufe(env, email);
  if (k && !k.ids.length && email !== email.toLowerCase()) { email = email.toLowerCase(); k = await kaeufe(env, email); }
  if (!k) throw new Error('Stripe nicht erreichbar');
  if (k.ids.length) {
    const link = DL_BASIS + '/k/' + (await kontoToken(env, email));
    const inhalt = `<h2 style="margin-top:0">Deine Materialien</h2>
<p>Hier ist dein persönlicher Zugang zu allen Materialien, die du mit <b>${esc(email)}</b> gekauft hast (${k.ids.length} ${k.ids.length === 1 ? 'Material' : 'Materialien'}):</p>
${knopf(link, 'Meine Materialien öffnen')}
<p>Der Link gilt ${KONTO_TAGE} Tage. Danach kannst du dir unter bildungsmanufaktur.shop/meine-materialien.html jederzeit einen neuen schicken lassen.</p>
<p style="font-size:14px;color:#555">Du hast diesen Link nicht angefordert? Dann kannst du diese E-Mail einfach ignorieren.</p>`;
    await sendeMail(env, { an: email, betreff: 'Dein Zugang zu „Meine Materialien“', html: rahmen(inhalt) });
  }
  return json(200, { ok: true });
}

async function apiWiderruf(req, env) {
  let d; try { d = await req.json(); } catch { return json(400, { fehler: 'Ungültige Anfrage.' }); }
  const name = String(d.name || '').trim().slice(0, 200);
  const vertrag = String(d.vertrag || '').trim().slice(0, 500);
  const email = String(d.email || '').trim().slice(0, 200);
  if (!name || !vertrag || !MAIL_RE.test(email)) return json(400, { fehler: 'Bitte alle Felder ausfüllen.' });
  const zeit = new Date().toLocaleString('de-DE', { timeZone: 'Europe/Berlin', dateStyle: 'long', timeStyle: 'medium' }) + ' Uhr';
  const inhalt = `<h2 style="margin-top:0">Eingangsbestätigung deines Widerrufs</h2>
<p>Dein Widerruf ist am <b>${esc(zeit)}</b> bei mir eingegangen.</p>
<p><b>Inhalt deiner Widerrufserklärung:</b><br>Hiermit widerrufe ich den folgenden Vertrag.<br>Name: ${esc(name)}<br>Vertrag: ${esc(vertrag)}<br>E-Mail: ${esc(email)}</p>
<p>Ich prüfe den Widerruf und melde mich zur Rückzahlung bei dir. Bei digitalen Inhalten kann das Widerrufsrecht erloschen sein, wenn der Download mit deiner ausdrücklichen Zustimmung begonnen hat – auch dazu bekommst du eine Rückmeldung.</p>`;
  try { await sendeMail(env, { an: email, name, betreff: 'Eingangsbestätigung: Dein Widerruf', html: rahmen(inhalt), kopieAnShop: true }); }
  catch (e) { console.error(e.message); return json(502, { fehler: 'Die Bestätigung konnte gerade nicht verschickt werden.' }); }
  return json(200, { ok: true, zeit });
}
