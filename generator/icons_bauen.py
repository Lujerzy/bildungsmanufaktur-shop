#!/usr/bin/env python3
"""Zeichnet die Icons (Fächer, Stufen, Themen) und die dezenten Seitenhintergründe als kleine SVG-Dateien.
Aufruf: python3 generator/icons_bauen.py  ->  site/assets/img/ico/*.svg und site/assets/img/bg/*.svg"""
import math, os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site', 'assets', 'img')
INK = '#262830'
O, Y, T, G, P, B, V, R, C, W, BR = '#F5A25D', '#FFD45C', '#5CB8C4', '#6FC28F', '#F4A7C3', '#82A8EA', '#B9A0E8', '#EA6C62', '#FFF4DE', '#FFFFFF', '#C98A5A'


def star(cx, cy, s, fill=Y):
    pts = []
    for i in range(10):
        r = s if i % 2 == 0 else s * .45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f'{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}')
    return f'<path d="M{" L".join(pts)}Z" fill="{fill}"/>'


def heart(cx, cy, s, fill=R):
    return (f'<path d="M{cx} {cy + s} C{cx - s * 1.6} {cy - s * .1} {cx - s * .7} {cy - s * 1.1} {cx} {cy - s * .35} '
            f'C{cx + s * .7} {cy - s * 1.1} {cx + s * 1.6} {cy - s * .1} {cx} {cy + s}Z" fill="{fill}"/>')


def ray(cx, cy, r1, r2, n, col=None, w=None):
    out = ''
    for i in range(n):
        a = 2 * math.pi * i / n
        x1, y1, x2, y2 = cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a)
        st = f' stroke="{col}"' if col else ''
        sw = f' stroke-width="{w}"' if w else ''
        out += f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}"{st}{sw}/>'
    return out


def snow():
    s = f'<circle cx="32" cy="32" r="28" fill="#DDF1FA" stroke="none"/>'
    for a in (0, 60, 120):
        s += f'<g transform="rotate({a} 32 32)"><path d="M32 8 V56"/><path d="M32 16 L26 11 M32 16 L38 11 M32 48 L26 53 M32 48 L38 53"/></g>'
    return s + f'<circle cx="32" cy="32" r="4" fill="{W}"/>'


