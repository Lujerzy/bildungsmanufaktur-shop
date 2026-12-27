"""Liest eduki_katalog.tsv und ordnet jedem Material Stufe, Fach, Art und Preis zu."""
import re, unicodedata, os

HIER = os.path.dirname(os.path.abspath(__file__))
SCHUL_FAKTOR = 3

LOKAL = {
    '2437447': '2437447.jpg',
    '2437999': '2437999.jpg',
    '2437996': '2437996.jpg',
    '2603081': '2603081.jpg',
    '2599411': '2599411.jpg',
    '2595462': '2595462.jpg',
    '2601420': '2601420.jpg',
    '2602950': '2602950.jpg',
    '2599371': '2599371.jpg',
    '2603964': '2603964.jpg',
    '2604136': '2604136.jpg',
    '2604178': '2604178.jpg',
    '2604199': '2604199.jpg',
  # eigene, schärfere Deckblätter, wo vorhanden
    '2425910': 'versicherungen.jpg', '2419366': 'werbung.jpg', '2437881': 'ausbildung.jpg', '2432399': 'mobil.jpg',
    '2437611': 'weihnachtspaket.jpg', '2437605': 'wissenspaket.jpg', '2437941': 'advent.jpg', '2437586': 'escape.jpg',
    '2438000': 'wintersuchsel.jpg', '1965098': 'waldtiere.jpg', '2441767': 'tierewelt.jpg', '2441758': 'tierebeiuns.jpg',
    '2437963': 'silvester.jpg',
    '2436197': 'merkspiel.jpg', '2436182': 'schattenbilder.jpg', '2435973': 'wimmelbilder.jpg', '1993749': 'hummel.jpg',
    '1938314': 'bauernhof.jpg', '2442509': 'speedmeeting.jpg',
    '2444235': '2444235.jpg', '2444602': '2444602.jpg', '2444619': '2444619.jpg', '2444685': '2444685.jpg', '2445521': '2445521.jpg', '2444389': '2444389.jpg', '2680198': '2680198.jpg', '2681700': '2681700.jpg', '2443125': '2443125_231226b.jpg', '2443144': '2443144_231226b.jpg', '2443151': '2443151_231226b.jpg', '2443160': '2443160_231226b.jpg', '2443163': '2443163_231226b.jpg', '2678753': '2678753.jpg', '2678974': '2678974.jpg', '2703294': '2703294_261226b.jpg', '2703417': '2703417.jpg', '2721378': '2721378.jpg', '2721028': '2721028.jpg', '2720755': '2720755.jpg', '2720459': '2720459.jpg', '2438924': '2438924.jpg', '2442036': '2442036.jpg', '2442069': '2442069.jpg', '2442083': '2442083.jpg',
}

