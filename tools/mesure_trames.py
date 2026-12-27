"""Mesure de l'image du jeu : durée de l'image, et durée pendant laquelle le prince est absent de l'écran (de la remise du
fond jusqu'à son redessin). Usage : python3 tools/mesure_trames.py [niveau] [trames] [colonne bit]"""
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construire as co  # noqa: E402
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402


SONDE_EN = "oda_wp"
SONDE = None      # fonction (emulateur, modules, construire) appelée à chaque passage en `oda_wp` (essais)


def mesurer(niveau=1, trames=40, touche=(0, 0, 0)):
    modules = ro.construire()
    d = Path(tempfile.mkdtemp(prefix="mes-"))
    depart = os.environ.get("DEPART")      # DEPART=salle,bloc,face : départ du prince ailleurs (essais)
    brut = co.niveau_brut(niveau, depart=[int(v) for v in depart.split(",")] if depart else None)
    libs, programme, lab = co.assembler_jeu(modules, d, niveau, jeu=False, trames=trames, cadence=int(os.environ.get("PACE", "0")), touche=touche)
    e = ph.Emu(co.cle_salles(niveau, [brut[co.OFF_DEPART]]))
    try:
        co.charger(e, d, co.segments(modules, niveau, brut, libs, programme), lab["debut"])
        # on s'arrête à chaque début d'image, à chaque remise du fond et à chaque fin du dessin des personnages
        ident = {}
        for nom in dict.fromkeys(("of_boucle", "peel_restore", "oda_wp", "oda_bg", "oda_f0", "om_perso", "om_param", "peel_save", "lay", "oda_apres_mid", "cmp_frame", "cf_ok", "cf_z", "oda_wcomp", "fin", SONDE_EN)):
            ident[nom] = int(re.search(r"id=(\d+)", e.cmd(f"break {lab[nom]:X}") if nom in lab else e.cmd(f"break {lab[nom]:X}")).group(1))
        journal = []
        for _ in range(trames * 60 + 10):
            e.cmd("continue")
            r = e.attendre("EVT stopped")
            pc = int(re.search(r"pc=([0-9A-Fa-f]+)", r).group(1), 16)
            cyc = int(re.search(r"cycles=(\d+)", r).group(1))
            journal.append((pc, cyc))
            if SONDE and pc == lab[SONDE_EN]:
                SONDE(e, modules, co)
            if pc == lab["fin"]:
                break
        return journal, lab
    finally:
        e.fin()


if __name__ == "__main__":
    niveau = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    trames = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    touche = (int(sys.argv[3]), int(sys.argv[4], 0), 24) if len(sys.argv) > 4 else (0, 0, 0)
    j, lab = mesurer(niveau, trames, touche)
    debuts = [c for pc, c in j if pc == lab["of_boucle"]]
    absences = []
    cur = None
    for pc, c in j:
        if pc == lab["peel_restore"]:
            cur = c
        elif pc == lab["oda_apres_mid"] and cur is not None:
            absences.append(c - cur)
            cur = None
    etapes = {}
    bandes = []
    cur = None
    for pc, c in j:
        if pc == lab["cmp_frame"]:
            cur = c
        elif pc == lab["oda_apres_mid"] and cur is not None:
            bandes.append(c - cur)
            cur = None
    bandes.sort()
    print("essuyages composés hors écran :", sum(1 for pc, c in j if pc == lab["oda_wcomp"]))
    ph1, ph2, cur = [], [], {}
    for pc, c in j:
        if pc == lab["cmp_frame"]:
            cur = {"d": c}
        elif pc == lab["cf_ok"] and "d" in cur:
            ph1.append(c - cur["d"])
            cur["o"] = c
        elif pc == lab["cf_z"] and "o" in cur:
            ph2.append(c - cur["o"])
            cur = {}
    print("phase 1 (images, paramètres) :", sorted(ph1)[len(ph1) // 2] if ph1 else 0, "; phase 2 (bandes) :", sorted(ph2)[len(ph2) // 2] if ph2 else 0)
    print("redessins par bandes :", len(bandes), "médiane", bandes[len(bandes) // 2] if bandes else 0, "cycles")
    cur = None
    ordre = ("peel_restore", "oda_wp", "oda_bg", "oda_f0", "om_perso", "om_param", "peel_save", "lay", "oda_apres_mid")
    for pc, c in j:
        for i, nom in enumerate(ordre):
            if pc == lab[nom]:
                if i and cur is not None and cur[0] == ordre[i - 1]:
                    etapes.setdefault(f"{cur[0]}->{nom}", []).append(c - cur[1])
                cur = (nom, c)
    for k, v in etapes.items():
        v = sorted(v)
        print(f"  {k}: médiane {v[len(v) // 2]} cycles (min {v[0]}, max {v[-1]})")
    periode = [b - a for a, b in zip(debuts, debuts[1:])]
    periode.sort()
    absences.sort()
    print("trames", len(debuts), "période médiane", periode[len(periode) // 2] if periode else 0, "cycles ; absence médiane", absences[len(absences) // 2] if absences else 0, "max", max(absences, default=0))
