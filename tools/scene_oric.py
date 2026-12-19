#!/usr/bin/env python3
"""Scène de démonstration : une salle (E4/E5) et des images de personnage (E6.2), exécutées sous Phosphoric.
Usage : python3 tools/scene_oric.py SORTIE.png"""
import re
import struct
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import images_oric as io  # noqa: E402
import phosphoric as ph  # noqa: E402
import salle_oric as so  # noqa: E402

COLS, LIGNES = 40, 192
# (table, image, X, Y, décalage, mode|miroir)
PRINCE = [("IMG.CHTAB1", 39, 8, 188, 0, 4), ("IMG.CHTAB1", 39, 18, 188, 2, 4), ("IMG.CHTAB1", 39, 29, 188, 4, 4 | 0x80),
          ("IMG.CHTAB1", 5, 14, 125, 3, 4), ("IMG.CHTAB1", 12, 33, 125, 1, 4 | 0x80)]


def scene(niveau, salle, personnages):
    """(écran Oric 192 x 40 octets, cycles totaux)."""
    lst, img = so.liste(niveau, salle)
    d = Path(tempfile.mkdtemp(prefix="scene-"))
    (d / "liste.bin").write_bytes(lst)
    (d / "images.bin").write_bytes(img)
    tables, blocs, params, adr = {}, [], bytearray([len(personnages)]), 0x4100
    for nom, num, x, y, sh, op in personnages:
        tables.setdefault(nom, io.lire_table(io.fichier_table(nom)))
        larg, haut, octets = tables[nom][num]
        blocs.append((adr, octets))
        params += struct.pack("<HBBBBBBBBBB", adr, larg, haut, x, y, sh, op, 0, 40, 0, 192)
        adr += len(octets)
    binf, lab = ph.assembler(RACINE / "tests/scene_test.s", [f'LISTE="{d}/liste.bin"', f'IMAGES="{d}/images.bin"'])
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    try:
        (d / "params.bin").write_bytes(bytes(params))
        e.cmd(f"load-mem {binf} 500")
        e.cmd(f"load-mem {d / 'params.bin'} 4000")
        for k, (a, octets) in enumerate(blocs):
            (d / f"i{k}.bin").write_bytes(octets)
            e.cmd(f"load-mem {d / f'i{k}.bin'} {a:X}")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        c0 = e.cycles()
        e.cmd("continue")
        cycles = int(re.search(r"cycles=(\d+)", e.attendre("EVT stopped")).group(1)) - c0
        mem = b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, 0xA000 + LIGNES * COLS - a):X}")[3:].replace(" ", ""))
                       for a in range(0xA000, 0xA000 + LIGNES * COLS, 0x1000))
        return mem, cycles
    finally:
        e.fin()


if __name__ == "__main__":
    mem, cycles = scene(1, 1, PRINCE)
    so.png(mem, sys.argv[1] if len(sys.argv) > 1 else "scene.png")
    print("cycles", cycles)
