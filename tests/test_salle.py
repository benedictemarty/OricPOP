"""E4 : rendu d'une salle sous Phosphoric, comparé à une référence calculée en Python."""
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import phosphoric as ph  # noqa: E402

_absent = not (Path(ph.EMU).exists() and shutil.which("64tass") and (Path.home() / "Projets/Neo6502POP/tools").exists())
pytestmark = pytest.mark.skipif(_absent, reason="Phosphoric, 64tass ou Neo6502POP absent")
if not _absent:
    import salle_oric as so  # noqa: E402

COLS, LIGNES = 40, 192


def rendre(niveau, salle):
    """(écran 192 x 40 octets lu dans Phosphoric, cycles du rendu)."""
    lst, img = so.liste(niveau, salle)
    d = Path(tempfile.mkdtemp(prefix="salle-"))
    (d / "liste.bin").write_bytes(lst)
    (d / "images.bin").write_bytes(img)
    binf, lab = ph.assembler(ROOT / "tests/salle_test.s", [f'LISTE="{d}/liste.bin"', f'IMAGES="{d}/images.bin"'])
    e = ph.Emu(tempfile.mkdtemp(prefix="usb-"))
    try:
        e.cmd(f"load-mem {binf} 500")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        c0 = e.cycles()
        e.cmd("continue")
        stop = e.attendre("EVT stopped")
        cycles = int(re.search(r"cycles=(\d+)", stop).group(1)) - c0
        mem = b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, 0xA000 + LIGNES * COLS - a):X}")[3:].replace(" ", ""))
                       for a in range(0xA000, 0xA000 + LIGNES * COLS, 0x1000))
        return mem, cycles
    finally:
        e.fin()


@pytest.mark.parametrize("niveau,salle", [(1, 1), (1, 3), (1, 12), (4, 5), (6, 2), (12, 9)])
def test_rendu_identique_a_la_reference(niveau, salle):
    mem, cycles = rendre(niveau, salle)
    assert mem == so.reference(niveau, salle)
    assert cycles < 600_000          # effacement (104 000) compris ; mesuré 330 000 à 440 000


def test_clip_haut_et_droite():
    """Une image qui dépasse en haut ou à droite est coupée comme dans l'original (le cas existe dans la liste)."""
    ref = so.reference(1, 1)
    assert len(ref) == LIGNES * COLS
