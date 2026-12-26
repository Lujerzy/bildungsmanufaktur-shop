#!/usr/bin/env python3
"""Erzeugt die statische Shop-Seite der Bildungsmanufaktur nach /home/claude/site."""
import html, json, os, re, shutil

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')
shutil.copytree(os.path.join(os.path.dirname(__file__), 'vorschau'),
                os.path.join(OUT, 'assets', 'vorschau'), dirs_exist_ok=True)
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vorschau_pruefen
_kaputt = vorschau_pruefen.fehler_liste()
if _kaputt:
    raise SystemExit('Kaputte Vorschaubilder, Bauen abgebrochen:\n  ' + '\n  '.join(_kaputt))
PREIS_FEHLT = 'Preis folgt'
import hashlib
VER = hashlib.md5(b''.join(open(os.path.join(OUT, 'assets', p), 'rb').read() for p in ('css/site.css', 'js/site.js'))).hexdigest()[:8]
E = html.escape

from katalog import laden, euro, SCHUL_FAKTOR, THEMEN
P = laden()
# Aktuelle Angaben von den eduki-Materialseiten (Umfang und Format), abgelesen am Stand-Datum in der Datei
_EDUKI_DATEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eduki_umfang_format.json')
if os.path.exists(_EDUKI_DATEN):
    _ed = json.load(open(_EDUKI_DATEN, encoding='utf-8'))['materialien']
    for _m in P:
        _d = _ed.get(_m['eduki'], {})
        if _d.get('umfang') and 'Seite' in _d['umfang'] and 'Seite' in _m['umfang']:
            _m['umfang'] = _d['umfang']
        # PowerPoint-Dateien liefert der Shop vorerst nicht aus (am 15.12. archiviert): nicht versprechen
        _m['format'] = ', '.join(t for t in (_d.get('format') or 'PDF').split(', ') if t != 'PowerPoint') or 'PDF'
else:
    for _m in P: _m['format'] = 'PDF'


def mit_praesi(m):
    return bool(re.search(r'(?i)power ?point|pptx?|präsentation', m['format']))
BY = {m['eduki']: m for m in P}

import re as _re
DESC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'beschreibungen.json')))
_EMO = _re.compile(r'^[\W_]+\s*', _re.U)
def _clean(z):
    z = _re.sub(r':?\s*https?://\S+', '', z).strip()
    return z
def beschreibung(eid):
    """liefert (unterzeile, lead, html, kurztext)"""
    d = DESC.get(eid)
    if not d: return '', '', '', ''
    zs = [_clean(z) for z in d['text'].split('\n')]
    zs = [z for z in zs if z and not z.startswith('⭐') and 'Folge der Bildungsmanufaktur' not in z]
    out = []
    for z in zs:
        if _re.sub(_EMO, '', z).strip().lower().startswith('passend dazu'): break
        out.append(z)
    if not out: return '', '', '', ''
    sub = _re.sub(r'^[^\wÄÖÜäöü„"]+|[^\w.!?)“"]+$', '', out[0]).strip()
    rest = out[1:]
    lead = rest[0] if rest and len(rest[0]) > 90 else ''
    if lead: rest = rest[1:]
    html_, liste = [], []
    def flush():
        if liste: html_.append('<ul class="ticks">' + ''.join(f'<li>{x}</li>' for x in liste) + '</ul>'); liste.clear()
    for z in rest:
        nackt = _re.sub(_EMO, '', z).strip()
        m = _re.match(r'^(Einsatz|Fördert|Umfang|Dauer|Klasse|Fächer|Differenzierung):\s*(.+)$', nackt)
        if m:
            flush(); html_.append(f'<p><b>{E(m.group(1))}:</b> {E(m.group(2))}</p>')
        elif len(nackt) < 42 and not nackt.endswith(('.', ':')) and (z != nackt or nackt.istitle() or nackt.split()[0] in ('Das', 'Im', 'So', 'Für', 'Was', 'Inhalt', 'Aufbau')) and not _re.search(r'\d', nackt[:2]):
            flush(); html_.append(f'<h3>{E(nackt)}</h3>')
        elif len(nackt) < 160 and not _re.search(r'[.!?]\s+\S', nackt):
            liste.append(E(nackt))
        else:
            flush(); html_.append(f'<p>{E(nackt)}</p>')
    flush()
    # Kartentext: ganze Sätze (nicht nach „am 6.“ oder „1.“ trennen), immer mindestens ca. 110 Zeichen, höchstens 150
    quelle = [x for x in ([lead] if lead else [sub]) + [_re.sub(_EMO, '', z).strip() for z in rest if len(z) > 60] if x]
    saetze = []
    for q in quelle:
        saetze += _re.split(r'(?<=[a-zäöüß)“"!?…])[.!?]?\s+(?=[A-ZÄÖÜ„"])|(?<=[.!?])\s+(?=[A-ZÄÖÜ„"])', q) if False else _re.split(r'(?<![0-9])(?<=[.!?])\s+(?=[A-ZÄÖÜ„"])', q)
    kurz = ''
    for sa in saetze:
        if kurz and len(kurz) + len(sa) + 1 > 150: break
        kurz = (kurz + ' ' + sa).strip()
        if len(kurz) >= 110: break
    if len(kurz) > 150: kurz = kurz[:147].rsplit(' ', 1)[0].rstrip(',;:–-') + ' …'
    return sub, lead, '\n'.join(html_), kurz

for _m in P:
    _sub, _lead, _html, _kurz = beschreibung(_m['eduki'])
    _m['sub'], _m['lead'], _m['desc'] = _sub, _lead, _html
    if _kurz: _m['info'] = _kurz
BADGE_BG = {'Neu': '#E0605A', 'Sparpaket': '#D1497A', 'Reihe': '#2E8C9A', 'Gratis': '#3E9E6A'}

FAECHER = [('Deutsch', 'feder_tinte.webp', '#FBE1DF'), ('Mathematik', 'geodreieck.webp', '#DFE8F8'),
           ('Sachunterricht', 'arbeitsblaetter.webp', '#DDF2E5'), ('Verbraucherbildung', 'sparschwein.webp', '#FFF0CC'),
           ('Sport', 'fussball_schuh.webp', '#DAF0F2'), ('Ernährung & Gesundheit', 'ruehrschuessel.webp', '#FADDE8'),
           ('Weltkunde & Geschichte', 'globus.webp', '#DFE8F8'), ('Englisch', 'sprechblase.webp', '#ECE3F8'),
           ('Ethik & Religion', 'denkblase.webp', '#FFF0CC'), ('Klassenleben', 'abzeichen.webp', '#DAF0F2'),
           ('Kunst & Basteln', 'farbpalette_pinsel.webp', '#FADDE8'), ('Rätsel & Spiele', 'puzzle.webp', '#DDF2E5'),
           ('Naturwissenschaften', 'liest.webp', '#DDF2E5'), ('Musik', 'winkt.webp', '#ECE3F8'),
           ('Französisch', 'sprechblase.webp', '#DFE8F8'), ('Medien & Informatik', 'tablet.webp', '#DAF0F2'),
           ('Saison & Feste', 'buecherstapel.webp', '#FBE1DF')]
from katalog import slugify as _slug
FAECHER = [(n, 'ico/saison-feste.svg' if n == 'Saison & Feste' else f'ico/{_slug(n)}.webp', bg)
           for n, _, bg in FAECHER]  # Fach-Icons als WebP (Codex), Rest gezeichnet: generator/icons_bauen.py
FANZ = {}
for _m in P: FANZ[_m['fach']] = FANZ.get(_m['fach'], 0) + 1

THEMA_NAME = {k: n for k, n, _ in THEMEN}
TANZ = {}
for _m in P:
    for _t in _m['themen']: TANZ[_t] = TANZ.get(_t, 0) + 1
THEMEN_AKTIV = [(k, n) for k, n, _ in THEMEN if TANZ.get(k, 0) >= 2]
# Themen, die gerade in der Saison sind, zuerst (Startseite)
# Phase nach Datum (BM_DATUM=2027-01-10 zum Ausprobieren). Weihnachtsmaterial rückt nach den Weihnachtsferien nach hinten.
import datetime as _dt0
_HEUTE = _dt0.date.fromisoformat(os.environ['BM_DATUM']) if os.environ.get('BM_DATUM') else _dt0.date.today()


def _phase(d):
    md = (d.month, d.day)
    if (12, 24) <= md or md < (1, 7): return 'ferien'          # 24.12. bis 6.1.: Silvester und Winter
    if md < (2, 7): return 'fruehlingsfest'                      # 7.1. bis 6.2.: Frühlingsfest (Chinesisches Neujahr)
    if md < (3, 1): return 'fasching'                            # 7.2. bis 28.2.: Fasching, dann Frühling
    if md < (4, 16): return 'ostern'                             # 1.3. bis 15.4.: Frühling und Ostern
    return 'monat'                                               # sonst nach Monat


PHASE = _phase(_HEUTE)
THEMEN_JETZT = {'ferien': ['silvester', 'winter'], 'fruehlingsfest': ['silvester', 'fasching', 'winter'], 'fasching': ['fasching', 'ostern', 'winter'],
                'ostern': ['ostern', 'muttertag']}.get(PHASE) or {5: ['muttertag'], 6: ['sommer', 'muttertag'],
                7: ['sommer'], 8: ['schulstart'], 9: ['schulstart', 'herbst'], 10: ['herbst'], 11: ['weihnachten', 'herbst'],
                12: ['weihnachten', 'silvester', 'winter'], 4: ['ostern']}.get(_HEUTE.month, [])
# Lampi im Themen-Kostüm (site/assets/img/lampi, gebaut mit generator/lampi/posen_bauen.py)
THEMA_LAMPI = {'weihnachten': 'lampi/weihnachten.webp', 'silvester': 'lampi/silvester.webp', 'winter': 'lampi/winter.webp'}
THEMA_FARBE = ['var(--koralle)', 'var(--gelb)', 'var(--tuerkis)', 'var(--gruen)', 'var(--lila)', 'var(--pink)', 'var(--blau)']


def thema_url(k):
    return f'/thema/{k}.html'


NAV = [('/', 'Start'), ('/materialien.html', 'Materialien'), ('/sparpakete.html', 'Sparpakete'),
       ('/gratis.html', 'Gratis'), ('/ratgeber.html', 'Ratgeber'), ('/newsletter.html', 'Newsletter'), ('/#ueber', 'Über mich')]


BASE = 'https://bildungsmanufaktur.shop'  # Hauptadresse ohne www
INDEXIEREN = True  # False = Seite für Suchmaschinen sperren (z. B. während einer Umbauphase)
OG_BILD = '/assets/img/og-bild.jpg'  # Teilen-Bild 1200x630, erzeugt mit og_bild.py
# Seiten ohne Nutzen für Suchmaschinen (persönlich oder nur nach einer Aktion)
NICHT_INDEXIEREN = {'warenkorb.html', 'danke.html', 'meine-materialien.html', 'newsletter-bestaetigt.html', '404.html', 'widerruf.html'}
SITEMAP = []

# ---------------- Fach- und Klassenseiten: Adressen ----------------
from katalog import slugify


def fach_url(f):
    return f'/fach/{slugify(f)}.html'


def klassen_von(m):
    """Alle Klassen, für die ein Material gedacht ist (z. B. „Kl. 5/6“ → 5, 6; „Grundschule“ → 1–4)."""
    if m['stufe'] == 'Grundschule':
        return list(range(1, 5))
    z = [int(x) for x in re.findall(r'\d+', m['stufe'])]
    return list(range(z[0], z[-1] + 1))


def stufe_lang(m):
    return 'Grundschule, Klasse 1–4' if m['stufe'] == 'Grundschule' else m['stufe'].replace('Kl. ', 'Klasse ')


KLASSEN = [n for n in range(1, 14) if sum(n in klassen_von(m) for m in P) >= 3]
STUFEN = [('gs', 'grundschule', 'Grundschule', 'Klasse 1 bis 4'), ('sek', 'sekundarstufe-1', 'Sekundarstufe I', 'Klasse 5 bis 10'),
          ('ober', 'oberstufe', 'Oberstufe', 'Klasse 11 bis 13')]
STUFEN = [s for s in STUFEN if any(s[0] in m['st'].split() for m in P)]


def klasse_url(n):
    return f'/klasse/{n}.html'


def stufe_url(kurz):
    return next((f'/klasse/{slug}.html' for k, slug, _, _ in STUFEN if k == kurz), f'/materialien.html?stufe={kurz}')


def adresse(path):
    """Kanonische Adresse: Cloudflare leitet /x.html auf /x weiter, /index.html auf /."""
    path = path[:-len('index.html')] if path.endswith('index.html') else path
    return BASE + '/' + (path[:-5] if path.endswith('.html') else path)


def absolut(u):
    return u if u.startswith('http') else BASE + u


def kurztext(t, n=155):
    """Beschreibung für Google und Teilen-Vorschau: höchstens n Zeichen, an Wortgrenze gekürzt."""
    t = ' '.join(t.split())
    return t if len(t) <= n else t[:n - 2].rsplit(' ', 1)[0].rstrip(',;:–-') + ' …'


def google_titel(t, n=65):
    """Zu lange Produkttitel für den Seitentitel kürzen: Untertitel weglassen, Klasse behalten."""
    if len(t) <= n: return t
    kl = re.search(r'(?:Kl\.|Klasse)\s*\d+(?:\s*[–/-]\s*\d+)?|Grundschule', t)
    kopf = re.split(r'\s*[:|]\s+|\s+[–—]\s+', t)[0]
    if len(kopf) < 15: kopf = t
    zusatz = f' – {kl.group(0)}' if kl and kl.group(0) not in kopf else ''
    if len(kopf) + len(zusatz) > n:
        kopf = kopf[:n - len(zusatz) - 1].rsplit(' ', 1)[0].rstrip(' ,;:–-&+') + '…'
    return kopf + zusatz


def jsonld(daten):
    return '<script type="application/ld+json">' + json.dumps(daten, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>\n'


def hintergrund(path):
    """Welches leise Hintergrundmuster zur Seite gehört (Dateien: assets/img/bg/<name>.svg)."""
    p = path.replace('.html', '')
    teile = p.split('/')
    if teile[0] == 'thema' and len(teile) > 1:
        return teile[1] if os.path.exists(os.path.join(OUT, 'assets', 'img', 'bg', teile[1] + '.svg')) else 'start'
    if teile[0] == 'fach' and len(teile) > 1:
        return 'f-' + teile[1]
    if teile[0] == 'ratgeber' and len(teile) > 1:
        return {'fruehlingsfest': 'ostern', 'vertretungsstunde': 'vertretung'}.get(teile[1], teile[1]) if os.path.exists(os.path.join(OUT, 'assets', 'img', 'bg', {'fruehlingsfest': 'ostern', 'vertretungsstunde': 'vertretung'}.get(teile[1], teile[1]) + '.svg')) else 'start'
    if teile[0] in ('klasse', 'fuer-klassenlehrkraefte'):
        return 'schule'
    return 'start'


def head(title, desc, active='', path='', bild=None, og_typ='website', daten=''):
    nav = '\n'.join(
        f'<a href="{h}"{" class=gratis" if l == "Gratis" else ""}{" aria-current=page" if l == active else ""}>{l}</a>'
        for h, l in NAV)
    # Google zeigt etwa 60 Zeichen: bei langen Titeln den Namen weglassen, damit der Inhalt sichtbar bleibt
    # Name nur anhängen, wenn der Titel samt Zusatz höchstens 65 Zeichen lang bleibt
    voll = title if ('Bildungsmanufaktur' in title or len(title) > 43) else f'{title} | Bildungsmanufaktur'
    if INDEXIEREN and path not in NICHT_INDEXIEREN:
        url = adresse(path)
        meta = '\n'.join([
            f'<link rel="canonical" href="{E(url)}">',
            '<meta property="og:site_name" content="Bildungsmanufaktur">', '<meta property="og:locale" content="de_DE">',
            f'<meta property="og:type" content="{og_typ}">', f'<meta property="og:url" content="{E(url)}">',
            f'<meta property="og:title" content="{E(title if path != "index.html" else voll)}">',
            f'<meta property="og:description" content="{E(desc)}">',
            f'<meta property="og:image" content="{E(absolut(bild or OG_BILD))}">',
            *([] if bild else ['<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                               '<meta property="og:image:alt" content="Bildungsmanufaktur – Unterrichtsmaterial mit Köpfchen">']),
            '<meta name="twitter:card" content="summary_large_image">']) + ('\n' + daten.rstrip('\n') if daten else '')
    else:
        meta = '<meta name="robots" content="noindex, nofollow">'
    return f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(voll)}</title>
<meta name="description" content="{E(desc)}">
{meta}
<link rel="icon" href="/favicon.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/titan-one.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/site.css?v={VER}">
<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "34e3be7fce2c47df97d1b9af2c0a832b"}}'></script>
</head>
<body class="bg-{hintergrund(path)}">
<header class="site-head">
<div class="wrap">
<a class="logo" href="/"><img src="/assets/img/logo_quer.webp" alt="Bildungsmanufaktur – zur Startseite" width="900" height="339"></a>
<nav class="nav" aria-label="Hauptmenü">
{nav}{SOCIAL_NAV}
</nav>
<div class="head-tools">
{SOCIAL_HTML}
<form action="/materialien.html" role="search"><label class="visually-hidden" for="q">Material suchen</label><input id="q" class="search" type="search" name="q" placeholder="Thema, Fach, Klasse …"></form>
<button type="button" class="search-btn" data-suche aria-label="Suche öffnen" aria-expanded="false"><svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg></button>
<a class="konto-btn" href="/meine-materialien.html" aria-label="Meine Materialien" title="Meine Materialien"><svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg></a>
<a class="cart-btn" href="/warenkorb.html" aria-label="Warenkorb"><svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4h2l2.4 11h10.8L21 7H6.2"/><circle cx="9.5" cy="19.5" r="1.4"/><circle cx="17" cy="19.5" r="1.4"/></svg><span class="cart-count" data-n="0">0</span></a>
</div>
</div>
</header>
<main>
'''


# Soziale Netzwerke oben im Kopf. Pinterest erst eintragen, wenn die Adresse feststeht.
SOCIAL = [('Instagram', 'https://www.instagram.com/diebildungsmanufaktur', '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r=".8" fill="currentColor"/></svg>'),
          ('Pinterest', 'https://de.pinterest.com/diebildungsmanufaktur/', '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M10.5 20.5 12.6 11M9.4 13.2c-1-3 .8-5.2 3.1-5.2 2 0 3.1 1.4 3.1 3 0 2.2-1.3 3.8-2.9 3.8-1 0-1.6-.7-1.3-1.7"/></svg>')]
SOCIAL_LINKS = ''.join(f'<a class="soc-btn" href="{u}" target="_blank" rel="noopener" aria-label="{n}" title="{n}">{i}</a>' for n, u, i in SOCIAL if u)
SOCIAL_HTML = f'<span class="soc soc-kopf">{SOCIAL_LINKS}</span>'
SOCIAL_NAV = f'<span class="soc soc-menue">{SOCIAL_LINKS}</span>'

# Zahlungsarten: nur was das Stripe-Bezahlfenster wirklich anbietet (abgelesen 25.12.2026).
ZAHLARTEN = ['Visa', 'Mastercard', 'American Express', 'PayPal', 'Klarna', 'Apple Pay', 'Amazon Pay']
ZAHL_HTML = '<ul class="zahlarten" aria-label="Zahlungsarten">' + ''.join(f'<li>{z}</li>' for z in ZAHLARTEN) + '</ul>'
FOOT = '''</main>
<footer class="site-foot">
<div class="wrap cols">
<div class="brand"><span><img src="/assets/img/logo_quer.webp" alt="Bildungsmanufaktur" width="900" height="339"></span><p style="margin:0">Unterrichtsmaterial mit Köpfchen – für Klasse 1 bis 10.</p></div>
<nav aria-label="Shop"><b>Shop</b><a href="/materialien.html">Alle Materialien</a><a href="/sparpakete.html">Sparpakete</a><a href="/gratis.html">Gratis</a><a href="/klasse/grundschule.html">Grundschule</a><a href="/klasse/sekundarstufe-1.html">Sekundarstufe I</a><a href="/fuer-klassenlehrkraefte.html">Für Klassenlehrkräfte</a><a href="/#ueber">Über mich</a></nav>
<nav aria-label="Rechtliches"><b>Rechtliches</b><a href="/impressum.html">Impressum</a><a href="/datenschutz.html">Datenschutz</a><a href="/agb.html">AGB &amp; Nutzungsrechte</a><a href="/widerrufsbelehrung.html">Widerrufsbelehrung</a><a class="widerruf-link" href="/widerruf.html">Vertrag widerrufen</a></nav>
<nav aria-label="Hilfe"><b>Hilfe</b><a href="/meine-materialien.html">Meine Materialien</a><a href="/agb.html#lizenzen">Einzel- &amp; Schullizenz</a><a href="/kontakt.html">Kontakt &amp; Schulbestellung</a><a href="https://www.instagram.com/diebildungsmanufaktur">Instagram</a></nav>
</div>
<div class="wrap foot-zahl"><b>Bezahlen mit</b>{ZAHL}</div>
<div class="wrap bottom"><span>© 2026 Bildungsmanufaktur · Lukas Jaskolka</span><span>Alle Preise sind Endpreise. Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.</span></div>
</footer>
<script src="/assets/js/site.js?v={VER}" defer></script>
</body>
</html>
'''
FOOT = FOOT.replace('{VER}', VER).replace('{ZAHL}', ZAHL_HTML)


NL_HINWEIS = 'Mit der Anmeldung willigst du ein, den Newsletter per E-Mail zu bekommen. Bestätige zuerst deine E-Mail-Adresse. Danach bekommst du einmalig einen Gutschein über 20 %. Versand über Brevo, das auch misst, ob du den Newsletter öffnest und welche Links du anklickst. Details in der <a href="/datenschutz.html">Datenschutzerklärung</a>. Jederzeit abbestellbar.'
def nl_form(btn='Anmelden'):
    return f'''<form class="nl-form" data-nl><input type="email" name="email" placeholder="deine@e-mail.de" autocomplete="email" required aria-label="E-Mail-Adresse"><input type="text" name="website" value="" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px"><select name="stufe" aria-label="Ich unterrichte (freiwillig)"><option value="">Ich unterrichte … (freiwillig)</option><option value="gs">Grundschule</option><option value="sek">Sekundarstufe I</option><option value="beides">Beides</option></select><button class="btn green" type="submit">{btn}</button></form>
