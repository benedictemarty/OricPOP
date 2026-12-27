"""Rejeu des listes de dessin : les listes bg, wipe et fg de chaque image du jeu, relevées dans l'émulateur, sont redessinées en Python,
avec les images d'origine (écran de l'Apple II, 7 pixels par octet) et avec celles de l'Oric, sans les personnages. Compare le décor
obtenu image après image à celui d'un redessin complet : dit si une trace vient du code d'origine ou du portage."""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construire as co  # noqa: E402
import images_oric as io  # noqa: E402
import phosphoric as ph  # noqa: E402
import salle_oric as so  # noqa: E402
from popdata import room  # noqa: E402

MAX_LISTE = 100


def relever(modules, niveau, depart, touche, trames):
    """[(genCLS, wipe [(x, y, h, w)], bg, fg [(image, x, y, op)])] à chaque appel de oric_drawall : début de niveau, TRAMES images, puis (à partir
    de l'indice rendu) le redessin complet de l'état final."""
    d = Path(tempfile.mkdtemp(prefix="rejeu-"))
    libs, programme, lab = co.assembler_jeu(modules, d, niveau, jeu=False, trames=trames, touche=touche)
    cle = co.cle_salles(niveau, range(1, 25))
    s = {n: co.symbole(modules, n) for n in ("genCLS", "wipeX", "wipeY", "wipeH", "wipeW", "bgX", "bgY", "bgIMG", "bgOP", "fgX", "fgY", "fgIMG", "fgOP")}
    e = ph.Emu(cle)
    releves, complet = [], None

    def lire(nom, n):
        return bytes.fromhex(e.cmd(f"read {s[nom]:X} {n:X}")[3:].replace(" ", ""))
    try:
        co.charger(e, d, co.segments(modules, niveau, co.niveau_brut(niveau, depart=depart), libs, programme), lab["debut"])
        for p in ("oric_drawall", "fin", "fin2"):
            e.cmd(f"break {lab[p]:X}")
        while True:
            e.cmd("continue")
            pc = int(re.search(r"pc=\$?([0-9A-Fa-f]+)", e.attendre("EVT stopped")).group(1), 16)
            if pc == lab["fin2"]:
                return releves, complet
            if pc == lab["fin"]:
                complet = len(releves)
                e.cmd(f"set PC {lab['redo']:X}")
                continue
            nw, nb, nf = (lire(g + "X", 1)[0] for g in ("wipe", "bg", "fg"))
            w = [lire("wipe" + c, nw + 1)[1:] for c in "XYHW"]
            b, f = ([lire(g + c, n + 1)[1:] for c in ("IMG", "X", "Y", "OP")] for g, n in (("bg", nb), ("fg", nf)))
            releves.append((lire("genCLS", 1)[0], list(zip(*w)), list(zip(*b)), list(zip(*f))))
    finally:
        e.fin()


def rendre_apple(releves, niveau, data):
    """Lignes d'octets de l'écran de l'Apple II."""
    tables = room.bg_tables(data, niveau)
    ecran = room.Screen(data.masks)
    for cls, wipe, bg, fg in releves:
        if cls:
            ecran = room.Screen(data.masks)
        for x, y, h, larg in wipe:
            for ligne in range(max(0, y - h + 1), min(192, y + 1)):
                for c in range(x, min(40, x + larg)):
                    ecran.mem[ligne][c] = 0
        for img, x, y, op in (*bg, *fg):
            tab, k = tables[img >> 7], img & 0x7F
            if 1 <= k <= len(tab):
                (ecran.fastmask(tab[k - 1], x, y) if op == room.MASK else ecran.fastlay(tab[k - 1], x, y, op))
    return [[b & 0x7F for b in ligne] for ligne in ecran.mem]


def rendre_oric(releves, images):
    ecran = bytes([so.BLANC]) * (192 * 40)
    for cls, wipe, bg, fg in releves:
        mem = bytearray(ecran if not cls else bytes([so.BLANC]) * (192 * 40))
        for x, y, h, larg in wipe:
            for ligne in range(max(0, y - h + 1), min(192, y + 1)):
                mem[ligne * 40 + x:ligne * 40 + min(40, x + larg)] = bytes([so.BLANC]) * (min(40, x + larg) - x)
        ecran = so.rendre([(img >> 7, img & 0x7F, x, y, op) for img, x, y, op in (*bg, *fg) if (img >> 7, img & 0x7F) in images], images, bytes(mem))
    return ecran


def ecarts(modules, niveau, depart, touche, trames, data=None):
    """(cellules qui diffèrent avec les images de l'Apple II, avec celles de l'Oric), hors flammes : [(ligne, colonne)]."""
    data = data or room.Data()
    releves, k = relever(modules, niveau, depart, touche, trames)
    flammes = {(x, y) for r in releves for img, x, y, _ in r[2] if (img >> 7, img & 0x7F) in {(0, f) for f in io.FLAMMES}}
    images = io.lire_fichier(io.fichier_salle(niveau, depart[0], data))
    a1, a2 = rendre_apple(releves[:k], niveau, data), rendre_apple(releves[k:], niveau, data)
    o1, o2 = rendre_oric(releves[:k], images), rendre_oric(releves[k:], images)

    def flamme(y, c):
        return any(fx <= c <= fx + 1 and fy - 20 <= y <= fy + 1 for fx, fy in flammes)
    apple = [(y, c) for y in range(192) for c in range(40) if a1[y][c] != a2[y][c] and not flamme(y, c)]
    oric = [(y, c) for y in range(192) for c in range(40) if o1[y * 40 + c] != o2[y * 40 + c] and not flamme(y, c)]
    return apple, oric
