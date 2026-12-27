#!/usr/bin/env python3
"""Dessine les deux textes de l'histoire, montrés avant et après la scène du vizir : assets/texte1.png et texte2.png, 240 x 200, noir et blanc.
Les écrans d'origine ne sont pas dans les sources publiées : le texte et la disposition sont repris de captures du jeu sur Apple II.
Usage : python3 tools/textes_image.py   (les images produites sont versionnées : les polices ne servent qu'ici)"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parent.parent
POLICE = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 14)
LETTRINE = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/P052-Bold.otf", 52)
GAUCHE, HAUT, INTERLIGNE = 16, 42, 19
TEXTES = (
    ("I", 40, ("n the Sultan's absence", "the Grand Vizier JAFFAR", "rules with the iron fist of", "tyranny.  Only one obstacle", "remains between Jaffar and",
               "the throne: the Sultan's", "beautiful young daughter. . . .")),
    ("m", 70, ("arry Jaffar . . . or die", "within the hour.  All", "the Princess's hopes now", "rest on the brave youth she", "loves.  Little does she know",
               "that he is already a prisoner", "in Jaffar's dungeons. . . .")),
)


def dessiner(lettrine, retrait, lignes):
    img = Image.new("1", (240, 200))
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    for k, ligne in enumerate(lignes):
        d.text((retrait if k < 2 else GAUCHE, HAUT + INTERLIGNE * k), ligne, font=POLICE, fill=1, anchor="ls")
        assert d.textbbox((retrait if k < 2 else GAUCHE, 0), ligne, font=POLICE, anchor="ls")[2] <= 238, ligne
    pied = HAUT + INTERLIGNE
    if lettrine == "I":                                   # un pilier, avec une pointe en haut à gauche
        d.rectangle((22, pied - 28, 34, pied), fill=1)
        d.polygon(((18, pied - 28), (24, pied - 28), (24, pied - 24)), fill=1)
    else:
        d.text((GAUCHE, pied), lettrine, font=LETTRINE, fill=1, anchor="ls")
    for y in (8, 9, 182, 183):
        d.line((12, y, 239, y), fill=1)
    return img


if __name__ == "__main__":
    for n, texte in enumerate(TEXTES, 1):
        dessiner(*texte).save(RACINE / f"assets/texte{n}.png")
