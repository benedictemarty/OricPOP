#!/usr/bin/env python3
"""Dessine les textes de l'histoire : assets/texte1.png et texte2.png (avant et après la scène du vizir), texte3.png (victoire), 240 x 200, noir et blanc.
Les écrans d'origine ne sont pas dans les sources publiées : le texte et la disposition sont repris de captures du jeu sur Apple II.
Usage : python3 tools/textes_image.py   (les images produites sont versionnées : les polices ne servent qu'ici)"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parent.parent
POLICES = [ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", n) for n in range(14, 9, -1)]
LETTRINE = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/P052-Bold.otf", 52)
GAUCHE = 14
# lettrine, son retrait et le nombre de lignes qu'elle décale, première ligne de base, interligne, lignes
TEXTES = (
    ("I", 40, 2, 42, 19, ("n the Sultan's absence", "the Grand Vizier JAFFAR", "rules with the iron fist of", "tyranny.  Only one obstacle", "remains between Jaffar and",
               "the throne: the Sultan's", "beautiful young daughter. . . .")),
    ("m", 70, 2, 42, 19, ("arry Jaffar . . . or die", "within the hour.  All", "the Princess's hopes now", "rest on the brave youth she", "loves.  Little does she know",
               "that he is already a prisoner", "in Jaffar's dungeons. . . .")),
    ("t", 42, 3, 34, 19, ("he tyrant Jaffar lies dead, his", "power shattered.  Through-", "out the land the people of", "Persia hail their Princess... and the",
                          "brave youth who saved her from the", "forces of darkness.  No longer a", "stranger, he shall from this day forth", "be known as... PRINCE OF PERSIA.")),
)


def dessiner(lettrine, retrait, decalees, haut, interligne, lignes):
    """La plus grande taille où toutes les lignes tiennent."""
    x = [retrait if k < decalees else GAUCHE for k in range(len(lignes))]
    police = next(p for p in POLICES if all(a + p.getlength(l) <= 238 for a, l in zip(x, lignes)))
    img = Image.new("1", (240, 200))
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    for k, ligne in enumerate(lignes):
        d.text((x[k], haut + interligne * k), ligne, font=police, fill=1, anchor="ls")
    pied = haut + interligne * (decalees - 1)
    if lettrine == "I":                                   # un pilier, avec une pointe en haut à gauche
        d.rectangle((22, pied - 28, 34, pied), fill=1)
        d.polygon(((18, pied - 28), (24, pied - 28), (24, pied - 24)), fill=1)
    else:
        d.text((GAUCHE, pied), lettrine, font=LETTRINE.font_variant(size=66) if lettrine == "t" else LETTRINE, fill=1, anchor="ls")
    for y in (8, 9, 182, 183):
        d.line((12, y, 239, y), fill=1)
    return img


if __name__ == "__main__":
    for n, texte in enumerate(TEXTES, 1):
        dessiner(*texte).save(RACINE / f"assets/texte{n}.png")
