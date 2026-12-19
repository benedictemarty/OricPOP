#!/usr/bin/env python3
"""E4 : liste de dessin d'une salle pour src/decor.s, et rendu de référence en Python.

La liste vient des listes bg puis fore de SURE (rendu de référence de Neo6502POP). Les entrées « mid »
(bulles des fioles, dessinées avec un décalage de 0 à 6 pixels) ne sont pas dessinées par ce livrable.
Format de la liste : octet n, puis par entrée : décalage de l'en-tête de l'image dans le fichier d'images,
colonne, ligne du bas, mode (0 ET, 1 OU, 2 STA, 4 MASQUE)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import images_oric as io  # noqa: E402
from popdata import room  # noqa: E402

BLANC = 0x40
LIGNES, COLS = 192, 40


def entrees(niveau, salle, data=None):
    """[(table, index, x, yco, mode)] dans l'ordre de dessin (bg puis fore)."""
    listes = room.build_lists(niveau, salle, data)
    return [(e.image >> 7, e.image & 0x7F, e.x, e.y, e.op) for g in (listes.back, listes.fore) for e in g]


def liste(niveau, salle, data=None):
    """(octets de la liste, octets du fichier d'images) de la salle."""
    data = data or room.Data()
    fichier = io.fichier_salle(niveau, salle, data)
    n = fichier[0]
    place = {(fichier[1 + 6 * k], fichier[2 + 6 * k]): 1 + 6 * k for k in range(n)}
    es = entrees(niveau, salle, data)
    sortie = bytearray([len(es)])
    for table, idx, x, y, op in es:
        assert 1 <= y <= 191 and x <= 39, (x, y)
        assert place[(table, idx)] <= 255, "la liste .LST code le décalage d'en-tête sur un octet (drawall.s n'a pas cette limite)"
        sortie += bytes([place[(table, idx)], x, y, op])
    return bytes(sortie), fichier


def reference(niveau, salle, data=None):
    """Écran attendu : 192 lignes de 40 octets, calculé sans le code 6502."""
    lst, fichier = liste(niveau, salle, data)
    return rendre(entrees(niveau, salle, data), io.lire_fichier(fichier))


def rendre(es, images, depart=None):
    """Écran attendu pour les entrées ES [(table, index, x, yco, mode)] et les IMAGES du fichier de la salle,
    à partir de l'écran DEPART (octets ; sinon un écran blanc)."""
    mem = [[BLANC] * COLS for _ in range(LIGNES)] if depart is None else \
        [list(depart[i * COLS:(i + 1) * COLS]) for i in range(LIGNES)]
    for table, idx, x, y, op in es:
        larg, haut, octets = images[(table, idx)]
        for i in range(haut):
            ligne = y - i
            if ligne < 0:
                break
            src = octets[(haut - 1 - i) * larg:(haut - i) * larg]
            for k, b in enumerate(src):
                if x + k >= COLS:
                    continue
                m = mem[ligne][x + k]
                mem[ligne][x + k] = (m & b if op == 0 else m | b if op == 1 else b if op == 2
                                     else m & (b ^ 0x3F))
    return bytes(v for l in mem for v in l)


def png(ecran, chemin, zoom=3):
    """Écran de 192 x 40 octets en PNG (pixel Oric 6 par octet, étiré à 4:3)."""
    from PIL import Image
    im = Image.new("L", (COLS * 6, LIGNES))
    for y in range(LIGNES):
        for c in range(COLS):
            b = ecran[y * COLS + c]
            for p in range(6):
                im.putpixel((c * 6 + p, y), 255 if b & (1 << (5 - p)) else 0)
    im.resize((im.width * zoom, int(im.height * zoom * 1.04)), Image.NEAREST).save(chemin)


def ecrire_cle(dossier, salles):
    """Écrit POP/NNSS.BIN (images) et POP/NNSS.LST (liste de dessin) de chaque (niveau, salle) dans `dossier`."""
    pop = Path(dossier) / "POP"
    pop.mkdir(parents=True, exist_ok=True)
    data = room.Data()
    for niveau, salle in salles:
        lst, img = liste(niveau, salle, data)
        (pop / f"{niveau:02d}{salle:02d}.BIN").write_bytes(img)
        (pop / f"{niveau:02d}{salle:02d}.LST").write_bytes(lst)
