"""Baut die Themen-Lampis (Mütze, Partyhut, Wintermütze) aus den vorhandenen Lampi-Posen.
Aufruf: python3 generator/lampi/posen_bauen.py   (braucht node + playwright für das Zeichnen der Hüte)
Ergebnis: site/assets/img/lampi/*.webp – bestehende Bilder werden nicht verändert."""
import os, subprocess
from PIL import Image
HIER = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HIER, '..', '..', 'site', 'assets', 'img')
# (Ergebnis, Grundpose, Hut-Zeichnung, Abstand oben, Bereich ohne Strahlen x0,y0,x1,y1)
POSEN = [('weihnachten', 'daumen.webp', 'santa.svg', 112, (60, 0, 360, 38)),
         ('silvester', 'winkt.webp', 'party.svg', 129, (180, 0, 330, 105)),
         ('winter', 'zeigt.webp', 'muetze.svg', 100, (60, 0, 290, 82))]
os.makedirs(os.path.join(IMG, 'lampi'), exist_ok=True)
for name, pose, svg, oben, frei in POSEN:
    base = Image.open(os.path.join(IMG, pose)).convert('RGBA')
    px = base.load()
    for y in range(frei[1], frei[3]):
        for x in range(frei[0], frei[2]): px[x, y] = (0, 0, 0, 0)
    w, h = base.width, base.height + oben
    hut = f'/tmp/hut_{name}.png'
    subprocess.run(['node', os.path.join(HIER, 'hat.js'), os.path.join(HIER, svg), hut, str(w), str(h)], check=True)
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0)); c.alpha_composite(base, (0, oben))
    c.alpha_composite(Image.open(hut).convert('RGBA').crop((0, 0, w, h)))
    c = c.crop(c.getbbox()); c = c.resize((420, int(c.height * 420 / c.width)), Image.LANCZOS)
    c.save(os.path.join(IMG, 'lampi', name + '.webp'), quality=88, method=6)
    print(name, c.size)
