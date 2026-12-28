#!/usr/bin/env python3
"""Jaquettes à imprimer (boîtier DVD, 273 x 183 mm) : docs/jaquettes/oric.pdf et neo6502.pdf, avec un aperçu PNG de chacune.
Usage : python3 tools/jaquettes.py [--dessiner]
--dessiner : refait aussi les illustrations illustration-*.png (images du prince de Neo6502POP). Sans cette option, celles du dossier sont
utilisées telles quelles : on peut donc les remplacer par d'autres images verticales. Chrome fabrique le PDF ; pdftoppm, l'aperçu."""
import argparse
import math
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "docs/jaquettes"
L, H = 160, 226                     # illustration : un pixel mesure 0,81 mm
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def seuil(x, y):
    return (BAYER[y % 4][x % 4] + 0.5) / 16


def prince(numero):
    """Points allumés de l'image NUMERO de IMG.CHTAB1, tournée vers la droite, et points de sa silhouette pleine."""
    import sys
    sys.path.insert(0, str(RACINE / "tools"))
    from neo import POP_NEO
    sys.path.insert(0, str(POP_NEO / "tools"))
    from popdata import imgtab
    image = next(i for i in imgtab.load("IMG.CHTAB1") if i.index == numero)
    im = imgtab.to_pil(imgtab.render_mono(image)).convert("1")
    larg, haut = im.size
    clairs = {(larg - 1 - x, y) for x in range(larg) for y in range(haut) if im.getpixel((x, y))}
    pleins = clairs | {(x, y) for x in range(larg) for y in range(haut) if (x - 1, y) in clairs and (x + 1, y) in clairs}
    return clairs, pleins, larg, haut


def poser(px, numero, x0, sol, clair, ombre, contour):
    clairs, pleins, larg, haut = prince(numero)
    y0 = sol - haut
    for x, y in pleins:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in pleins:
                    px[x0 + x + dx, y0 + y + dy] = contour
    for p in pleins:
        px[x0 + p[0], y0 + p[1]] = clair if p in clairs else ombre


