"""E6.4c-3 : fond sauvegardé sous les personnages (peel), restauration à la trame suivante, essuyages."""
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402

_absent = not (Path(ph.EMU).exists() and shutil.which("64tass") and (Path.home() / "Projets/Neo6502POP/tools").exists())
pytestmark = pytest.mark.skipif(_absent, reason="Phosphoric, 64tass ou Neo6502POP absent")
if not _absent:
    sys.path.insert(0, str(Path.home() / "Projets/Neo6502POP/tools"))
    import images_oric as io  # noqa: E402
    import test_lay  # noqa: E402

COLS, LIGNES = 40, 192
BASE = 0x4100
LISTES = {"genCLS": 1, "bgX": 64, "bgY": 64, "bgIMG": 64, "bgOP": 64, "fgX": 64, "fgY": 64, "fgIMG": 64, "fgOP": 64,
          "midX": 64, "midOFF": 64, "midY": 64, "midIMG": 64, "midOP": 64, "midTYP": 64, "midTAB": 64, "midCU": 64,
          "midCD": 64, "midCL": 64, "midCR": 64, "wipeX": 64, "wipeY": 64, "wipeH": 64, "wipeW": 64}
ADR = {}
_a = BASE
for _n, _t in LISTES.items():
    ADR[_n] = _a
    _a += 64
PEELBASE = 0xE200      # le harnais de ce test occupe $EA00-$EAFF (dans le jeu : ro.PEEL_BASE)
SH = [0, 1, 2, 3, 3, 4, 5]


def cle():
    c = ROOT / "build/oric/cle"
    if not (c / "POP/C0/001.IMG").exists():
        io.ecrire_personnages(c / "POP")
    return c


@pytest.fixture(scope="module")
def session():
    d = Path(tempfile.mkdtemp(prefix="peel-"))
    (d / "symboles.inc").write_text("".join(f"POP_{n} = ${a:04x}\n" for n, a in ADR.items()))
    binf, lab = ph.assembler(ROOT / "tests/peel_test.s", [f"PEELBASE={PEELBASE}", f"HARNAIS={ro.HARNAIS}"], include=d)
    e = ph.Emu(cle())
    e.overlay()
    e.cmd(f"load-mem {binf} C000")
    (d / "vide.bin").write_bytes(bytes([0]))
    e.cmd(f"load-mem {d / 'vide.bin'} 8E50")     # le fichier de la salle est vide (octet n = 0)
    yield e, lab, d
    e.fin()


def ecrire(e, d, nom, valeurs):
    (d / "l.bin").write_bytes(bytes(valeurs) + bytes(64 - len(valeurs)))
    e.cmd(f"load-mem {d / 'l.bin'} {ADR[nom]:X}")


def poser(e, d, persos, wipes, cls):
    """Écrit les listes mid et wipe. Perso : (x, off, y, img, op, typ, tab, cu, cd, cl, cr)."""
    cols = ("midX", "midOFF", "midY", "midIMG", "midOP", "midTYP", "midTAB", "midCU", "midCD", "midCL", "midCR")
    for k, nom in enumerate(cols):
        ecrire(e, d, nom, [len(persos)] + [p[k] for p in persos])
    for k, nom in enumerate(("wipeX", "wipeY", "wipeH", "wipeW")):
        ecrire(e, d, nom, [len(wipes)] + [w[k] for w in wipes])
    ecrire(e, d, "genCLS", [cls])
    for nom in ("bgX", "fgX"):
        ecrire(e, d, nom, [0])


def lire_ecran(e):
    return b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, 0xA000 + LIGNES * COLS - a):X}")[3:].replace(" ", ""))
                    for a in range(0xA000, 0xA000 + LIGNES * COLS, 0x1000))


def trame(session, ecran_avant, persos, wipes, cls, premiere):
    e, lab, d = session
    if ecran_avant is not None:
        (d / "ecran.bin").write_bytes(ecran_avant)
        e.cmd(f"load-mem {d / 'ecran.bin'} A000")
    poser(e, d, persos, wipes, cls)
    e.cmd(f"set PC {lab['debut' if premiere else 'rep']:X}")
    e.cmd(f"break {lab['fin']:X}") if premiere else None
    e.cmd("continue")
    e.attendre("EVT stopped")
    return lire_ecran(e)


def modele(ecran, persos, wipes):
    """Écran attendu : essuyages, puis personnages (oracle de lay)."""
    mem = bytearray(ecran)
    for x, y, h, w in wipes:
        for ligne in range(max(0, y + 1 - h), min(y + 1, LIGNES)):
            for col in range(x, min(x + w, COLS)):
                mem[ligne * COLS + col] = 0x40
    ecran = bytes(mem)
    for x, off, y, img, op, typ, tab, cu, cd, cl, cr in persos:
        f = (cle() / f"POP/C{tab}/{img:03d}.IMG").read_bytes()
        mode = op & 0x7F
        ecran = test_lay.oracle(ecran, f[2:], f[0], f[1], x, y, SH[off], (1 if mode == 3 else mode) | (op & 0x80),
                                cl, cr, cu, cd)
    return ecran


def perso_alea(r):
    img = r.choice([5, 12, 39, 45, 60])
    f = (cle() / f"POP/C0/{img:03d}.IMG").read_bytes()
    miroir = r.choice([0, 0x80])
    cl, cr = (0, 40) if r.random() < 0.7 else (r.randrange(0, 10), r.randrange(20, 41))
    cu, cd = (0, 192) if r.random() < 0.7 else (r.randrange(0, 60), r.randrange(100, 193))
    return (r.randrange(0, 40), r.randrange(0, 7), r.randrange(10, 192), img, r.choice([1, 2, 4]) | miroir,
            0x82, 0, cu, cd, cl, cr)


def fond(graine):
    r = random.Random(graine)
    return bytes(0x40 | r.randrange(64) for _ in range(LIGNES * COLS))


@pytest.mark.parametrize("graine", range(12))
def test_trame_suivante_restaure_le_fond(session, graine):
    r = random.Random(graine)
    f0 = fond(graine)
    p1 = [perso_alea(r) for _ in range(r.randrange(1, 3))]
    w1 = [(r.randrange(0, 38), r.randrange(0, 192), r.randrange(1, 40), r.randrange(1, 6)) for _ in range(r.randrange(0, 3))]
    ecran1 = trame(session, f0, p1, w1, 0, True)
    assert ecran1 == modele(f0, p1, w1)
    # trame 2 : les personnages ont bougé, d'autres essuyages ; le fond de la trame 1 doit réapparaître
    p2 = [perso_alea(r) for _ in range(r.randrange(1, 3))]
    w2 = [(r.randrange(0, 38), r.randrange(0, 192), r.randrange(1, 40), r.randrange(1, 6)) for _ in range(r.randrange(0, 2))]
    ecran2 = trame(session, None, p2, w2, 0, False)
    sans_persos = modele(f0, [], w1)
    assert ecran2 == modele(sans_persos, p2, w2)


def test_ecran_efface_invalide_les_fonds(session):
    """genCLS : l'écran est effacé (blanc), aucun fond n'est restauré."""
    r = random.Random(99)
    f0 = fond(7)
    trame(session, f0, [perso_alea(r)], [], 0, True)
    ecran = trame(session, f0, [], [], 1, False)
    assert ecran == bytes([0x40]) * (LIGNES * COLS)
