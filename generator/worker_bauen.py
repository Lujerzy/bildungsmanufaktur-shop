"""Baut cloudflare/worker.js aus worker.template.js + Katalog (Titel, Slugs, Gratis) + pakete.json."""
import html as htmllib, json, os, re, sys
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
from katalog import laden

def eindeutige_ids(paare):
    ergebnis = {}
    for id_, wert in paare:
        if id_ in ergebnis:
            raise ValueError(f'Doppelte Revisions-ID: {id_}')
        ergebnis[id_] = wert
    return ergebnis


def revisionen_laden(produkte):
    pfad = os.path.join(HIER, '..', 'cloudflare', 'download_revisions.json')
    try:
        with open(pfad, encoding='utf-8') as datei:
            revisionen = json.load(datei, object_pairs_hook=eindeutige_ids)
    except FileNotFoundError:
        return {}
    if not isinstance(revisionen, dict):
        raise ValueError('Revisionslisten müssen ein JSON-Objekt sein')
    gueltige_ids = {str(m['eduki']) for m in produkte}
    for id_, keys in revisionen.items():
        if not re.fullmatch(r'[0-9]+', id_) or id_ not in gueltige_ids:
            raise ValueError(f'Ungültige Produkt-ID: {id_}')
        if not isinstance(keys, list):
            raise ValueError(f'Dateiliste erwartet für {id_}')
        muster = re.compile(rf'v20261213_{id_}_[0-9a-f]{{8,64}}_[^/\\\x00-\x1f\x7f]+\.(?i:pdf)')
        for key in keys:
            if not isinstance(key, str) or not muster.fullmatch(key):
                raise ValueError(f'Ungültiger PDF-Revisions-Key für {id_}')
        if len(set(keys)) != len(keys):
            raise ValueError(f'Doppelter Revisions-Key für {id_}')
    return revisionen


def rechtstext(datei):
    """Holt den Artikeltext einer Rechtsseite (ohne Überschrift) für die Kaufmail: HTML mit Inline-Stil und reiner Text."""
    seite = open(os.path.join(HIER, '..', 'site', datei), encoding='utf-8').read()
    art = re.search(r'<article>(.*?)</article>', seite, re.S).group(1)
    art = re.sub(r'<h1[^>]*>.*?</h1>', '', art, flags=re.S).strip()
    art = re.sub(r'href="/', 'href="https://bildungsmanufaktur.shop/', art)
    h = re.sub(r'<h3[^>]*>', '<p style="margin:12px 0 4px;font-weight:bold">', art).replace('</h3>', '</p>')
    h = re.sub(r'<p>', '<p style="margin:0 0 8px">', h)
    h = re.sub(r'<ul>', '<ul style="margin:0 0 8px;padding-left:20px">', h)
    t = re.sub(r'<h3[^>]*>(.*?)</h3>', lambda m: '\n\n' + m.group(1).upper() + '\n', art, flags=re.S)
    t = re.sub(r'<li[^>]*>', '\n- ', t)
    t = re.sub(r'</p>|</ul>', '\n\n', t)
    t = re.sub(r'<br\s*/?>', '\n', t)
    t = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', lambda m: m.group(2) + ' (' + m.group(1) + ')', t, flags=re.S)
    t = htmllib.unescape(re.sub(r'<[^>]+>', '', t))
    t = re.sub(r'[ \t]*\n[ \t]*', '\n', t)
    t = re.sub(r'\n{3,}', '\n\n', t).strip()
    return {'html': h, 'text': t}


P = laden(alle=True)
gesperrt = set(json.load(open(os.path.join(HIER, '..', 'cloudflare', 'gesperrt.json'), encoding='utf-8')))  # nicht kaufbar
man = {'recht': {'agb': rechtstext('agb.html'), 'widerruf': rechtstext('widerrufsbelehrung.html')}, 'dateien': revisionen_laden(P), 'pakete': json.load(open(os.path.join(HIER, '..', 'cloudflare', 'pakete.json'), encoding='utf-8')),
       'titel': {m['eduki']: m['titel'] for m in P}, 'slug': {m['id']: m['eduki'] for m in P},
       'gratis': [m['eduki'] for m in P if m['gratis'] and m['eduki'] not in gesperrt],
       'preise': {m['id']: {'titel': m['titel'], 'preis': m['preis'], 'schul': m['schul'], 'eduki': m['eduki']} for m in laden() if not m['gratis'] and m['eduki'] not in gesperrt}}
t = open(os.path.join(HIER, '..', 'cloudflare', 'worker.template.js'), encoding='utf-8').read() + open(os.path.join(HIER, '..', 'cloudflare', 'api.template.js'), encoding='utf-8').read()
open(os.path.join(HIER, '..', 'cloudflare', 'worker.js'), 'w', encoding='utf-8').write(
    t.replace('__MANIFEST__', json.dumps(man, ensure_ascii=False, separators=(',', ':'))))
print('worker.js:', len(man['titel']), 'Titel,', len(man['pakete']), 'Pakete,', len(man['gratis']), 'gratis')
