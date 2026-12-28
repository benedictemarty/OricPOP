"""Écran titre et menu (src/titre.s) : image assets/titre.png, police de la ROM de l'Atmos, prince qui court (images d'origine 7 à 14 de
IMG.CHTAB1), musique de Neo6502POP (tools/titre_build.py, air original) convertie pour le PSG. Utilisé par boot_oric.py."""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
from neo import POP_NEO  # noqa: E402
import images_oric as io  # noqa: E402
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402
sys.path.insert(0, str(POP_NEO / "tools"))
import titre_build as tb  # noqa: E402
from popdata import imgtab  # noqa: E402

DONNEES = 0x1000                    # police, prince et musique, après le programme
SOL, HAUT_COURSE = 148, 44          # le prince court sur les lignes 104 à 147
CYCLE = 48                          # pixels parcourus en 8 images (44,6 dans le jeu : arrondi à 8 octets)
COULEURS = ((0, 44, 3), (44, 104, 6), (104, 148, 7), (148, 152, 6), (152, 200, 3))     # (première ligne, fin, encre)
# « PERSIA » (cases 14 à 35) est à côté de la lune et du grand minaret : sur ces lignes, l'encre change dans une case vide
ENCRES = ((44, 58, range(13, 8, -1), 3), (44, 58, range(36, 37), 6))     # (première ligne, fin, cases possibles, encre)
VOLUMES = (12, 9, 10)


def image():
    """Écran de 8000 octets ; la colonne 0 porte la couleur de l'encre de la ligne ; ENCRES la change en cours de ligne."""
    img = Image.open(RACINE / "assets/titre.png").convert("1")
    assert img.size == (240, 200)
    px = img.load()
    out = bytearray(0x40 | sum((px[c * 6 + p, y] != 0) << (5 - p) for p in range(6)) for y in range(200) for c in range(40))
    for a, b, encre in COULEURS:
        for y in range(a, b):
            out[y * 40] = encre
    for a, b, cases, encre in ENCRES:
        for y in range(a, b):
            out[y * 40 + next(c for c in cases if out[y * 40 + c] == 0x40)] = encre
    return bytes(out)


def police():
    """96 caractères de 8 lignes, de l'espace à $7F."""
    return Path(ph.ROM).read_bytes()[0xFC78 - 0xC000:][:768]


def course():
    """(largeur d'une case en octets, 8 cases, avance en octets après chaque image). Une case efface la place de la précédente."""
    table = {i.index: i for i in imgtab.load("IMG.CHTAB1")}
    images, x, somme = [], 0, sum(tb.RUN_STEPS)
    for numero, pas in zip(tb.RUN_IMAGES, tb.RUN_STEPS):
        lignes = [list(reversed(l)) for l in io.reduire(table[numero], "seuil")]      # tourné vers la droite
        while not any(l[0] for l in lignes):
            lignes = [l[1:] for l in lignes]
        images.append((lignes, round(x * CYCLE / somme) + (numero not in tb.RUN_EVEN)))     # bord droit
        x += pas
    marge = max(len(l[0]) for l, _ in images) + 12
    larg = -(-(marge + 6) // 6)
    cases, avances = [], []
    for k, (lignes, droite) in enumerate(images):
        octet = droite // 6
        suivant = images[k + 1][1] // 6 if k < 7 else (CYCLE + images[0][1]) // 6
        avances.append(suivant - octet)
        px = [[0] * (larg * 6) for _ in range(HAUT_COURSE)]
        x0, y0 = marge + droite % 6 - len(lignes[0]), HAUT_COURSE - len(lignes)
        for y, l in enumerate(lignes):
            for x1, v in enumerate(l):
                px[y0 + y][x0 + x1] |= v
        cases.append(bytes(0x40 | sum(l[c * 6 + p] << (5 - p) for p in range(6)) for l in px for c in range(larg)))
    return larg, cases, avances


def musique():
    """Trois voies : suites d'événements (période sur 2 octets, volume, durée en centièmes), closes par une durée nulle."""
    voies = []
    for voie, (tons, volume) in enumerate(zip(tb.channels()[:3], VOLUMES)):
        out = bytearray()
        for f, cs, genre in tons:
            if voie == 2:
                periode = 28 if f < 1000 else 4                 # doum grave, tek aigu
            else:
                periode = min(4095, round(1_000_000 / (16 * f)))
            assert 0 < cs < 256
            out += periode.to_bytes(2, "little") + bytes((0 if genre == 2 else volume, cs))
        voies.append(bytes(out) + bytes(4))
    return voies


def ligne_version():
    """Première ligne de la page « à propos », sur 38 caractères : la version vient du fichier VERSION."""
    return f"ORICPOP, VERSION {(RACINE / 'VERSION').read_text().strip()}".center(38)


def segments(niveau, chargeur):
    """Segments (adresse, octets) de MENU.BIN ; CHARGEUR : étiquettes de src/boot.s. Rend aussi les étiquettes du programme."""
    larg, cases, avances = course()
    blocs = [police(), *cases, *musique()]
    adresses, a = [], DONNEES
    for b in blocs:
        adresses.append(a)
        a += len(b)
    assert a <= 0x9FFF
    run, mus = adresses[1:9], adresses[9:]
    octets = lambda nom, v: f"{nom}: .byte " + ", ".join(str(x) for x in v)
    d = Path(tempfile.mkdtemp(prefix="titre-"))
    (d / "titre.bin").write_bytes(b"".join(blocs))
    valeurs = {"DONNEES": DONNEES, "POLICE": adresses[0], "RUN_W": larg, "RUN_H": HAUT_COURSE, "RUN_Y": SOL - HAUT_COURSE, "NIVEAU0": niveau,
               "CHOIX": ro.CHOIX, "MUET": ro.MUET, "B_RELIRE": chargeur["relire"], "B_OP": chargeur["op"], "B_FERMER": chargeur["fermer"], "B_FD": chargeur["fd"],
               "B_NOM": chargeur["nom"], "B_NOM_L": chargeur["nom_fin"] - chargeur["nom"]}
    source = (RACINE / "src/titre.s").read_text(encoding="utf-8")
    (d / "titredata.inc").write_text("".join(f"{n} = {v}\n" for n, v in valeurs.items()))
    tables = [octets("run_lo", [x & 255 for x in run]), octets("run_hi", [x >> 8 for x in run]), octets("run_pas", avances),
              octets("mus_l", [x & 255 for x in mus]), octets("mus_h", [x >> 8 for x in mus]),
              f's_a1: .text "{ligne_version()}"']
    (d / "titretab.inc").write_text("\n".join(tables) + "\n")
    assert '.include "titretab.inc"' in source
    binf, lab = ph.assembler(RACINE / "src/titre.s", include=d)
    return [(0x0600, binf.read_bytes()), (0xA000, image())], lab