<p class="nl-hinweis" style="font-size:13px;margin-top:8px">{NL_HINWEIS}</p><p data-nl-ok role="status" style="display:none;font-weight:700"></p>'''
def nl_box(titel='20 % Rabatt zur Anmeldung', text='Melde dich zum Newsletter an und bekomme einmalig 20 % Rabatt auf deine nächste Bestellung.'):
    return f'''<div class="box banner dots" style="background-color:var(--tuerkis);margin-top:28px;text-align:left"><img src="/assets/img/daumen.webp" alt="" width="120" style="flex:0 0 auto"><div class="txt"><h2 style="font-size:26px">{titel}</h2><p class="lead">{text}</p>{nl_form()}</div></div>'''


def page(path, title, desc, body, active='', extra='', **kw):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    seite = head(title, desc, active, path, **kw) + body + extra + FOOT
    # Interne Links direkt auf die Adressen ohne .html setzen (so stehen sie in der Sitemap)
    seite = re.sub(r'(href="/[^"?#]*?)\.html(?=["?#])', r'\1', seite)
    open(full, 'w').write(seite)
    if INDEXIEREN and path not in NICHT_INDEXIEREN:
        SITEMAP.append(adresse(path))


PAKETE = json.load(open(os.path.join(os.path.dirname(OUT), 'cloudflare', 'pakete.json'), encoding='utf-8'))


def vorschau(m, klein=False):
    """Vorschauseiten mit Wasserzeichen; bei Paketen die Deckblätter der Inhalte."""
    d = os.path.join(OUT, 'assets', 'vorschau', m['eduki'])
    if os.path.isdir(d):
        return [f"/assets/vorschau/{m['eduki']}/{f}" for f in sorted(os.listdir(d)) if f.endswith('.jpg')]
    if m['eduki'] in PAKETE:
        return [(BY[k]['thumb'] if klein else BY[k]['src']) for k in PAKETE[m['eduki']] if k in BY][:6]
    return []


def umfang_kurz(m):
    """Seitenangabe wie im Katalog; bei Paketen die Zahl der Materialien, die Käufer wirklich bekommen."""
    if m['eduki'] in PAKETE:
        kinder = [BY[k] for k in PAKETE[m['eduki']] if k in BY]
        zahlen = [re.match(r'(\d+) Seiten', k['umfang']) for k in kinder]
        if kinder and all(zahlen):
            return f'{sum(int(z.group(1)) for z in zahlen)} Seiten'
        n = len(PAKETE[m['eduki']])
        return f'{n} Materialien' if n != 1 else '1 Material'
    return m['umfang']


def pakete_mit(m):
    """Sichtbare Sparpakete, in denen dieses Material steckt, mit Einzelpreis-Summe."""
    out = []
    for pk, kinder in PAKETE.items():
        if m['eduki'] in kinder and pk in BY and pk != m['eduki']:
            p = BY[pk]
            summe = round(sum(BY[k]['preis'] for k in kinder if k in BY), 2)
            out.append((p, len(kinder), summe))
    return sorted(out, key=lambda t: t[0]['preis'])


def card(m):
    badge = 'Gratis' if m['gratis'] else m['badge']
    tags = m['st'].split() + (['gratis'] if m['gratis'] else []) + (['paket'] if m['art'] == 'Sparpaket' else []) + (['saison'] if m['saison'] else [])
    url = f"/material/{m['id']}.html"
    b = f'<span class="badge" style="background:{BADGE_BG[badge]}">{badge}</span>' if badge else ''
    if m['gratis']:
        price, act = '<span class="price free">Gratis</span>', f'<a class="btn small green" href="{url}">Ansehen</a>'
    else:
        price = f'<span class="price">{euro(m["preis"])}</span>'
        act = f'<button type="button" class="btn small" data-add="{m["id"]}">In den Warenkorb</button>'
    return f'''<article class="card" data-tags="{' '.join(tags)}" data-stufe="{m['st']}" data-klassen="{' '.join(str(k) for k in klassen_von(m))}" data-fach="{E(m['fach'])}" data-art="{m['art']}" data-preis="{'gratis' if m['gratis'] else 'bezahlt'}" data-saison="{'1' if m['saison'] else '0'}" data-thema="{' '.join(m['themen'])}" data-p="{m['preis']}" data-n="{m['eduki']}">
{b}<a class="pic" href="{url}" style="background:{m['tint']}"><span class="ctrack"><img src="{m['thumb']}" alt="Deckblatt {E(m['titel'])}" loading="lazy" decoding="async">{''.join(f'<img src="{v}" alt="Vorschau Seite {k+2}: {E(m['titel'])}" loading="lazy" decoding="async">' for k, v in enumerate(vorschau(m, True)))}</span><span class="seiten">{E(umfang_kurz(m))}{' + Präsentation' if mit_praesi(m) else ''}</span>{'<span class="cdots"></span>' if vorschau(m) else ''}</a>
<div class="body"><div><span class="chip">{m['stufe']}</span> <span class="chip t">{E(m['fach'])}</span></div>
<h3><a href="{url}">{E(m['titel'])}</a></h3><p>{E(m['info'])}</p>
<div class="foot">{price}{act}</div></div>
</article>'''


AUTOR_BOX = ('<div class="autor-box entstehen"><img src="/assets/img/lukas-hantel.webp" alt="Lukas als Comicfigur" width="120" height="84" style="width:120px;height:auto" loading="lazy"><div><h2>So entstehen unsere Hefte</h2><ul>'
             '<li><b>Von einem Lehrer:</b> Lukas unterrichtet in Schleswig-Holstein und baut das Material, das er sich selbst gewünscht hätte.</li>'
             '<li><b>Für deinen Unterricht:</b> fertig zum Ausdrucken, viele Hefte in Niveaus und mit Lösungen. Was drin ist, steht in der Beschreibung.</li>'
             '<li><b>Fehler gefunden?</b> <a href="/kontakt.html">Schreib mir</a>.</li></ul><a href="/#ueber">Mehr über mich</a></div></div>')

# ---------------- Startseite ----------------
home_ids = ['2603964', '2604136', '2604178', '2604199', '2602954', '2602957', '2438493', '2437611', '2425910', '2441649', '2437941', '2433934', '2442098', '2419366', '2437586', '2442712', '2441758', '2437963']
# Je nach Phase nach vorn: Frühlingsfest, Ostern. Weihnachtsmaterial (Pakete, Advent, Dezember) fällt nach den Ferien heraus.
_VORN = {'fruehlingsfest': ['2604178', '2604199', '2603964', '2604136'], 'fasching': ['2604178', '2604199', '1926532', '1940860'],
         'ostern': ['1926532', '1940860', '1954502', '2604178']}
_WEIHN = ('2438493', '2437611', '2437941', '2437586')
if PHASE in _VORN:
    home_ids = _VORN[PHASE] + [i for i in home_ids if i not in _VORN[PHASE] and i not in _WEIHN]
# Drei Hefte im Hauptbild (je Phase)
HERO = {'ostern': ['1926532', '1940860', '1954502'], 'fasching': ['2604178', '2604199', '1926532'], 'fruehlingsfest': ['2604178', '2604199', '2603964']}.get(PHASE, ['2604178', '2602954', '2603964'])
faecher_html = '\n'.join(
    f'<a class="fach" href="{fach_url(n)}"><span class="i" style="background:{bg}"><img src="/assets/img/{i}" alt="" width="64" height="64"></span><span>{E(n)}<small>{FANZ.get(n, 0)} {"Material" if FANZ.get(n, 0) == 1 else "Materialien"}</small></span></a>'
    for n, i, bg in FAECHER if n != 'Saison & Feste')
_th = sorted(THEMEN_AKTIV, key=lambda t: (THEMEN_JETZT.index(t[0]) if t[0] in THEMEN_JETZT else 99))
themen_html = ''.join(
    f'<a class="thema" href="{thema_url(k)}" style="background:{THEMA_FARBE[i % len(THEMA_FARBE)]}"><img class="ti" src="/assets/img/ico/{k}.svg" alt="" width="30" height="30">{E(n)}<small>{TANZ[k]}</small></a>'
    for i, (k, n) in enumerate(_th))
body = f'''<section class="hero dots"><div class="wrap">
<div class="hero-text">
<p class="kicker">Von einem Lehrer · für Lehrkräfte</p>
<h1>Unterrichts&shy;material <span>mit Köpfchen</span></h1>
<p class="lead">Heute Abend kaufen, morgen früh kopieren: durchdachte Arbeitshefte, Rätsel und Saisonmaterial für Klasse 1 bis 10 – differenziert, mit Lösungen und sofort als PDF einsetzbar.</p>
<div class="hero-btns"><a class="btn" href="/materialien.html">Materialien entdecken</a><a class="btn light" href="/gratis.html">Gratis-Material</a></div>
<p style="margin:14px 0 0"><a href="/fuer-klassenlehrkraefte.html"><b>Für Klassenlehrkräfte:</b> Kennenlernen, Klassenleben, Vertretung →</a></p>
<ul class="stickers"><li style="background:var(--gelb)"><span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v10m0 0-4-4m4 4 4-4M5 19h14"/></svg></span>Sofort als PDF</li><li style="background:var(--tuerkis)"><span class="lvl" aria-hidden="true"><i>★</i><i>★</i><i>★</i></span>in 3 Niveaus</li><li style="background:var(--pink)"><span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg></span>Immer mit Lösungen</li></ul>
</div>
<div class="collage" aria-hidden="true">
<span class="blob"></span>
<img class="c1" src="{BY[HERO[0]]['thumb']}" alt="">
<img class="c2" src="{BY[HERO[1]]['thumb']}" alt="">
<img class="c3" src="{BY[HERO[2]]['thumb']}" alt="">
<img class="fig" src="/assets/img/winkt.webp" alt="">
</div>
</div></section>

<section class="beweis"><div class="wrap"><p><b>Über 8.000 Lehrkräfte</b> folgen der Bildungsmanufaktur auf eduki · <a href="https://eduki.com/de/autor/936835/bildungsmanufaktur" rel="noopener">Profil auf eduki ansehen</a></p></div></section>

<section class="sec" id="stufen"><div class="wrap">
<h2>Für welche Klasse suchst du?</h2><p class="lead" style="margin-bottom:28px">Wähle deine Stufe – alles ist nach Klassen sortiert.</p>
<div class="grid3">
<a class="stufe" href="{stufe_url('gs')}" style="background:var(--gruen)"><img class="stufe-ico" src="/assets/img/ico/gs.svg" alt="" width="72" height="72"><span class="big-num" style="color:var(--green)">1–4</span><b>Grundschule</b><span>Jahreskreis, Sachthemen, Rätsel, Ausmalbilder und Bewegung – groß, bunt und kindgerecht.</span></a>
<a class="stufe" href="{stufe_url('sek')}" style="background:var(--tuerkis)"><img class="stufe-ico" src="/assets/img/ico/sek.svg" alt="" width="72" height="72"><span class="big-num" style="color:var(--petrol)">5–10</span><b>Sekundarstufe I</b><span>Arbeitshefte mit Bausteinen, Klassenarbeit A/B, Lösungen und Präsentation – ESA und MSA.</span></a>
<a class="stufe" href="/fuer-klassenlehrkraefte.html" style="background:var(--gelb)"><img class="stufe-ico" src="/assets/img/ico/kl.svg" alt="" width="72" height="72"><span class="big-num" style="color:var(--petrol)">KL</span><b>Klassenlehrkräfte</b><span>Kennenlernen, Klassenrat, Vertretungsstunde und die letzte Stunde vor den Ferien – fertig zum Ausdrucken.</span></a>
</div></div></section>

<section class="sec" id="faecher"><div class="wrap">
<h2>Fächer</h2><p class="lead" style="margin-bottom:28px">Von Deutsch bis Verbraucherbildung – {len(P)} Materialien im Shop.</p>
<div class="faecher">{faecher_html}</div>
</div></section>

<section class="sec" id="themen"><div class="wrap themen-box">
<div><h2>Themen</h2><p class="lead" style="margin-bottom:22px">Von Weihnachten bis Tiere – passend zur Jahreszeit und zum Unterricht.</p>
<div class="themen">{themen_html}</div>
<p style="margin:18px 0 0"><b><a href="/ratgeber.html">Ratgeber</a>:</b> <a href="/ratgeber/silvester.html">Silvester</a> · <a href="/ratgeber/fruehlingsfest.html">Chinesisches Neujahr</a> · <a href="/ratgeber/ostern.html">Ostern</a> · <a href="/ratgeber/winter.html">Winter</a> · <a href="/ratgeber/muttertag.html">Muttertag</a> · <a href="/ratgeber/vertretungsstunde.html">Vertretungsstunde</a> · <a href="/ratgeber/klassendienste.html">Klassendienste</a> · <a href="/ratgeber/routinen.html">Routinen</a> · <a href="/ratgeber/geburtstagskiste.html">Geburtstagskiste</a></p></div>
<img class="themen-lampi" src="/assets/img/{THEMA_LAMPI.get(_th[0][0], 'zeigt.webp')}" alt="" width="170" loading="lazy">
</div></section>

<section class="sec" id="materialien"><div class="wrap">
<div class="filterbar"><div><h2>Beliebt &amp; neu</h2><p class="lead">Klick dich durch – jedes Material mit Vorschau.</p></div>
<div class="pills" role="group" aria-label="Filter" data-filterbar>
<button type="button" class="pill" data-f="alle" aria-pressed="true">Alle</button><button type="button" class="pill" data-f="gs" aria-pressed="false">Grundschule</button><button type="button" class="pill" data-f="sek" aria-pressed="false">Sek I</button><button type="button" class="pill" data-f="paket" aria-pressed="false">Sparpakete</button><button type="button" class="pill" data-f="gratis" aria-pressed="false">Gratis</button>
</div></div>
<div class="cards" data-grid>{''.join(card(BY[i]) for i in home_ids)}</div>
<p style="text-align:center;margin-top:34px"><a class="btn light" href="/materialien.html">Alle Materialien ansehen</a></p>
</div></section>

<section class="sec" id="pakete"><div class="wrap">
<div class="box banner" style="background:var(--gelb)">
<div class="txt"><span class="badge-tag" style="background:#D1497A;color:#fff">Sparpakete</span>
<h2>Ganze Reihen im Paket – günstiger als einzeln</h2>
<p class="lead">Alle Module einer Reihe zusammen, dazu die Gesamtklassenarbeit und das Abschlussprojekt. Einmal kaufen, ein Halbjahr planen.</p>
<a class="btn petrol" style="align-self:flex-start" href="/sparpakete.html">Zu den Paketen</a></div>
<div class="covers"><img src="/assets/img/wissenspaket.jpg" alt="Deckblatt Wissenspaket Dezember" style="transform:rotate(-4deg)" loading="lazy"><img src="/assets/img/weihnachtspaket.jpg" alt="Deckblatt Großes Weihnachtspaket" style="transform:rotate(4deg)" loading="lazy"></div>
</div></div></section>

<section class="sec"><div class="wrap">
<h2 style="text-align:center;margin-bottom:28px">So arbeitet die Bildungsmanufaktur</h2>
<div class="steps">
<div class="step" style="background:var(--koralle)"><span class="big-num" style="color:#E0605A">1</span><h3>Aus dem Klassenzimmer</h3><p>Jedes Material entsteht aus echtem Unterricht – erprobt statt ausgedacht.</p></div>
<div class="step" style="background:var(--blau)"><span class="big-num" style="color:#3F6FC4">2</span><h3>Differenziert</h3><p>Sterne für Basis, Standard und Experte – damit alle im selben Heft mitkommen.</p></div>
<div class="step" style="background:var(--gruen)"><span class="big-num" style="color:var(--green)">3</span><h3>Komplett</h3><p>Lösungen, Handreichung, Klassenarbeit A/B und Präsentation – alles dabei.</p></div>
<div class="step" style="background:var(--lila)"><span class="big-num" style="color:#8A63C7">4</span><h3>Sofort im Postfach</h3><p>Nach dem Kauf kommt der Download-Link direkt per E-Mail – samt Rechnung.</p></div>
</div></div></section>

<section class="sec" id="stimmen"><div class="wrap">
<h2>Stimmen von eduki</h2>
<div class="steps">
<figure class="step" style="background:var(--cream);margin:0"><h3>Erste eigene Wohnung · Modul 1</h3>
<blockquote>„Die Materialien sind richtig gut aufbereitet.“</blockquote>
<figcaption>Verifizierter Kauf, 15. April 2026<br><a href="https://eduki.com/de/material/1897069/erste-eigene-wohnung---ausziehen-lebensplanung-modul-1">5 von 5 Sternen · 1 Bewertung auf eduki</a></figcaption></figure>
<figure class="step" style="background:var(--tuerkis);margin:0"><h3>Vatertag · zwei kostenlose Ausmalbilder</h3>
<blockquote>„ansprechend gestaltet“</blockquote>
<figcaption>conny1901, 4. Juli 2026 · kostenlos erworben<br><a href="https://eduki.com/de/material/1991509/vatertag-zwei-kostenlose-ausmalbilder">5 von 5 Sternen · 3 Bewertungen auf eduki</a></figcaption></figure>
</div></div></section>

<section class="sec" id="schullizenz"><div class="wrap"><div class="box banner" style="background:var(--tuerkis)">
<div class="txt"><h2>Ein Material für das ganze Kollegium</h2>
<p class="lead">Mit der Schullizenz dürfen alle Lehrkräfte deiner Schule das Material in ihren Klassen einsetzen. Sie kostet das {SCHUL_FAKTOR}-Fache der Einzellizenz. Bei einem Einzelpreis von {euro(5.99)} zahlt die Schule einmalig {euro(5.99 * SCHUL_FAKTOR)}.</p>
<p>Wähle beim Material „Schullizenz“. Für eine Bestellung auf Rechnung kannst du mir direkt schreiben.</p>
<a class="btn light" href="/kontakt.html">Schulbestellung anfragen</a></div></div></div></section>

<section class="sec" id="newsletter"><div class="wrap">
<div class="box banner dots" style="background-color:var(--tuerkis)">
<img src="/assets/img/daumen.webp" alt="" width="170" style="flex:0 0 auto">
<div class="txt"><h2>20 % Rabatt zur Anmeldung</h2>
<p class="lead">Melde dich zum Newsletter an und bekomme einmalig 20 % Rabatt auf deine nächste Bestellung.</p>
{nl_form()}
</div></div></div></section>