# Stufe, wo der Titel sie nicht verrät (abgeleitet aus Reihe/Paket)
STUFE_FIX = {
    '2437579': '7/8', '2437586': '7/8', '2437551': '3/4', '2437544': '3/4', '2437572': '5/6', '2437560': '5/6',
    '2437441': '5/6', '2213674': '7/8', '2442108': '7', '2437448': '1–6', '2437427': '1–6', '2437445': '1–6',
    '2438004': '2–6', '2440117': '1–4', '2437985': '5–10', '2437992': '5–10', '2437988': '5–10', '2437522': '5–10',
    '2437527': '5–10', '2440135': '5–10', '2440140': '5–10', '2437941': '1–6', '2440153': '1–6', '2018260': '1–6',
    '2037029': '1–6', '2437430': '1–6', '2437429': '1–6', '2436306': '1–6', '2436270': '1–6', '2436291': '1–6',
}
# Neu 16.11.: Fach, Stufe und Art fest zugeordnet (Titel allein reichen nicht)
FIX = {
    '2603081': ('Kunst & Basteln', '1–3', 'Basteln & Deko'),
    '2599411': ('Rätsel & Spiele', '3/4', 'Rätsel'),
    '2595462': ('Weltkunde & Geschichte', '5/6', 'Arbeitsheft'),
    '2601420': ('Weltkunde & Geschichte', '5/6', 'Arbeitsheft'),
    '2602950': ('Kunst & Basteln', '2–5', 'Basteln & Deko'),
    '2599371': ('Kunst & Basteln', '2–5', 'Basteln & Deko'),
    '2603964': ('Weltkunde & Geschichte', '5/6', 'Arbeitsheft'),
    '2604136': ('Weltkunde & Geschichte', '7/8', 'Arbeitsheft'),
    '2604178': ('Weltkunde & Geschichte', '5/6', 'Arbeitsheft'),
    '2604199': ('Weltkunde & Geschichte', '7/8', 'Arbeitsheft'),
    '2442492': ('Kunst & Basteln', '1–6', 'Spiele'), '2442509': ('Klassenleben', '5–8', 'Spiele'),
    '2442518': ('Kunst & Basteln', '1–6', 'Spiele'), '2442532': ('Klassenleben', '3–10', 'Arbeitsblätter'),
    '2442553': ('Kunst & Basteln', '1–4', 'Basteln & Deko'), '2442563': ('Deutsch', '2–6', 'Spiele'),
    '2678753': ('Klassenleben', '4', 'Arbeitsheft'),
    '2678974': ('Klassenleben', '1/2', 'Basteln & Deko'),
    '2703294': ('Klassenleben', '3–6', 'Arbeitsblätter'),
    '2703417': ('Klassenleben', '3–6', 'Arbeitsblätter'),
    '2721378': ('Klassenleben', '7/8', 'Basteln & Deko'),
    '2721028': ('Klassenleben', '5/6', 'Basteln & Deko'),
    '2720755': ('Klassenleben', '3/4', 'Basteln & Deko'),
    '2720459': ('Klassenleben', '1/2', 'Basteln & Deko'),
    '2443125': ('Klassenleben', '5', 'Arbeitsheft'), '2443144': ('Klassenleben', '6', 'Arbeitsheft'),
    '2443160': ('Klassenleben', '8', 'Arbeitsheft'), '2443163': ('Klassenleben', '9', 'Arbeitsheft'),
    '2680198': ('Klassenleben', '4–6', 'Sparpaket'), '2681700': ('Klassenleben', '7–9', 'Sparpaket'),
    '2444207': ('Klassenleben', '5/6', 'Sparpaket'), '2444217': ('Klassenleben', '8/9', 'Sparpaket'),
    '2443354': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2444416': ('Verbraucherbildung', '7', 'Arbeitsblätter'),
    '2444204': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2444259': ('Verbraucherbildung', '7/8', 'Arbeitsheft'),
    '2444283': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2444327': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'),
    '2444367': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'), '2444477': ('Deutsch', '7/8', 'Arbeitsheft'),
    '2444640': ('Ernährung & Gesundheit', '9/10', 'Arbeitsheft'), '2444665': ('Ernährung & Gesundheit', '9/10', 'Arbeitsheft'),
    '2444719': ('Sport', '5–7', 'Rätsel'), '2444756': ('Sport', '5–7', 'Rätsel'), '2444783': ('Sport', '5–7', 'Rätsel'),
    '2444802': ('Sport', '5–7', 'Rätsel'), '2444824': ('Sport', '5–7', 'Rätsel'),
    '2445422': ('Kunst & Basteln', '1–4', 'Basteln & Deko'), '2445443': ('Kunst & Basteln', '1–10', 'Basteln & Deko'),
    '2445467': ('Weltkunde & Geschichte', '5/6', 'Arbeitsheft'),
    '2445952': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2445958': ('Verbraucherbildung', '5/6', 'Arbeitsheft'),
    '2445962': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2445964': ('Verbraucherbildung', '5/6', 'Arbeitsheft'),
    '2445984': ('Kunst & Basteln', '1–4', 'Ausmalbilder'), '2445992': ('Kunst & Basteln', '1–4', 'Ausmalbilder'),
    '2445991': ('Rätsel & Spiele', '1–4', 'Rätsel'), '2445997': ('Kunst & Basteln', '1–4', 'Ausmalbilder'),
    '2446006': ('Klassenleben', '5/6', 'Arbeitsblätter'), '2446009': ('Mathematik', '1/2', 'Rätsel'),
    '2446017': ('Mathematik', '1/2', 'Arbeitsblätter'), '2446014': ('Deutsch', '2–4', 'Basteln & Deko'),
    '2446026': ('Deutsch', '2–4', 'Rätsel'), '2446028': ('Deutsch', '2–4', 'Rätsel'),
    '2446030': ('Englisch', '5/6', 'Arbeitsblätter'),
    # in Prüfung bei eduki (16.11.), eigene Deckblätter
    '2444344': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'),
    '2444235': ('Verbraucherbildung', '7/8', 'Arbeitsheft'),
    '2444602': ('Ernährung & Gesundheit', '9/10', 'Arbeitsheft'),
    '2444619': ('Ernährung & Gesundheit', '9/10', 'Arbeitsheft'),
    '2444685': ('Ernährung & Gesundheit', '9/10', 'Arbeitsheft'),
    '2445521': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'),
    '2444389': ('Verbraucherbildung', '9/10', 'Arbeitsheft'),
    '2443151': ('Klassenleben', '7', 'Arbeitsheft'),
    '2438924': ('Verbraucherbildung', '9/10', 'Arbeitsheft'),
    '2442036': ('Weltkunde & Geschichte', '7/8', 'Arbeitsblätter'),
    '2442069': ('Weltkunde & Geschichte', '5/6', 'Arbeitsblätter'),
    '2442083': ('Weltkunde & Geschichte', '3/4', 'Arbeitsblätter'),
}
# 24.12. Abgleich mit eduki, Klasse 56: Fach, Stufe und Art fest; Adressen bleiben trotz neuer Titel
FIX.update({'2688289': ('Verbraucherbildung', '5/6', 'Sparpaket'), '2688306': ('Verbraucherbildung', '5/6', 'Sparpaket'), '2688322': ('Ernährung & Gesundheit', '5/6', 'Sparpaket'), '2688338': ('Ernährung & Gesundheit', '5/6', 'Sparpaket'), '2688350': ('Verbraucherbildung', '5/6', 'Sparpaket'), '2688356': ('Weltkunde & Geschichte', '5/6', 'Sparpaket'), '2688363': ('Verbraucherbildung', '5/6', 'Sparpaket'), '2683554': ('Naturwissenschaften', '5/6', 'Arbeitsheft'), '2683793': ('Medien & Informatik', '5/6', 'Arbeitsheft'), '2687032': ('Deutsch', '5/6', 'Arbeitsblätter'), '2687047': ('Deutsch', '5/6', 'Arbeitsheft'), '2635031': ('Deutsch', '5/6', 'Arbeitsheft'), '2437426': ('Deutsch', '1–4', 'Arbeitsblätter'), '2445952': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2445958': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2445962': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2445964': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2483333': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2485656': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2483695': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2445467': ('Weltkunde & Geschichte', '5/6', 'Arbeitsheft'), '2446423': ('Ernährung & Gesundheit', '5/6', 'Arbeitsheft'), '2446435': ('Verbraucherbildung', '5/6', 'Arbeitsheft'), '2446444': ('Weltkunde & Geschichte', '5/6', 'Arbeitsheft'), '2447084': ('Ernährung & Gesundheit', '5/6', 'Arbeitsheft'), '2442098': ('Weltkunde & Geschichte', '5/6', 'Arbeitsblätter'), '2454828': ('Verbraucherbildung', '5/6', 'Sparpaket'), '2454814': ('Ernährung & Gesundheit', '5/6', 'Sparpaket'), '2487488': ('Verbraucherbildung', '5/6', 'Sparpaket')})
# 24.12. Abgleich mit eduki, Klasse 78: Fach, Stufe und Art fest; Adressen bleiben trotz neuer Titel
FIX.update({'2688481': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'), '2631619': ('Ethik & Religion', '7/8', 'Arbeitsheft'), '2683649': ('Naturwissenschaften', '7/8', 'Arbeitsheft'), '2683883': ('Medien & Informatik', '7/8', 'Arbeitsheft'), '2446349': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2446357': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2446368': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2444477': ('Deutsch', '7/8', 'Arbeitsheft'), '2483611': ('Klassenleben', '7/8', 'Arbeitsheft'), '2483642': ('Klassenleben', '7/8', 'Arbeitsheft'), '2483664': ('Klassenleben', '7/8', 'Arbeitsheft'), '2444327': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'), '2444344': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'), '2444367': ('Ernährung & Gesundheit', '7/8', 'Arbeitsheft'), '2443354': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2501725': ('Naturwissenschaften', '7/8', 'Arbeitsheft'), '2501751': ('Sport', '7/8', 'Bewegung & Spiele'), '2583609': ('Verbraucherbildung', '7/8', 'Arbeitsheft'), '2442108': ('Ernährung & Gesundheit', '7', 'Arbeitsblätter'), '2444416': ('Verbraucherbildung', '7', 'Arbeitsblätter')})
# 24.12. Abgleich mit eduki, Klasse 910: Fach, Stufe und Art fest; Adressen bleiben trotz neuer Titel
FIX.update({'2628876': ('Verbraucherbildung', '9/10', 'Arbeitsheft'), '2688654': ('Verbraucherbildung', '9/10', 'Arbeitsheft'), '2683682': ('Naturwissenschaften', '9/10', 'Arbeitsheft'), '2683766': ('Weltkunde & Geschichte', '9/10', 'Arbeitsheft'), '2683906': ('Medien & Informatik', '9/10', 'Arbeitsheft'), '2687077': ('Deutsch', '8–10', 'Arbeitsheft'), '2501375': ('Verbraucherbildung', '9/10', 'Arbeitsheft'), '2615394': ('Weltkunde & Geschichte', '9/10', 'Arbeitsblätter'), '2446373': ('Verbraucherbildung', '9/10', 'Arbeitsheft'), '2446378': ('Verbraucherbildung', '9/10', 'Arbeitsheft'), '2446385': ('Verbraucherbildung', '9/10', 'Arbeitsheft'), '2446388': ('Verbraucherbildung', '9/10', 'Arbeitsheft'), '2501616': ('Medien & Informatik', '9/10', 'Arbeitsheft'), '2454855': ('Verbraucherbildung', '9/10', 'Sparpaket')})
STUFE_FIX.update({k: v[1] for k, v in FIX.items()})
# 16.12.: alle übrigen eduki-Angebote übernommen; Fach und Klassen aus den eduki-Angaben (Kategorie, Klassenstufen)
import json as _json
NEU = _json.load(open(os.path.join(HIER, 'zuordnung_neu.json'), encoding='utf-8'))

# Nicht mehr im Shop anzeigen (bei eduki offline, 16.11.) – Dateien bleiben für ältere Pakete erhalten
VERSTECKT = {'1949562', '2213674', '2444207', '2444217'}  # 16.12.: die vier Gratis-Suchsel sind auf eduki wieder online (gratis) und daher wieder sichtbar

SEK_REIHEN = ('Erste eigene Wohnung', 'Versicherungen', 'Endlich 18', 'Werbung', 'Führerschein', 'Ausbildung')

FACH_REGELN = [
    ('Verbraucherbildung', r'Wohnung|Versicherung|Endlich 18|Werbung durchschaut|Führerschein|Ausbildung|Konsum'),
    ('Sport', r'Sport|Badminton|Fitness|Fußball|Bewegt|Bewegungs'),
    ('Englisch', r'vocabulary'),
    ('Mathematik', r'Mathe|Einmaleins|umrechnen'),
    ('Ernährung & Gesundheit', r'Ernährung|schläfst'),
    ('Ethik & Religion', r'Chanukka|Lucia|Sternsinger|Myra|Weihnachten verstehen|Christkind'),
    ('Weltkunde & Geschichte', r'Geschichte|Kalenderreform|Weihnachtsfrieden|Saturnalien|Lichterfeste|weltweit|Migration|25\. Dezember|im Wandel|Escape: Knackt|Dezember Kl\. 7|Wissenspaket Dezember 7'),
    ('Sachunterricht', r'Insekt|Biene|Hummel|Ameise|Schmetterling|Marienkäfer|Libelle|Hornisse|Waldtiere (16|XXL)|Legekreis|Lese-Zuordnung|Herbst-(Tier-)?Quiz|Waldtiere zuordnen|Sachunterricht|Barbarazweige|Wintersonnenwende|Advent für Entdecker|Wissenspaket Dezember|Nikolaus von|Glücksbringer|Silvester & Neujahr: Glück|Silvester-Geschichte|Dezember-Quiz'),
    ('Deutsch', r'Elfchen|Wunschzettel|erzählen|Lückentext|Wortschlange|Silbenrätsel|Buchstabensalat|Lexikon|Geheimschrift'),
    ('Klassenleben', r'Schulstart|Geburtstag|Schuljahr|Sommerferien -|Ferienpass|Buddy Book|Das bin ich|Urkunden|Wichteln|Jahresrückblick|Osterferien'),
    ('Rätsel & Spiele', r'Suchsel|Kreuzwort|Rätsel|Labyrinth|Bingo|Sudoku|Quiz|Merkspiel|Schattenbilder|Logical|Escape|Erklärspiel|Wer bin ich|Stadt, Land|Wimmel|Quartett'),
    ('Kunst & Basteln', r'Ausmal|Mandala|[Bb]astel|Fensterbild|[Kk]arten|[Aa]nhänger|Zeichnen|Muttertag|Vatertag|Weihnachtsbaum: Alle'),
]
FACH_TINT = {'Verbraucherbildung': '#FFF0CC', 'Sport': '#DAF0F2', 'Englisch': '#ECE3F8', 'Mathematik': '#DFE8F8',
             'Ernährung & Gesundheit': '#FADDE8', 'Ethik & Religion': '#FFF0CC', 'Weltkunde & Geschichte': '#DFE8F8',
             'Sachunterricht': '#DDF2E5', 'Deutsch': '#FBE1DF', 'Klassenleben': '#ECE3F8', 'Rätsel & Spiele': '#DDF2E5',
             'Kunst & Basteln': '#FADDE8', 'Saison & Feste': '#FBE1DF', 'Naturwissenschaften': '#DDF2E5',
             'Musik': '#ECE3F8', 'Französisch': '#DFE8F8', 'Medien & Informatik': '#DAF0F2'}

# Themen (zusätzlich zu Stufe und Fach). Ein Material kann mehrere Themen haben.
# (Adresse, Name, Suchmuster im Titel). Reihenfolge = Reihenfolge im Filter.
THEMEN = [
    ('weihnachten', 'Weihnachten & Advent', r'Weihnacht|Advent|Nikolaus|Christ|Wichtel|Wunschzettel|Lucia|Chanukka|Lichterfest|Barbara|Plätzchen|Saturnalien|25\. Dezember|Dezember|Sternsinger|Geschenkanhänger|Ugly-Pulli|Kegel-Figuren|Fensterkerzen|Lolli-Anhänger'),
    ('silvester', 'Silvester & Neujahr', r'Silvester|Neujahr|Jahresrückblick|Jahresende|Jahresbaum|Glücksbringer|Vorsatz|Zeitkapsel|Jahreskalender|Frühlingsfest'),
    ('winter', 'Winter', r'Winter|Schnee|Pinguin|Barbarazweige'),
    ('fasching', 'Fasching & Karneval', r'Fasching|Karneval|Fastnacht|Faschings'),
    ('herbst', 'Herbst & Halloween', r'Herbst|Halloween'),
    ('ostern', 'Frühling & Ostern', r'Frühling(?!sfest)|Oster'),
    ('muttertag', 'Muttertag & Vatertag', r'Muttertag|Vatertag'),
    ('sommer', 'Sommer & Schuljahresende', r'Sommer|Schuljahresende|Mein Schuljahr'),
    ('schulstart', 'Schulstart & Kennenlernen', r'Schulstart|Schuljahresanfang|Kennenlern|Das bin ich|Klassenregeln|Geburtstagskalender|Osterferien'),
    ('tiere', 'Tiere', r'Tier|[a-zß]tiere?\b|Dino|Insekt|Biene|Hummel|Ameise|Schmetterling|Marienkäfer|Libelle|Hornisse|Bauernhof|Gartenvögel|Pinguin|Ozean'),
    ('natur', 'Natur & Jahreszeiten', r'Natur|Wald|Ozean|Blüten|Blumen|Wintersonnenwende|Jahreszeit|durchs Jahr|fürs Jahr|rund ums Jahr|Herbst bis Sommer'),
    ('welt', 'Länder & Kulturen', r'weltweit|Weltreise|der Welt|um die Welt|Europa|Ägypten|Griechenland|Migration|Lichterfeste'),
    ('medien', 'Medien & Social Media', r'Social Media|Fake News|Influencer|Gaming|Beautyfilter|Werbung|im Film'),
    ('geld', 'Geld & Alltag', r'Geld|Taschengeld|Sparen|Einkaufen|Schulden|Versicherung|Wohnung|Konsum|Führerschein|Endlich 18|Ausbildung'),
    ('maerchen', 'Märchen', r'Märchen'),
    ('vertretung', 'Vertretungsstunde', r'Notfallmappe|Rätselmix|Mega-Rätselpaket|Giga-Rätselpaket'),
]
# Feste Zuordnung, wo der Titel allein nicht reicht (eduki-ID → zusätzliche Themen)
THEMA_FIX = {}
SAISON = r'Fasching|Karneval|Weihnacht|Advent|Nikolaus|Silvester|Neujahr|Christ|Dezember|Winter|Herbst|Halloween|Ostern|Frühling|Muttertag|Vatertag|Sommerferien|Plätzchen|Barbara|Lucia|Chanukka|Sternsinger|Jul|Wichteln|Wunschzettel|Geschenk'


# Adresse behalten, wenn sich nur der Titel ändert
SLUG_FEST = {'2680198': 'notfallmappen-kl-4-6-vertretungsstunden-paket', '2681700': 'notfallmappen-kl-7-9-vertretungsstunden-paket', '2445521': 'food-profi-kl-7-ernaehrung-in-12-stationen'}

SLUG_FEST.update({'2437426': 'elfchen-weihnachten-gedichte-in-11-woertern', '2445952': 'taschengeld-kl-5-6-planen-sparen-ausgeben', '2445958': 'einkaufen-kl-5-6-brauchen-oder-wollen', '2445962': 'sparen-kl-5-6-sparziele-planen-erreichen', '2445964': 'fair-mit-geld-kl-5-6-verdienen-teilen', '2483333': 'digital-clever-kl-5-6-mein-erstes-handy', '2485656': 'berufe-entdecken-kl-5-6-6-berufe-erforschen', '2483695': 'kaufen-mit-koepfchen-kl-5-6-klug-entscheiden', '2445467': 'europa-klasse-5-6-laender-grenzen-eu', '2446423': 'woher-kommt-mein-essen-kl-5-6', '2446435': 'regional-saisonal-kl-5-6-erdbeeren-im-winter', '2446444': 'tischkultur-weltweit-kl-5-6-fruehstueck-feste', '2447084': 'lebensmittel-retten-kl-5-6-mhd-reste-kueche', '2442098': 'migration-flucht-5-6-weggehen-ankommen', '2454828': 'taschengeld-sparen-einkaufen-fair-teilen', '2454814': 'woher-kommt-mein-essen-vom-feld-zum-teller', '2487488': 'lebensnah-lernen-kl-5-6-13-materialien-im-paket'})
SLUG_FEST.update({'2446349': 'bezahlen-heute-kl-7-8-bar-karte-handy', '2446357': 'taschengeld-nebenjob-budget-kl-7-8', '2446368': 'clever-shoppen-kl-7-8-rabatt-in-app-kauf', '2444477': 'kommunikation-koerpersprache-4-ohren-modell', '2483611': 'kommunikation-streiten-ich-botschaften', '2483642': 'kommunikation-gruppendruck-vorurteile', '2483664': 'kommunikation-argumentieren-feedback-geben', '2444327': 'stress-verstehen-koerper-signale-eustress', '2444344': 'stress-im-alltag-zeit-aufschieben-handy', '2444367': 'gelassen-bleiben-strategien-gegen-stress', '2443354': 'geld-werkstatt-kl-7-stationen-brettspiel', '2501725': 'immunsystem-kl-7-8-abwehr-impfung-fieber', '2501751': 'sportverletzungen-erste-hilfe-kl-7-8', '2583609': 'weihnachten-konsum-kl-7-8-wuensche-werbung-wegwerfen-heft-mit-praesent', '2442108': 'ernaehrung-im-film-5-filmstunden-fuer-klasse-7', '2444416': 'taschengeld-konsum-im-film-5-stunden-kl-7'})
SLUG_FEST.update({'2501375': 'recht-im-alltag-jugendstrafrecht-kl-9-10', '2615394': 'weihnachten-weltweit-kl-9-10-heft-mit-praesentation', '2446373': 'meine-finanzen-kl-9-10-mein-erstes-konto-heft-mit-praesentation-giroko', '2446378': 'budget-haushaltsplan-kl-9-10-erste-bude', '2446385': 'sparen-geldanlage-kl-9-10-grundlagen', '2446388': 'erstes-gehalt-kl-9-10-brutto-netto', '2501616': 'wissensfilme-ki-kl-9-10-mit-qr-codes', '2454855': 'erstes-geld-konto-gehalt-budget-sparen'})

def slugify(t):
    t = t.replace('ä', 'ae').replace('ö', 'oe').replace('ü', 'ue').replace('Ä', 'ae').replace('Ö', 'oe').replace('Ü', 'ue').replace('ß', 'ss')
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:70].rstrip('-')


def stufe_von(id_, t):
    if id_ in STUFE_FIX:
        s = STUFE_FIX[id_]
    else:
        m = re.search(r'(?:Kl\.|Klasse)\s*(\d+)\s*(?:[–\-/&]|bis)\s*(\d+)', t) or re.search(r'\b(\d{1,2})\s*/\s*(\d{1,2})\b', t)
        if m:
            s = f'{m.group(1)}/{m.group(2)}' if int(m.group(2)) - int(m.group(1)) == 1 else f'{m.group(1)}–{m.group(2)}'
        elif (m := re.search(r'(?:Kl\.|Klasse)\s*(\d+)', t)):
            s = m.group(1)
        elif id_ in NEU and NEU[id_]['stufe']:
            s = NEU[id_]['stufe']
        elif any(r in t for r in SEK_REIHEN) or 'eigene Wohnung' in t:
            s = '9/10'
        else:
            s = '1–4'
    a, b = (int(x) for x in re.findall(r'\d+', s)) if re.search(r'\D', s) else (int(s), int(s))
    st = []
    if a <= 4: st.append('gs')
    if b >= 5 and a <= 10: st.append('sek')
    if b >= 11: st.append('ober')
    label = 'Grundschule' if s == '1–4' else 'Kl. ' + s
    return label, st


def art_von(t, umfang, seiten, fach):
    if 'Material' in umfang: return 'Sparpaket'
    if fach == 'Sport' and not re.search(r'Rätsel', t): return 'Bewegung & Spiele'
    if re.search(r'Ausmal|Mandala', t): return 'Ausmalbilder'
    if fach == 'Kunst & Basteln' or re.search(r'[Bb]astel|Fensterbild|Anhänger|Girlande|Geburtstagskalender', t): return 'Basteln & Deko'
    if re.search(r'(?i)Suchsel|Kreuzwort|Rätsel|Labyrinth|Sudoku|Logical|Escape|Geheimschrift|Buchstabensalat|Wortschlange|Quiz', t): return 'Rätsel'
    if re.search(r'(?i)Bingo|Merkspiel|Spiel|Quartett|Schattenbilder|Wimmel|Wer bin ich|Stadt, Land', t): return 'Spiele'
    if seiten >= 40: return 'Arbeitsheft'
    return 'Arbeitsblätter'


def laden(alle=False):
    P, slugs = [], set()
    for z in open(os.path.join(HIER, 'eduki_katalog.tsv'), encoding='utf-8'):
        if not z.strip(): continue
        eid, titel, umfang, preis, cov = z.rstrip('\n').split('\t')
        if eid in VERSTECKT and not alle: continue
        preis = float(preis.replace(',', '.'))
        fach = next((f for f, rx in FACH_REGELN if re.search(rx, titel, re.I)), 'Saison & Feste')
        stufe, st = stufe_von(eid, titel)
        seiten = int(re.match(r'\d+', umfang).group()) if 'Seite' in umfang else 0
        art = art_von(titel, umfang, seiten, fach)
        if eid in NEU and eid not in FIX:
            fach = NEU[eid]['fach']
            art = art_von(titel, umfang, seiten, fach)
        if eid in FIX: fach, art = FIX[eid][0], FIX[eid][2]
        slug = slugify(re.sub(r'\s*\|\s*Grundschule$', '', titel))
        slug = SLUG_FEST.get(eid, slug)
        while slug in slugs: slug += '-2'
        slugs.add(slug)
        if cov.startswith('c/'): src = 'https://eduki.com/covers/de/' + cov[2:]
        else: src = 'https://eduki.com/bundle-covers/' + cov[2:]
        thumb = 'https://eduki.com/images/convert?background=255,255,255&height=440&quality=85&type=webp&url=' + src
        og = src  # Teilen-Bild bleibt das PNG von eduki (WhatsApp & Co. zeigen WebP nicht zuverlässig)
        if os.path.exists(os.path.join(HIER, '..', 'site', 'assets', 'cover', eid + '.webp')):
            src, thumb = f'/assets/cover/{eid}.webp', f'/assets/cover/{eid}_t.webp'  # selbst ausgeliefert statt von eduki geladen
        if eid in LOKAL: src = thumb = '/assets/img/' + LOKAL[eid]
        if eid in LOKAL: og = src
        anzahl = umfang.split()[0]
        info = (f'Sparpaket mit {anzahl} Materialien – günstiger als einzeln.' if art == 'Sparpaket'
                else f'{umfang} als PDF zum Ausdrucken und sofort Einsetzen.')
        themen = [k for k, _, rx in THEMEN if re.search(rx, titel)]
        themen += [k for k in THEMA_FIX.get(eid, []) if k not in themen]
        P.append(dict(themen=themen, id=slug, eduki=eid, titel=titel, stufe=stufe, st=' '.join(st), fach=fach, art=art, info=info,
                      umfang=umfang, src=src, og=og, thumb=thumb, tint=FACH_TINT[fach], gratis=preis == 0, preis=preis,
                      schul=round(preis * SCHUL_FAKTOR, 2), saison=bool(re.search(SAISON, titel)),
                      badge='Sparpaket' if art == 'Sparpaket' else ('Neu' if int(eid) >= 2441000 else '')))
    return P


def euro(x):
    return f'{x:.2f}'.replace('.', ',') + ' €'


if __name__ == '__main__':
    from collections import Counter
    P = laden()
    print(len(P), Counter(m['fach'] for m in P))
    print(Counter(m['art'] for m in P)); print(Counter(m['st'] for m in P))
    print(Counter(t for m in P for t in m['themen']))
    for m in P: print(m['eduki'], ','.join(m['themen']) or '-', '|', m['titel'])
    for m in P: print(m['eduki'], m['stufe'], m['st'], '|', m['fach'], '|', m['art'], '|', m['titel'])
