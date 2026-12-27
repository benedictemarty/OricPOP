#!/usr/bin/env python3
"""E11 : démarrage réel du jeu, sans run_oric.py. Fabrique POP.TAP (le chargeur src/boot.s, en $0500), POP/MENU.BIN (écran titre et menu, src/titre.s) et POP/BOOT.BIN
(le jeu : les enregistrements que le chargeur recopie en RAM : zéros, modules d'origine, stubs, niveau, bibliothèques, programme, puis
l'adresse de lancement). Usage : python3 tools/boot_oric.py [--level N] [--room K]
Le jeu lit ensuite ses salles et ses images dans POP/ sur la même clé (build/oric/cle)."""
import argparse
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import construire as co  # noqa: E402
import fin_oric as fo  # noqa: E402
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402
import scenes_oric as sc  # noqa: E402
import titre_oric as to  # noqa: E402

BIN2TAP = os.environ.get("BIN2TAP", str(Path.home() / "Projets/Phosphoric/bin2tap"))
SORTIE = RACINE / "build/boot"
MAX = 0x4000


def enregistrements(segments, lancement):
    """segments : [(adresse, octets)] ; ('zero', adresse, longueur) pour un remplissage. Rend le contenu de BOOT.BIN."""
    out = bytearray()
    for s in segments:
        if s[0] == "zero":
            out += struct.pack("<BHHB", 1, s[1], s[2], 0)
            continue
        adr, octets = s
        for i in range(0, len(octets), MAX):
            bloc = octets[i:i + MAX]
            out += struct.pack("<BHHB", 0, adr + i, len(bloc), 0) + bloc
    out += struct.pack("<BHHB", 2, lancement, 0, 0)
    return bytes(out)


def fichiers(niveau=1, salle=0):
    """Tous les fichiers de la clé : 14 niveaux, écran titre (MENU.BIN), jeu (BOOT.BIN), épilogue
    et scènes ; rend (clé, chargeur assemblé)."""
    modules = ro.construire()
    libs, programme, lab = co.assembler_jeu(modules, Path(tempfile.mkdtemp(prefix="boot-")), niveau)
    segments = [("zero", 0x0400, 0x0100), ("zero", 0x0600, 0xA000 - 0x0600),
                *co.segments(modules, niveau, co.niveau_brut(niveau, salle), libs, programme)]
    for s in segments:      # rien dans les registres (VIA, LOCI : $0300-$03FF) ni dans l'écran
        if s[0] != "zero":
            assert not (s[0] < 0x0400 and s[0] + len(s[1]) > 0x0300), f"segment {s[0]:04X} sur les registres"
            assert s[0] + len(s[1]) <= 0xFFF0, f"segment {s[0]:04X} trop long"
    for n in range(1, 15):      # toute la partie : niveaux suivants, et retour au niveau 1 en fin de partie
        cle = co.cle_salles(n, range(1, 25))       # la clé : POP/NNSS.BIN, images des personnages
    (cle / "POP").mkdir(parents=True, exist_ok=True)
    (cle / "POP/BOOT.BIN").write_bytes(enregistrements(segments, lab["debut"]))
    chargeur, lab_c = ph.assembler(RACINE / "src/boot.s", ["FIN=0"])
    titre, _ = to.segments(niveau, lab_c)
    (cle / "POP/MENU.BIN").write_bytes(enregistrements([("zero", 0x0400, 0x0100), *titre], 0x0600))
    fo.fichiers(cle)                               # épilogue, et scènes de la princesse
    sc.fichiers(cle)
    return cle, chargeur


def fabriquer(niveau=1, salle=0):
    """Écrit POP.TAP dans build/boot/, et tous les fichiers de la clé ; rend (tap, cle)."""
    cle, chargeur = fichiers(niveau, salle)
    SORTIE.mkdir(parents=True, exist_ok=True)
    tap = SORTIE / "POP.TAP"
    subprocess.run([BIN2TAP, str(chargeur), "--start", "0x0500", "--exec", "0x0500", "-o", str(tap), "--name", "POP"],
                   check=True, stdout=subprocess.DEVNULL)
    return tap, cle


def lancer(tap, cle, fenetre=True):
    """Phosphoric sur la clé, avec POP.TAP chargé et lancé seul (chargement rapide)."""
    return subprocess.Popen([ph.EMU, *([] if fenetre else ["-n"]), "-m", "atmos", "-r", ph.ROM, "--loci", "--loci-usb", "none",
                             "--loci-usb", str(cle), "--tape", str(tap), "--fast-load"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", type=int, default=1)
    ap.add_argument("--room", type=int, default=0)
    ap.add_argument("--lancer", action="store_true", help="ouvre ensuite Phosphoric sur le jeu")
    a = ap.parse_args()
    tap, cle = fabriquer(a.level, a.room)
    print(tap, tap.stat().st_size, "octets ; clé", cle)
    if a.lancer:
        p = lancer(tap, cle)
        try:
            p.wait()
        except KeyboardInterrupt:
            p.terminate()
