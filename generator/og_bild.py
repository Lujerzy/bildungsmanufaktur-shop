#!/usr/bin/env python3
"""Einmalig: erzeugt das Teilen-Bild (1200x630) site/assets/img/og-bild.jpg für WhatsApp, Facebook & Co.
Braucht Pillow und fonttools+brotli (zum Lesen der woff2-Schriften)."""
import io, os
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site')
A = lambda *p: os.path.join(SITE, 'assets', *p)
INK, CREAM, ORANGE, PETROL = '#262830', '#FFF8EC', '#E07A2E', '#2E8C9A'


def schrift(name, groesse):
    f = TTFont(A('fonts', name)); f.flavor = None
    b = io.BytesIO(); f.save(b); b.seek(0)
    fo = ImageFont.truetype(b, groesse)
    try: fo.set_variation_by_axes([600])
    except Exception: pass
    return fo


W, H = 1200, 630
img = Image.new('RGB', (W, H), CREAM)
d = ImageDraw.Draw(img)
for x in range(0, W, 28):
    for y in range(0, H, 28):
        d.ellipse((x, y, x + 3, y + 3), fill='#F3E6CF')

def karte(datei, box, winkel):
    c = Image.open(A('img', datei)).convert('RGB')
    c.thumbnail(box)
    r = Image.new('RGBA', (c.width + 12, c.height + 12), INK)
    r.paste(c, (6, 6))
    return r.rotate(winkel, expand=True, resample=Image.BICUBIC)

for datei, pos, w in (('versicherungen.jpg', (700, 70), 6), ('werbung.jpg', (590, 150), -5)):
    k = karte(datei, (260, 360), w)
    img.paste(k, pos, k)
fig = Image.open(A('img', 'winkt.webp')).convert('RGBA')
fig.thumbnail((330, 520))
img.paste(fig, (W - fig.width - 20, H - fig.height - 10), fig)

logo = Image.open(A('img', 'logo_quer.webp')).convert('RGBA')
logo.thumbnail((420, 160))
img.paste(logo, (60, 48), logo)
t1 = schrift('titan-one.woff2', 64)
d.text((60, 230), 'Unterrichts-', font=t1, fill=INK)
d.text((60, 305), 'material', font=t1, fill=INK)
d.text((60, 380), 'mit Köpfchen', font=t1, fill=ORANGE)
f = schrift('fredoka.woff2', 30)
d.rounded_rectangle((60, 490, 560, 560), radius=35, fill=PETROL, outline=INK, width=4)
d.text((310, 525), 'Klasse 1–13 · sofort als PDF', font=f, fill='white', anchor='mm')
d.rectangle((0, 0, W - 1, H - 1), outline=INK, width=8)
img.save(A('img', 'og-bild.jpg'), quality=86, optimize=True)
print('og-bild.jpg', img.size, os.path.getsize(A('img', 'og-bild.jpg')) // 1024, 'KB')