<section class="sec" id="ueberblick"><div class="wrap">
<h2>Unterrichtsmaterial zum Herunterladen – für Grundschule und Sekundarstufe</h2>
<p>In der Bildungsmanufaktur findest du fertige Arbeitsblätter, Arbeitshefte, Rätsel, Spiele, Ausmalbilder und Sparpakete für den Unterricht von Klasse 1 bis 10. Für die <a href="{stufe_url('gs')}">Grundschule</a> gibt es Sachunterricht zu Tieren und Jahreszeiten, Deutsch mit Silbenrätseln, Lückentexten und Elfchen, dazu Material für Mathe, Kunst und das Klassenleben. Für die <a href="{stufe_url('sek')}">Sekundarstufe I</a> gibt es Arbeitshefte zur Verbraucherbildung wie „Erste eigene Wohnung“, „Versicherungen“ und „Endlich 18“, dazu Ernährung, Sport, Geschichte und Religion – passend für ESA und MSA.</p>
<p>Jedes Material ist ein PDF zum Ausdrucken, oft in drei Niveaus differenziert und mit Lösungen. Nach dem Kauf kommt der Download sofort per E-Mail. Für Fachschaften gibt es eine Schullizenz für das ganze Kollegium.</p>
<p style="margin-top:18px"><b>Nach Klasse:</b> {' · '.join(f'<a href="{klasse_url(n)}">Klasse {n}</a>' for n in KLASSEN)}</p>
<p><b>Nach Fach:</b> {' · '.join(f'<a href="{fach_url(f)}">{E(f)}</a>' for f, _, _ in FAECHER if f in FANZ)}</p>
</div></section>

<section class="sec" id="ueber"><div class="wrap about">
<div class="portrait"><div class="ich"><img src="/assets/img/lukas-hantel.webp" alt="Lukas als Comicfigur beim Gewichtheben" width="640" height="450" loading="lazy"></div></div>
<div class="txt"><span class="badge-tag">Hinter der Bildungsmanufaktur</span><h2>Hallo, ich bin Lukas!</h2>
<p>Ich bin Lehrer in Schleswig-Holstein und weiß, wie viele Abende in gute Vorbereitung fließen. Mit der Bildungsmanufaktur baue ich das Material, das ich mir selbst gewünscht hätte: klar aufgebaut, schön gestaltet und so vollständig, dass du es morgen früh kopieren kannst.</p>
<p>Vorher war ich Soldat bei der Marine und habe ein eigenes Fitnessstudio aufgebaut – deshalb steckt in vielen Materialien auch Bewegung und echter Lebensweltbezug.</p>
<div style="display:flex;flex-wrap:wrap;gap:12px"><a class="btn small light" href="https://www.instagram.com/diebildungsmanufaktur">@diebildungsmanufaktur</a></div>
</div></div></section>
'''
ORG = {'@type': 'Organization', '@id': BASE + '/#org', 'name': 'Bildungsmanufaktur', 'url': BASE + '/',
       'logo': BASE + '/apple-touch-icon.png', 'email': 'kontakt@bildungsmanufaktur.shop',
       'founder': {'@type': 'Person', 'name': 'Lukas Jaskolka'}, 'sameAs': ['https://www.instagram.com/diebildungsmanufaktur']}
page('index.html', 'Bildungsmanufaktur – Unterrichtsmaterial Klasse 1 bis 10 als PDF',
     'Arbeitsblätter, Arbeitshefte, Rätsel und Sparpakete für Grundschule und Sekundarstufe I – differenziert, mit Lösungen, sofort als PDF zum Download. Von einem Lehrer.', body, 'Start',
     daten=jsonld({'@context': 'https://schema.org', '@graph': [ORG, {'@type': 'WebSite', 'name': 'Bildungsmanufaktur', 'url': BASE + '/', 'inLanguage': 'de',
                   'publisher': {'@id': BASE + '/#org'}}]}))

# ---------------- Materialien ----------------
# Eigene Suchtexte (höchstens 155 Zeichen, ganze Sätze) für Weltreisen, die sonst mitten im Satz abbrächen
META_TEXT = {
    '2604178': '18 Seiten zu Chinesischem Neujahr: Festessen, Parade, Laternenfest und Mondkalender. Aufgaben für Klasse 5/6, mit Lösungen und Quellenblatt.',
    '2604199': 'Frühlingsfest-Weltreise für Klasse 7/8: Mondkalender, Reisewelle Chunyun und Quellenvergleich. 19 Seiten mit Lösungen und Quellenblatt.',
    '2603964': 'Silvester-Weltreise für Klasse 5/6: Bräuche in Madrid, Edinburgh, Tokio und Rio vergleichen. 18 Seiten mit Lösungen, Quiz und Rätseln.',
    '2604136': 'Silvester-Weltreise für Klasse 7/8: Quellen prüfen, Ortszeiten mit UTC berechnen, Reportage schreiben. 17 Seiten mit Lösungen.',
}
assert all(len(t) <= 155 for t in META_TEXT.values())
# Reihenfolge „Empfohlen“: Highlights, Pakete, Arbeitshefte, aktuelle Saison, Rest nach Preis, Gratis zuletzt
import datetime as _dt
_monat = _HEUTE.month
_SAISON_PHASE = {'ferien': r'Silvester|Neujahr|Winter|Schnee', 'fruehlingsfest': r'Frühlingsfest|Chinesisch|Neujahr|Fasching|Karneval|Winter',
                'fasching': r'Fasching|Karneval|Frühling|Ostern|Valentin', 'ostern': r'Ostern|Frühling|Muttertag'}
_SAISON_JETZT = _SAISON_PHASE.get(PHASE) or {11: r'Advent|Weihnacht|Nikolaus|Winter|Silvester|Neujahr|Lebkuchen|Plätzchen', 12: r'Advent|Weihnacht|Nikolaus|Winter|Silvester|Neujahr|Lebkuchen|Plätzchen',
                 1: r'Winter|Silvester|Neujahr|Schnee', 2: r'Fasching|Karneval|Valentin|Winter', 3: r'Ostern|Frühling', 4: r'Ostern|Frühling', 5: r'Muttertag|Frühling|Sommer',
                 6: r'Sommer|Vatertag|Ferien', 7: r'Sommer|Ferien', 8: r'Schulstart|Einschulung|Schuljahr', 9: r'Herbst|Schulstart|Schuljahr', 10: r'Herbst|Halloween|Laterne|St\.? Martin'}.get(_monat, r'$^')
def _rang(m):
    if m['eduki'] in home_ids: return (0, home_ids.index(m['eduki']))
    if m['gratis']: return (6, -float(m['preis']))
    if m['art'] == 'Sparpaket': return (1, -m['preis'])
    if m['art'] == 'Arbeitsheft': return (2, -m['preis'])
    if re.search(_SAISON_JETZT, m['titel'], re.I): return (3, -m['preis'])
    return (4 if m['preis'] >= 3 else 5, -m['preis'])
EMPFOHLEN = sorted(P, key=_rang)

def _pilltext(l):
    # Anzahl am Ende ("Deutsch (19)") steht rechts in einer eigenen Spalte
    mt = re.match(r'^(.*?)\s*\((\d+)\)$', l)
    return f'<span class="t">{E(mt.group(1))}</span><span class="n">{mt.group(2)}</span>' if mt else f'<span class="t">{E(l)}</span>'


ICONS = {
    'Deutsch': '📖', 'Mathematik': '➗', 'Sachunterricht': '🔎', 'Verbraucherbildung': '🛒', 'Sport': '⚽',
    'Ernährung & Gesundheit': '🍎', 'Weltkunde & Geschichte': '🌍', 'Englisch': '🇬🇧', 'Ethik & Religion': '🕊️',
    'Klassenleben': '🤝', 'Naturwissenschaften': '🔬', 'Musik': '🎵', 'Französisch': '🇫🇷', 'Medien & Informatik': '💻', 'Kunst & Basteln': '🎨', 'Rätsel & Spiele': '🧩', 'Saison & Feste': '🎉',
    'Arbeitsheft': '📘', 'Arbeitsblätter': '📝', 'Sparpaket': '🎁', 'Rätsel': '🧩', 'Spiele': '🎲',
    'Ausmalbilder': '🖍️', 'Basteln & Deko': '✂️', 'Bewegung & Spiele': '🏃',
    'weihnachten': '🎄', 'silvester': '🎆', 'winter': '❄️', 'herbst': '🍂', 'ostern': '🐣', 'muttertag': '💐',
    'sommer': '☀️', 'schulstart': '🎒', 'tiere': '🐾', 'natur': '🌿', 'welt': '🌍', 'medien': '📱',
    'geld': '💶', 'maerchen': '🏰', 'vertretung': '🗓️',
}
ICON_STANDARD = {'fach': '📚', 'art': '📄', 'thema': '⭐'}


def opts(g, items):
    def ic(v):
        if g not in ICON_STANDARD: return ''
        return f'<span class="i" aria-hidden="true">{ICONS.get(v, ICON_STANDARD[g])}</span>'
    return ''.join(f'<button type="button" class="pill" data-g="{g}" data-v="{E(v)}" aria-pressed="false">{ic(v)}{_pilltext(l)}</button>' for v, l in items)

fach_opts = [(f, f'{f} ({FANZ[f]})') for f, _, _ in FAECHER if f in FANZ]


def stoebern(ohne=''):
    """Linkliste zu allen Fach- und Klassenseiten (hilft Google und Besuchern beim Weiterklicken)."""
    f = ''.join(f'<a class="btn small light" href="{fach_url(n)}">{E(n)}</a>' for n, _, _ in FAECHER if n in FANZ and fach_url(n) != ohne)
    t = ''.join(f'<a class="btn small light" href="{thema_url(k)}">{E(n)}</a>' for k, n in THEMEN_AKTIV if thema_url(k) != ohne)
    k = ''.join(f'<a class="btn small light" href="{u}">{E(t)}</a>' for u, t in
                [(f'/klasse/{slug}.html', name) for _, slug, name, _ in STUFEN] + [(klasse_url(n), f'Klasse {n}') for n in KLASSEN] if u != ohne)
    return f'''<section class="sec"><div class="wrap">
<h2>Nach Thema stöbern</h2><div style="display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 28px">{t}</div>
<h2>Nach Fach stöbern</h2><div style="display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 28px">{f}</div>
<h2>Nach Klasse stöbern</h2><div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px">{k}</div>
</div></section>
'''
body = f'''<section class="page-head dots"><div class="wrap"><div class="txt">
<nav class="crumbs" aria-label="Brotkrumen"><a href="/">Start</a> › <span>Alle Materialien</span></nav>
<h1>Alle Materialien</h1><p class="lead">Filtere nach Klasse, Fach und Materialart – jedes Material mit Vorschau.</p></div>
<img src="/assets/img/zeigt.webp" alt="" width="120"></div></section>
<div class="wrap shop">
<aside class="filters" aria-label="Filter" data-filters><details class="ftoggle" open><summary>Filter</summary><div class="fbody">
<fieldset><legend><span class="li" aria-hidden="true">🎒</span>Klassenstufe</legend><div class="opts">{opts('stufe', [('alle', 'Alle'), ('gs', 'Grundschule 1–4'), ('sek', 'Sek I 5–10')])}</div></fieldset>
<fieldset><legend><span class="li" aria-hidden="true">✏️</span>Klasse</legend><div class="opts">{opts('klasse', [(str(n), str(n)) for n in KLASSEN if n <= 10])}</div></fieldset>
<fieldset><legend>Fach</legend><div class="opts lang">{opts('fach', fach_opts)}</div></fieldset>
<fieldset><legend>Preis</legend><div class="opts">{opts('preis', [('alle', 'Alle'), ('gratis', 'Gratis'), ('bezahlt', 'Kostenpflichtig')])}</div></fieldset>
<fieldset><legend>Materialart</legend><div class="opts lang">{opts('art', [(a, a) for a in ['Arbeitsheft', 'Arbeitsblätter', 'Sparpaket', 'Rätsel', 'Spiele', 'Ausmalbilder', 'Basteln & Deko', 'Bewegung & Spiele']])}</div></fieldset>
<fieldset><legend>Thema</legend><div class="opts lang">{opts('thema', [(k, f'{n} ({TANZ[k]})') for k, n in THEMEN_AKTIV])}</div></fieldset>
<button type="button" class="linkbtn" data-reset>Alle Filter zurücksetzen</button>
</div></details></aside>
<div class="results">
<div class="livesuche"><label class="visually-hidden" for="ls">Materialien durchsuchen</label><svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg><input id="ls" type="search" data-livesuche placeholder="Suchen: z. B. Weihnachten, Versicherung, Rätsel, Klasse 5" autocomplete="off"></div>
<div class="sortbar"><p style="margin:0;font-family:Fredoka,sans-serif;font-weight:600;font-size:19px" data-count></p><label class="sortwahl">Sortieren: <select data-sort><option value="empf">Empfohlen</option><option value="neu">Neueste zuerst</option><option value="preis-auf">Preis aufsteigend</option><option value="preis-ab">Preis absteigend</option></select></label></div>
<div class="empty" data-empty hidden><img src="/assets/img/liest.webp" alt=""><div><h2 style="font-size:26px">Hier wird gerade gebaut</h2><p style="margin:0">Für diese Auswahl gibt es noch kein Material – das Angebot wächst jede Woche.</p></div></div>
<div class="cards" data-grid>{''.join(card(m) for m in EMPFOHLEN)}</div>
</div></div>
{stoebern()}
'''
page('materialien.html', 'Alle Unterrichtsmaterialien – nach Klasse und Fach',
     f'Über {len(P) // 10 * 10} Unterrichtsmaterialien als PDF: Arbeitsblätter, Arbeitshefte, Rätsel, Ausmalbilder und Sparpakete für Klasse 1 bis 10. Nach Klasse, Fach und Materialart filtern.', body, 'Materialien')

# ---------------- Produktseiten ----------------
VS_EXTRA = {
    'sub': 'Welche Versicherungen gibt\'s – und brauche ich sie?',
    'text': 'Das Komplettpaket für den Einstieg in die Versicherungsreihe: Die Klasse lernt die wichtigsten Versicherungsarten kennen, versteht das Solidarprinzip, unterscheidet Personen- und Sachversicherungen sowie Pflicht- und freiwillige Versicherungen und wendet alles auf lebensnahe Fälle an. Differenziert in drei Niveaus, mit Klassenarbeit und Präsentation.',
    'ticks': ['8–10 Unterrichtsstunden, Bausteine auch einzeln einsetzbar', '42 Seiten: 5 Bausteine, Lösungen und Handreichung', 'Klassenarbeit Version A (★ ESA) und B (★★ MSA) mit Erwartungshorizont', 'Präsentation zur Stundenführung'],
    'bilder': [('versicherungen.jpg', 'Deckblatt'), ('vs_s3.jpg', 'Beispielseite: So arbeitest du mit diesem Heft'), ('vs_s5.jpg', 'Beispielseite: Versicherungen suchen'), ('vs_s7.jpg', 'Beispielseite: Fallbeispiele'), ('vs_s9.jpg', 'Beispielseite: Was ist eine Versicherung?'), ('vs_s12.jpg', 'Beispielseite: Die Idee der gemeinsamen Absicherung')],
    'bausteine': [('1', '#E0605A', 'var(--koralle)', 'Versicherungen kennenlernen', 'Mindmap zum Vorwissen, Suchsel, Zuordnung und 14 Fallbeispiele: Welche Versicherung passt?'),
                  ('2', '#D9960F', 'var(--gelb)', 'Was ist eine Versicherung?', 'Informationstext zum Grundprinzip, Begriffe erklären und eine eigene Definition formulieren – mit Tippkarte.'),
                  ('3', '#3F6FC4', 'var(--blau)', 'Das Versicherungsprinzip', 'Die Idee der gemeinsamen Absicherung, Klassenspiel „Gemeinsamer Topf“ und zwei Fallanalysen.'),
                  ('4', '#3E9E6A', 'var(--gruen)', 'Personen oder Sachen?', 'Versicherungen unterscheiden und Karten sortieren – mit Kopiervorlage.'),
                  ('5', '#8A63C7', 'var(--lila)', 'Pflicht oder freiwillig?', 'Informationstext, Zuordnen, Stellungnahme und ein Kreuzworträtsel.')],
    'facts': [('Klasse', '9/10 (Haupt- und Realschule, ESA/MSA)'), ('Fächer', 'Wirtschaft, Wirtschaft/Politik, Sozialkunde, Arbeitslehre, Verbraucherbildung'), ('Umfang', 'Arbeitsheft mit 42 Seiten, Präsentation, Quellen (alles PDF)'), ('Dauer', '8–10 Unterrichtsstunden'), ('Differenzierung', '★ Basis · ★★ Standard · ★★★ Experte')],
}
FAQ = [('Wie bekomme ich das Material?', 'Direkt nach der Bezahlung erscheint der Download-Link, und du bekommst ihn zusätzlich per E-Mail – zusammen mit deiner Rechnung.'),
       ('Was ist der Unterschied zwischen Einzel- und Schullizenz?', 'Mit der Einzellizenz nutzt du das Material für deine eigenen Klassen. Die Schullizenz gilt für alle Lehrkräfte einer Schule – ideal für Fachschaften.'),
       ('Kann meine Schule auf Rechnung kaufen?', 'Ja. Schreib mir kurz mit Schulname und Rechnungsadresse, dann bekommst du eine Rechnung zum Überweisen.')]

ART_TXT = {'Arbeitsheft': 'Arbeitsheft', 'Arbeitsblätter': 'Arbeitsblätter', 'Sparpaket': 'Sparpaket', 'Rätsel': 'Rätsel',
           'Spiele': 'Spiel', 'Ausmalbilder': 'Ausmalbilder', 'Basteln & Deko': 'Bastelvorlage', 'Bewegung & Spiele': 'Bewegungsspiel'}


FACH_IM_SATZ = {'Rätsel & Spiele': '', 'Saison & Feste': '', 'Kunst & Basteln': 'Kunst', 'Klassenleben': 'das Klassenleben'}


def seitentitel(m):
    """Titel für Google: Materialname, dazu Klasse und Fach, wenn der Name sie nicht schon nennt."""
    t = m['titel']
    if not re.search(r'Kl\.|Klasse|Grundschule|\b\d{1,2}\s*/\s*\d{1,2}\b', t):
        t += ' – ' + ('Grundschule' if m['stufe'] == 'Grundschule' else m['stufe'].replace('Kl. ', 'Klasse '))
    return t


def stufe_link(m):
    kl = [n for n in klassen_von(m) if n in KLASSEN]
    if m['stufe'] == 'Grundschule' or len(kl) > 2:
        return stufe_url(m['st'].split()[0]) if m['st'] else '/materialien.html'
    return klasse_url(kl[0]) if kl else '/materialien.html'


META_VERGEBEN, TITEL_VERGEBEN = set(), set()
for m in P:
    x = VS_EXTRA if m['eduki'] == '2425910' else None
    bilder = [(m['src'], 'Deckblatt')]
    vdir = os.path.join(OUT, 'assets', 'vorschau', m['eduki'])
    vor = sorted(f for f in os.listdir(vdir) if f.endswith('.jpg')) if os.path.isdir(vdir) else []
    bilder += [(f"/assets/vorschau/{m['eduki']}/{f}", f'Vorschau Seite {i}') for i, f in enumerate(vor, 1)]
    if not vor and m['eduki'] in PAKETE:
        bilder += [(BY[k]['src'], 'Im Paket enthalten: „' + BY[k]['titel'] + '“') for k in PAKETE[m['eduki']] if k in BY]
    thumbs = ''
    if len(bilder) > 1:
        thumbs = '<div class="thumbs" role="group" aria-label="Vorschauseiten">' + ''.join(
            f'<button type="button" data-thumb aria-label="{E(l)}" aria-pressed="{"true" if i == 0 else "false"}"><img src="{f}" alt="" loading="lazy"></button>'
            for i, (f, l) in enumerate(bilder[:6])) + '</div>'
    lazy = ' loading="lazy"'
    slides = ''.join(f'<figure class="slide" data-bildtext="{E('Deckblatt des Pakets' if i == 0 else l)}"><img src="{f}" alt="{E(l)} – {E(m["titel"])}"{lazy if i else ""}></figure>' for i, (f, l) in enumerate(bilder))
    # Bei Paketen: Unterschrift zeigt, welches enthaltene Material gerade zu sehen ist (wird beim Blättern aktualisiert)
    bildtext = f'<p class="bildtext" data-bildtext-ziel aria-live="polite">Deckblatt des Pakets</p>' if (not vor and m['eduki'] in PAKETE and len(bilder) > 1) else ''
    nav = '<button type="button" class="nav l" data-prev aria-label="Vorheriges Bild">‹</button><button type="button" class="nav r" data-next aria-label="Nächstes Bild">›</button><span class="zaehler" data-zaehler></span><div class="dots" data-dots></div>' if len(bilder) > 1 else ''
    if vor:
        probebild = bilder[1][0]
        hinweis = 'Vorschauseiten mit Wasserzeichen – im gekauften Material natürlich ohne.'
    else:
        probebild = ''
        hinweis = 'Hier siehst du das Deckblatt. Eine Probeseite ist noch nicht verfügbar.'
        for kind in PAKETE.get(m['eduki'], []):
            if kind in BY:
                seiten = [url for url in vorschau(BY[kind]) if url.startswith('/assets/vorschau/')]
                if seiten:
                    probebild = seiten[0]
                    hinweis = 'Die Probeseite als PDF stammt aus „' + E(BY[kind]['titel']) + '“.'
                    break
    knopf = f'<button type="button" class="btn small" data-probe="{probebild}" data-name="{E(m["id"])}">Probeseite als PDF</button>' if probebild else ''
    teilen = f'<button type="button" class="btn small light" data-teilen data-titel="{E(m["titel"])}">Teilen</button>'
    probe = f'<div class="vorschau-hinweis"><span class="muted">{hinweis}</span><span class="knoepfe">{knopf}{teilen}</span></div>'
    if m['gratis']:
        kauf = f'<div class="info-box"><b>Kostenlos</b>Einfach herunterladen und loslegen – ohne Anmeldung.</div><p><a class="btn green" href="https://bm-downloads.lukas-jaskolka.workers.dev/gratis/{m["eduki"]}" rel="nofollow">Gratis herunterladen</a></p><div class="info-box" style="margin-top:14px"><b>20 % Rabatt</b>Einmalig zur Newsletter-Anmeldung.{nl_form()}</div>'
    else:
        kauf = f'''<fieldset class="lic"><legend>Lizenz wählen</legend>
