#!/usr/bin/env python3
"""E11 : démarrage réel du jeu, sans run_oric.py. Fabrique POP.TAP (le chargeur src/boot.s, en $0500) et POP/BOOT.BIN
(les enregistrements que le chargeur recopie en RAM : zéros, modules d'origine, stubs, niveau, bibliothèques, harnais, images de la
salle, puis l'adresse de lancement). Usage : python3 tools/boot_oric.py [--level N] [--room K]
Le jeu lit ensuite ses salles et ses images dans POP/ sur la même clé (la clé de test, build/oric/cle)."""
import argparse
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
sys.path.insert(0, str(RACINE / "tests"))
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402
import test_start as ts  # noqa: E402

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


def fabriquer(niveau=1, salle=0):
    """Écrit POP.TAP dans build/boot/ et POP/BOOT.BIN dans la clé ; rend (tap, cle)."""
    from popdata import room
    import popdata
    import images_oric as io
    data = room.Data()
    modules = ro.construire()
    d = Path(tempfile.mkdtemp(prefix="boot-"))
    (d / "symboles.inc").write_text(ts.texte_symboles(modules))
    brut = bytearray((popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes())
    if salle:
        from popdata import level
        tuiles = level.load(niveau).room(salle).tiles
        bloc = next((b for b in range(10, 20) if tuiles[b] in (1, 2)), 10)
        brut[2048 + 0x40:2048 + 0x43] = bytes((salle, bloc, 0))
    libs, binf, lab = ph.assembler_en_deux(RACINE / "tests/start_test.s",
                             [f"LEVELNO={niveau}", f"BGSET={data.bgset1[niveau]}", f"KIDSWORD={0 if niveau == 1 else 1}",
                              "DRAW=1", "RUN=1", "FRAMES=0", "PACE=0", "KEYCOL=0", "KEYBIT=0", "KEYAFTER=0", f"ROOMIMG={ro.ROOM_IMG}",
                              f"PEELBASE={ro.PEEL_BASE}", f"PREVBASE={ro.PREV_BASE}", f"HARNAIS={ro.HARNAIS}"], d, True)
    adr_stubs, oct_stubs = ro.stubs(True)
    segments = [("zero", 0x0400, 0x0100), ("zero", 0x0600, 0xA000 - 0x0600)]
    for nom, (adr, _, _) in modules.items():
        segments.append((adr, (ro.SORTIE / (nom + ".bin")).read_bytes()))
    segments += [(adr_stubs, oct_stubs), (ro.DONNEES["blueprnt"], bytes(brut)), (0xC000, Path(libs).read_bytes()),
                 (ro.HARNAIS, Path(binf).read_bytes()), (ro.ROOM_IMG, io.fichier_salle(niveau, brut[2048 + 0x40], data))]
    for s in segments:      # rien dans les registres (VIA, LOCI : $0300-$03FF) ni dans l'écran
        if s[0] != "zero":
            assert not (s[0] < 0x0400 and s[0] + len(s[1]) > 0x0300), f"segment {s[0]:04X} sur les registres"
            assert s[0] + len(s[1]) <= 0xFFF0, f"segment {s[0]:04X} trop long"
    for n in range(1, 15):      # toute la partie : niveaux suivants, et retour au niveau 1 en fin de partie
        cle = ts.cle_salles(n, range(1, 25))       # la clé de test : POP/NNSS.BIN, images des personnages
    (cle / "POP").mkdir(parents=True, exist_ok=True)
    (cle / "POP/BOOT.BIN").write_bytes(enregistrements(segments, lab["debut"]))
    SORTIE.mkdir(parents=True, exist_ok=True)
    chargeur = SORTIE / "boot.bin"
    subprocess.run(["64tass", "-q", "--nostart", "-DFIN=0", "-o", str(chargeur), str(RACINE / "src/boot.s")], check=True)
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
