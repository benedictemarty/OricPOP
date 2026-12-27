"""Mesure de l'image du jeu, en cycles : durée totale, logique d'origine, dessin (décor, personnages, avant-plans).
Usage : [DEPART=salle,bloc,face] [PACE=1] python3 tools/mesure_trames.py [niveau] [images] [colonne bit]"""
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construire as co  # noqa: E402
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402


POINTS = ("of_boucle", "oda_core", "oda_pe", "cp_rendre", "oda_fg", "oric_cadence", "fin")


def mesurer(niveau=1, trames=40, touche=(0, 0, 0)):
    """Journal [(étiquette, cycles)] des passages aux POINTS."""
    modules = ro.construire()
    d = Path(tempfile.mkdtemp(prefix="mes-"))
    depart = os.environ.get("DEPART")      # DEPART=salle,bloc,face : départ du prince ailleurs (essais)
    brut = co.niveau_brut(niveau, depart=[int(v) for v in depart.split(",")] if depart else None)
    libs, programme, lab = co.assembler_jeu(modules, d, niveau, jeu=False, trames=trames, cadence=int(os.environ.get("PACE", "0")), touche=touche)
    e = ph.Emu(co.cle_salles(niveau, range(1, 25)))
    noms = {lab[n]: n for n in POINTS if n in lab}
    try:
        co.charger(e, d, co.segments(modules, niveau, brut, libs, programme), lab["debut"])
        for a in noms:
            e.cmd(f"break {a:X}")
        journal = []
        while not journal or journal[-1][0] != "fin":
            e.cmd("continue")
            r = e.attendre("EVT stopped")
            journal.append((noms[int(re.search(r"pc=([0-9A-Fa-f]+)", r).group(1), 16)], int(re.search(r"cycles=(\d+)", r).group(1))))
        return journal
    finally:
        e.fin()


def images(journal):
    """Pour chaque image : (durée, logique, décor, personnages, avant-plans) ; dessin sauté : zéros."""
    sortie, i = [], [k for k, (n, _) in enumerate(journal) if n in ("of_boucle", "fin")]
    for a, b in zip(i, i[1:]):
        t = dict(journal[a:b])          # dernier passage à chaque point : un redessin complet en fait deux
        debut, fin = journal[a][1], t.get("oric_cadence", journal[b][1])
        if "oda_core" in t:
            sortie.append((fin - debut, t["oda_core"] - debut, t["oda_pe"] - t["oda_core"], t["oda_fg"] - t["oda_pe"], fin - t["oda_fg"]))
        else:
            sortie.append((fin - debut, fin - debut, 0, 0, 0))
    return sortie


def mediane(v):
    return sorted(v)[len(v) // 2]


if __name__ == "__main__":
    niveau = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    trames = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    touche = (int(sys.argv[3]), int(sys.argv[4], 0), 24) if len(sys.argv) > 4 else (0, 0, 0)
    t = images(mesurer(niveau, trames, touche))
    for k, nom in enumerate(("image", "logique", "décor", "personnages", "avant-plans")):
        v = [x[k] for x in t]
        print(f"{nom:12s} médiane {mediane(v):7d}  90 % {sorted(v)[len(v) * 9 // 10]:7d}  max {max(v):7d}")
    print(f"{len(t)} images ; au-delà de 83 332 cycles : {sum(x[0] > 83332 for x in t)}")