ICO = {
    # ---------------- Fächer ----------------
    'deutsch': f'<path d="M6 20 Q19 15 32 22 Q45 15 58 20 V52 Q45 47 32 54 Q19 47 6 52Z" fill="{C}"/><path d="M32 22 V54"/>'
               f'<path d="M12 29 Q19 27 26 30 M12 36 Q19 34 26 37 M12 43 Q19 41 26 44" stroke-width="2"/>'
               f'<path d="M44 6 C58 8 58 24 42 36 L38 33 C43 25 45 16 44 6Z" fill="{O}"/><path d="M42 36 L35 46"/><path d="M44 6 C44 16 42 24 38 33" stroke-width="1.6"/>',
    'mathematik': f'<rect x="14" y="6" width="36" height="52" rx="7" fill="{B}"/><rect x="19" y="12" width="26" height="12" rx="3" fill="{C}"/>'
                  + ''.join(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{c}"/>' for y in (33, 42, 51) for x, c in ((23, Y), (32, Y), (41, R if y == 51 else Y))),
    'sachunterricht': f'<path d="M8 50 C4 26 20 8 44 10 C46 32 32 50 8 50Z" fill="{G}"/><path d="M8 50 L32 26"/><path d="M20 38 L18 28 M28 30 L36 28" stroke-width="2"/>'
                      f'<circle cx="42" cy="40" r="12" fill="{W}" fill-opacity=".75"/><path d="M50 49 L59 58" stroke-width="5"/>',
    'verbraucherbildung': f'<circle cx="30" cy="12" r="7" fill="{Y}"/><path d="M30 9 V15" stroke-width="2"/>'
                          f'<path d="M20 46 V56 H27 V50 M40 50 V56 H47 V46" fill="#F29393"/><ellipse cx="32" cy="36" rx="22" ry="15" fill="#F6A9A9"/>'
                          f'<path d="M24 22 L24 14 L33 21" fill="#F29393"/><ellipse cx="52" cy="38" rx="5" ry="4.5" fill="#F29393"/><circle cx="51" cy="38" r="1" fill="{INK}"/><circle cx="53.5" cy="38" r="1" fill="{INK}"/>'
                          f'<circle cx="44" cy="31" r="2" fill="{INK}"/><path d="M26 25 H36" stroke-width="3"/><path d="M10 34 C4 32 5 26 9 28" />',
    'sport': f'<circle cx="32" cy="32" r="22" fill="{W}"/><path d="M32 23 L41 29.5 L37.5 40 L26.5 40 L23 29.5Z" fill="{INK}"/>'
             f'<path d="M32 23 V10 M41 29.5 L52 25 M37.5 40 L44 50 M26.5 40 L20 50 M23 29.5 L12 25" /><path d="M52 25 L54 34 M12 25 L10 34 M44 50 L36 54 M20 50 L28 54" stroke-width="2"/>',
    'ernaehrung-gesundheit': f'<path d="M32 19 C22 11 6 18 9 36 C12 50 22 60 32 55 C42 60 52 50 55 36 C58 18 42 11 32 19Z" fill="{R}"/>'
                             f'<path d="M32 19 C32 13 34 9 38 6" /><path d="M36 14 C40 6 50 6 53 10 C49 16 41 17 36 14Z" fill="{G}"/><path d="M17 28 C15 33 16 38 19 41" stroke="{W}" stroke-width="3"/>',
    'weltkunde-geschichte': f'<circle cx="32" cy="29" r="21" fill="#8CCBEA"/><path d="M17 21 C21 13 31 14 31 22 C29 29 22 31 19 28Z" fill="{G}"/><path d="M37 30 C43 26 51 30 49 37 C47 44 39 44 36 38Z" fill="{G}"/><path d="M26 40 C30 38 33 42 30 46Z" fill="{G}"/>'
                              f'<circle cx="32" cy="29" r="21" fill="none"/><path d="M11 47 A24 24 0 0 0 53 47" stroke-width="2.4"/><path d="M32 50 V57 M22 59 H42" stroke-width="3.2"/>',
    'englisch': f'<clipPath id="uk"><rect x="6" y="14" width="52" height="36" rx="4"/></clipPath><rect x="6" y="14" width="52" height="36" rx="4" fill="#4C6FBF"/><g clip-path="url(#uk)" stroke-linecap="butt"><path d="M6 14 L58 50 M58 14 L6 50" stroke="{W}" stroke-width="8"/><path d="M6 14 L58 50 M58 14 L6 50" stroke="{R}" stroke-width="2.6"/>'
               f'<path d="M32 14 V50 M6 32 H58" stroke="{W}" stroke-width="12"/><path d="M32 14 V50 M6 32 H58" stroke="{R}" stroke-width="6.5"/></g><rect x="6" y="14" width="52" height="36" rx="4" fill="none"/>',
    'ethik-religion': f'<path d="M14 40 C3 38 3 22 16 22 C16 10 34 8 38 17 C46 10 60 20 53 30 C61 35 54 48 43 45 C37 52 25 50 22 44 C19 46 14 44 14 40Z" fill="{W}"/>'
                      f'<circle cx="12" cy="54" r="3.4" fill="{W}"/><circle cx="6" cy="60" r="2" fill="{W}"/>' + heart(33, 31, 8),
    'klassenleben': f'<circle cx="13" cy="30" r="6" fill="#FFD9B3"/><path d="M2 54 C2 40 24 40 24 54Z" fill="{G}"/><circle cx="51" cy="30" r="6" fill="#FFD9B3"/><path d="M40 54 C40 40 62 40 62 54Z" fill="{B}"/>'
                    f'<circle cx="32" cy="22" r="8.5" fill="#FFD9B3"/><path d="M17 56 C17 36 47 36 47 56Z" fill="{O}"/><path d="M29 24 Q32 27 35 24" stroke-width="2"/>' + star(32, 6, 5),
    'kunst-basteln': f'<path d="M30 10 C48 8 60 22 56 34 C54 42 46 40 42 44 C40 51 34 56 26 55 C12 53 5 38 9 26 C13 16 21 11 30 10Z" fill="#FFE3B0"/>'
                     f'<circle cx="21" cy="23" r="4.2" fill="{R}"/><circle cx="33" cy="17" r="4.2" fill="{Y}"/><circle cx="45" cy="23" r="4.2" fill="{B}"/><circle cx="17" cy="37" r="4.2" fill="{G}"/><circle cx="36" cy="45" r="4" fill="{C}"/>'
                     f'<path d="M40 34 L56 10" stroke-width="5" stroke="{INK}"/><path d="M40 34 L56 10" stroke-width="2" stroke="{BR}"/><path d="M38 34 C36 38 40 40 43 36Z" fill="{V}"/>',
    'raetsel-spiele': f'<g transform="rotate(14 20 26)"><rect x="6" y="12" width="28" height="28" rx="6" fill="{T}"/><circle cx="14" cy="20" r="2.6" fill="{W}"/><circle cx="26" cy="32" r="2.6" fill="{W}"/><circle cx="20" cy="26" r="2.6" fill="{W}"/><circle cx="26" cy="20" r="2.6" fill="{W}"/><circle cx="14" cy="32" r="2.6" fill="{W}"/></g>'
                      f'<g transform="rotate(-10 44 42)"><rect x="30" y="28" width="28" height="28" rx="6" fill="{Y}"/><circle cx="37" cy="35" r="2.8" fill="{INK}"/><circle cx="51" cy="49" r="2.8" fill="{INK}"/><circle cx="44" cy="42" r="2.8" fill="{INK}"/></g>',
    'naturwissenschaften': f'<path d="M24 6 H40" stroke-width="3.4"/><path d="M19 43 H45 L52 54 C54 58 51 59 48 59 H16 C13 59 10 58 12 54Z" fill="{G}" stroke="none"/><circle cx="27" cy="50" r="2.4" fill="{W}" stroke="none"/><circle cx="37" cy="47" r="1.8" fill="{W}" stroke="none"/>'
                           f'<path d="M26 6 V26 L10 53 C8 58 12 60 16 60 H48 C52 60 56 58 54 53 L38 26 V6" fill="{W}" fill-opacity=".35"/><path d="M19 43 H45" /><circle cx="42" cy="14" r="3" fill="{P}" stroke-width="2"/><circle cx="48" cy="6" r="2" fill="{Y}" stroke-width="1.6"/>',
    'musik': f'<path d="M20 48 V16 L48 10 V42" stroke-width="2.6"/><path d="M20 22 L48 16" stroke-width="6"/><ellipse cx="14" cy="49" rx="8" ry="6.2" fill="{V}" transform="rotate(-18 14 49)"/><ellipse cx="42" cy="43" rx="8" ry="6.2" fill="{V}" transform="rotate(-18 42 43)"/>'
             + star(54, 26, 5) + star(8, 18, 4, P),
    'franzoesisch': f'<path d="M32 4 V13" stroke-width="2.4"/><path d="M28 14 H36 L40 36 L46 58 H37 L32 46 L27 58 H18 L24 36Z" fill="{V}"/><path d="M26 27 H38 M22 42 H42" /><path d="M27 58 C27 48 37 48 37 58" fill="{C}" stroke-width="2"/><rect x="8" y="58" width="48" height="3" rx="1.5" fill="{G}" stroke="none"/>',
    'medien-informatik': f'<rect x="10" y="10" width="44" height="32" rx="4" fill="{T}"/><rect x="14" y="14" width="36" height="24" rx="2" fill="{C}"/><path d="M26 20 L20 26 L26 32 M38 20 L44 26 L38 32 M35 19 L29 33" stroke-width="2.6"/><path d="M4 48 H60 L56 56 H8Z" fill="{B}"/>',
    'saison-feste': f'<rect x="8" y="12" width="48" height="44" rx="6" fill="{W}"/><path d="M8 24 H56" /><rect x="8" y="12" width="48" height="12" rx="6" fill="{R}" stroke-linejoin="round"/><path d="M20 6 V16 M44 6 V16" stroke-width="3.4"/>' + star(32, 40, 9),
    # ---------------- Stufen ----------------
    'gs': f'<path d="M24 20 C24 6 40 6 40 20" fill="none" stroke-width="3"/><rect x="12" y="18" width="40" height="40" rx="9" fill="{O}"/><path d="M12 33 Q12 25 21 25 H43 Q52 25 52 33 V40 H12Z" fill="#F08A3C"/><rect x="19" y="43" width="26" height="12" rx="3" fill="{Y}"/><rect x="29" y="35" width="6" height="8" rx="1.5" fill="{Y}"/>',
    'sek': f'<path d="M32 8 L60 22 L32 36 L4 22Z" fill="#4C6FBF"/><path d="M14 30 V44 C14 54 50 54 50 44 V30 L32 39Z" fill="{B}"/><path d="M56 24 V42" /><circle cx="56" cy="45" r="3.4" fill="{Y}"/>',
    'kl': f'<rect x="4" y="8" width="56" height="42" rx="4" fill="{BR}"/><rect x="9" y="13" width="46" height="32" rx="2" fill="#3F8C78"/><path d="M15 22 H36 M15 30 H28" stroke="{W}" stroke-width="2.6"/><circle cx="44" cy="31" r="5" fill="none" stroke="{W}" stroke-width="2"/><rect x="40" y="47" width="10" height="3.4" fill="{W}" stroke-width="1.4"/><path d="M14 50 L10 60 M50 50 L54 60"/>',
    # ---------------- Themen ----------------
    'weihnachten': f'<path d="M32 12 L43 28 H38 L49 43 H41 L53 57 H11 L23 43 H15 L26 28 H21Z" fill="{G}"/><rect x="28" y="57" width="8" height="5" fill="{BR}"/><circle cx="24" cy="50" r="2.6" fill="{R}"/><circle cx="40" cy="48" r="2.6" fill="{Y}"/><circle cx="32" cy="34" r="2.6" fill="{R}"/>' + star(32, 8, 8),
    'silvester': ray(32, 30, 8, 18, 8, R, 4.5) + ray(32, 30, 22, 25, 8, Y, 3.6) + star(32, 30, 8) + '<circle cx="10" cy="54" r="2.6" fill="%s"/><circle cx="54" cy="52" r="2.6" fill="%s"/><circle cx="32" cy="58" r="2.6" fill="%s"/>' % (T, P, B),
    'winter': snow(),
    'fasching': f'<path d="M32 8 L50 56 H14Z" fill="{P}"/><path d="M24 30 L40 36 M20 42 L45 50" stroke="{Y}" stroke-width="5"/><path d="M24 30 L40 36 M20 42 L45 50" stroke-width="1" stroke="{P}" /><circle cx="32" cy="8" r="5.5" fill="{Y}"/><circle cx="10" cy="20" r="2.4" fill="{T}"/><circle cx="54" cy="24" r="2.4" fill="{V}"/><circle cx="52" cy="44" r="2.4" fill="{R}"/>',
    'herbst': f'<ellipse cx="32" cy="38" rx="23" ry="19" fill="{O}"/><path d="M32 19 C23 27 23 49 32 57 M32 19 C41 27 41 49 32 57" stroke-width="2.2"/><path d="M19 23 C12 31 13 46 22 54 M45 23 C52 31 51 46 42 54" stroke-width="2.2"/>'
              f'<path d="M29 20 C29 13 31 9 34 8 L38 9 C38 13 37 17 36 21Z" fill="{G}"/><path d="M38 15 C44 9 50 11 51 15" stroke-width="2"/>',
    'ostern': f'<path d="M32 6 C46 6 54 30 54 40 C54 52 44 58 32 58 C20 58 10 52 10 40 C10 30 18 6 32 6Z" fill="{P}" stroke="none"/>'
              f'<path d="M11.5 34 L17 38 L23 34 L29 38 L35 34 L41 38 L47 34 L52.5 38 V44 L47 40 L41 44 L35 40 L29 44 L23 40 L17 44 L11.5 40Z" fill="{Y}" stroke="none"/><circle cx="22" cy="22" r="2.4" fill="{W}" stroke="none"/><circle cx="40" cy="22" r="2.4" fill="{W}" stroke="none"/>'
              f'<path d="M32 6 C46 6 54 30 54 40 C54 52 44 58 32 58 C20 58 10 52 10 40 C10 30 18 6 32 6Z" fill="none"/>',
    'muttertag': f'<path d="M32 40 C32 50 32 54 32 61"/><path d="M32 52 C40 52 46 47 46 44 C40 42 34 46 32 52Z" fill="{G}"/>'
                 + ''.join(f'<circle cx="{32 + 11 * math.cos(math.radians(a)):.1f}" cy="{24 + 11 * math.sin(math.radians(a)):.1f}" r="9" fill="{P}"/>' for a in (-90, -18, 54, 126, 198)) + f'<circle cx="32" cy="24" r="6.5" fill="{Y}"/>',
    'sommer': ray(32, 32, 18, 27, 10, INK, 3.4) + f'<circle cx="32" cy="32" r="13" fill="{Y}"/><path d="M27 36 Q32 40 37 36" stroke-width="2"/><circle cx="27" cy="29" r="1.6" fill="{INK}" stroke="none"/><circle cx="37" cy="29" r="1.6" fill="{INK}" stroke="none"/>',
    'schulstart': f'<path d="M16 24 L32 60 L48 24Z" fill="{V}"/><circle cx="29" cy="36" r="2.6" fill="{Y}" stroke="none"/><circle cx="38" cy="33" r="2.6" fill="{Y}" stroke="none"/><circle cx="32" cy="46" r="2.6" fill="{Y}" stroke="none"/>'
                  f'<path d="M12 24 Q32 12 52 24 Q32 31 12 24Z" fill="{Y}"/><path d="M25 17 L21 6 M32 15 V3 M39 17 L43 6" stroke="{R}" stroke-width="3.4"/>',
    'tiere': f'<ellipse cx="14" cy="30" rx="5.2" ry="7.4" transform="rotate(-22 14 30)" fill="{BR}"/><ellipse cx="25" cy="18" rx="5.2" ry="7.4" transform="rotate(-8 25 18)" fill="{BR}"/><ellipse cx="39" cy="18" rx="5.2" ry="7.4" transform="rotate(8 39 18)" fill="{BR}"/><ellipse cx="50" cy="30" rx="5.2" ry="7.4" transform="rotate(22 50 30)" fill="{BR}"/>'
             f'<path d="M32 33 C22 33 14 45 19 52 C24 58 30 54 32 54 C34 54 40 58 45 52 C50 45 42 33 32 33Z" fill="{BR}"/>',
    'natur': f'<rect x="28" y="38" width="8" height="22" rx="1" fill="{BR}"/><path d="M32 4 C43 2 52 11 49 20 C58 25 57 40 46 42 C41 49 23 49 18 42 C7 40 6 25 15 20 C12 11 21 2 32 4Z" fill="{G}"/><circle cx="26" cy="22" r="2.6" fill="{R}"/><circle cx="40" cy="28" r="2.6" fill="{R}"/><circle cx="29" cy="36" r="2.6" fill="{R}"/>',
    'welt': f'<path d="M32 61 C32 61 13 41 13 26 C13 15 21 7 32 7 C43 7 51 15 51 26 C51 41 32 61 32 61Z" fill="{R}"/><circle cx="32" cy="26" r="9" fill="{W}"/><ellipse cx="32" cy="61" rx="10" ry="2.2" fill="{INK}" fill-opacity=".25" stroke="none"/>',
    'medien': f'<rect x="17" y="5" width="30" height="54" rx="7" fill="{T}"/><rect x="21" y="12" width="22" height="34" rx="2" fill="{C}"/><circle cx="32" cy="53" r="2.4" fill="{W}"/>' + heart(32, 27, 6.5),
    'geld': f'<circle cx="40" cy="25" r="17" fill="#FFC93C"/><circle cx="26" cy="41" r="18" fill="{Y}"/><circle cx="26" cy="41" r="12" fill="none" stroke-width="2"/><path d="M31 36 C26 31 20 35 21 41 C20 47 26 51 31 46 M18 39 H27 M18 43 H27" stroke-width="2.4"/>',
    'maerchen': f'<path d="M7 50 L9 20 L22 33 L32 14 L42 33 L55 20 L57 50Z" fill="{Y}"/><rect x="7" y="48" width="50" height="9" rx="2.5" fill="{O}"/><circle cx="32" cy="40" r="3.4" fill="{R}"/><circle cx="19" cy="42" r="2.6" fill="{B}"/><circle cx="45" cy="42" r="2.6" fill="{G}"/><circle cx="9" cy="17" r="3.4" fill="{R}"/><circle cx="32" cy="11" r="3.4" fill="{R}"/><circle cx="55" cy="17" r="3.4" fill="{R}"/>',
    'vertretung': f'<circle cx="15" cy="13" r="8" fill="{Y}"/><circle cx="49" cy="13" r="8" fill="{Y}"/><path d="M18 54 L12 61 M46 54 L52 61"/><circle cx="32" cy="36" r="23" fill="{C}"/><circle cx="32" cy="36" r="23" fill="none"/><path d="M32 36 V21 M32 36 L42 42" stroke-width="3.2"/><circle cx="32" cy="36" r="2.4" fill="{INK}"/><path d="M32 16 V19 M32 53 V56 M12 36 H15 M49 36 H52" stroke-width="2"/>',
}

THEMEN_ICO = ['weihnachten', 'silvester', 'winter', 'fasching', 'herbst', 'ostern', 'muttertag', 'sommer', 'schulstart', 'tiere', 'natur', 'welt', 'medien', 'geld', 'maerchen', 'vertretung']


def svg(inner, vb='0 0 64 64'):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round">{inner}</svg>\n')


# ---------------- Hintergründe: je Seite ein ganz leises Muster aus passenden Symbolen ----------------
BG = {  # Schlüssel -> Symbole (Namen aus ICO), die im Muster verstreut werden
    'start': ['deutsch', 'sport', 'raetsel-spiele', 'musik', 'kunst-basteln', 'mathematik'],
    'weihnachten': ['weihnachten', 'winter', 'weihnachten', 'maerchen'],
    'silvester': ['silvester', 'fasching', 'silvester', 'winter'],
    'winter': ['winter', 'winter', 'weihnachten', 'vertretung'],
    'fasching': ['fasching', 'silvester', 'fasching', 'musik'],
    'herbst': ['herbst', 'natur', 'herbst', 'tiere'],
    'ostern': ['ostern', 'muttertag', 'ostern', 'natur'],
    'muttertag': ['muttertag', 'ethik-religion', 'muttertag', 'kunst-basteln'],
    'sommer': ['sommer', 'sport', 'sommer', 'ernaehrung-gesundheit'],
    'schulstart': ['schulstart', 'gs', 'klassenleben', 'deutsch'],
    'tiere': ['tiere', 'natur', 'tiere', 'sachunterricht'],
    'natur': ['natur', 'sachunterricht', 'herbst', 'sommer'],
    'welt': ['welt', 'weltkunde-geschichte', 'welt', 'englisch'],
    'medien': ['medien', 'medien-informatik', 'medien', 'ethik-religion'],
    'geld': ['geld', 'verbraucherbildung', 'geld', 'welt'],
    'maerchen': ['maerchen', 'deutsch', 'maerchen', 'kunst-basteln'],
    'vertretung': ['vertretung', 'raetsel-spiele', 'klassenleben', 'vertretung'],
    'schule': ['gs', 'sek', 'kl', 'deutsch', 'mathematik', 'musik'],
}
for _f in ['deutsch', 'mathematik', 'sachunterricht', 'verbraucherbildung', 'sport', 'ernaehrung-gesundheit', 'weltkunde-geschichte', 'englisch', 'ethik-religion',
           'klassenleben', 'kunst-basteln', 'raetsel-spiele', 'naturwissenschaften', 'musik', 'franzoesisch', 'medien-informatik', 'saison-feste']:
    BG['f-' + _f] = [_f] * 3 + ['deutsch' if _f != 'deutsch' else 'mathematik']
SPOTS = [(14, 18, -14), (96, 70, 12), (172, 12, 8), (60, 130, 10), (150, 142, -10), (10, 210, 16), (110, 196, -6), (200, 100, 14)]  # x, y, Drehung in 230er-Kachel


def bg(symbole):
    teile = ''
    for i, (x, y, r) in enumerate(SPOTS):
        k = symbole[i % len(symbole)]
        teile += f'<g transform="translate({x} {y}) rotate({r} 20 20) scale(.62)">{ICO[k]}</g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="230" height="230" viewBox="0 0 230 230"><g opacity=".085" fill="none" stroke="{INK}" '
            f'stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round">{teile}</g></svg>\n')


if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'ico'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'bg'), exist_ok=True)
    for k, v in ICO.items():
        open(os.path.join(OUT, 'ico', k + '.svg'), 'w').write(svg(v))
    for k, v in BG.items():
        open(os.path.join(OUT, 'bg', k + '.svg'), 'w').write(bg(v))
    print(len(ICO), 'Icons,', len(BG), 'Hintergründe')
