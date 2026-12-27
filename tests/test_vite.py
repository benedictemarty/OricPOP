"""Remplacements rapides (src/vite.s, src/copies.s) : le jeu donne les mêmes listes de dessin et les mêmes personnages que le code d'origine, image par image."""
import re
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo")
import construire as co  # noqa: E402
import relocate_oric as ro  # noqa: E402

DROITE, GAUCHE, HAUT, RIEN = (7, 0x10, 2), (5, 0x10, 2), (3, 0x10, 2), (0, 0, 0)
LISTES = {"bg": ("X", "Y", "IMG", "OP"), "fg": ("X", "Y", "IMG", "OP"), "wipe": ("X", "Y", "H", "W"),
          "mid": ("X", "OFF", "Y", "IMG", "OP", "TYP", "TAB", "CU", "CD", "CL", "CR")}


def sans_detours():
    """Modules d'origine, sans les remplacements de vite.s et copies.s."""
    garde = dict(ro.DETOURS)
    try:
        for cle in ro.ENTREES_VITE + ro.ENTREES_COPIES:
            del ro.DETOURS[cle]
        return ro.construire()
    finally:
        ro.DETOURS.clear()
        ro.DETOURS.update(garde)


@pytest.fixture(scope="module")
def versions():
    sans = sans_detours()
    return ro.construire(), sans


def etats(modules, niveau, depart, touche, trames):
    """À chaque image : les listes, les variables de page zéro des personnages et les tampons de redessin."""
    d = Path(tempfile.mkdtemp(prefix="vite-"))
    libs, programme, lab = co.assembler_jeu(modules, d, niveau, jeu=False, trames=trames, touche=touche)
    e = co.ph.Emu(co.cle_salles(niveau, range(1, 25)))

    def lire(adr, n):
        return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))
    sortie = []
    try:
        co.charger(e, d, co.segments(modules, niveau, co.niveau_brut(niveau, depart=depart), libs, programme), lab["debut"])
        for p in ("oric_drawall", "fin"):
            e.cmd(f"break {lab[p]:X}")
        while True:
            e.cmd("continue")
            pc = int(re.search(r"pc=\$?([0-9A-Fa-f]+)", e.attendre("EVT stopped")).group(1), 16)
            if pc == lab["fin"]:
                return sortie
            image = {}
            for g, champs in LISTES.items():
                n = lire(co.symbole(modules, g + "X"), 1)[0]
                image[g] = [lire(co.symbole(modules, g + c), n + 1)[1:] for c in champs]
            image["personnages"] = lire(0x40, 0x30)
            image["tampons"] = lire(ro.DONNEES["redbufs"], 310)
            sortie.append(image)
    finally:
        e.fin()


@pytest.mark.parametrize("niveau,depart,touche,trames", [
    (1, (9, 11, 0), DROITE, 60), (2, (4, 12, 255), DROITE, 80), (3, (5, 5, 255), DROITE, 60), (4, (7, 12, 0), DROITE, 60), (6, (1, 19, 255), GAUCHE, 60),
    (7, (7, 1, 0), HAUT, 40), (12, (3, 26, 0), DROITE, 60), (13, (1, 1, 255), DROITE, 60), (14, (3, 14, 0), GAUCHE, 50)])
def test_memes_images_que_le_code_d_origine(versions, niveau, depart, touche, trames):
    rapide, origine = (etats(m, niveau, depart, touche, trames) for m in versions)
    assert len(rapide) == len(origine) >= trames
    for k, (a, b) in enumerate(zip(rapide, origine)):
        for nom in a:
            assert a[nom] == b[nom], (k, nom)