def bulbe(cx, base, r):
    """{(x, y)} d'une coupole en bulbe et de sa flèche."""
    pts, h = set(), round(r * 1.7)
    for i in range(h + 1):
        w = r * math.sin(math.pi * (0.3 + 0.7 * i / h)) ** 0.8
        pts |= {(x, base - i) for x in range(round(cx - w), round(cx + w) + 1)}
    return pts | {(cx, base - h - k) for k in range(max(3, r // 2))}


def rect(x0, y0, x1, y1):
    return {(x, y) for x in range(x0, x1) for y in range(y0, y1)}


def minaret(cx, haut, larg):
    d = larg // 2
    return rect(cx - d, haut, cx + d + 1, H) | rect(cx - d - 2, haut, cx + d + 3, haut + 2) | rect(cx - d - 1, haut + 16, cx + d + 2, haut + 18) | bulbe(cx, haut, d + 1)


def mur(x0, x1, haut):
    return rect(x0, haut, x1, H) | {(x, y) for x in range(x0, x1) if (x - x0) % 6 < 3 for y in range(haut - 3, haut)}


def dessin_neo():
    """Nuit violette : le prince saute d'un toit à l'autre devant la pleine lune."""
    ciel = [(13, 10, 40), (26, 17, 66), (48, 26, 94), (82, 36, 116), (128, 50, 122), (178, 72, 112), (226, 112, 92)]
    im = Image.new("RGB", (L, H))
    px, alea = im.load(), random.Random(6502)
    for y in range(H):
        v = max(0, min(5.999, (y - 40) / 150 * 6))
        for x in range(L):
            px[x, y] = ciel[int(v) + (v % 1 > seuil(x, y))]
    for _ in range(120):
        x, y = alea.randrange(L), int(alea.random() ** 1.2 * 130)
        px[x, y] = alea.choice([(255, 255, 255), (170, 160, 220), (255, 226, 160)])
    cx, cy, r = 80, 124, 50
    lune = [(255, 236, 170), (255, 212, 112), (246, 176, 74), (222, 134, 62)]
    for y in range(cy - r - 7, cy + r + 8):
        for x in range(cx - r - 7, cx + r + 8):
            d = math.hypot(x - cx, y - cy)
            if 0 <= x < L and r < d <= r + 7 and (r + 7 - d) / 12 > seuil(x, y):
                px[x, y] = (196, 92, 118)
            if 0 <= x < L and d <= r:
                v = 0.15 + 1.5 * max(0, (x - cx) * 0.5 + (y - cy)) / r
                v += sum(0.7 for mx, my, mr in ((-24, -20, 9), (-8, -34, 5), (20, -26, 7), (-34, 4, 5), (28, 12, 6), (-12, 28, 8)) if math.hypot(x - cx - mx, y - cy - my) < mr)
                v = min(2.999, v)
                px[x, y] = lune[int(v) + (v % 1 > seuil(x, y))]
    loin = mur(0, L, 186) | minaret(22, 158, 4) | minaret(136, 152, 4) | bulbe(52, 184, 13) | bulbe(80, 180, 17) | bulbe(110, 184, 13) | rect(66, 180, 95, 190)
    for x, y in loin:
        if 0 <= x < L and 0 <= y < H:
            px[x, y] = (58, 28, 88) if (x + y) % 2 or y > 200 else (72, 34, 100)
    pres = mur(0, 46, 172) | mur(116, L, 178) | minaret(8, 112, 8) | minaret(151, 104, 8) | bulbe(30, 170, 9) | rect(0, 208, L, H)
    for x, y in pres:
        if 0 <= x < L and 0 <= y < H:
            px[x, y] = (18, 10, 38)
    for x0, x1, y in ((0, 46, 172), (116, L, 178)):
        for x in range(x0, x1):
            if (x - x0) % 6 < 3:
                px[x, y - 3] = (150, 74, 110)
    for x, y in ((14, 186), (30, 186), (128, 192), (144, 192), (8, 128), (151, 120), (50, 202), (80, 200), (110, 202)):
        for dx in range(-1, 2):
            for dy in range(5):
                if dy or not dx:
                    px[x + dx, y + dy] = (255, 176, 66) if dy < 3 else (232, 120, 44)
    poser(px, 37, 64, 142, (255, 255, 255), (196, 180, 214), (30, 14, 52))
    return im


def dessin_oric():
    """Les huit couleurs de l'Oric, sans mélange : le prince court devant un sablier géant, dans un cachot."""
    N, R, V, J, B, M, C, W = [(255 * (k & 1), 255 * (k >> 1 & 1), 255 * (k >> 2 & 1)) for k in range(8)]
    im = Image.new("RGB", (L, H), N)
    px = im.load()
    for y in range(70, 184):                                     # murs de pierre, en trame bleue, autour de l'arche
        rang, dans = divmod(y - 70, 14)
        for x in range(L):
            bord = 60 - (max(0, 118 - y) / 50) ** 2 * 60
            if abs(x - 79.5) < bord:
                continue
            joint = dans == 0 or (x + rang % 2 * 12) % 24 == 0
            force = 0.62 if abs(x - 79.5) > bord + 3 else 1
            if not joint and force * min(1, (y - 66) / 45) > seuil(x, y):
                px[x, y] = B if force < 1 else C
    cx, haut, bas = 79.5, 84, 174
    milieu = (haut + bas) / 2
    for y in range(haut, bas):                                   # sablier
        t = abs(y - milieu) / (bas - milieu)
        w = 2.5 + 33 * min(1, t * 1.15) ** 1.25 * (1 if t < 0.87 else math.sqrt(max(0, 1 - ((t - 0.87) / 0.13) ** 2 * 0.35)))
        for x in range(L):
            d = abs(x - cx)
            if d > w:
                continue
            verre = d > w - 1.6
            sable = (y < milieu and y > haut + 27) or (y >= milieu and y > bas - 27 + d * 0.62) or (y > milieu and d < 1)
            if verre:
                px[x, y] = W
            elif sable:
                px[x, y] = J if 0.92 - 0.75 * max(0, (x - cx) / w) > seuil(x, y) else R
            elif x - cx < -w * 0.55 and seuil(x, y) < 0.3:
                px[x, y] = C
    for y0 in (haut - 9, bas):
        for y in range(y0, y0 + 9):
            for x in range(38, 122):
                if y in (y0, y0 + 8) or 40 <= x < 120:
                    px[x, y] = J if y - y0 in (0, 1, 7, 8) or (x + y) % 3 else R
    for x0 in (41, 115):
        for y in range(haut, bas):
            for x in range(x0, x0 + 4):
                px[x, y] = J if x < x0 + 2 else (R if (x + y) % 2 else N)
    for x0 in (10, 149):                                         # torches
        for y in range(118, 134):
            for x in range(x0 - 1 - (y < 121) * 2, x0 + 2 + (y < 121) * 2):
                px[x, y] = W
        for y in range(98, 118):
            w = 4.5 * math.sin(math.pi * ((y - 96) / 23) ** 1.6) + 0.5
            for x in range(x0 - 6, x0 + 7):
                d = abs(x - x0 - math.sin(y * 0.6))
                if d <= w + 1:
                    px[x, y] = N if d > w else J if d < w * 0.55 else R
    for y in range(182, H):                                      # sol
        for x in range(L):
            px[x, y] = C if y in (182, 183) else B if (1 - (y - 184) / 24) * 0.7 > seuil(x, y) else N
    poser(px, 12, 62, 201, W, N, N)
    return im


COMMUN = """
@page { size: 273mm 183mm; margin: 0 }
* { box-sizing: border-box; margin: 0; padding: 0 }
body { width: 273mm; height: 183mm; display: flex; overflow: hidden; -webkit-print-color-adjust: exact; print-color-adjust: exact; font: 8.6pt/1.38 Lato, sans-serif }
img { display: block; image-rendering: pixelated }
.dos, .face { width: 129.5mm; height: 183mm; position: relative; overflow: hidden; flex: none }
.tranche { width: 14mm; height: 183mm; flex: none; position: relative }
.tranche div { position: absolute; top: 0; left: 14mm; width: 183mm; height: 14mm; transform: rotate(90deg); transform-origin: 0 0; display: flex; align-items: center; justify-content: space-between; padding: 0 9mm; white-space: nowrap }
.face > img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover }
.titre { position: absolute; top: 9mm; left: 0; right: 0; text-align: center; font-family: "Linux Libertine Display O", "Linux Libertine O", serif; line-height: .86 }
.titre b { display: block; font-weight: normal; font-size: 62pt; letter-spacing: -.5pt } .titre i { display: block; font-size: 23pt; line-height: 1 }
.pied { position: absolute; left: 0; right: 0; bottom: 0; padding: 0 9mm 7mm; display: flex; justify-content: space-between; align-items: flex-end }
.dos { padding: 9mm 9mm 7mm; display: flex; flex-direction: column; justify-content: space-between }
h1 { font: 22pt/1.05 "Linux Libertine Display O", "Linux Libertine O", serif; margin-bottom: 2.5mm }
.vues { display: grid; grid-template-columns: 1fr 1fr; gap: 2.5mm } .vues img { width: 100%; height: 37mm; object-fit: contain; background: #000 }
.bas { display: grid; grid-template-columns: 1.55fr 1fr; gap: 4mm } h2 { font-size: 8.6pt; margin-bottom: .8mm }
li { list-style: none; padding-left: 3mm; text-indent: -3mm } li::before { content: "■"; font-size: 5pt; vertical-align: 1.5pt; display: inline-block; width: 3mm; text-indent: 0 }
.droits { font-size: 6.2pt; line-height: 1.35 }
"""

PAGES = {
    "neo6502": {
        "style": """
html, body { background: #120a26; color: #ece4f4 } .dos { background: linear-gradient(#1a1142, #120a26 45%, #2c1746) }
.tranche { background: #120a26; color: #ffd470 } .titre, h1, h2 { color: #ffd470 } .titre { text-shadow: 0 .7mm 0 #7a2f2a } li::before { color: #e08a3e }
.vues img { border: .5mm solid #e0a24a } .droits { color: #b9a9cf } .pied { color: #ffd470 }
.machine { font: bold 25pt/1 Lato; letter-spacing: .5pt } .petit { font-size: 9pt; text-align: right; color: #ece4f4 }""",
        "machine": '<div class="machine">Neo6502</div><div class="petit">Clé USB<br>14 niveaux en couleurs</div>',
        "tranche": '<span style="font:bold 13pt Lato">Neo6502</span>',
        "accroche": "Une heure pour sauver la princesse",
        "texte": """En l’absence du sultan, le vizir Jaffar règne par la terreur. La princesse a une heure pour choisir : l’épouser ou mourir.
Au fond des cachots, vous êtes son seul espoir. Courez, sautez, trouvez une épée, et remontez jusqu’au palais avant le dernier grain de sable.""",
        "vues": ["neo-titre", "neo-vizir", "neo-niveau1", "neo-niveau4"],
        "plus": ["14 niveaux, des cachots au palais", "Animation et règles du jeu Apple II d’origine", "Textes de l’histoire et scènes de la princesse",
                 "Musique du titre et des scènes, bruitages", "Touches et volume réglables, pause"],
        "config": ["Carte Neo6502, firmware Trinity", "Clé USB", "Clavier ou manette USB"],
        "note": "Jeu vérifié dans l’émulateur Trinity ; essais partiels sur la carte.",
    },
    "oric": {
        "style": """
html, body { background: #000; color: #fff } .vues img { height: 44mm !important } .tranche { background: #000; color: #ff0; border-left: .3mm solid #0ff; border-right: .3mm solid #0ff }
.titre, h1 { color: #ff0 } .titre i { color: #0ff } h2 { color: #0ff } li::before { color: #f00 } .vues img { border: .5mm solid #0ff } .droits { color: #ccc }
.machine { font: bold 21pt/1 Lato; color: #fff } .petit { font-size: 10pt; font-weight: bold; color: #000; background: #ff0; padding: 1mm 2.5mm }
.pied { padding-bottom: 10mm } .barre { position: absolute; left: 0; right: 0; bottom: 0; height: 4mm; display: flex } .barre s { flex: 1 }""",
        "machine": '<div class="machine">Oric-1 &amp; Atmos</div><div class="petit">avec LOCI</div>',
        "tranche": '<span style="font:bold 11.5pt Lato;color:#fff">Oric-1 &amp; Atmos <span style="color:#0ff">avec LOCI</span></span>',
        "accroche": "60 minutes. 14 niveaux. Une épée.",
        "texte": """Enfermé dans les cachots du vizir Jaffar, vous avez une heure pour rejoindre la princesse. Dalles piégées, herses, tranchoirs et gardes
vous barrent la route. Le code du jeu Apple II de Jordan Mechner tourne ici sur le 6502 de votre Oric, en haute résolution.""",
        "vues": ["oric-titre", "oric-vizir", "oric-niveau1", "oric-niveau4"],
        "plus": ["14 niveaux, des cachots au palais", "Animation et règles du jeu Apple II d’origine", "Scène du vizir, scènes de la princesse, épilogue",
                 "Airs originaux et bruitages sur la puce AY", "Choix du niveau au menu"],
        "config": ["Oric-1 (48 Ko) ou Oric Atmos", "Carte LOCI (indispensable)", "Clé USB et POP.TAP"],
        "note": "Jeu vérifié dans l’émulateur Phosphoric ; pas encore essayé sur un Oric réel.",
    },
}
DROITS = """Portage amateur réalisé par bmarty, 2026. D’après <i>Prince of Persia</i>, créé par Jordan Mechner (Apple II, 1989), dont le code source a été publié
par son auteur. <i>Prince of Persia</i> est une marque d’Ubisoft, qui n’est pas associée à ce portage."""


def page(nom):
    p = PAGES[nom]
    puces = lambda l: "<ul>" + "".join(f"<li>{x}</li>" for x in l) + "</ul>"
    barre = '<div class="barre">' + "".join(f'<s style="background:{c}"></s>' for c in ("#f00", "#0f0", "#ff0", "#00f", "#f0f", "#0ff", "#fff")) + "</div>"
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Prince of Persia, jaquette {nom}</title><style>{COMMUN}{p['style']}</style>
<section class="dos"><div><h1>{p['accroche']}</h1><p>{p['texte']}</p></div>
<div class="vues">{"".join(f'<img src="captures/{v}.png">' for v in p['vues'])}</div>
<div class="bas"><div><h2>Dans cette version</h2>{puces(p['plus'])}</div><div><h2>Il vous faut</h2>{puces(p['config'])}</div></div>
<p class="droits">{p['note']}<br>{DROITS}</p></section>
<section class="tranche"><div><span style="font:21pt 'Linux Libertine Display O',serif">Prince of Persia</span>{p['tranche']}</div></section>
<section class="face"><img src="illustration-{nom}.png"><div class="titre"><b>Prince</b><i>of</i><b>Persia</b></div>
<div class="pied">{p['machine']}</div>{barre if nom == "oric" else ""}</section></html>"""


def fabriquer(nom):
    chrome = next(c for c in map(shutil.which, ("google-chrome", "chromium", "chromium-browser")) if c)
    html, pdf = DOSSIER / f"{nom}.html", DOSSIER / f"{nom}.pdf"
    html.write_text(page(nom), encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="jaquette-") as profil:
        subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={profil}", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", html.as_uri()],
                       check=True, capture_output=True, timeout=120)
    subprocess.run(["pdftoppm", "-r", "150", "-png", "-singlefile", str(pdf), str(DOSSIER / nom)], check=True)
    return pdf


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dessiner", action="store_true", help="refaire aussi les illustrations")
    if ap.parse_args().dessiner:
        for nom, dessin in (("neo6502", dessin_neo), ("oric", dessin_oric)):
            dessin().resize((L * 8, H * 8), Image.NEAREST).save(DOSSIER / f"illustration-{nom}.png", optimize=True)
    for nom in PAGES:
        print(fabriquer(nom))
