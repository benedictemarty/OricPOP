"""US-002 : bibliothèque de dessin hires par tables, exécutée sous Phosphoric."""
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import phosphoric as ph  # noqa: E402

pytestmark = pytest.mark.skipif(
    not (Path(ph.EMU).exists() and shutil.which("64tass")), reason="Phosphoric ou 64tass absent")

BASE, LIGNES, COLS = 0xA000, 200, 40
POSITIONS = [(1, 10), (14, 10), (27, 10), (1, 100), (14, 100), (27, 100)]


def image(larg, haut, graine=1):
    """Pixels aléatoires : haut lignes de larg octets de 6 pixels (bits 0-5)."""
    r = random.Random(graine)
    return bytes(r.randrange(64) for _ in range(larg * haut))


def attendu(img, larg, haut):
    """Écran produit par six dessins aux décalages 0 à 5, calculé pixel par pixel."""
    mem = bytearray([0x40] * (LIGNES * COLS))
    for s, (col, y) in enumerate(POSITIONS):
        for dy in range(haut):
            for ox in range(larg * 6):
                if img[dy * larg + ox // 6] & (1 << (5 - ox % 6)):
                    px = col * 6 + s + ox
                    mem[(y + dy) * COLS + px // 6] |= 1 << (5 - px % 6)
    return bytes(mem)


def executer(img, larg, haut):
    fichier = Path(tempfile.mkdtemp(prefix="img-")) / "img.bin"
    fichier.write_bytes(img)
    binf, lab = ph.assembler(ROOT / "tests/dessin_test.s", [f"LARG={larg}", f"HAUT={haut}", f'IMAGE="{fichier}"'])
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    try:
        e.cmd(f"load-mem {binf} 500")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['apres_blit']:X}")
        prec, cycles = e.cycles(), []
        for _ in range(6):
            e.cmd("continue")
            c = int(re.search(r"cycles=(\d+)", e.attendre("EVT stopped")).group(1))
            cycles.append(c - prec)
            prec = c
        mem = b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, BASE + LIGNES * COLS - a):X}")[3:].replace(" ", ""))
                       for a in range(BASE, BASE + LIGNES * COLS, 0x1000))
        return cycles, mem
    finally:
        e.fin()


@pytest.mark.parametrize("larg,haut", [(9, 41), (1, 1), (4, 24), (5, 60)])
def test_dessin_exact_a_tous_les_decalages(larg, haut):
    img = image(larg, haut, graine=larg * 100 + haut)
    cycles, mem = executer(img, larg, haut)
    assert mem == attendu(img, larg, haut)
    assert len(cycles) == 6


def test_cycles_constants_et_bornes():
    larg, haut = 9, 41                       # le prince d'origine : 49 x 41 pixels, soit 9 octets sur 41 lignes
    cycles, _ = executer(image(larg, haut), larg, haut)
    # le premier intervalle comprend l'effacement de l'écran ; les cinq autres sont des dessins seuls
    assert max(cycles[1:]) - min(cycles[1:]) <= 40, cycles   # indépendant du décalage (écart : retenues d'adresse)
    assert cycles[1] <= 17500, cycles[1]               # mesuré sur Neo : 16 730 pour la même taille
    assert cycles[1] >= 10000, cycles[1]


def test_cout_proportionnel_a_la_taille():
    c1 = executer(image(4, 20), 4, 20)[0][1]
    c2 = executer(image(8, 40), 8, 40)[0][1]
    assert 3.0 < c2 / c1 < 4.5


def test_pas_de_debordement_hors_de_la_zone():
    """Les dessins n'écrivent que dans les colonnes prévues : tout le reste de l'écran reste à $40."""
    img = image(9, 41)
    _, mem = executer(img, 9, 41)
    voulu = attendu(img, 9, 41)
    assert [i for i, (a, b) in enumerate(zip(mem, voulu)) if a != b] == []
