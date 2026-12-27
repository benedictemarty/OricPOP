"""E12 : le programme de fin indépendant (FIN.TAP) joue l'étreinte sur le fond de nuit et s'arrête sur l'image finale."""
import re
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
    assert initial != final and table[0] == len(fo.IMAGES) + 1       # les images, puis l'invite
    assert sum(b != 0x40 for b in initial) > 500


def _lire(e, adr, n):
    return b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x800, adr + n - a):X}")[3:].replace(" ", "")) for a in range(adr, adr + n, 0x800))


def test_victoire_epilogue_puis_retour_au_titre():
    """Niveau 14 : le prince entre dans la salle 5 (chambre de la princesse), le code d'origine (PrepCut) déclare la victoire ; l'épilogue est
    lu sur la clé et joué, puis ESPACE ramène à l'écran titre."""
    import boot_oric as bo
    import construire as co
    import run_oric as rr
    import scenes_oric as sc
    bo.fabriquer(1)                                    # la clé complète : MENU.BIN compris
    modules = bo.ro.construire()
    final = fo.construire()[2]
    e = rr.lancer(14, fenetre=False)
    try:
        e.p.stdin.write("pause\n")
        e.p.stdin.flush()
        e.attendre("EVT stopped")
        level, vis, cut = (co.symbole(modules, n) for n in ("level", "VisScrn", "cutscrn"))
        assert e.tourner(60_000_000, lambda: _lire(e, level, 1) == b"\x0e" and _lire(e, vis, 1) != b"\0" and _lire(e, 0xBFDF, 1) == b"\x1e")
        e.tourner(3_000_000)
        point = re.search(r"id=(\d+)", e.cmd(f"break {modules['TOPCTRL'][2]['PrepCut']:X}")).group(1)
        e.cmd("continue")
        e.attendre("EVT stopped")
        e.cmd(f"write {cut:X} 5")
        e.cmd(f"unbreak {point}")
        assert e.tourner(100_000_000, lambda: _lire(e, 0xA000, 8000) == sc.texte(3)[0][0][1]), "le texte de la victoire n'apparaît pas"
        assert e.tourner(200_000_000, lambda: _lire(e, 0xA000, 8000) == final), "l'épilogue n'apparaît pas"
        e.tourner(3_000_000)
        assert _lire(e, 0xA000, 8000) == final         # il attend une touche
        e.cmd("keys \\n")            # RETURN
        titre = lambda: _lire(e, 0xA000, 8000)[:40 * 50]
        attendu = bo.to.image()[:40 * 50]
        assert e.tourner(120_000_000, lambda: titre() == attendu), "l'écran titre ne revient pas"
    finally:
        e.p.terminate()
