"""E7 : clavier de l'Oric. Le balayage de la matrice (VIA + PSG) voit les touches là où la table de la ROM Atmos les met,
et `oric_input_map` en tire les entrées du jeu d'origine (kbdX, kbdY, BTN0)."""
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import phosphoric as ph  # noqa: E402

pytestmark = pytest.mark.skipif(not (Path(ph.EMU).exists() and shutil.which("64tass")), reason="Phosphoric ou 64tass absent")
ROM = Path(ph.ROM).read_bytes()
TABLE = ROM[0xFF78 - 0xC000:0xFF78 - 0xC000 + 64]       # table des touches de l'Atmos : octet [colonne PSG][ligne VIA]


def position(code):
    i = TABLE.index(code)
    return i // 8, i % 8



def test_la_table_de_la_rom_place_les_fleches_et_l_espace_la_ou_entree_s_les_attend():
    texte = (ROOT / "src/entree.s").read_text()
    col = {k: int(re.search(rf"KB_COL_{k}\s*=\s*(\d+)", texte).group(1)) for k in ("GAUCHE", "DROITE", "BAS", "HAUT", "ESPACE")}
    bit = int(re.search(r"KB_BIT_FLECHE\s*=\s*\$([0-9A-Fa-f]+)", texte).group(1), 16)
    for nom, code in (("GAUCHE", 8), ("DROITE", 9), ("BAS", 10), ("HAUT", 11), ("ESPACE", 32)):
        assert position(code) == (col[nom], bit.bit_length() - 1), nom


@pytest.mark.parametrize("touche,code", [("a", 0xE1), ("q", 0xF1), ("1", ord("1")), ("x", 0xF8), ("\\n", 13)])
def test_balayage_voit_la_touche_ou_la_rom_la_met(touche, code):
    b, lab = ph.assembler(ROOT / "tests/clavier_test.s")
    e = ph.Emu(tempfile.mkdtemp())
    try:
        e.cmd(f"load-mem {b} 210")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd("keys " + touche)
        e.cmd("continue")
        time.sleep(1.5)
        e.cmd("pause")
        vu = bytes.fromhex(e.cmd(f"read {lab['vu']:X} 8")[3:].replace(" ", ""))
    finally:
        e.fin()
    g, p = position(code)
    attendu = bytearray(8)
    attendu[g] = 1 << p
    assert vu == bytes(attendu)


@pytest.mark.parametrize("colonne,bit,x,y,bouton", [
    (5, 0x10, 0xFF, 0, 0), (7, 0x10, 1, 0, 0), (3, 0x10, 0, 0xFF, 0), (6, 0x10, 0, 1, 0), (0, 0x10, 0, 0, 0x80), (5, 0x20, 0, 0, 0)])
def test_correspondance_matrice_entrees(colonne, bit, x, y, bouton):
    b, lab = ph.assembler(ROOT / "tests/entree_test.s")
    e = ph.Emu(tempfile.mkdtemp())
    try:
        e.cmd(f"load-mem {b} 210")
        e.cmd(f"write {lab['kb_mat'] + colonne:X} {bit:X}")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        e.cmd("continue")
        e.attendre("EVT stopped")
        v = bytes.fromhex(e.cmd("read 50 3")[3:].replace(" ", ""))
    finally:
        e.fin()
    assert tuple(v) == (x, y, bouton)


def test_input_orig_est_a_jour():
    """src/input_orig.s est celui que génère tools/input_oric.py à partir de SPECIALK d'origine."""
    import input_oric
    if not input_oric.SOURCE.exists():
        pytest.skip("build/asm de Neo6502POP absent")
    assert input_oric.SORTIE.read_text() == input_oric.generer()
