"""E12 : le programme de fin indépendant (FIN.TAP) joue l'étreinte sur le fond de nuit et s'arrête sur l'image finale."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo", "bin2tap")
import fin_oric as fo  # noqa: E402
import phosphoric as ph  # noqa: E402


def test_la_fin_affiche_le_dernier_etat_attendu():
    tap, cle, final = fo.fabriquer()
    assert len(final) == 8000
    e = ph.Emu(cle, extra=["--tape", str(tap), "--fast-load"])

    def ecran():
        return b"".join(bytes.fromhex(e.cmd(f"read {a:X} 800")[3:].replace(" ", "")) for a in range(0xA000, 0xA000 + 8000, 0x800))[:8000]
    try:
        assert e.tourner(200_000_000, lambda: ecran() == final), "l'image finale n'apparaît pas"
        e.tourner(3_000_000)       # et elle reste
        lu = ecran()
        mode = bytes.fromhex(e.cmd("read BFDF 1")[3:].replace(" ", ""))
    finally:
        e.p.terminate()
    assert mode == bytes((30,))
    assert lu == final


def test_le_fond_de_nuit_a_des_etoiles_et_le_mot_fin():
    initial, table, final = fo.construire()
    assert initial != final and table[0] == len(fo.IMAGES)
    assert sum(b != 0x40 for b in initial) > 500