<label><input type="radio" name="lizenz" value="Einzellizenz" checked><span><span class="n">Einzellizenz</span><span class="d">Für dich und deine eigenen Klassen</span></span><span class="p">{euro(m["preis"])}</span></label>
<label><input type="radio" name="lizenz" value="Schullizenz"><span><span class="n">Schullizenz</span><span class="d">Für alle Lehrkräfte deiner Schule</span></span><span class="p">{euro(m["schul"])}</span></label>
</fieldset>
<div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center"><button type="button" class="btn" data-add="{m['id']}">In den Warenkorb</button><span class="small muted">Sofort-Download {'als PDF und Präsentation' if mit_praesi(m) else 'als PDF'} nach dem Kauf</span></div>
<p class="small muted" style="margin:0">Endpreis. Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.</p>
{ZAHL_HTML}'''
    ticks = ''.join(f'<li>{E(t)}</li>' for t in x['ticks']) if x else ''
    bausteine = ''
    if x:
        bs = ''.join(f'<div class="baustein" style="background:{hell}"><span class="big-num" style="color:{c}">{n}</span><div><h3>{E(t)}</h3><p>{E(d)}</p></div></div>' for n, c, hell, t, d in x['bausteine'])
        facts = ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in x['facts'])
        bausteine = f'''<section class="white-band"><div class="wrap">
<div class="bausteine"><h2>Das steckt drin</h2>{bs}<p class="small" style="margin:0">Dazu: Lernkontrolle, Lernweg, Wortbank, Leistungsnachweise zur Wahl, Klassenarbeit A/B sowie Lösungen, Handreichung und Korrekturbögen.</p></div>
<div class="facts"><h2>Auf einen Blick</h2><dl>{facts}</dl></div></div></section>'''
    if x:
        details = ''
    else:
        zeilen = [('Klasse', m['stufe'].replace('Kl. ', '')), ('Fach', m['fach']), ('Materialart', m['art']),
                  ('Umfang', umfang_kurz(m)), ('Format', m['format'] + (' zum Ausdrucken' if m['format'] == 'PDF' else '')),
                  ('Lizenz', 'kostenlos für deinen Unterricht' if m['gratis'] else 'Einzel- oder Schullizenz')]
        details = '<div class="details"><h2>Produktdetails</h2><dl>' + ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in zeilen) + '</dl></div>'
    paket_html = ''
    if m['art'] != 'Sparpaket' and not m['gratis']:
        boxen = []
        for p, n, summe in pakete_mit(m)[:3]:
            spar = round(summe - p['preis'], 2)
            preis = f'<b>{euro(p["preis"])}</b>' + (f' <s>{euro(summe)}</s> <span class="spar">Du sparst {euro(spar)}</span>' if spar >= 0.5 else '')
            boxen.append(f'<a class="paket-tipp" href="/material/{p["id"]}.html"><img src="{p["thumb"]}" alt="" loading="lazy"><span><span class="t">{E(p["titel"])}</span><span class="small muted">{n} Materialien im Paket</span><span class="pp">{preis}</span></span></a>')
        if boxen:
            paket_html = '<div class="pakete-mit"><h2>Auch im Sparpaket</h2>' + ''.join(boxen) + '</div>'
    passend = [p for p in P if p['id'] != m['id'] and p['fach'] == m['fach'] and set(p['st'].split()) & set(m['st'].split())][:4]
    kl = klassen_von(m)
    mehr = ''.join([f'<a class="btn small light" href="{fach_url(m["fach"])}">Alles für {E(m["fach"])}</a>']
                   + [f'<a class="btn small light" href="{klasse_url(n)}">Material für Klasse {n}</a>' for n in kl if n in KLASSEN][:4]
                   + [f'<a class="btn small light" href="{thema_url(k)}">Thema: {E(THEMA_NAME[k])}</a>' for k in m['themen'] if (k, THEMA_NAME[k]) in THEMEN_AKTIV]
                   + ([f'<a class="btn small light" href="/sparpakete.html">Sparpakete</a>'] if m['art'] != 'Sparpaket' else []))
    nl_mat = '' if m['gratis'] else '<section class="sec"><div class="wrap">' + nl_box('Gefällt dir das Material?') + '</div></section>'
    faq = ''.join(f'<details class="faq"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in FAQ)
    body = f'''<div class="wrap" style="padding-top:24px"><nav class="crumbs" aria-label="Brotkrumen"><a href="/">Start</a> › <a href="/materialien.html">Materialien</a> › <a href="{fach_url(m['fach'])}">{E(m['fach'])}</a> › <span>{E(m['titel'])}</span></nav></div>
<div class="wrap product">
<div class="gallery"><div class="box main slider" style="background:{m['tint']}"><div class="track" data-track>{slides}</div>{nav}</div>{bildtext}{thumbs}{probe}</div>
<div class="info">
<div><a class="chip" href="{stufe_link(m)}">{m['stufe']}</a> <a class="chip t" href="{fach_url(m['fach'])}">{E(m['fach'])}</a> <span class="chip l">{m['art']}</span> <span class="chip">{m['umfang']}</span></div>
<h1>{E(m['titel'])}</h1>
{f'<p class="sub">{E(x["sub"] if x else m["sub"])}</p>' if (x or m['sub']) else ''}
<p style="margin:0;font-size:18px;line-height:1.6">{E(x['text'] if x else (m['lead'] or m['info']))}</p>
{kauf}
{f'<ul class="ticks">{ticks}</ul>' if ticks else ''}
{details}
{paket_html}
{AUTOR_BOX}
</div></div>
{bausteine}
{f'<section class="sec"><div class="wrap desc"><h2>Beschreibung</h2>{m["desc"]}</div></section>' if (m['desc'] and not x) else ''}
<section class="sec"><div class="wrap"><h2>Häufige Fragen</h2>{faq}</div></section>
{nl_mat}
{f'<section class="sec"><div class="wrap"><h2>Passt dazu</h2><div class="cards">{"".join(card(p) for p in passend)}</div></div></section>' if passend else ''}
<section class="sec"><div class="wrap"><h2>Mehr entdecken</h2><div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:14px">{mehr}</div></div></section>
'''
    pfad = f"material/{m['id']}.html"
    beschr = _re.sub(_EMO, '', x['text'] if x else (m['lead'] or m['info'])).strip()
    # Bild zum Teilen: Deckblatt als JPG/PNG (WhatsApp & Co. zeigen kein WebP zuverlässig)
    angebot = {'@type': 'Offer', 'url': adresse(pfad), 'priceCurrency': 'EUR', 'price': f"{m['preis']:.2f}",
               'availability': 'https://schema.org/InStock', 'seller': {'@id': BASE + '/#org'},
               # Digitaler Download: kein Versand, sofort per Link; Rückgabe nicht möglich, Widerruf siehe Widerrufsbelehrung
               'shippingDetails': {'@type': 'OfferShippingDetails',
                                   'shippingRate': {'@type': 'MonetaryAmount', 'value': '0', 'currency': 'EUR'},
                                   'shippingDestination': {'@type': 'DefinedRegion', 'addressCountry': 'DE'},
                                   'deliveryTime': {'@type': 'ShippingDeliveryTime',
                                                    'handlingTime': {'@type': 'QuantitativeValue', 'minValue': 0, 'maxValue': 0, 'unitCode': 'DAY'},
                                                    'transitTime': {'@type': 'QuantitativeValue', 'minValue': 0, 'maxValue': 0, 'unitCode': 'DAY'}}},
               'hasMerchantReturnPolicy': {'@type': 'MerchantReturnPolicy', 'applicableCountry': 'DE',
                                           'returnPolicyCategory': 'https://schema.org/MerchantReturnNotPermitted',
                                           'merchantReturnLink': adresse('widerrufsbelehrung.html')}}
    produkt = {'@type': 'Product', 'name': m['titel'], 'description': beschr, 'sku': m['eduki'], 'url': adresse(pfad),
               'image': [absolut(b) for b, _ in bilder[:3]], 'brand': {'@type': 'Brand', 'name': 'Bildungsmanufaktur'},
               'category': f"Unterrichtsmaterial › {m['fach']}", 'audience': {'@type': 'PeopleAudience', 'audienceType': 'Lehrkräfte'},
               'offers': angebot}
    krumen = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Start', 'item': BASE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Materialien', 'item': adresse('materialien.html')},
        {'@type': 'ListItem', 'position': 3, 'name': m['fach'], 'item': adresse(fach_url(m['fach'])[1:])},
        {'@type': 'ListItem', 'position': 4, 'name': m['titel'], 'item': adresse(pfad)}]}
    fs = FACH_IM_SATZ.get(m['fach'], m['fach'])
    meta = META_TEXT.get(m['eduki']) or kurztext(f"{ART_TXT.get(m['art'], m['art'])}{' für ' + fs if fs else ''}, {stufe_lang(m)}. {beschr}")
    if meta in META_VERGEBEN:  # gleiche Anfänge: dann mit dem Materialnamen beginnen
        meta = kurztext(f"{m['titel']}: {beschr}")
    META_VERGEBEN.add(meta)
    gt = google_titel(seitentitel(m))
    if gt in TITEL_VERGEBEN: gt = seitentitel(m)  # Kürzung wäre doppelt
    TITEL_VERGEBEN.add(gt)
    page(pfad, gt, meta, body, 'Materialien', bild=m['og'], og_typ='product',
         daten=jsonld({'@context': 'https://schema.org', '@graph': [produkt, krumen]}))

# ---------------- Fach-, Klassen- und Paketseiten ----------------
# Eigene Seiten mit festen Adressen, damit Google z. B. „Arbeitsblätter Sachunterricht Grundschule“ einer Seite zuordnen kann.
FACH_TEXT = {
    'Deutsch': 'Deutsch-Material für die Grundschule und Klasse 5 bis 8: Silbenrätsel, Buchstabensalat, Lückentexte, Elfchen, Geheimschriften und Schreibanlässe – zum Lesen üben, Wortschatz trainieren und Schreiben lernen.',
    'Mathematik': 'Mathe-Arbeitsblätter und Rätsel für Klasse 1 bis 6: Einmaleins, Zahlenrätsel, Sachaufgaben zum Umrechnen und Rechnen mit Bezug zum Alltag.',
    'Sachunterricht': 'Arbeitsblätter für den Sachunterricht in der Grundschule: Insekten und Waldtiere mit Körperbau und Steckbriefen, Jahreszeiten, Advent und Wissensquiz – mit Bildern, Lückentexten und Lösungen.',
    'Verbraucherbildung': 'Arbeitshefte zur Verbraucherbildung für Klasse 5 bis 10: Erste eigene Wohnung, Versicherungen, Endlich 18, Werbung, Führerschein und Ausbildung. Differenziert für ESA und MSA, mit Klassenarbeit, Lösungen und Präsentation – auch passend für Wirtschaft/Politik und Arbeitslehre.',
    'Sport': 'Material für den Sportunterricht: Fitnesskarten für die Sporthalle, Badminton-Technikkarten, Sportspiele, Escape-Spiel und Rätsel zu Fußball und Fitness für Klasse 5 bis 10 – dazu Bewegungspausen für die Grundschule.',
    'Ernährung & Gesundheit': 'Arbeitshefte zu Ernährung, Fitness, Schlaf und Stress für Klasse 7 bis 10: Was braucht mein Körper, gesund essen im Alltag, Stress verstehen und gelassen bleiben – differenziert und mit Lösungen.',
    'Weltkunde & Geschichte': 'Arbeitsblätter für Weltkunde und Geschichte in Klasse 3 bis 8: Quellenarbeit, Bräuche weltweit, Kalenderreform, Migration und die Geschichte unserer Feste – mit Rätseln und Lösungen.',
    'Englisch': 'Englisch-Arbeitsblätter für Klasse 5 und 6: Vokabeln mit Bildern und Grammatik wie das Present Progressive – zum Üben und Wiederholen.',
    'Ethik & Religion': 'Arbeitsblätter für Religion und Ethik in Klasse 3 bis 8: Nikolaus, Weihnachten, Sternsinger, Chanukka, Luciafest und Lichterfeste der Welt – Feste verstehen und vergleichen.',
    'Klassenleben': 'Material für das Klassenleben: Kennenlernen zum Schulstart, Geburtstagskalender, Steckbriefe, Wichteln, Urkunden, Jahresrückblick und Material zum Schuljahresende – für Klassenlehrkräfte von Klasse 1 bis 10.',
    'Kunst & Basteln': 'Ausmalbilder, Mandalas und Bastelvorlagen für die Grundschule: zu Herbst, Halloween, Weihnachten, Silvester, Muttertag und Vatertag – oft in mehreren Schwierigkeitsstufen.',
    'Rätsel & Spiele': 'Rätsel und Spiele für den Unterricht: Suchsel, Kreuzworträtsel, Labyrinthe, Bingo, Merkspiele, Logicals und Escape-Spiele – für Vertretungsstunden, Freiarbeit und die letzte Stunde vor den Ferien.',
    'Naturwissenschaften': 'Biologie, Chemie und Physik für Klasse 5 bis 10: Ökologie, Genetik, Immunsystem, Herz und Kreislauf, Experimente und Detektiv-Fälle – mit Heft, Präsentation und Lösungen.',
    'Musik': 'Musik-Material für Grundschule und Klasse 5/6: Weihnachtslieder an Stationen, Rhythmus, Takt und Notenwerte – mit Lösungen und sofort einsetzbar.',
    'Französisch': 'Französisch-Arbeitsblätter für Klasse 6 bis 8: Feste, Wortschatz und kleine Werkstätten – zum Üben und Wiederholen.',
    'Medien & Informatik': 'Material zu Medien, Informatik und KI für Klasse 7 bis 10: Künstliche Intelligenz verstehen, Wissensfilme und digitale Welt – mit Lösungen.',
    'Saison & Feste': 'Große Pakete für Advent und Weihnachten: Adventskalender mit Mini-Spielen und Weihnachtspakete mit vielen Ideen für die Grundschule und Klasse 5 bis 8.',
}
FACH_KURZ = {'Mathematik': 'Mathe'}


def landing(pfad, titel, h1, intro, liste, krumen, desc, aktiv='Materialien', filter_link=None, bild='zeigt.webp', extra=''):
    liste = sorted(liste, key=_rang)
    fl = f'<p style="margin-top:6px"><a href="{filter_link}">Im Shop weiter filtern und durchsuchen</a></p>' if filter_link else ''
    kr = ''.join(f'<a href="{u}">{E(t)}</a> › ' for t, u in krumen)
    body = f'''<section class="page-head dots"><div class="wrap"><div class="txt">
