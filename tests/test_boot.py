"""E11 : le jeu démarre seul depuis POP.TAP (chargeur src/boot.s + POP/BOOT.BIN sur la clé), sans run_oric.py."""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import boot_oric as bo  # noqa: E402
import run_oric as rr  # noqa: E402


def test_enregistrements_du_chargeur():
    b = bo.enregistrements([("zero", 0x0600, 0x100), (0x2000, bytes(range(10)) * 2000)], 0x0200)
    # un remplissage (6 octets), puis 20000 octets en deux blocs de $4000 au plus, puis le lancement
    assert b[:6] == bytes((1, 0x00, 0x06, 0x00, 0x01, 0))
    assert b[6:12] == bytes((0, 0x00, 0x20, 0x00, 0x40, 0))
    assert b[-6:] == bytes((2, 0x00, 0x02, 0, 0, 0))
    assert len(b) == 6 + 20000 + 2 * 6 + 6


def test_boot_bin_absent_message_puis_demarrage():
    """BOOT.BIN manque : le chargeur affiche son message en rouge et recommence ; le fichier revenu, le jeu démarre (mode HIRES)."""
    tap, cle = bo.fabriquer(1)
    fichier, cache = cle / "POP/BOOT.BIN", cle / "POP/BOOT.ABS"
    fichier.rename(cache)
    e = bo.ph.Emu(cle, extra=["--tape", str(tap), "--fast-load"])

    def lire(adr, n):
        return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))

    def attendre(condition):
        for _ in range(40):
            e.cmd("continue")
            time.sleep(0.3)
            e.p.stdin.write("pause\n")
            e.p.stdin.flush()
            e.attendre("EVT stopped")
            if condition():
                return True
        return False
    try:
        assert attendre(lambda: lire(0xBB80 + 12 * 40, 22) == b"\x01CLE USB ILLISIBLE : N")
        assert lire(0xBFDF, 1) != bytes((30,))
        cache.rename(fichier)
        assert attendre(lambda: lire(0xBFDF, 1) == bytes((30,)) and lire(0xC000, 1) == b"\x4C")
    finally:
        if cache.exists():
            cache.rename(fichier)
        e.p.terminate()


def test_le_jeu_demarre_seul_depuis_le_tap(tmp_path):
    from PIL import Image, ImageChops
    tap, cle = bo.fabriquer(1)
    boot, ref = tmp_path / "boot.png", tmp_path / "ref.png"
    subprocess.run([bo.ph.EMU, "-n", "-m", "atmos", "-r", bo.ph.ROM, "--loci", "--loci-usb", "none", "--loci-usb", str(cle),
                    "--tape", str(tap), "--fast-load", "-c", "12000000", "--screenshot-at", f"11000000:{boot}"],
                   check=True, capture_output=True, timeout=300)
    e = rr.lancer(1, capture=str(ref), fenetre=False)
    try:
        for _ in range(600):     # l'émulateur piloté ne s'arrête pas seul après la capture
            if ref.exists() and ref.stat().st_size > 0:
                break
            time.sleep(0.5)
        time.sleep(1)
    finally:
        e.p.terminate()
    d = ImageChops.difference(Image.open(boot).convert("RGB"), Image.open(ref).convert("RGB")).getbbox()
    assert Image.open(boot).getbbox() is not None
    # même image qu'avec run_oric.py, aux flammes des deux torches près (octets 5 et 9 ; animées, d'une phase à l'autre)
    assert d is None or (d[0] >= 28 and d[2] <= 80 and d[1] >= 55 and d[3] <= 95), d
