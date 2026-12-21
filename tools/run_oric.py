import re
#!/usr/bin/env python3
"""make run_oric : lance l'Oric (Phosphoric, avec fenêtre) sur le décor d'une salle dessiné par le code d'origine.

Chaîne exécutée sur l'Oric émulé : niveau brut, début de niveau d'origine (SETINITIALS, STARTKID, PrepCut),
ZEROLSTS + SURE d'origine, puis `oric_drawall`. Le prince (image lue sur la clé, `POP/Cn/NNN.IMG`) est dessiné, immobile.
Usage : python3 tools/run_oric.py [--level N] [--shot FICHIER.png]"""
import argparse
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
sys.path.insert(0, str(RACINE / "tests"))
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402
import test_start as ts  # noqa: E402


def lancer(niveau, capture=None, salle=0, fenetre=None, suivants=(1,)):
    from popdata import room
    import popdata
    import images_oric as io
    data = room.Data()
    modules = ro.construire()
    d = Path(tempfile.mkdtemp(prefix="run-"))
    (d / "symboles.inc").write_text(ts.texte_symboles(modules))
    brut = bytearray((popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes())
    if salle:       # le prince part de cette salle, sur la première case de sol de la rangée du milieu (blocs 10 à 19)
        from popdata import level
        tuiles = level.load(niveau).room(salle).tiles
        bloc = next((b for b in range(10, 20) if tuiles[b] in (1, 2)), 10)
        brut[2048 + 0x40:2048 + 0x43] = bytes((salle, bloc, 0))
    (d / "brut.bin").write_bytes(brut)
    libs, binf, lab = ph.assembler_en_deux(RACINE / "tests/start_test.s",
                             [f"LEVELNO={niveau}", f"BGSET={data.bgset1[niveau]}", f"KIDSWORD={0 if niveau == 1 else 1}",
                              "DRAW=1", "RUN=1", "FRAMES=0", "PACE=0", "KEYCOL=0", "KEYBIT=0", "KEYAFTER=0", f"ROOMIMG={ro.ROOM_IMG}",
                              f"PEELBASE={ro.PEEL_BASE}", f"PREVBASE={ro.PREV_BASE}", f"HARNAIS={ro.HARNAIS}"], d, True)
    (d / "images.bin").write_bytes(io.fichier_salle(niveau, brut[2048 + 0x40], data))
    (d / "zero.bin").write_bytes(bytes(0x9C00))
    adr_stubs, oct_stubs = ro.stubs(True)
    (d / "stubs.bin").write_bytes(oct_stubs)
    extra = ["--screenshot-at", f"6000000:{capture}"] if capture else []
    for n in suivants:      # niveaux suivants : leur fichier de niveau, leurs salles et les images de leur adversaire (sortie de niveau)
        if 1 <= niveau + n <= 14:
            ts.cle_salles(niveau + n, range(1, 25))
    e = ph.Emu(ts.cle_salles(niveau, range(1, 25)), fenetre=(not capture) if fenetre is None else fenetre, extra=extra)   # toutes les salles du niveau (changements de salle)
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