<nav class="crumbs" aria-label="Brotkrumen"><a href="/">Start</a> › {kr}<span>{E(titel)}</span></nav>
<h1>{h1}</h1><p class="lead">{intro}</p>{fl}</div>
<img src="/assets/img/{bild}" alt="" width="120"></div></section>
{extra}<section class="sec"><div class="wrap"><p style="margin:0 0 18px;font-family:Fredoka,sans-serif;font-weight:600;font-size:19px">{len(liste)} {"Material" if len(liste) == 1 else "Materialien"}</p>
<div class="cards">{''.join(card(m) for m in liste)}</div></div></section>
<section class="sec"><div class="wrap">{nl_box()}</div></section>
{stoebern(ohne='/' + pfad)}'''
    liste_ld = {'@type': 'ItemList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'url': adresse(f"material/{m['id']}.html"), 'name': m['titel']} for i, m in enumerate(liste[:30], 1)]}
    kr_ld = {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Start', 'item': BASE + '/'}] + [
        {'@type': 'ListItem', 'position': i, 'name': t, 'item': adresse(u[1:])} for i, (t, u) in enumerate(krumen, 2)] + [
        {'@type': 'ListItem', 'position': len(krumen) + 2, 'name': titel, 'item': adresse(pfad)}]}
    page(pfad, h1_text(h1), kurztext(desc), body, aktiv,
         daten=jsonld({'@context': 'https://schema.org', '@graph': [{'@type': 'CollectionPage', 'name': h1_text(h1), 'url': adresse(pfad), 'mainEntity': liste_ld}, kr_ld]}))


def h1_text(h):
    return html.unescape(re.sub(r'<[^>]+>|&shy;', '', h))


for f, _, _ in FAECHER:
    liste = [m for m in P if m['fach'] == f]
    if not liste: continue
    stufen = ' und '.join(n for k, _, n, _ in STUFEN if any(k in m['st'].split() for m in liste))
    kurz = FACH_KURZ.get(f, f)
    landing(fach_url(f)[1:], f, f'{E(kurz)}: Unterrichtsmaterial &amp; Arbeitsblätter', E(FACH_TEXT.get(f, '')), liste,
            [('Materialien', '/materialien.html')], FACH_TEXT.get(f, f'{kurz}-Unterrichtsmaterial für {stufen} als PDF.'),
            filter_link=f'/materialien.html?fach={E(f)}')

for k, slug, name, spanne in STUFEN:
    liste = [m for m in P if k in m['st'].split()]
    faecher = [f for f, _, _ in FAECHER if any(m['fach'] == f for m in liste) and f != 'Saison & Feste'][:6]
    intro = (f'Unterrichtsmaterial für die {name} ({spanne}): Arbeitsblätter, Arbeitshefte, Rätsel, Spiele und Sparpakete '
             f'für {", ".join(faecher[:-1])} und {faecher[-1]}. Alles als PDF zum Ausdrucken, viele Materialien differenziert und mit Lösungen.')
    landing(f'klasse/{slug}.html', name, f'Unterrichtsmaterial für die {name}', E(intro), liste,
            [('Materialien', '/materialien.html')], intro, filter_link=f'/materialien.html?stufe={k}')

# Seite für Klassenlehrkräfte: Kennenlernen, Klassenleben, Vertretung, Rätsel – so suchen Lehrkräfte
_KL = [m for m in P if m['fach'] == 'Klassenleben' or {'schulstart', 'vertretung', 'sommer'} & set(m['themen'])]
if len(_KL) >= 6:
    _t = ('Klassenlehrkräfte: Kennenlernen, Klassenleben und Vertretungsstunde. Fertige Materialien für Klassenleitung, Klassenrat, den ersten Schultag, '
          'Vertretungsstunden und die letzte Stunde vor den Ferien – als PDF zum Ausdrucken, mit Lösungen.')
    landing('fuer-klassenlehrkraefte.html', 'Für Klassenlehrkräfte', 'Klassenlehrkräfte: Kennenlernen, Klassenleben &amp; Vertretung',
            E(_t), _KL, [('Materialien', '/materialien.html')], _t)

for n in KLASSEN:
    liste = [m for m in P if n in klassen_von(m)]
    faecher = [f for f, _, _ in FAECHER if any(m['fach'] == f for m in liste) and f != 'Saison & Feste'][:6]
    stufe = 'Grundschule' if n <= 4 else ('Sekundarstufe I' if n <= 10 else 'Oberstufe')
    intro = (f'Arbeitsblätter und Unterrichtsmaterial für Klasse {n} ({stufe}): {", ".join(faecher[:-1])} und {faecher[-1]}. '
             f'Sofort als PDF herunterladen, ausdrucken und einsetzen.')
    landing(klasse_url(n)[1:], f'Klasse {n}', f'Arbeitsblätter &amp; Unterrichtsmaterial Klasse {n}', E(intro), liste,
            [('Materialien', '/materialien.html')] + [(name, f'/klasse/{slug}.html') for k, slug, name, _ in STUFEN if name == stufe], intro)

THEMA_TEXT = {
    'weihnachten': 'Unterrichtsmaterial für Advent und Weihnachten: Rätsel, Spiele, Ausmalbilder, Bastelideen, Wissensblätter und große Weihnachtspakete für die Grundschule und Klasse 5 bis 8.',
    'silvester': 'Material zu Silvester und Neujahr: Bräuche weltweit, Glücksbringer, Jahresrückblick, Neujahrsziele, Ausmalbilder und Bastelvorlagen für Grundschule und Sekundarstufe.',
    'winter': 'Wintermaterial für den Unterricht: Suchsel, Logicals, Labyrinthe, Ausmalbilder und Bastelideen rund um Schnee, Kälte und Wintertiere.',
    'fasching': 'Fasching und Karneval im Unterricht: Rätsel, Spiele, Bastelideen und Wissensblätter zu Verkleiden, Bräuchen und Umzügen – direkt einsetzbar in der Faschingszeit.',
    'herbst': 'Herbst und Halloween im Unterricht: Quiz, Kreuzworträtsel und Ausmalbilder zu Herbsttieren und Herbstzeit für die Grundschule.',
    'ostern': 'Material für Frühling und Ostern: Suchsel in drei Niveaus und Ideen für die Zeit nach den Osterferien.',
    'muttertag': 'Muttertag und Vatertag in der Grundschule: Bastelvorlagen, Steckbriefe, Ausmalbilder und kleine Geschenke zum Selbermachen.',
    'sommer': 'Material zum Schuljahresende und für die Sommerferien: Ferienpass, Buddy Book und Ausmalbilder.',
    'schulstart': 'Für den Schulstart und das Kennenlernen: Steckbriefe, Kennenlernspiele, Klassenregeln und Geburtstagskalender für die Klasse.',
    'tiere': 'Unterrichtsmaterial zu Tieren: Insekten, Waldtiere und Tiere der Welt mit Steckbriefen, Körperbau, Rätseln und Spielen – vor allem für die Grundschule.',
    'natur': 'Natur und Jahreszeiten im Unterricht: Waldtiere, Pflanzen, Jahreszeiten und Rätsel, die durchs ganze Jahr begleiten.',
    'welt': 'Länder und Kulturen entdecken: Feste weltweit, Weltreisen zu Silvester und zum Frühlingsfest, Europa, Ägypten, Griechenland und Migration.',
    'medien': 'Medienbildung für Klasse 7 bis 10: Werbung, Influencer, Social Media, Fake News, Gaming und Schönheitsideale kritisch verstehen.',
    'geld': 'Geld und Alltag für Jugendliche: Taschengeld, Sparen, Einkaufen, Versicherungen, erste eigene Wohnung und Volljährigkeit – praxisnah für Klasse 5 bis 10.',
    'maerchen': 'Märchen in der Grundschule: Lapbook zu Merkmalen und Figuren und Rätsel zu den Grimm-Märchen.',
    'vertretung': 'Für Vertretungsstunden: Notfallmappen mit fertigen Stunden und Rätselpakete, die ohne Vorbereitung funktionieren.',
}
def _lk(m):
    return f'<a href="/material/{m["id"]}"><b>{E(m["titel"])}</b></a>'


THEMA_EXTRA = {
    'silvester': f'''<section class="sec"><div class="wrap desc"><h2>Welche Silvester-Weltreise passt zu meiner Klasse?</h2>
<p>{_lk(BY['2603964'])} (Klasse 5/6): Die Klasse reist nach Madrid, Edinburgh, Tokio und Rio und vergleicht Bräuche. Einfache Sprache, gelöste Beispiele und Satzanfänge helfen beim Einstieg.</p>
<p>{_lk(BY['2604136'])} (Klasse 7/8): Die Klasse plant eine Silvestersendung, prüft Quellen und rechnet Ortszeiten mit UTC. Das passt zu Klassen, die schon selbstständig mit Texten und Quellen arbeiten.</p>
<p>Mehr Ideen für die letzten Schultage findest du im <a href="/ratgeber/silvester.html">Ratgeber: Silvester im Unterricht</a>. Das Frühlingsfest in China behandelt der <a href="/ratgeber/fruehlingsfest.html">Ratgeber zum Chinesischen Neujahr</a>.</p></div></section>
''',
    'vertretung': '''<section class="sec"><div class="wrap desc"><p>Tipps, wie die Vertretungsstunde ruhig bleibt: <a href="/ratgeber/vertretungsstunde.html">Ratgeber: Vertretungsstunde ohne Vorbereitung</a>.</p></div></section>
''',
    'winter': '''<section class="sec"><div class="wrap desc"><p>Ideen für Januar und Februar nach Klassenstufe: <a href="/ratgeber/winter.html">Ratgeber: Winter im Unterricht</a>.</p></div></section>
''',
    'muttertag': '''<section class="sec"><div class="wrap desc"><p>Tipps für den Muttertag, auch für Kinder in anderen Familienformen: <a href="/ratgeber/muttertag.html">Ratgeber: Muttertag in der Grundschule</a>.</p></div></section>
''',
    'ostern': '''<section class="sec"><div class="wrap desc"><p>Ideen für die Zeit vor und nach den Osterferien: <a href="/ratgeber/ostern.html">Ratgeber: Ostern im Unterricht</a>.</p></div></section>
