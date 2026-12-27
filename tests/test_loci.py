"""E5 : chargement des fichiers d'une salle par la LOCI sous Phosphoric, puis rendu."""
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
BUF_LST = 0x3400


def lire(e, adr, n):
    return b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, adr + n - a):X}")[3:].replace(" ", ""))
                    for a in range(adr, adr + n, 0x1000))


def cycles(stop):
    return int(re.search(r"cycles=(\d+)", stop).group(1))


def executer(niveau, salle, cle):
    """Charge puis dessine ; rend (arrêt 'fin' ou 'erreur', écran, images en XRAM, cycles de la lecture, errno)."""
    binf, lab = ph.assembler(ROOT / "tests/loci_test.s", [f"T_NIVEAU={niveau}", f"T_SALLE={salle}"])
    e = ph.Emu(cle)
    try:
        e.cmd(f"load-mem {binf} 500")
        e.cmd(f"set PC {lab['debut']:X}")
        for nom in ("apres_efface", "apres_chargement", "fin", "erreur"):
            e.cmd(f"break {lab[nom]:X}")
        c = []
        pc = None
        while pc not in (lab["fin"], lab["erreur"]):
            e.cmd("continue")
            stop = e.attendre("EVT stopped")
            pc = int(re.search(r"pc=([0-9A-Fa-f]+)", stop).group(1), 16)
            c.append(cycles(stop))
        ecran = lire(e, 0xA000, LIGNES * COLS)
        errno = int(lire(e, 0x3AD, 1).hex(), 16)
        return ("fin" if pc == lab["fin"] else "erreur"), ecran, e.lire_xram(so.io.X_SALLE, 0x1800), c, errno
    finally:
        e.fin()


@pytest.fixture(scope="module")
def cle():
    d = Path(tempfile.mkdtemp(prefix="cle-"))
    so.ecrire_cle(d, [(1, 1), (1, 3), (4, 5), (12, 9)])
    return d


@pytest.mark.parametrize("niveau,salle", [(1, 1), (1, 3), (4, 5), (12, 9)])
def test_salle_chargee_par_la_loci_puis_dessinee(cle, niveau, salle):
    etat, ecran, tampon, c, _ = executer(niveau, salle, cle)
    assert etat == "fin"
    lst, img = so.liste(niveau, salle)
    assert tampon[:len(img)] == img                       # le fichier est arrivé intact en XRAM
    assert ecran == so.reference(niveau, salle)           # et le rendu est celui de la référence


def test_cout_du_chargement(cle):
    _, _, _, c, _ = executer(1, 1, cle)
    lecture = c[1] - c[0]                                 # entre apres_efface et apres_chargement
    # modèle instantané de Phosphoric : les images restent en XRAM, seule la liste de dessin des essais (moins de 1 Ko) est copiée
    assert lecture < 20_000, lecture


def test_fichier_absent_signale_une_erreur(cle):
    etat, ecran, _, _, errno = executer(2, 7, cle)       # cette salle n'est pas sur la clé
    assert etat == "erreur"
    assert errno != 0
    assert set(ecran) == {0x40}                           # rien n'a été dessiné


def test_les_fichiers_de_la_cle_ne_sont_pas_modifies(cle):
    avant = {p.name: p.read_bytes() for p in (cle / "POP").iterdir()}
    executer(1, 1, cle)
    assert {p.name: p.read_bytes() for p in (cle / "POP").iterdir()} == avant
    assert sorted(p.name for p in cle.iterdir()) == ["POP"]
