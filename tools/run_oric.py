#!/usr/bin/env python3
"""make run_oric : lance l'Oric (Phosphoric, avec fenêtre) sur le décor d'une salle dessiné par le code d'origine.

Chaîne exécutée sur l'Oric émulé : niveau brut, début de niveau d'origine (SETINITIALS, STARTKID, PrepCut),
ZEROLSTS + SURE d'origine, puis `oric_drawall`. Les images sont lues sur la clé (`POP/`) dans la XRAM de la LOCI.
Usage : python3 tools/run_oric.py [--level N] [--shot FICHIER.png]"""
import argparse
import functools
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boot_oric as bo  # noqa: E402
import construire as co  # noqa: E402
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402


@functools.lru_cache
def cle_complete():
    """Scènes, épilogue, écran titre et BOOT.BIN sur la clé : une fois par exécution (les essais lancent le jeu souvent)."""
    bo.fichiers()


def lancer(niveau, capture=None, salle=0, fenetre=None, suivants=(1,)):
    modules = ro.construire()
    d = Path(tempfile.mkdtemp(prefix="run-"))
    brut = co.niveau_brut(niveau, salle)
    libs, programme, lab = co.assembler_jeu(modules, d, niveau)
    extra = ["--screenshot-at", f"6000000:{capture}"] if capture else []
    cle_complete()           # scènes, épilogue, et le jeu lui-même (BOOT.BIN), relu après une scène
    for n in suivants:      # niveaux suivants : leur fichier de niveau, leurs salles et les images de leur adversaire (sortie de niveau)
        if 1 <= niveau + n <= 14:
            co.cle_salles(niveau + n, range(1, 25))
    cle = co.cle_salles(niveau, range(1, 25))       # toutes les salles du niveau (changements de salle)
    e = ph.Emu(cle, fenetre=(not capture) if fenetre is None else fenetre, extra=extra)
    co.charger(e, d, co.segments(modules, niveau, brut, libs, programme), lab["debut"])
    e.p.stdin.write("continue\n")
    e.p.stdin.flush()
    return e


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", type=int, default=1)
    ap.add_argument("--shot")
    ap.add_argument("--room", type=int, default=0, help="salle de départ du prince (sinon celle du niveau)")
    a = ap.parse_args()
    e = lancer(a.level, a.shot, a.room)
    try:
        e.p.wait()
    except KeyboardInterrupt:
        e.p.terminate()
