#!/usr/bin/env python3
"""Sicherung gegen kaputte Vorschaubilder (z. B. schwarze Flächen durch verlorene Transparenz).

Wird von build.py vor jedem Bauen aufgerufen und bricht mit Fehler ab, wenn ein Bild
in site/assets/vorschau/ unbrauchbar ist. Einzeln: python3 generator/vorschau_pruefen.py
"""
import glob, os, sys
import numpy as np
from PIL import Image

WURZEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site', 'assets', 'vorschau')
MAX_SCHWARZ = 0.15   # Anteil reinschwarzer Pixel; echte Vorschauen liegen bei fast 0
MIN_BREITE = 400


def fehler_liste():
    f = []
    for pfad in sorted(glob.glob(os.path.join(WURZEL, '*', '*.jpg'))):
        rel = os.path.relpath(pfad, WURZEL)
        try:
            im = Image.open(pfad); im.load()
        except Exception as e:
            f.append(f'{rel}: nicht lesbar ({e})'); continue
        if im.size[0] < MIN_BREITE:
            f.append(f'{rel}: zu klein {im.size}')
        g = np.asarray(im.convert('L').resize((168, 238)))
        if (g < 12).mean() > MAX_SCHWARZ:
            f.append(f'{rel}: {(g < 12).mean():.0%} reinschwarz (Wasserzeichen kaputt?)')
        if g.std() < 8:
            f.append(f'{rel}: fast einfarbig')
    return f


if __name__ == '__main__':
    fl = fehler_liste()
    for z in fl: print('FEHLER', z)
    print('Vorschaubilder in Ordnung' if not fl else f'{len(fl)} kaputte Vorschaubilder')
    sys.exit(1 if fl else 0)
