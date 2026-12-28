"""E11 : le jeu démarre seul depuis POP.TAP (chargeur src/boot.s, menu POP/MENU.BIN, puis POP/BOOT.BIN sur la clé), sans run_oric.py."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo", "bin2tap")
import boot_oric as bo  # noqa: E402
import run_oric as rr  # noqa: E402


def test_enregistrements_du_chargeur():
    b = bo.enregistrements([("zero", 0x0600, 0x100), (0x2000, bytes(range(10)) * 2000)], 0x0200)
    # un remplissage (6 octets), puis 20000 octets en deux blocs de $4000 au plus, puis le lancement
    assert b[:6] == bytes((1, 0x00, 0x06, 0x00, 0x01, 0))
    assert b[6:12] == bytes((0, 0x00, 0x20, 0x00, 0x40, 0))
    assert b[-6:] == bytes((2, 0x00, 0x02, 0, 0, 0))
    assert len(b) == 6 + 20000 + 2 * 6 + 6


def test_menu_bin_absent_message_puis_demarrage():
    """MENU.BIN manque : le chargeur affiche son message en rouge et recommence ; le fichier revenu, l'écran titre s'affiche (mode HIRES)."""
    tap, cle = bo.fabriquer(1)
    fichier, cache = cle / "POP/MENU.BIN", cle / "POP/MENU.ABS"
    fichier.rename(cache)
    e = bo.ph.Emu(cle, extra=["--tape", str(tap), "--fast-load"])

    def lire(adr, n):
        return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))

    def attendre(condition):
        return e.tourner(120_000_000, condition)
    try:
        assert attendre(lambda: lire(0xBB80 + 12 * 40, 22) == b"\x01CLE USB ILLISIBLE : N")
        assert lire(0xBFDF, 1) != bytes((30,))
        cache.rename(fichier)
        assert attendre(lambda: lire(0xBFDF, 1) == bytes((30,)) and lire(0x0600, 1) == b"\x78")
    finally:
        if cache.exists():
            cache.rename(fichier)
        e.p.terminate()


def test_sans_carte_loci_message_puis_arret():
    """Oric sans LOCI : le chargeur le dit en rouge et s'arrête, sans appeler la routine de la carte."""
    tap, cle = bo.fabriquer(1)
    _, lab = bo.ph.assembler(ROOT / "src/boot.s", ["FIN=0"])
    e = bo.ph.Emu(cle, extra=["--tape", str(tap), "--fast-load"], loci=False)

    def lire(adr, n):
        return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))
    try:
        assert e.tourner(60_000_000, lambda: lire(0xBB80 + 12 * 40, 40) == b"\x01CARTE LOCI ABSENTE : ELLE EST REQUISE  ")
        e.tourner(2_000_000)
        assert f"PC={lab['arret']:04X}" in e.cmd("regs").upper().replace("$", "")
    finally:
        e.p.terminate()


@pytest.mark.parametrize("loci, attendu", ((True, "relire"), (False, "absente")))
def test_marque_de_la_loci(loci, attendu, tmp_path):
    """« L » en $0319 : reconnu avec la carte ; sans elle, le compteur T2 du VIA qui passe par cette valeur ne trompe pas le chargeur."""
    _, cle = bo.fabriquer(1)
    binaire, lab = bo.ph.assembler(ROOT / "src/boot.s", ["FIN=0"])
    e = bo.ph.Emu(cle, loci=loci)
    try:
        e.cmd(f"load-mem {binaire} 500")
        amorce = tmp_path / "amorce.bin"    # SEI ; T2 = $4CF0 (sans la carte, « L » aux premières lectures de $0319) ; JMP $0500
        amorce.write_bytes(bytes.fromhex("78 A9F0 8D0803 A94C 8D0903 4C0005"))
        e.cmd(f"load-mem {amorce} 9000")
        for nom in ("relire", "absente"):
            e.cmd(f"break {lab[nom]:X}")
        e.cmd("set PC 9000")
        e.cmd("continue")
        e.attendre("EVT stopped")
        assert f"PC={lab[attendu]:04X}" in e.cmd("regs").upper().replace("$", "")
        if not loci:
            assert "X=00" not in e.cmd("regs").upper().replace("$", "")     # au moins une lecture a bien rendu « L »
    finally:
        e.p.terminate()


def test_le_jeu_demarre_depuis_le_tap():
    """Par le chargeur et le menu, ou chargé directement en mémoire (run_oric.py) : même image, aux flammes des deux torches près."""
    def ecran(e):
        return b"".join(bytes.fromhex(e.cmd(f"read {a:X} {n:X}")[3:].replace(" ", "")) for a, n in ((0xA000, 0x1000), (0xB000, 0xE00)))

    def jeu_en_place(e):
        return e.cmd("read C000 1")[3:].strip() == "4C" and e.cmd("read BFDF 1")[3:].strip() == "1E"
    tap, cle = bo.fabriquer(1)
    e = bo.ph.Emu(cle, extra=["--tape", str(tap), "--fast-load"])
    try:
        assert e.tourner(60_000_000, lambda: e.cmd("read BFDF 1")[3:].strip() == "1E")
        e.tourner(1_000_000)
        e.cmd("keys \\n")               # RETURN sur JOUER
        assert e.tourner(120_000_000, lambda: jeu_en_place(e))
        e.tourner(8_000_000)
        boot = ecran(e)
    finally:
        e.p.terminate()
    e = rr.lancer(1, fenetre=False)
    try:
        e.p.stdin.write("pause\n")
        e.p.stdin.flush()
        e.attendre("EVT stopped")
        e.tourner(8_000_000)
        ref = ecran(e)
    finally:
        e.p.terminate()
    ecarts = [k for k in range(192 * 40) if boot[k] != ref[k]]
    assert any(b != 0x40 for b in boot)
    assert all(4 <= k % 40 <= 13 and 55 <= k // 40 <= 95 for k in ecarts), ecarts[:10]
