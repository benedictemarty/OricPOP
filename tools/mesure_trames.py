"""Mesure de l'image du jeu : durée de l'image, et durée pendant laquelle le prince est absent de l'écran (de la remise du
fond jusqu'à son redessin). Usage : python3 tools/mesure_trames.py [niveau] [trames] [colonne bit]"""
import os
import re
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
sys.path.insert(0, str(RACINE / "tests"))
sys.path.insert(0, str(Path.home() / "Projets/Neo6502POP/tools"))
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402
import test_start as ts  # noqa: E402


SONDE_EN = "oda_wp"
SONDE = None      # fonction (emulateur, modules, test_start) appelée à chaque passage en `oda_wp` (essais)


def mesurer(niveau=1, trames=40, touche=(0, 0, 0)):
    from popdata import room
    import popdata
    import images_oric as io
    data = room.Data()
    modules = ro.construire()
    d = Path(tempfile.mkdtemp(prefix="mes-"))
    (d / "symboles.inc").write_text("".join(f"POP_{n} = ${ts.symbole(modules, n):04x}\n" for n in ts.NOMS))
    brut = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()
    if os.environ.get("DEPART"):      # DEPART=salle,bloc,face : départ du prince ailleurs (essais)
        brut = bytearray(brut)
        brut[2048 + 0x40:2048 + 0x43] = bytes(int(v) for v in os.environ["DEPART"].split(","))
    (d / "brut.bin").write_bytes(brut)
    libs, binf, lab = ph.assembler_en_deux(RACINE / "tests/start_test.s",
        [f"LEVELNO={niveau}", f"BGSET={data.bgset1[niveau]}", f"KIDSWORD={0 if niveau == 1 else 1}", "DRAW=1", "RUN=0", f"FRAMES={trames}", f"PACE={os.environ.get('PACE', '0')}",
         f"KEYCOL={touche[0]}", f"KEYBIT={touche[1]}", f"KEYAFTER={touche[2]}", f"ROOMIMG={ro.ROOM_IMG}", f"PEELBASE={ro.PEEL_BASE}", f"PREVBASE={ro.PREV_BASE}",
         f"HARNAIS={ro.HARNAIS}"], d, True)
    (d / "images.bin").write_bytes(io.fichier_salle(niveau, brut[2048 + 0x40], data))
    (d / "zero.bin").write_bytes(bytes(0x9C00))
    adr_stubs, oct_stubs = ro.stubs()
    (d / "stubs.bin").write_bytes(oct_stubs)
    e = ph.Emu(ts.cle_salles(niveau, [brut[2048 + 0x40]]))
    try:
        e.overlay()
        e.cmd(f"load-mem {d / 'zero.bin'} 400")
        for nom, (adr, _, _) in modules.items():
            e.cmd(f"load-mem {ro.SORTIE / (nom + '.bin')} {adr:X}")
        e.cmd(f"load-mem {d / 'stubs.bin'} {adr_stubs:X}")
        e.cmd(f"load-mem {d / 'brut.bin'} {ro.DONNEES['blueprnt']:X}")
        e.cmd(f"load-mem {libs} C000")
        e.cmd(f"load-mem {binf} {ro.HARNAIS:X}")
        e.cmd(f"load-mem {d / 'images.bin'} {ro.ROOM_IMG:X}")
        e.cmd(f"set PC {lab['debut']:X}")
        # on s'arrête à chaque début d'image, à chaque remise du fond et à chaque fin du dessin des personnages
        ident = {}
        for nom in ("of_boucle", "peel_restore", "oda_wp", "oda_bg", "oda_f0", "om_perso", "om_param", "peel_save", "lay", "oda_apres_mid", "cmp_frame", "cf_ok", "cf_z", "oda_wcomp", "fin", *([SONDE_EN] if SONDE_EN not in ("oda_wp",) else [])):
            ident[nom] = int(re.search(r"id=(\d+)", e.cmd(f"break {lab[nom]:X}") if nom in lab else e.cmd(f"break {lab[nom]:X}")).group(1))
        journal = []
        for _ in range(trames * 6 + 10):
            e.cmd("continue")
            r = e.attendre("EVT stopped")
            pc = int(re.search(r"pc=([0-9A-Fa-f]+)", r).group(1), 16)
            cyc = int(re.search(r"cycles=(\d+)", r).group(1))
            journal.append((pc, cyc))
            if SONDE and pc == lab[SONDE_EN]:
                SONDE(e, modules, ts)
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