''',
}
for k, n in THEMEN_AKTIV:
    liste = [m for m in P if k in m['themen']]
    intro = THEMA_TEXT.get(k, f'Unterrichtsmaterial zum Thema {n} als PDF.')
    landing(thema_url(k)[1:], n, f'{E(n)}: Unterrichtsmaterial &amp; Ideen', E(intro), liste,
            [('Materialien', '/materialien.html')], intro, filter_link=f'/materialien.html?thema={k}', bild=THEMA_LAMPI.get(k, 'zeigt.webp'),
            extra=THEMA_EXTRA.get(k, ''))

landing('sparpakete.html', 'Sparpakete', 'Sparpakete: ganze Reihen günstiger',
        'Alle Module einer Reihe zusammen – günstiger als einzeln. Für Verbraucherbildung, Ernährung, Sport, Sachunterricht, Klassenleben und die Weihnachtszeit.',
        [m for m in P if m['art'] == 'Sparpaket'], [('Materialien', '/materialien.html')],
        'Sparpakete mit Unterrichtsmaterial als PDF: ganze Reihen zu Verbraucherbildung, Ernährung, Sport, Sachunterricht und Weihnachten – günstiger als einzeln.',
        aktiv='Sparpakete', filter_link='/materialien.html?art=Sparpaket')

# ---------------- Ratgeberseiten (saisonale Ideen mit Links auf passende Materialien) ----------------
RATGEBER = {
    'nach-den-ferien': dict(
        titel='Nach den Ferien wieder ankommen: Den Wiedereinstieg gestalten',
        desc='Sanfter Start nach den Ferien: Ankommensrunde, Regeln neu üben und kleine Ziele. Konkrete Abläufe für Klasse 1 bis 10.',
        intro='Nach den Ferien ist vieles wieder neu: früh aufstehen, lange sitzen, sich in der Gruppe zurechtfinden. Wer den ersten Tagen etwas Zeit gibt, muss später weniger nachholen. Diese Abläufe funktionieren mit kleinen Anpassungen in jedem Alter.',
        abschnitte=[
            ('Die erste Stunde: ankommen statt aufholen', ['Schreibt den Ablauf des Tages an die Tafel, bevor die Klasse hereinkommt. Wer weiß, was passiert, wird schneller ruhig.', 'Plant zehn Minuten freies Ankommen mit einer leisen Aufgabe ein, etwa ein Rätsel oder drei Sätze über einen Moment aus den Ferien.']),
            ('Erzählen ohne Vergleichen', ['Nicht alle waren verreist oder hatten schöne Tage. Fragt deshalb nicht nach dem Urlaub, sondern zum Beispiel: Was hast du gern gemacht? Worauf freust du dich jetzt?', 'Jedes Kind darf passen. Ein Satz wie „Du kannst auch nur zuhören“ nimmt den Druck raus. Ältere Klassen schreiben ihre Antwort lieber auf eine Karte.']),
            ('Regeln wieder üben, nicht nur ansagen', ['Sucht euch zwei oder drei Abläufe aus, die zuerst sitzen sollen, zum Beispiel Stundenbeginn, Material holen und Leisezeichen.', 'Macht jeden Ablauf einmal gemeinsam vor und wiederholt ihn in der ersten Woche täglich. Lobt konkret: „Der Stuhlkreis stand in einer Minute.“']),
            ('Kleine Ziele für die nächsten Wochen', ['Jeder notiert ein Ziel, das man beobachten kann: „Ich packe meine Tasche am Abend“ ist besser als „Ich strenge mich mehr an“.', 'Legt fest, wann ihr wieder darauf schaut, etwa nach drei Wochen. Ohne diesen Termin ist das Ziel schnell vergessen.']),
            ('Auf die Stillen achten', ['Beobachtet in den ersten Tagen, wer allein bleibt, sehr müde wirkt oder anders reagiert als sonst. Ein kurzes Gespräch nebenbei reicht oft als Anfang.', 'Wenn euch etwas länger Sorgen macht, holt euch Unterstützung, zum Beispiel bei der Schulsozialarbeit.']),
        ],
        ids=['2437447', '2603011'],
        mehr=('/gratis.html', 'Alle Gratis-Materialien')),
    'winter-stimmung': dict(
        titel='Der Schulalltag im Winter: Stimmung und Konzentration',
        desc='Müde Klasse im Winter? Licht, Luft, Bewegungspausen und ruhige Rituale, die Stimmung und Konzentration im Unterricht stützen.',
        intro='Dunkle Morgen, Heizungsluft und Pausen im Gebäude: Im Winter lässt die Aufmerksamkeit oft früher nach. Daran ist niemand schuld, und mit ein paar festen Gewohnheiten wird der Tag deutlich leichter.',
        abschnitte=[
            ('Licht und Luft zuerst', ['Vorhänge auf, Plakate von den oberen Fensterscheiben nehmen und in der ersten Stunde alle Lampen einschalten.', 'Stoßlüften nach festem Plan: alle 20 Minuten einige Minuten die Fenster ganz öffnen. Ein Lüftungsdienst erinnert daran.']),
            ('Bewegung einplanen, bevor es unruhig wird', ['Setzt die Pause fest in die Stunde, zum Beispiel nach der ersten Arbeitsphase. Zwei Minuten genügen.', 'Ideen: Fensterplätze tauschen mit Türplätzen, Rechenaufgabe an der gegenüberliegenden Wand lösen oder Antworten durch Aufstehen und Hinsetzen geben. Ältere Klassen machen ein Laufdiktat oder ein Stationengespräch.']),
            ('Ein ruhiger Anfang und ein klarer Schluss', ['Beginnt jeden Tag gleich: ein leises Signal, ein Blick auf den Plan, eine kurze Aufgabe zum Reinkommen.', 'Beendet die letzte Stunde mit einer Frage, die man in einem Satz beantworten kann: Was ist heute gut gelungen?']),
            ('Schwierige Aufgaben in die wachen Stunden', ['Beobachtet eine Woche lang, wann eure Klasse am aufmerksamsten ist, und legt Neues möglichst dorthin.', 'In müden Stunden passen Üben, Partnerarbeit, Vorlesen oder ein Rätsel besser als eine lange Erklärung.']),
            ('Für euch selbst', ['Kürzt an zähen Tagen ohne schlechtes Gewissen: Eine Aufgabe weniger, dafür in Ruhe besprochen.', 'Geht in einer Pause pro Tag kurz ans Tageslicht, wenn die Aufsicht es zulässt, und trinkt etwas, bevor ihr weitermacht.']),
        ],
        ids=['2554938', '2438000'],
        mehr=('/materialien.html', 'Alle Materialien')),
    'silvester': dict(
        titel='Silvester im Unterricht: Ideen für die letzten Schultage',
        desc='Silvester im Unterricht: Jahresrückblick, Bräuche der Welt, Wünsche und Vorsätze. Konkrete Abläufe für die letzten Schultage und den Start im Januar.',
        intro='Vor und nach den Weihnachtsferien ist die Konzentration wackelig. Der Jahreswechsel ist ein Thema, bei dem alle mitreden können. Diese Ideen kommen mit Papier und Stiften aus und passen auch in den Januar.',
        abschnitte=[
            ('Jahresrückblick in drei Fragen', ['Jedes Kind beantwortet auf einem Zettel: Was habe ich gelernt? Was war schön? Was war schwer? Erst allein, dann zu zweit, zum Schluss freiwillig in der Runde.', 'Niemand muss vorlesen. Wer nicht schreiben mag, darf zeichnen.']),
            ('Vorsätze, die man schafft', ['„Ich will besser werden“ lässt sich nicht prüfen. Hilf den Kindern, klein und konkret zu formulieren: „Ich lese jeden Abend zehn Minuten.“', 'Ein gutes Muster: Was mache ich, wann mache ich es, woran merke ich, dass es klappt. Nach vier Wochen kurz nachschauen.']),
            ('Bräuche in aller Welt vergleichen', ['Zwölf Trauben in Spanien, 108 Glockenschläge in Japan, in China ein ganz anderer Termin: Feste sehen überall anders aus.', 'Lass zuerst raten, wo das neue Jahr zuerst beginnt, und prüft dann mit Zeitzonenkarte nach. Vorsicht bei „alle Menschen dort“: Besser sagen „viele Menschen“ oder „in manchen Familien“.']),
            ('Zeitkapsel', ['Die Kinder schreiben an ihr zukünftiges Ich: ein Wunsch, ein Lieblingsding, eine Frage. Alles kommt in einen Umschlag, die Lehrkraft hebt ihn auf.', 'Legt gleich den Öffnungstag im Kalender fest, zum Beispiel den letzten Tag vor den Sommerferien. Sonst gerät die Kapsel in Vergessenheit.']),
            ('Feuerwerk und Lärm ansprechen', ['Manche Kinder freuen sich, andere haben Angst, und nicht alle dürfen mitfeiern. Fragt offen, wer was mag, ohne zu bewerten.', 'Klärt kurz die Sicherheit: Feuerwerk ist Sache der Erwachsenen, Blindgänger bleiben liegen.']),
        ],
        ids=['2563316', '2602987', '2603052', '2442083', '2603964', '2604136', '2489934', '2490669', '2599371'],
        mehr=('/thema/silvester.html', 'Alle Materialien zu Silvester & Neujahr')),
    'fruehlingsfest': dict(
        titel='Chinesisches Neujahr im Unterricht: Ideen für Klasse 5 bis 8',
        desc='Chinesisches Neujahr im Unterricht: Mondkalender, Bräuche, Reisewelle und faires Sprechen über andere. Konkrete Stundenideen für Klasse 5 bis 8.',
        intro='Das Frühlingsfest, bei uns meist Chinesisches Neujahr genannt, fällt 2027 auf den 6. Februar. Es verbindet Erdkunde, Mathematik und Sprache und zeigt, wie man über Feste anderer spricht, ohne alle in einen Topf zu werfen.',
        abschnitte=[
            ('Einstieg mit dem Kalender', ['Schreib drei Daten des Festes aus verschiedenen Jahren an die Tafel und lass vermuten, warum es wandert.', 'Die Erklärung: Das Fest richtet sich nach dem Mondkalender mit eingeschobenen Monaten und liegt deshalb jedes Jahr zwischen Ende Januar und Mitte Februar.']),
            ('Bräuche als Stationen', ['Vier Stationen mit je einem kurzen Text: Essen am Vorabend, rote Umschläge, Laternenfest, Tierzeichen. Jede Gruppe stellt ihre Station in zwei Minuten vor.', 'Gebt jeder Station dieselbe Leitfrage: Was ähnelt einem Fest, das du kennst, und was ist anders?']),
            ('Zahlen kritisch lesen', ['Zur Reisewelle rund um das Fest kursieren riesige Zahlen. Lasst die Klasse prüfen: Werden Fahrten oder Personen gezählt? Wer hat gezählt, und wann?', 'Zeigt ein Diagramm einmal mit und einmal ohne Nullpunkt und vergleicht die Wirkung.']),
            ('Genau formulieren', ['Statt „Die Chinesen feiern so“ sagt die Klasse, wer wo wie feiert. Das Fest wird auch in Hongkong, in Südostasien und in chinesischen Gemeinden weltweit begangen, und Familien machen es unterschiedlich.', 'Satzanfänge helfen: „Viele Familien …“, „In … ist es üblich …“, „Manche feiern …“.']),
            ('Kinder mit eigenem Bezug', ['Vielleicht kennt jemand das Fest aus der eigenen Familie. Frag vorher unter vier Augen, ob das Kind erzählen möchte. Niemand soll zum Experten für ein ganzes Land gemacht werden.']),
        ],
        ids=['2604178', '2604199', '2437573', '2442036'],
        mehr=('/thema/silvester.html', 'Alle Materialien zu Silvester & Neujahr')),
    'ostern': dict(
        titel='Ostern im Unterricht: Ideen für die Grundschule',
        desc='Ostern im Unterricht der Grundschule: Bräuche besprechen, Frühling beobachten, sanft nach den Ferien starten. Ideen ohne lange Vorbereitung.',
        intro='Ostersonntag ist 2027 am 28. März. Die Wochen davor und die ersten Tage danach eignen sich für kurze Aufgaben, die draußen und drinnen funktionieren und bei denen alle Kinder mitmachen können.',
        abschnitte=[
            ('Frühling beobachten', ['Geht mit der Klasse zehn Minuten raus. Jedes Kind sucht drei Zeichen für Frühling: eine Knospe, ein Geräusch, einen Geruch.', 'Wiederholt das nach zwei Wochen am selben Ort und vergleicht. So wird aus dem Spaziergang eine Forscheraufgabe.']),
            ('Offen über Bräuche sprechen', ['Nicht alle Kinder feiern Ostern. Frag deshalb: „Was machst du in den freien Tagen?“', 'Sammelt an der Tafel, was genannt wird, und lasst andere Frühlingsfeste ebenso stehen.']),
            ('Kresse säen', ['Kresse keimt in wenigen Tagen auf feuchter Watte. Die Kinder notieren täglich, was sie sehen.', 'Stellt eine zweite Schale ohne Licht daneben. Dann haben sie einen echten Vergleich.']),
            ('Schreiben mit Osterwörtern', ['Zehn Frühlings- oder Osterwörter an die Tafel, daraus entstehen Sätze oder eine kurze Geschichte. Wer schnell ist, verwendet alle zehn.']),
            ('Sanfter Start nach den Ferien', ['Beginnt mit einer Erzählrunde in Zweiergruppen und einem Bewegungsspiel, dann erst mit neuem Stoff.', 'Wiederholt zuerst etwas Bekanntes. Das gibt Sicherheit.']),
        ],
        ids=['1926532', '1940860', '1954502'],
        mehr=('/thema/ostern.html', 'Alle Materialien zu Frühling & Ostern')),
    'vertretungsstunde': dict(
        titel='Vertretungsstunde ohne Vorbereitung: So bleibt sie ruhig',
        desc='Vertretungsstunde ohne Vorbereitung: erste fünf Minuten, klare Aufgaben, ruhiger Schluss und ein Ordner, der wirklich hilft.',
        intro='Fünf Minuten vor Stundenbeginn erfährst du von der Vertretung, die Klasse kennst du kaum. Mit ein paar festen Schritten läuft die Stunde trotzdem ruhig, auch fachfremd.',
        abschnitte=[
            ('Die ersten fünf Minuten', ['Stell dich kurz vor, schreib deinen Namen an die Tafel und sag, was heute passiert: eine Aufgabe, eine Pause, ein Abschluss.', 'Nenne eine einzige Regel, die dir wichtig ist. Lange Regellisten laden zur Diskussion ein.']),
            ('Namen nutzen', ['Lass Namensschilder falten oder nimm den Sitzplan. Wer angesprochen wird, hört anders zu.']),
            ('Ein Ablauf in drei Teilen', ['Ruhige Einzelarbeit mit Lösungsblatt, dann Vergleich zu zweit, zum Schluss ein kurzes Spiel oder Rätsel.', 'Gib für jede Phase eine sichtbare Zeit an, zum Beispiel als Uhrzeit an der Tafel.']),
            ('Wenn es unruhig wird', ['Sprich leise und einzeln statt laut vor allen. Geh zum Platz und gib eine Wahl: „Du kannst hier oder dort weiterarbeiten.“', 'Notiere Vorfälle knapp für die Klassenleitung und lobe am Ende konkret, was gut lief.']),
            ('Der Vertretungsordner', ['Lege pro Klassenstufe ein paar Aufgaben mit Lösungen ab, dazu Sitzplan, Regeln und wichtige Hinweise zur Klasse.', 'Sag dem Kollegium, wo der Ordner steht, und füll ihn nach jeder Nutzung wieder auf.']),
        ],
        ids=['2443125', '2443144', '2443151', '2443160', '2443163', '2680198', '2681700', '2438004', '2433934'],
        mehr=('/thema/vertretung.html', 'Alle Materialien für Vertretungsstunden')),
    'winter': dict(
        titel='Winter im Unterricht: Ideen für Januar und Februar',
        desc='Winter im Unterricht: Eis und Schnee erforschen, Tiere beobachten, Bewegung trotz grauer Tage. Ideen für Klasse 1 bis 10.',
        intro='Nach den Weihnachtsferien ist der Winter lang und die Konzentration schwankt. Gut sind dann kurze Versuche, Beobachtungen und viel Bewegung. Die Ideen lassen sich nach Alter anpassen.',
        abschnitte=[
            ('Eis-Versuche für die Kleinen', ['Zwei Gläser mit Eiswürfeln, eines mit Salz bestreut: Welches schmilzt schneller? Erst vermuten, dann beobachten, dann malen.', 'Ein Versuch pro Stunde reicht. Das Vermuten ist der wichtigste Teil.']),
            ('Tiere im Winter', ['Winterschlaf, Winterruhe, Winterstarre: Die Kinder ordnen Tiere zu und erklären den Unterschied in eigenen Worten.', 'Richtet, wenn es erlaubt ist, eine Futterstelle am Fenster ein und führt eine Strichliste der Vogelarten.']),
            ('Schnee und Temperatur messen', ['Ab Klasse 3 messt ihr eine Woche lang zur selben Uhrzeit die Temperatur und zeichnet ein Diagramm.', 'Ältere Klassen vergleichen mit Daten aus einer anderen Stadt und fragen, warum es Unterschiede gibt.']),
            ('Bewegung gegen das Grau', ['Zwei Minuten aktive Pause nach 20 Minuten Arbeit, Fenster auf, Stoßlüften. Das hilft mehr als noch eine Ermahnung.']),
            ('Ruhige Stunden zum Knobeln', ['Logicals, Suchsel oder ein Gruppenrätsel eignen sich nach Klassenarbeiten und in der letzten Stunde.', 'Lasst Gruppen selbst ein Rätsel erfinden und tauschen. Das fordert mehr als Ausfüllen.']),
        ],
        ids=['2554938', '2572046', '2531500', '2548861', '2572034', '2485961', '2492976', '2492991', '2602991', '2531495', '2559806', '2559807', '2560038', '2610477', '2437987', '2438000', '2546537'],
        mehr=('/thema/winter.html', 'Alle Materialien zum Winter')),
    'muttertag': dict(
        titel='Muttertag in der Grundschule: Basteln, Schreiben, offen für alle',
        desc='Muttertag in der Grundschule: persönliche Geschenke ohne Stress und so gestaltet, dass jedes Kind mitmachen kann.',
        intro='Muttertag ist 2027 am 9. Mai. Ein Geschenk wirkt, wenn es persönlich ist, nicht wenn es perfekt aussieht. Und jedes Kind soll jemanden haben, dem es etwas schenken kann.',
        abschnitte=[
            ('Offen ankündigen', ['Sag von Anfang an: Wir basteln für eine Person, die uns wichtig ist. Das kann eine Mama sein, ein Papa, eine Oma, eine Pflegemutter oder jemand anderes.', 'So muss sich kein Kind erklären. Sprich vorher mit Familien, bei denen der Tag schwer sein könnte.']),
            ('Persönlich statt perfekt', ['Lass die Kinder drei Sätze beenden: „Du kannst gut …“, „Ich mag, wenn du …“, „Mit dir will ich …“.', 'Diese Sätze sind oft das Schönste am Geschenk. Korrigiere nur behutsam.']),
            ('Zeit und Material planen', ['Zwei kurze Stunden sind besser als eine lange. In der ersten schreiben und entwerfen, in der zweiten schneiden und kleben.', 'Bereite pro Tisch eine Materialkiste vor und eine Beispielarbeit zum Anschauen, nicht zum Kopieren.']),
            ('Stationen für einen Projektvormittag', ['Schreibstation, Faltstation, Malstation und eine Ruheecke. Die Kinder wechseln im Takt von 15 Minuten.', 'Schreibt die Reihenfolge an die Tafel, dann fragt niemand zehnmal nach.']),
        ],
        ids=['1978821', '1979920', '1971059', '1974790', '1991509'],
        mehr=('/thema/muttertag.html', 'Alle Materialien zu Muttertag und Vatertag')),
    'klassendienste': dict(
        titel='Klassendienste einführen: Ämter, die wirklich laufen',
        desc='Klassendienste einführen: wenige klare Ämter, fairer Wechsel, sichtbarer Plan und eine kurze Rückmeldung am Freitag.',
        intro='Tafel, Lüften, Material: Klassendienste nehmen dir Kleinigkeiten ab und geben Kindern Verantwortung. Damit sie nicht nach zwei Wochen einschlafen, braucht es wenige Dienste und einen festen Rhythmus.',
        abschnitte=[
            ('Wenige Dienste, die gebraucht werden', ['Sammelt, was im Alltag wirklich anfällt. Jeder Dienst bekommt einen Satz: was, wann, wo.', 'Ein Dienst, den niemand braucht, wird vergessen. Streich ihn.']),
            ('Vormachen und üben', ['Zeig jeden Dienst einmal: So wischt man die Tafel, so lüftet man. Das kostet zehn Minuten und spart Wochen an Nachfragen.']),
            ('Fair verteilen', ['Zwei Kinder pro Dienst helfen, wenn jemand fehlt. Jede Woche rückt der Plan eine Stelle weiter.', 'Ältere Klassen dürfen sich auf ein Amt bewerben und kurz begründen, warum.']),
            ('Sichtbar machen', ['Plan auf Augenhöhe, Namensklammern zum Umstecken. Wer nachsehen kann, muss nicht fragen.']),
            ('Rückmeldung am Freitag', ['Zwei Minuten: Was hat geklappt, wo hakt es? Danke sagen nicht vergessen.', 'Wenn etwas nicht klappt, frag nach dem Grund, statt nur zu ermahnen. Oft ist die Aufgabe unklar.']),
        ],
        ids=['2446006'],
        mehr=('/fuer-klassenlehrkraefte.html', 'Alle Materialien für Klassenlehrkräfte')),
    'routinen': dict(
        titel='Routinen im Unterricht: Weniger ansagen, mehr lernen',
        desc='Routinen einführen: Stundenbeginn, Ruhesignal, Lautstärke und Stundenende. Konkrete Schritte, wie sie wirklich sitzen.',
        intro='Wenn die Klasse weiß, wie eine Stunde beginnt, wie es leise wird und wie sie endet, erklärst du weniger. Führe eine Routine nach der anderen ein, die nächste erst, wenn die vorige sitzt.',
        abschnitte=[
            ('Ankommen und anfangen', ['Eine Startaufgabe liegt schon bereit: drei Wiederholungsfragen, ein Rätsel oder ein Satz zum Thema.', 'Währenddessen begrüßt du, sammelst Unterschriften ein und klärst Kleinigkeiten.']),
            ('Ein Ruhesignal', ['Wähle ein einziges Signal, etwa die gehobene Hand, und vereinbart, was dann alle tun: Stift weg, Blick nach vorn.', 'Übt es zu Beginn ein paarmal spielerisch und lobt, wenn es schnell geht.']),
            ('Lautstärke zeigen', ['Eine Skala von 0 (still) bis 3 (Gruppengespräch) vor jeder Arbeitsphase spart Nachfragen.']),
            ('Stundenende', ['Zwei Minuten: aufräumen, ein Satz zum Gelernten, verabschieden.', 'Plane das fest ein, sonst geht es im Zusammenpacken unter.']),
            ('Dranbleiben', ['Nach den Ferien oder bei neuen Kindern übt ihr die Routinen kurz neu. Wenn eine nicht klappt, vereinfache sie.']),
        ],
        ids=['2446006', '2443125', '2443144'],
        mehr=('/fuer-klassenlehrkraefte.html', 'Alle Materialien für Klassenlehrkräfte')),
    'geburtstagskiste': dict(
        titel='Geburtstagskiste in der Grundschule: Feiern ohne Stress',
        desc='Geburtstagskiste für die Grundschule: Inhalt, kurzes Ritual, Feiern in den Ferien und was tun, wenn jemand nicht feiert.',
        intro='Jedes Kind möchte an seinem Geburtstag gesehen werden. Eine Kiste, in der alles bereitliegt, sorgt dafür, dass das auch an vollen Tagen klappt. Einmal packen, das ganze Jahr nutzen.',
        abschnitte=[
            ('Was in die Kiste kommt', ['Krone oder Anhänger, LED-Kerze, vorbereitete Karten, die Liste aller Geburtstage und eine Wahlkarte: Spiel, Lied oder Geschichte.']),
            ('Ein Ritual, das gleich bleibt', ['Stuhlkreis, Glückwunsch, das Geburtstagskind wählt. Zehn Minuten reichen.', 'Die Gleichheit ist wichtig: Niemand bekommt mehr Aufwand als andere.']),
            ('Nette Sätze', ['Drei Kinder sagen je einen Satz: „Ich finde gut, dass du …“. Die Lehrkraft schreibt mit, das Kind nimmt den Zettel mit.', 'Übt vorher, was ein nettes, ehrliches Kompliment ist.']),
            ('Ferien, Allergien, keine Feier', ['Feriengeburtstage holt ihr an einem festen Tag nach. Manche Familien feiern nicht: Frag vorher und biete einen eigenen Ehrentag an.', 'Klärt mit den Eltern, ob Essen mitgebracht werden darf, und denkt an Unverträglichkeiten.']),
            ('Kalender an der Wand', ['Ein gut sichtbarer Kalender zeigt, wer wann dran ist. Die Kinder dürfen mitgestalten und vorausschauen.']),
        ],
        ids=['2440153', '2018260', '2037029', '2440159', '2026438'],
        mehr=('/fach/klassenleben.html', 'Alle Materialien zum Klassenleben')),
}

RATGEBER_BILDER = {}  # Material nur dezent am Seitenende
RATGEBER_CSS = ('<style>.rg-wrap{max-width:1040px}'
    '.rg-inhalt{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 26px}.rg-inhalt a{display:inline-block;font-weight:700;font-size:14px;padding:6px 13px;border:2px solid #232733;border-radius:999px;background:#fff;color:#232733;text-decoration:none}.rg-inhalt a:hover{background:#FFE9C7}'
    '.rg-sec{display:flex;gap:30px;align-items:center;margin:0 0 24px;padding:26px 28px;border:2px solid #232733;border-radius:22px;box-shadow:5px 5px 0 #232733;scroll-margin-top:90px}'
    '.rg-sec.c0{background:#FFF0D2}.rg-sec.c1{background:#DDF1EC}.rg-sec.c2{background:#FADDE8}.rg-sec.c3{background:#E3E8FB}'
    '.rg-txt{flex:1 1 300px;min-width:0}.rg-txt h2{font-size:27px;line-height:1.15;margin:0 0 12px;hyphens:manual}'
    '.rg-txt p{font-size:17px;line-height:1.65;margin:0 0 10px}'
    '.rg-nr{display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;border-radius:50%;background:#232733;color:#fff;font-family:"Titan One",sans-serif;font-size:18px;margin:0 0 10px}'
    '.rg-bilder{display:flex;gap:16px;flex:0 0 auto}'
    '.rg-bilder a{display:block;width:150px;text-align:center;font-size:13px;line-height:1.3;font-weight:600;color:#232733;text-decoration:none}'
    '.rg-bilder img{display:block;width:150px;height:auto;border:2px solid #232733;border-radius:12px;background:#fff;margin-bottom:8px;box-shadow:3px 3px 0 rgba(35,39,51,.25);transition:transform .15s}'
    '.rg-bilder a:nth-child(odd) img{transform:rotate(-1.5deg)}.rg-bilder a:nth-child(even) img{transform:rotate(1.5deg)}.rg-bilder a:hover img{transform:translateY(-4px) rotate(0)}'
    '.rg-bilder span{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}'
    '.rg-foto{display:block;width:100%;max-width:520px;height:auto;margin:14px 0 4px;border:2px solid #232733;border-radius:14px;box-shadow:3px 3px 0 rgba(35,39,51,.25)}'
    '.rg-foto-lampi{display:block;width:150px;height:auto;margin:10px 0 0}'
    '.rg-lampi{flex:0 0 auto;width:110px;height:auto}@media(max-width:860px){.rg-lampi{display:none}}'
    '@media(max-width:860px){.rg-sec{flex-direction:column;align-items:stretch;gap:16px;padding:20px 18px;box-shadow:4px 4px 0 #232733}.rg-txt{flex:0 0 auto}.rg-txt h2{font-size:23px}'
    '.rg-bilder{gap:10px;justify-content:center}.rg-bilder a{flex:1 1 0;min-width:0;max-width:none;width:auto;font-size:12px}.rg-bilder a:only-child{flex:0 1 72%;font-size:14px}.rg-bilder a:first-child:nth-last-child(2),.rg-bilder a:last-child:nth-child(2){flex:0 1 46%}.rg-bilder img{width:100%}}@media(min-width:861px){.rg-bilder a:only-child,.rg-bilder a:only-child img{width:210px}}'
    '.rg-liste{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:26px}'
    '.rg-karte{display:flex;flex-direction:column;background:#fff;border:2px solid #232733;border-radius:20px;overflow:hidden;text-decoration:none;color:inherit;box-shadow:5px 5px 0 #232733;transition:transform .15s}.rg-karte:hover{transform:translateY(-4px)}'
    '.rk-bild{position:relative;container-type:inline-size;aspect-ratio:100/58;display:flex;justify-content:center;align-items:flex-end;padding:0 8px;border-bottom:2px solid #232733;overflow:hidden}'
    '.rk-bild>img{width:32cqw;height:auto;border:2px solid #232733;border-radius:10px;background:#fff;margin:0 -6px -34px;box-shadow:3px 3px 0 rgba(35,39,51,.25)}'
    '.rk-bild .rk-c0{transform:rotate(-6deg) translateY(-6px)}.rk-bild .rk-c1{transform:translateY(-22px);z-index:2;width:38cqw}.rk-bild .rk-c2{transform:rotate(6deg) translateY(-6px)}'
    '.rk-bild.rk-hero{padding:0;display:block}.rk-bild.rk-hero>img{width:100%;height:100%;object-fit:cover;border:0;border-radius:0;box-shadow:none;margin:0;transform:none}'
    '.rg-hero{display:block;width:100%;height:auto;aspect-ratio:100/58;object-fit:cover;border:2px solid #232733;border-radius:22px;box-shadow:5px 5px 0 #232733;margin:0 0 28px}'
    '.rk-bild>.rk-lampi{position:absolute;right:8px;top:8px;width:78px;border:0;border-radius:0;background:none;box-shadow:none;margin:0;transform:none}'
    '.rk-txt{display:flex;flex-direction:column;gap:10px;padding:18px 20px 22px;flex:1}.rk-txt h2{font-size:21px;line-height:1.2;margin:0}.rk-txt p{margin:0;font-size:15.5px;line-height:1.55}.rk-txt .btn{align-self:flex-start;margin-top:auto}</style>')
RATGEBER_FOTO = {('winter', 1): ('ratgeber-schneeflocke.jpg', 'Gefaltete Papierschneeflocke am Fenster', 'rg-foto'),
                 ('muttertag', 0): ('lampi/bastelt.webp', 'Lampi schneidet einen Stern aus Papier', 'rg-foto-lampi')}
RATGEBER_LAMPI = {'nach-den-ferien': 'winkt.webp', 'winter-stimmung': 'lampi/winter.webp', 'klassendienste': 'daumen.webp', 'routinen': 'zeigt.webp', 'geburtstagskiste': 'winkt.webp', 'winter': 'lampi/winter.webp', 'silvester': 'lampi/silvester.webp', 'vertretungsstunde': 'liest.webp', 'muttertag': 'daumen.webp', 'ostern': 'winkt.webp', 'fruehlingsfest': 'winkt.webp'}
def _rg_hero(k):
    for _e in ('jpg', 'webp', 'png'):
        if os.path.exists(os.path.join(OUT, 'assets', 'img', 'ratgeber', f'{k}.{_e}')): return f'/assets/img/ratgeber/{k}.{_e}'
    return None
RATGEBER_DATUM = '2026-12-16'
RATGEBER_AM = {'nach-den-ferien': '2026-12-26', 'winter-stimmung': '2026-12-26'}
RATGEBER_NEU = {'klassendienste', 'routinen', 'geburtstagskiste'}  # erschienen am 23.12.
for _slug, _r in RATGEBER.items():
    _pfad = f'ratgeber/{_slug}.html'
    _sb = RATGEBER_BILDER.get(_slug, [])
    def _bilder(n):
        ids = _sb[n] if n < len(_sb) else []
        if not ids:
            if n % 2 or (_slug, n) in RATGEBER_FOTO: return ''
            _po = ['daumen', 'zeigt', 'winkt', 'liest'][n // 2 % 4]
            return f'<img class="rg-lampi" src="/assets/img/{_po}.webp" alt="" width="110" loading="lazy">'
        return '<div class="rg-bilder">' + ''.join(f'<a href="/material/{BY[i]["id"]}.html"><img src="{BY[i]["thumb"]}" alt="Deckblatt {E(BY[i]["titel"])}" width="150" loading="lazy"><span>{E(BY[i]["titel"])}</span></a>' for i in ids) + '</div>'
    def _foto(n):
        f = RATGEBER_FOTO.get((_slug, n))
        return f'<img class="{f[2]}" src="/assets/img/{f[0]}" alt="{E(f[1])}" loading="lazy">' if f else ''
    _inh = '<nav class="rg-inhalt" aria-label="Inhalt">' + ''.join(f'<a href="#abschnitt-{n+1}">{E(h)}</a>' for n, (h, ts) in enumerate(_r['abschnitte'])) + '</nav>' if len(_r['abschnitte']) > 2 else ''
    _abs = RATGEBER_CSS + _inh + ''.join(f'<div class="rg-sec c{n % 4}{" ohne" if n >= len(_sb) or not _sb[n] else ""}" id="abschnitt-{n+1}"><div class="rg-txt"><span class="rg-nr">{n+1}</span><h2>{E(h)}</h2>' + ''.join(f'<p>{E(t)}</p>' for t in ts) + _foto(n) + f'</div>{_bilder(n)}</div>' for n, (h, ts) in enumerate(_r['abschnitte']))
    _karten = ''.join(card(BY[i]) for i in _r['ids'][:4])
    _body = f"""<section class="page-head dots"><div class="wrap"><div class="txt">
<nav class="crumbs" aria-label="Brotkrumen"><a href="/">Start</a> › <a href="/ratgeber.html">Ratgeber</a> › <span>{E(_r['titel'])}</span></nav>
<h1>{E(_r['titel'])}</h1><p class="lead">{E(_r['intro'])}</p></div>
<img src="/assets/img/{RATGEBER_LAMPI.get(_slug, 'zeigt.webp')}" alt="" width="120"></div></section>
<section class="sec"><div class="wrap rg-wrap">{('<img class="rg-hero" src="' + _rg_hero(_slug) + '" alt="' + E(_r['titel']) + '" width="1280" height="720">') if _rg_hero(_slug) else ''}{_abs}</div></section>
<section class="sec"><div class="wrap"><h2>Falls du etwas Fertiges suchst</h2>
<div class="cards">{_karten}</div>
<p style="margin-top:22px"><a class="btn light" href="{_r['mehr'][0]}">{E(_r['mehr'][1])}</a></p></div></section>
<section class="sec"><div class="wrap">{nl_box()}</div></section>
{stoebern()}"""
    _ld = {'@context': 'https://schema.org', '@graph': [
        {'@type': 'Article', 'headline': _r['titel'], 'description': _r['desc'], 'inLanguage': 'de', 'datePublished': RATGEBER_AM.get(_slug, '2026-12-23' if _slug in RATGEBER_NEU else RATGEBER_DATUM),
         'url': adresse(_pfad), 'author': {'@type': 'Person', 'name': 'Lukas Jaskolka'}, 'publisher': {'@id': BASE + '/#org'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Start', 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Ratgeber', 'item': adresse('ratgeber.html')},
            {'@type': 'ListItem', 'position': 3, 'name': _r['titel'], 'item': adresse(_pfad)}]}]}
    assert len(_r['desc']) <= 160, _slug
    page(_pfad, _r['titel'], _r['desc'], _body, 'Ratgeber', daten=jsonld(_ld))

# Ratgeber-Übersicht (Reiter im Hauptmenü)
_reihe = ['nach-den-ferien', 'winter-stimmung', 'winter', 'klassendienste', 'routinen', 'geburtstagskiste', 'vertretungsstunde', 'fruehlingsfest', 'ostern', 'muttertag', 'silvester']
_FARBEN = ['#FFF0D2', '#DDF1EC', '#FADDE8', '#E3E8FB']
def _rg_karte(n, k):
    _r = RATGEBER[k]
    _h = _rg_hero(k)
    if _h:
        return (f'<a class="rg-karte" href="/ratgeber/{k}.html"><div class="rk-bild rk-hero"><img src="{_h}" alt="{E(_r["titel"])}" width="1280" height="720" loading="lazy"></div>'
                f'<div class="rk-txt"><h2>{E(_r["titel"])}</h2><p>{E(_r["desc"])}</p><span class="btn small">Ratgeber lesen</span></div></a>')
    _ids = [i for g in RATGEBER_BILDER.get(k, []) for i in g][:3] or _r['ids'][:3]
    _cov = ''.join(f'<img class="rk-c{j}" src="{BY[i]["thumb"]}" alt="Deckblatt {E(BY[i]["titel"])}" width="120" loading="lazy">' for j, i in enumerate(_ids))
    return (f'<a class="rg-karte" href="/ratgeber/{k}.html"><div class="rk-bild" style="background:{_FARBEN[n % 4]}">{_cov}'
            f'<img class="rk-lampi" src="/assets/img/{RATGEBER_LAMPI.get(k, "zeigt.webp")}" alt="" width="84" loading="lazy"></div>'
            f'<div class="rk-txt"><h2>{E(_r["titel"])}</h2><p>{E(_r["desc"])}</p><span class="btn small">Ratgeber lesen</span></div></a>')
_kart = ''.join(_rg_karte(n, k) for n, k in enumerate(_reihe))
_rb = f"""<section class="page-head dots"><div class="wrap"><div class="txt">
<nav class="crumbs" aria-label="Brotkrumen"><a href="/">Start</a> › <span>Ratgeber</span></nav>
<h1>Ratgeber für den Unterricht</h1><p class="lead">Ideen für die Jahreszeit, für den Klassenalltag, für Vertretungsstunden und für Feste, mit passendem Material zum Ausdrucken.</p></div>
<img src="/assets/img/liest.webp" alt="" width="120"></div></section>
<section class="sec"><div class="wrap">{RATGEBER_CSS}<div class="rg-liste">{_kart}</div></div></section>
<section class="sec"><div class="wrap">{nl_box()}</div></section>"""
page('ratgeber.html', 'Ratgeber: Ideen für den Unterricht', 'Ratgeber für Lehrkräfte: Ideen für Winter, Ostern, Muttertag und Silvester, Tipps für Vertretungsstunden und passendes Unterrichtsmaterial als PDF.', _rb, 'Ratgeber')

# ---------------- Warenkorb ----------------
katalog = {m['id']: {'titel': m['titel'], 'stufe': m['stufe'], 'img': m['thumb'], 'preis': m['preis'], 'schul': m['schul']} for m in P if not m['gratis']}
body = '''<div class="wrap" style="padding-top:28px"><nav class="crumbs"><a href="/">Start</a> › <span>Warenkorb</span></nav><h1 style="margin-top:12px">Dein Warenkorb</h1></div>
<div class="wrap cart">
<div class="cart-items">
<div class="empty" data-cart-empty hidden><img src="/assets/img/zeigt.webp" alt=""><div style="display:flex;flex-direction:column;gap:12px"><b style="font-family:Fredoka,sans-serif;font-size:22px">Dein Warenkorb ist leer.</b><a class="btn" style="align-self:flex-start" href="/materialien.html">Materialien entdecken</a></div></div>
<div data-cart style="display:flex;flex-direction:column;gap:16px"></div>
<div class="info-box"><b>Für Schulen: Kauf auf Rechnung</b>Deine Schule möchte per Überweisung zahlen? Schick mir Schulname, Rechnungsadresse und die gewünschten Materialien – du bekommst eine Rechnung. <a href="/kontakt.html">Anfrage senden</a></div>
</div>
<aside class="box summary" aria-label="Zusammenfassung">
<h2 style="font-size:26px">Zusammenfassung</h2>
<div style="display:flex;justify-content:space-between"><span data-cart-n>0 Materialien</span><span data-cart-sum>0,00 €</span></div>
<div style="display:flex;justify-content:space-between;font-family:Fredoka,sans-serif;font-weight:600;font-size:22px"><span>Gesamt</span><span data-cart-sum>0,00 €</span></div>
<p class="small muted" style="margin:0">Endpreis. Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.</p>
<label for="mail">E-Mail für Download und Rechnung</label><input id="mail" type="email" autocomplete="email" placeholder="deine@e-mail.de" data-mail>
<label class="consent"><input type="checkbox" data-consent><span>Ich stimme ausdrücklich zu, dass der Download vor Ablauf der Widerrufsfrist beginnt. Mir ist bekannt, dass ich dadurch mein Widerrufsrecht verliere.</span></label>
<p class="small" style="margin:0">Es gelten die <a href="/agb.html">AGB</a> und die <a href="/datenschutz.html">Datenschutzerklärung</a>.</p>
<button type="button" class="btn" data-checkout>Zahlungspflichtig bestellen</button>
<p class="small muted" style="margin:0;text-align:center" data-checkout-msg>Sichere Bezahlung über Stripe.</p>
''' + ZAHL_HTML + '''
</aside></div>
'''
page('warenkorb.html', 'Warenkorb', 'Dein Warenkorb bei der Bildungsmanufaktur.', body, '',
     '<script>window.BM_KATALOG=' + json.dumps(katalog, ensure_ascii=False) + '</script>\n')

# ---------------- Gratis ----------------
body = f'''<section class="page-head dots" style="background-color:var(--gruen)"><div class="wrap"><div class="txt">
<nav class="crumbs"><a href="/">Start</a> › <span>Gratis</span></nav><h1>Gratis-Material zum Ausprobieren</h1>
<p class="lead">Suchsel, Ausmalbilder und kleine Spiele – kostenlos. So lernst du die Bildungsmanufaktur kennen.</p></div>
<img src="/assets/img/winkt.webp" alt="" width="130"></div></section>
<section class="sec"><div class="wrap"><div class="cards">{''.join(card(m) for m in P if m['gratis'])}</div>{nl_box()}</div></section>
'''
page('gratis.html', 'Kostenloses Unterrichtsmaterial – gratis als PDF',
     'Kostenloses Unterrichtsmaterial zum Ausdrucken: Suchsel, Ausmalbilder, Rätsel und kleine Spiele für die Grundschule und Klasse 5 bis 10 – ohne Anmeldung als PDF.', body, 'Gratis')

# ---------------- Rechtliches ----------------
def legal(path, title, inner):
    links = ''.join(f'<a class="pill" href="/{p}"{" aria-current=page" if p == path else ""}>{l}</a>' for p, l in [('impressum.html', 'Impressum'), ('datenschutz.html', 'Datenschutz'), ('agb.html', 'AGB & Nutzungsrechte'), ('widerrufsbelehrung.html', 'Widerrufsbelehrung'), ('kontakt.html', 'Kontakt')])
    body = f'<div class="wrap legal"><nav class="crumbs"><a href="/">Start</a> › <span>{title}</span></nav><nav class="legal-nav" aria-label="Rechtliches">{links}</nav><article><h1 style="font-size:36px">{title}</h1>{inner}</article></div>'
    page(path, title, title + ' – Bildungsmanufaktur', body)

legal('impressum.html', 'Impressum', '''<h3>Angaben gemäß § 5 DDG</h3><p>Lukas Jaskolka<br>Bildungsmanufaktur<br>Paul-Klee-Straße 72<br>24539 Neumünster</p>
<h3>Kontakt</h3><p>E-Mail: <a href="mailto:kontakt@bildungsmanufaktur.shop">kontakt@bildungsmanufaktur.shop</a><br>Telefon: <a href="tel:+491733004942">0173 300 49 42</a></p>
<h3>Umsatzsteuer</h3><p>Kleinunternehmer gemäß § 19 UStG – es wird keine Umsatzsteuer ausgewiesen.</p>
<h3>Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV</h3><p>Lukas Jaskolka, Anschrift wie oben</p>
<h3>Verbraucherstreitbeilegung</h3><p>Ich bin nicht bereit und nicht verpflichtet, an Streitbeilegungsverfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.</p>''')

legal('datenschutz.html', 'Datenschutzerklärung', '''<h3>1. Verantwortlicher</h3><p>Lukas Jaskolka, Bildungsmanufaktur, Paul-Klee-Straße 72, 24539 Neumünster, kontakt@bildungsmanufaktur.shop</p>
<h3>2. Hosting</h3><p>Diese Website wird über Cloudflare, Inc. (101 Townsend St, San Francisco, CA 94107, USA) bereitgestellt. Beim Aufruf werden technisch notwendige Daten (z. B. IP-Adresse, Zeitpunkt, aufgerufene Seite, Browser) verarbeitet, um die Seite sicher und schnell auszuliefern und vor Angriffen zu schützen (Art. 6 Abs. 1 lit. f DSGVO). Mit Cloudflare besteht ein Auftragsverarbeitungsvertrag. Cloudflare ist unter dem EU-US Data Privacy Framework zertifiziert; ergänzend gelten die EU-Standardvertragsklauseln.</p>
<h3>2a. Kontakt per E-Mail</h3><p>Schreibst du mir eine E-Mail, verarbeite ich deine Adresse und den Inhalt, um deine Anfrage zu beantworten (Art. 6 Abs. 1 lit. b DSGVO bei Fragen zu Bestellungen, sonst lit. f). Mein E-Mail-Postfach liegt beim Anbieter STRATO (Berlin). Die Nachrichten lösche ich, wenn sie erledigt sind und keine Aufbewahrungspflicht besteht.</p>
<h3>3. Warenkorb</h3><p>Der Warenkorb wird nur lokal in deinem Browser gespeichert (Local Storage) und nicht an mich übertragen.</p>
<h3>4. Bestellung, Zahlung und Download</h3><p>Für Bestellungen verarbeite ich Name, E-Mail-Adresse, Bestelldaten und – bei Schulen – die Rechnungsadresse (Art. 6 Abs. 1 lit. b DSGVO); Rechnungsdaten bewahre ich nach den steuerrechtlichen Pflichten auf (Art. 6 Abs. 1 lit. c DSGVO).</p>
<p><b>Zahlung:</b> Die Bezahlung wickelt Stripe Payments Europe Ltd. (Irland) ab. Dafür werden deine Zahlungs- und Bestelldaten an Stripe übermittelt; Kartendaten gibst du direkt bei Stripe ein, sie erreichen mich nicht. Stripe kann Daten auch in die USA übertragen (EU-US Data Privacy Framework, Standardvertragsklauseln). Wählst du PayPal, wird PayPal (Europe) S.à r.l. et Cie, S.C.A. (Luxemburg) eingebunden.</p>
<p><b>Download:</b> Die Dateien liegen in einem Speicher von Cloudflare, Inc. (USA). Beim Herunterladen werden technisch nötige Daten (IP-Adresse, Zeitpunkt, Download-Link) verarbeitet; der Link prüft bei Stripe, ob die Bestellung bezahlt ist (Art. 6 Abs. 1 lit. b DSGVO). Cloudflare ist unter dem EU-US Data Privacy Framework zertifiziert.</p>
<p><b>E-Mails zur Bestellung:</b> Den Download-Link und Eingangsbestätigungen (z. B. beim Widerruf) verschicke ich über Brevo (Sendinblue GmbH, Berlin) an die von dir angegebene E-Mail-Adresse (Art. 6 Abs. 1 lit. b und c DSGVO).</p>
<p><b>Meine Materialien und Update-Hinweise:</b> Damit du gekaufte Materialien jederzeit erneut herunterladen kannst, werden deine Käufe anhand deiner E-Mail-Adresse bei Stripe abgefragt; der Zugang erfolgt über einen Link per E-Mail, der 7 Tage gilt. Außerdem speichere ich deine E-Mail-Adresse und die gekauften Materialien bei Brevo, um dich zu informieren, wenn ein gekauftes Material aktualisiert wird (Art. 6 Abs. 1 lit. b DSGVO – Bereitstellung des gekauften digitalen Inhalts). Diese Hinweise sind keine Werbung; du kannst ihnen jederzeit per E-Mail an kontakt@bildungsmanufaktur.shop widersprechen.</p>
<h3>4a. Widerruf über die Website</h3><p>Nutzt du die Funktion „Vertrag widerrufen“, verarbeite ich Name, Angaben zum Vertrag und E-Mail-Adresse, um den Widerruf zu bearbeiten und dir den Eingang zu bestätigen (Art. 6 Abs. 1 lit. c DSGVO i. V. m. § 356a BGB).</p>
<h3>5. Newsletter</h3><p>Für den Newsletter brauche ich deine E-Mail-Adresse und deine Einwilligung (Art. 6 Abs. 1 lit. a DSGVO), die per Bestätigungs-E-Mail eingeholt wird (Double-Opt-in). Zum Nachweis der Einwilligung werden Zeitpunkt der Anmeldung und Bestätigung gespeichert. Optional kannst du angeben, ob du Grundschule oder Sekundarstufe I unterrichtest; dann bekommst du passendere Mails. Die Angabe ist freiwillig und wird nur dafür gespeichert. Deine Anmeldung wird an Brevo übermittelt; die Bestätigungs-E-Mail und der Versand laufen über Brevo (Sendinblue GmbH, Köpenicker Str. 126, 10179 Berlin), mit der ich einen Auftragsverarbeitungsvertrag habe; die Daten werden in der EU verarbeitet. Brevo kann auswerten, ob ein Newsletter geöffnet und welche Links geklickt wurden. Abmelden geht jederzeit über den Link in jedem Newsletter oder per E-Mail an kontakt@bildungsmanufaktur.shop.</p><p>Nach der Bestätigung deiner Anmeldung erzeuge ich für dich einen persönlichen Willkommens-Gutscheincode bei Stripe (Stripe Payments Europe Ltd., Irland), speichere ihn mit deiner E-Mail-Adresse bei Brevo und schicke ihn dir per E-Mail, damit du ihn nicht mehrfach bekommst und er nur von dir eingelöst werden kann (Art. 6 Abs. 1 lit. b DSGVO).</p>
<h3>6. Schriften, Cookies und Reichweitenmessung</h3><p>Alle Schriften werden lokal von diesem Server geladen. Es werden keine Tracking- oder Werbe-Cookies eingesetzt.</p><p>Um zu verstehen, wie viele Menschen die Seite besuchen und welche Seiten gelesen werden, nutze ich Cloudflare Web Analytics (Cloudflare, Inc., USA). Der Dienst arbeitet ohne Cookies und speichert nichts auf deinem Gerät; er legt keine Profile an und erkennt dich nicht über mehrere Seiten oder Besuche hinweg wieder. Ausgewertet werden nur zusammengefasste Angaben wie aufgerufene Seite, Herkunftsseite, Land, Browser und Gerätetyp. Rechtsgrundlage ist mein berechtigtes Interesse an einer bedarfsgerechten Gestaltung der Seite (Art. 6 Abs. 1 lit. f DSGVO). Du kannst dem jederzeit mit Wirkung für die Zukunft widersprechen, per E-Mail an kontakt@bildungsmanufaktur.shop.</p>
<h3>7. Speicherdauer</h3><p>Bestell- und Rechnungsdaten werden nach den gesetzlichen Aufbewahrungsfristen gelöscht, Newsletter-Daten nach deiner Abmeldung.</p>
<h3>8. Deine Rechte</h3><p>Du hast das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit, Widerspruch und Widerruf einer Einwilligung. Beschweren kannst du dich bei einer Datenschutz-Aufsichtsbehörde, z. B. dem Unabhängigen Landeszentrum für Datenschutz Schleswig-Holstein (ULD).</p>
<p class="small muted">Stand: Dezember 2026</p>''')

legal('agb.html', 'AGB & Nutzungsrechte', '''<h3>§ 1 Geltungsbereich</h3><p>Diese Bedingungen gelten für alle Bestellungen digitaler Unterrichtsmaterialien über diese Website zwischen Lukas Jaskolka, Bildungsmanufaktur, und Verbraucher:innen, Lehrkräften und Schulen.</p>
<h3>§ 2 Vertragsschluss</h3><p>Die Darstellung der Materialien ist noch kein bindendes Angebot. Mit dem Klick auf „Zahlungspflichtig bestellen“ gibst du ein verbindliches Angebot ab. Der Vertrag kommt zustande, wenn ich die Bestellung per E-Mail bestätige oder den Download bereitstelle. Vertragssprache ist Deutsch. Eingabefehler kannst du vor dem Absenden im Warenkorb korrigieren, indem du Materialien entfernst oder deine Angaben änderst. Die Bestelldaten bekommst du mit der Bestätigungs-E-Mail und der Rechnung von Stripe; diese AGB kannst du jederzeit auf dieser Seite abrufen, speichern und ausdrucken.</p>
<h3>§ 3 Preise und Zahlung</h3><p>Alle Preise sind Endpreise. Als Kleinunternehmer nach § 19 UStG weise ich keine Umsatzsteuer aus. Bezahlt wird über die im Bestellprozess angebotenen Zahlungsarten; Schulen können auf Rechnung kaufen.</p>
<h3>§ 3a Gutscheincodes</h3><p>Gutscheincodes aus dem Newsletter gelten einmal, für die Bestellung des Codes im Bezahlfenster, innerhalb der angegebenen Frist. Sie sind nicht auszahlbar und nicht mit anderen Codes kombinierbar. Bei einem Widerruf wird nur der tatsächlich gezahlte Betrag erstattet.</p>
<h3>§ 4 Bereitstellung</h3><p>Die Materialien sind PDF-Dateien zum Ausdrucken und Ansehen; du brauchst dafür ein gängiges PDF-Programm oder einen Browser. Nach Zahlungseingang erhältst du einen Download-Link auf der Bestätigungsseite und per E-Mail. Der Link bleibt gültig; zusätzlich kannst du alle gekauften Materialien unter „Meine Materialien“ jederzeit erneut herunterladen, auch in aktualisierten Versionen.</p>
<h3 id="lizenzen">§ 5 Nutzungsrechte</h3><ul><li><b>Einzellizenz:</b> Eine Lehrkraft darf das Material für den eigenen Unterricht nutzen und für die eigenen Lerngruppen kopieren – auch digital in geschlossenen Lernplattformen der eigenen Klassen.</li><li><b>Schullizenz:</b> Alle Lehrkräfte einer Schule (ein Standort) dürfen das Material im selben Umfang nutzen. Sie kostet das Dreifache der Einzellizenz.</li><li><b>Nicht erlaubt:</b> Weitergabe außerhalb der Lizenz, öffentliches Hochladen (z. B. auf Websites, Tauschbörsen oder Plattformen), Weiterverkauf und die Veröffentlichung veränderter Fassungen.</li></ul><p>Alle Inhalte sind urheberrechtlich geschützt.</p>
<h3>§ 6 Widerrufsrecht</h3><p>Verbraucher:innen haben ein Widerrufsrecht nach Maßgabe der <a href="/widerrufsbelehrung.html">Widerrufsbelehrung</a>. Den Widerruf kannst du auch über die Seite <a href="/widerruf.html">„Vertrag widerrufen“</a> erklären.</p>
<h3>§ 7 Gewährleistung und Haftung</h3><p>Es gelten die gesetzlichen Gewährleistungsrechte. Ich hafte unbeschränkt bei Vorsatz und grober Fahrlässigkeit sowie bei Verletzung von Leben, Körper und Gesundheit; im Übrigen nur bei Verletzung wesentlicher Vertragspflichten und begrenzt auf den vorhersehbaren Schaden.</p>
<h3>§ 8 Schlussbestimmungen</h3><p>Es gilt deutsches Recht. Gegenüber Verbraucher:innen gilt diese Rechtswahl nur, soweit dadurch nicht zwingende Schutzvorschriften ihres Aufenthaltsstaates entzogen werden.</p>''')

legal('widerrufsbelehrung.html', 'Widerrufsbelehrung', '''<h3>Widerrufsrecht</h3>
<p>Sie haben das Recht, binnen vierzehn Tagen ohne Angabe von Gründen diesen Vertrag zu widerrufen.</p>
<p>Die Widerrufsfrist beträgt vierzehn Tage ab dem Tag des Vertragsabschlusses.</p>
<p>Um Ihr Widerrufsrecht auszuüben, müssen Sie mir (Lukas Jaskolka, Bildungsmanufaktur, Paul-Klee-Straße 72, 24539 Neumünster, E-Mail: kontakt@bildungsmanufaktur.shop) mittels einer eindeutigen Erklärung (z. B. ein mit der Post versandter Brief oder eine E-Mail) über Ihren Entschluss, diesen Vertrag zu widerrufen, informieren. Sie können dafür das beigefügte Muster-Widerrufsformular verwenden, das jedoch nicht vorgeschrieben ist.</p>
<p>Sie können Ihr Widerrufsrecht auch online unter <a href="/widerruf.html">bildungsmanufaktur.shop/widerruf.html</a> über die Schaltfläche „Vertrag widerrufen“ ausüben. Wenn Sie diese Widerrufsfunktion nutzen, übermittle ich Ihnen unverzüglich (z. B. per E-Mail) eine Eingangsbestätigung mit Informationen zum Inhalt Ihrer Widerrufserklärung sowie dem Datum und der Uhrzeit ihres Eingangs.</p>
<p>Zur Wahrung der Widerrufsfrist reicht es aus, dass Sie die Mitteilung über die Ausübung des Widerrufsrechts vor Ablauf der Widerrufsfrist absenden.</p>
<h3>Folgen des Widerrufs</h3>
<p>Wenn Sie diesen Vertrag widerrufen, habe ich Ihnen alle Zahlungen, die ich von Ihnen erhalten habe, unverzüglich und spätestens binnen vierzehn Tagen ab dem Tag zurückzuzahlen, an dem die Mitteilung über Ihren Widerruf dieses Vertrags bei mir eingegangen ist. Für diese Rückzahlung verwende ich dasselbe Zahlungsmittel, das Sie bei der ursprünglichen Transaktion eingesetzt haben, es sei denn, mit Ihnen wurde ausdrücklich etwas anderes vereinbart; in keinem Fall werden Ihnen wegen dieser Rückzahlung Entgelte berechnet.</p>
<h3>Vorzeitiges Erlöschen des Widerrufsrechts</h3>
<p>Bei einem Vertrag über die Bereitstellung digitaler Inhalte, die nicht auf einem körperlichen Datenträger geliefert werden (Download), erlischt das Widerrufsrecht, wenn ich mit der Vertragserfüllung begonnen habe, nachdem Sie ausdrücklich zugestimmt haben, dass ich mit der Ausführung des Vertrags vor Ablauf der Widerrufsfrist beginne, Sie Ihre Kenntnis davon bestätigt haben, dass Sie durch Ihre Zustimmung mit Beginn der Ausführung des Vertrags Ihr Widerrufsrecht verlieren, und ich Ihnen eine Bestätigung des Vertrags auf einem dauerhaften Datenträger zur Verfügung gestellt habe.</p>
<h3>Muster-Widerrufsformular</h3>
<p>(Wenn Sie den Vertrag widerrufen wollen, dann füllen Sie bitte dieses Formular aus und senden Sie es zurück.)</p>
<p>– An Lukas Jaskolka, Bildungsmanufaktur, Paul-Klee-Straße 72, 24539 Neumünster, E-Mail: kontakt@bildungsmanufaktur.shop:<br>
– Hiermit widerrufe(n) ich/wir (*) den von mir/uns (*) abgeschlossenen Vertrag über den Kauf der folgenden Waren (*)/die Erbringung der folgenden Dienstleistung (*)/die Bereitstellung der folgenden digitalen Inhalte (*)<br>
– Bestellt am (*)/erhalten am (*)<br>
– Name des/der Verbraucher(s)<br>
– Anschrift des/der Verbraucher(s)<br>
– Unterschrift des/der Verbraucher(s) (nur bei Mitteilung auf Papier)<br>
– Datum</p>
<p>(*) Unzutreffendes streichen.</p>''')

legal('kontakt.html', 'Kontakt & Schulbestellung', '''<p>Fragen zu einem Material, einer Lizenz oder einer Rechnung? Schreib mir an <a href="mailto:kontakt@bildungsmanufaktur.shop">kontakt@bildungsmanufaktur.shop</a>.</p>
<h3>Kauf auf Rechnung für Schulen</h3><p>Bitte schick mir den Namen der Schule, die Rechnungsadresse, die gewünschten Materialien und ob du eine Einzel- oder Schullizenz brauchst. Du bekommst eine Rechnung zum Überweisen; nach Zahlungseingang folgt der Download-Link.</p>''')

body = '''<div class="wrap legal"><nav class="crumbs"><a href="/">Start</a> › <span>Vertrag widerrufen</span></nav>
<h1 style="margin:14px 0">Vertrag widerrufen</h1>
<p>Hier kannst du einen Kauf widerrufen. Bitte beachte: Bei digitalen Inhalten erlischt das Widerrufsrecht, sobald der Download mit deiner ausdrücklichen Zustimmung begonnen hat – Details stehen in der <a href="/widerrufsbelehrung.html">Widerrufsbelehrung</a>.</p>
<form class="box form" data-widerruf>
<label for="wn">Dein Name</label><input id="wn" name="name" type="text" autocomplete="name" required>
<label for="wb">Welcher Vertrag? (Bestelldatum, Material oder Bestellnummer)</label><input id="wb" name="vertrag" type="text" required>
<label for="wm">E-Mail-Adresse für die Eingangsbestätigung</label><input id="wm" name="email" type="email" autocomplete="email" required>
<button type="submit" class="btn" style="align-self:flex-start">Widerruf bestätigen</button>
<p class="small muted" style="margin:0" data-widerruf-msg>Du bekommst sofort eine Eingangsbestätigung per E-Mail mit Datum und Uhrzeit.</p>
</form></div>
<script>(function(){var f=document.querySelector('[data-widerruf]');var m=document.querySelector('[data-widerruf-msg]');
f.addEventListener('submit',function(e){e.preventDefault();var b=f.querySelector('button');b.disabled=true;b.textContent='Wird gesendet …';
fetch('/api/widerruf',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:f.name.value,vertrag:f.vertrag.value,email:f.email.value})})
.then(function(r){return r.json().then(function(d){if(!r.ok)throw new Error(d.fehler||'Fehler');return d;});})
.then(function(d){f.innerHTML='<h3 style="margin:0">Dein Widerruf ist eingegangen.</h3><p>Eingang: '+d.zeit+'. Die Bestätigung ist per E-Mail unterwegs.</p>';})
.catch(function(err){b.disabled=false;b.textContent='Widerruf bestätigen';m.style.color='#C0392B';m.textContent=err.message+' Alternativ per E-Mail an kontakt@bildungsmanufaktur.shop.';});});})();</script>'''
page('widerruf.html', 'Vertrag widerrufen', 'Vertrag widerrufen – Bildungsmanufaktur', body)

body = '''<div class="wrap legal" style="text-align:center"><img src="/assets/img/daumen.webp" alt="" width="150">
<h1 style="margin:14px 0">Danke für deine Bestellung!</h1>
<p class="lead" data-danke>Deine Zahlung ist eingegangen. Hier geht es direkt zu deinen Dateien:</p>
<p><a class="btn green" data-dl href="#" style="font-size:20px">Zu deinen Downloads</a></p>
<p class="small muted">Der Link bleibt gültig – und unter <a href="/meine-materialien.html">Meine Materialien</a> kannst du alle deine Käufe jederzeit wieder herunterladen. Die Rechnung kommt per E-Mail.</p>
<p class="small muted">Keine Mail da? Schau bitte im Spam-Ordner nach oder schreib an <a href="mailto:kontakt@bildungsmanufaktur.shop">kontakt@bildungsmanufaktur.shop</a>.</p>
<p style="margin-top:20px"><a class="btn" href="/materialien.html">Weiter stöbern</a></p>''' + nl_box() + '''</div>
<script>try{localStorage.removeItem('bm-warenkorb')}catch(e){}
var sid=new URLSearchParams(location.search).get('session_id');var a=document.querySelector('[data-dl]');
if(sid&&/^cs_(test|live)_[A-Za-z0-9]+$/.test(sid)){a.href='https://bm-downloads.lukas-jaskolka.workers.dev/d/'+sid;}else{a.parentNode.style.display='none';}</script>'''
page('danke.html', 'Danke für deine Bestellung', 'Bestellung abgeschlossen', body)
body = '''<div class="wrap legal" style="text-align:center"><img src="/assets/img/liest.webp" alt="" width="140">
<h1 style="margin:14px 0">Meine Materialien</h1>
<p class="lead">Hier findest du alles, was du bei der Bildungsmanufaktur gekauft hast – jederzeit zum erneuten Herunterladen, auch wenn ich ein Material aktualisiert habe.</p>
<form class="box form" data-konto style="max-width:520px;margin:24px auto;text-align:left">
<label for="ke">E-Mail-Adresse, mit der du gekauft hast</label><input id="ke" name="email" type="email" autocomplete="email" required>
<button type="submit" class="btn" style="align-self:flex-start">Zugangslink schicken</button>
<p class="small muted" style="margin:0" data-konto-msg>Kein Passwort nötig: Du bekommst einen Link per E-Mail, der 7 Tage gilt.</p>
</form></div>
<script>(function(){var f=document.querySelector('[data-konto]'),m=document.querySelector('[data-konto-msg]');
f.addEventListener('submit',function(e){e.preventDefault();var b=f.querySelector('button');b.disabled=true;b.textContent='Wird gesendet …';
fetch('/api/konto',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:f.email.value})})
.then(function(r){return r.json();}).then(function(d){if(!d.ok)throw new Error(d.fehler||'Fehler');f.innerHTML='<h3 style="margin:0">Schau in dein Postfach!</h3><p style="margin-bottom:0">Wenn es zu dieser Adresse Käufe gibt, ist der Zugangslink jetzt unterwegs (bitte auch im Spam-Ordner nachsehen).</p>';})
.catch(function(err){b.disabled=false;b.textContent='Zugangslink schicken';m.style.color='#C0392B';m.textContent='Das hat nicht geklappt. Bitte versuch es gleich noch einmal oder schreib an kontakt@bildungsmanufaktur.shop.';});});})();</script>'''
page('meine-materialien.html', 'Meine Materialien', 'Alle gekauften Materialien jederzeit erneut herunterladen.', body, 'Meine Materialien')
NL_CSS = ('<style>.nl-hero{display:grid;grid-template-columns:1.2fr .8fr;gap:30px;align-items:center}'
    '.nl-geschenk{position:relative;background:#fff;border:2px solid var(--ink);border-radius:18px;padding:18px;text-align:center;box-shadow:var(--sh-m);transform:rotate(1.5deg)}'
    '.nl-geschenk .nl-prozent{display:block;font-family:"Titan One",sans-serif;font-size:76px;line-height:1.1;padding-top:14px}'
    '.nl-geschenk b{display:block;font-family:"Fredoka",sans-serif;font-size:20px;margin-top:10px}'
    '.nl-geschenk .nl-fahne{position:absolute;top:-14px;left:-10px;background:var(--orange);color:#fff;font-family:"Fredoka",sans-serif;font-weight:600;padding:5px 14px;border-radius:999px;border:2px solid var(--ink);transform:rotate(-6deg)}'
    '.nl-vorteile{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:20px}'
    '.nl-v{border:2px solid var(--ink);border-radius:16px;padding:20px;display:flex;flex-direction:column;gap:8px}'
    '.nl-v .nl-zahl{font-family:"Titan One",sans-serif;font-size:34px;line-height:1}.nl-v h3{margin:0;font-size:21px}.nl-v p{margin:0}'
    '.nl-schritte{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;counter-reset:s}'
    '.nl-schritte div{background:#fff;border:2px solid var(--ink);border-radius:14px;padding:16px 16px 16px 58px;position:relative}'
    '.nl-schritte div:before{counter-increment:s;content:counter(s);position:absolute;left:14px;top:14px;width:32px;height:32px;border-radius:50%;background:var(--green);color:#fff;font-family:"Fredoka",sans-serif;font-weight:700;display:flex;align-items:center;justify-content:center}'
    '.nl-faq details{background:#fff;border:2px solid var(--ink);border-radius:12px;padding:12px 16px;margin-bottom:10px}.nl-faq summary{font-weight:700;cursor:pointer}.nl-faq p{margin:8px 0 0}'
    '@media(max-width:820px){.nl-hero{grid-template-columns:1fr}.nl-geschenk{max-width:300px;margin:0 auto}}</style>')
body = f"""<section class="page-head dots" style="background-color:var(--tuerkis)"><div class="wrap nl-hero" style="align-items:center"><div class="txt">
<nav class="crumbs" aria-label="Brotkrumen"><a href="/">Start</a> › <span>Newsletter</span></nav>
<h1>20 % Rabatt zur Anmeldung</h1>
<p class="lead">Zur Anmeldung schenke ich dir einmalig 20 % Rabatt, sobald du deine Adresse bestätigt hast.</p>
<div style="max-width:560px">{nl_form('Geschenk sichern')}</div></div>
<div class="nl-geschenk"><span class="nl-fahne">Willkommensgeschenk</span><span class="nl-prozent">20 %</span><b>Rabatt auf deine nächste Bestellung</b><span class="small">Einmalig, 30 Tage gültig</span></div></div></section>
<section class="sec"><div class="wrap">{NL_CSS}<h2>So einfach geht es</h2>
<div class="nl-schritte"><div><b>E-Mail eintragen</b><br>Optional sagst du, ob du Grundschule oder Sekundarstufe I unterrichtest.</div><div><b>Adresse bestätigen</b><br>Du bekommst eine Mail mit einem Bestätigungslink.</div><div><b>Gutschein holen</b><br>Danach erscheint dein Code, der auch per Mail kommt.</div></div></div></section>
<section class="sec"><div class="wrap" style="display:flex;gap:24px;align-items:center;flex-wrap:wrap"><img src="/assets/img/lampi/winter.webp" alt="" width="150" style="flex:0 0 auto"><div style="flex:1 1 320px"><h2 style="margin-top:0">Von einem Lehrer, für Lehrkräfte</h2>
<p>Ich bin Lukas, selbst Lehrer in Schleswig-Holstein. Ich baue das Material, das ich mir selbst gewünscht hätte.</p></div></div></section>
<section class="sec"><div class="wrap nl-faq"><h2>Häufige Fragen</h2>
<details><summary>Was kostet der Newsletter?</summary><p>Nichts. Er ist kostenlos und du kannst ihn jederzeit mit einem Klick abbestellen.</p></details>
<details><summary>Was passiert mit meiner Adresse?</summary><p>Sie wird nur für den Newsletter genutzt. Der Versand läuft über Brevo, einen Anbieter aus Berlin. Details stehen in der <a href="/datenschutz.html">Datenschutzerklärung</a>.</p></details>
</div></section>"""
page('newsletter.html', 'Newsletter: 20 % Rabatt zur Anmeldung', 'Newsletter der Bildungsmanufaktur: einmalig 20 % Rabatt auf deine nächste Bestellung, sobald du deine Adresse bestätigt hast.', body, 'Newsletter')

body = '''<div class="wrap legal" style="text-align:center"><img src="/assets/img/daumen.webp" alt="" width="150">
<h1 style="margin:14px 0">Anmeldung bestätigt!</h1>
<p class="lead">Danke! Deine Adresse ist bestätigt.</p>
<div data-gutschein hidden style="max-width:460px;margin:26px auto 0;background:var(--gelb);border:2px dashed var(--ink);border-radius:16px;padding:18px"><b style="font-family:Fredoka,sans-serif;font-size:20px">Dein Willkommensgutschein: 20 % Rabatt</b><p style="font-family:Titan One,sans-serif;font-size:28px;letter-spacing:2px;margin:10px 0" data-gutschein-code></p><p class="small" style="margin:0">Einmal einlösbar, 30 Tage gültig. Gib den Code im Bezahlfenster bei „Gutscheincode hinzufügen“ ein. Ich habe ihn dir auch per E-Mail geschickt.</p></div>
<p style="margin-top:20px"><a class="btn" href="/materialien.html">Alle Materialien</a></p></div>
<script>(function(){var q=new URLSearchParams(location.search),e=q.get('e'),g=q.get('g');if(!e||!g)return;fetch('/api/gutschein',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({e:e,g:g})}).then(function(r){return r.json();}).then(function(d){if(!d.code)return;var b=document.querySelector('[data-gutschein]');b.querySelector('[data-gutschein-code]').textContent=d.code;b.hidden=false;history.replaceState(null,'',location.pathname);}).catch(function(){});})();</script>'''
page('newsletter-bestaetigt.html', 'Anmeldung bestätigt', 'Newsletter-Anmeldung bestätigt', body)
fk = {m['id']: {'titel': m['titel'], 'preis': m['preis'], 'schul': m['schul'], 'eduki': m['eduki']} for m in P if not m['gratis']}
_fd = os.path.join(os.path.dirname(OUT), 'netlify', 'functions')
os.makedirs(_fd, exist_ok=True)
open(os.path.join(_fd, 'katalog.json'), 'w').write(json.dumps(fk, ensure_ascii=False))

page('404.html', 'Seite nicht gefunden', 'Seite nicht gefunden',
     '<div class="wrap legal" style="text-align:center"><img src="/assets/img/zeigt.webp" alt="" width="140"><h1>Hoppla – diese Seite gibt es nicht.</h1><p style="margin-top:16px"><a class="btn" href="/">Zur Startseite</a></p></div>')

if INDEXIEREN:
    open(os.path.join(OUT, 'robots.txt'), 'w').write(
        'User-agent: *\n' + ''.join(f'Disallow: {p}\n' for p in ('/api/', '/d/', '/f/', '/k/', '/kf/'))
        + f'\nSitemap: {BASE}/sitemap.xml\n')
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'<url><loc>{E(u)}</loc></url>\n' for u in sorted(set(SITEMAP), key=lambda u: (u.count('/'), u)))
        + '</urlset>\n')
else:
    open(os.path.join(OUT, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /\n')
    if os.path.exists(os.path.join(OUT, 'sitemap.xml')): os.remove(os.path.join(OUT, 'sitemap.xml'))
open(os.path.join(os.path.dirname(OUT), 'netlify.toml'), 'w').write('''[build]
  publish = "site"

[[headers]]
  for = "/*"
  [headers.values]
    X-Robots-Tag = "noindex, nofollow"
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"

[[headers]]
  for = "/assets/img/*"
  [headers.values]
    Cache-Control = "public, max-age=604800"
''')
open(os.path.join(OUT, '_headers'), 'w').write(('' if INDEXIEREN else '/*\n  X-Robots-Tag: noindex, nofollow\n\n') + '''/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin

/assets/img/*
  Cache-Control: public, max-age=604800
''')
print('fertig:', sum(len(f) for _, _, f in os.walk(OUT)), 'Dateien')
