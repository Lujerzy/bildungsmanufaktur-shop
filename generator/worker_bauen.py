"""Baut cloudflare/worker.js aus worker.template.js + Katalog (Titel, Slugs, Gratis) + pakete.json."""
import json, os, re, sys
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
            gueltig = (re.fullmatch(r'v20261221_2501751_[0-9a-f]{12}_SportverletzungenErsteHilfe_Kl7-8_[A-Za-z0-9_-]+_211226\.(?:pdf|docx)', key) if id_ == '2501751' and isinstance(key, str) else isinstance(key, str) and muster.fullmatch(key))
            if not gueltig:
                raise ValueError(f'Ungültiger PDF-Revisions-Key für {id_}')
        if len(set(keys)) != len(keys):
            raise ValueError(f'Doppelter Revisions-Key für {id_}')
    return revisionen


P = laden(alle=True)
man = {'dateien': revisionen_laden(P), 'pakete': json.load(open(os.path.join(HIER, '..', 'cloudflare', 'pakete.json'), encoding='utf-8')),
       'titel': {m['eduki']: m['titel'] for m in P}, 'slug': {m['id']: m['eduki'] for m in P},
       'gratis': [m['eduki'] for m in P if m['gratis']],
       'preise': {m['id']: {'titel': m['titel'], 'preis': m['preis'], 'schul': m['schul'], 'eduki': m['eduki']} for m in laden() if not m['gratis']}}
t = open(os.path.join(HIER, '..', 'cloudflare', 'worker.template.js'), encoding='utf-8').read() + open(os.path.join(HIER, '..', 'cloudflare', 'api.template.js'), encoding='utf-8').read()
open(os.path.join(HIER, '..', 'cloudflare', 'worker.js'), 'w', encoding='utf-8').write(
    t.replace('__MANIFEST__', json.dumps(man, ensure_ascii=False, separators=(',', ':'))))
print('worker.js:', len(man['titel']), 'Titel,', len(man['pakete']), 'Pakete,', len(man['gratis']), 'gratis')
