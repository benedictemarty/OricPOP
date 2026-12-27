#!/usr/bin/env python3
"""Dessine l'image de l'écran titre : assets/titre.png, 240 x 200, noir et blanc. Palais persan la nuit, lune, titre.
Les lignes 104 à 147 restent noires (le prince y court), et 152 à 199 aussi (menu) : voir src/titre.s.
Usage : python3 tools/titre_image.py [--font FICHIER.ttf]   (l'image produite est versionnée : la police ne sert qu'ici)"""
import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "assets/titre.png"
POLICE = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
L, H, K = 240, 200, 4               # dessin agrandi K fois, puis réduit
PIED = 104                          # bas du palais
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def masque(dessin):
    m = Image.new("L", (L * K, H * K), 0)
    dessin(ImageDraw.Draw(m))
    return m.resize((L, H), Image.BOX).point(lambda v: 255 * (v > 110))


def rect(d, x0, y0, x1, y1):
    d.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], fill=255)


def coupole(d, cx, base, r, fleche):
    """Bulbe : large au tiers de sa hauteur, resserré à sa base, pointu en haut."""
    bord = [(r * math.sin(math.pi * (0.3 + 0.7 * i / 40)) ** 0.8, base - i / 40 * r * 1.7) for i in range(41)]
    d.polygon([((cx - w) * K, y * K) for w, y in bord] + [((cx + w) * K, y * K) for w, y in reversed(bord)], fill=255)
    rect(d, cx - 0.5, base - r * 1.7 - fleche, cx + 0.5, base - r * 1.7 + 3)


def minaret(d, cx, haut, larg):
    rect(d, cx - larg / 2, haut, cx + larg / 2, PIED)
    for y in (haut, haut + (PIED - haut) * 0.4):
        rect(d, cx - larg / 2 - 2, y, cx + larg / 2 + 2, y + 2)
    coupole(d, cx, haut + 1, larg * 0.75, 6)


def creneaux(d, x0, x1, y):
    rect(d, x0, y, x1, PIED)
    for x in range(x0, x1, 6):
        rect(d, x, y - 3, x + 3, y)


def loin(d):
    creneaux(d, 6, 110, 94)
    for cx, r in ((24, 9), (58, 12), (90, 8)):
        rect(d, cx - r, 88, cx + r, 95)
        coupole(d, cx, 89, r, 6)
    minaret(d, 41, 72, 4)
    minaret(d, 76, 68, 4)


def pres(d):
    creneaux(d, 118, 240, 90)
    rect(d, 152, 80, 208, 92)
    coupole(d, 180, 81, 15, 7)
    coupole(d, 158, 81, 6, 5)
    coupole(d, 202, 81, 6, 5)
    minaret(d, 134, 64, 6)
    minaret(d, 227, 60, 6)


def fenetres(d):
    for cx, bas, w, h in ((180, 91, 7, 11), (168, 91, 4, 8), (192, 91, 4, 8), (134, 75, 2, 5), (227, 71, 2, 5),
                          (146, 101, 4, 7), (162, 101, 4, 7), (198, 101, 4, 7), (214, 101, 4, 7), (58, 101, 3, 6), (24, 101, 3, 6)):
        d.polygon([((cx - w / 2) * K, bas * K), ((cx - w / 2) * K, (bas - h * 0.6) * K), (cx * K, (bas - h) * K),
                   ((cx + w / 2) * K, (bas - h * 0.6) * K), ((cx + w / 2) * K, bas * K)], fill=255)


def lettres(texte, police, centre, y, ecart):
    def dessin(d):
        larg = [d.textlength(c, font=police) + ecart * K for c in texte]
        x = centre * K - (sum(larg) - ecart * K) / 2
        for c, w in zip(texte, larg):
            d.text((x, y * K), c, font=police, fill=255, anchor="ls")
            x += w
    return masque(dessin)


def dessiner(police=POLICE):
    img = Image.new("L", (L, H), 0)
    px, hasard = img.load(), random.Random(1989)
    for _ in range(75):
        px[hasard.randrange(8, L), int(hasard.random() ** 1.3 * 80)] = 255
    cx, cy, r = 32, 62, 15                              # lune, ombrée par trame
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if math.hypot(x - cx, y - cy) <= r:
                clair = 1.1 - 0.75 * max(0, (x - cx) + (y - cy)) / r
                clair -= sum(0.35 for mx, my, mr in ((-5, -5, 4), (4, 1, 3), (-3, 7, 4)) if math.hypot(x - cx - mx, y - cy - my) < mr)
                px[x, y] = 255 * (clair > BAYER[y % 4][x % 4] / 16)
    for m, trame in ((masque(loin), lambda x, y: x % 2 == 0 and y % 2 == 0), (masque(pres), lambda x, y: (x + y) % 2 == 0)):
        img.paste(0, mask=m.filter(ImageFilter.MaxFilter(3)))
        contour = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(3))).load()
        mp = m.load()
        for y in range(PIED):
            for x in range(L):
                if mp[x, y]:
                    px[x, y] = 255 * (trame(x, y) or (contour[x, y] and not mp[x, y - 1]))
    f = masque(fenetres)
    img.paste(0, mask=f.filter(ImageFilter.MaxFilter(3)))
    img.paste(255, mask=f)
    grand, petit = ImageFont.truetype(police, 33 * K), ImageFont.truetype(police, 26 * K)
    moyen = ImageFont.truetype(police, 11 * K)
    titre = lettres("P", grand, 51, 29, 0)
    for m in (lettres("RINCE", petit, 117, 29, 1), lettres("OF", moyen, 188, 29, 1), lettres("P", grand, 99, 58, 0), lettres("ERSIA", petit, 164, 58, 1)):
        titre = ImageChops.lighter(titre, m)
    img.paste(0, mask=titre.filter(ImageFilter.MaxFilter(5)))
    img.paste(255, mask=titre)
    d = ImageDraw.Draw(img)
    d.rectangle([0, PIED, L, H], fill=0)
    d.line([6, 148, L, 148], fill=255)                  # terrasse
    for x in range(6, L):
        for y in (149, 150):
            px[x, y] = 255 * ((x + y) % 2)
    d.rectangle([0, 0, 5, H], fill=0)                   # colonne 0 : attributs de couleur
    return img.convert("1", dither=Image.Dither.NONE)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--font", default=POLICE)
    SORTIE.parent.mkdir(exist_ok=True)
    dessiner(ap.parse_args().font).save(SORTIE, optimize=True)
    print(SORTIE)
