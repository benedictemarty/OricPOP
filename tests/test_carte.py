"""E6.4b : la carte mémoire complète de l'Oric. Aucun bloc ne se recouvre, tout tient dans la RAM utile
($0600-$9FFF et $C000-$DFFF, l'écran hires occupant $A000-$BFFF), les modules assemblent en NMOS et la liste
des équivalences d'origine qui ne sont pas encore portées est connue et figée."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import relocate_oric as ro  # noqa: E402

RAM = [(0x0600, 0xA000), (0xC000, 0xFFF0)]
# équivalences d'origine sans équivalent sur l'Oric à ce stade (E6.4c les traite : images de personnages,
# tampons de fond, tables Apple de l'écran) ; si cette liste change, le test échoue et force à le dire
NON_PORTEES = {"chtable1", "chtable2", "chtable3", "chtable4", "chtable5", "chtable6", "chtable7", "bgtable1",
               "bgtable2", "menudata", "hrtables", "unpack", "rw18", "peelbuf1",
               "peelbuf2", "bluecopy", "debugs", "params", "spkr"}


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


def taille_hal(tmp):
    """Taille des bibliothèques de l'Oric, assemblées ensemble."""
    src = tmp / "hal_all.s"
    inc = "\n".join(f'.include "{RACINE}/src/{f}.s"' for f in ("zp", "hooks", "input_orig", "dessin", "decor", "lay", "loci", "changesalle", "peel", "bandes", "drawall", "cadence", "clavier", "entree", "frame"))
    # les symboles d'origine (POP_*) et ROOM_IMG viennent du harnais : valeurs factices pour mesurer la taille
    noms = set(re.findall(r"POP_\w+", (RACINE / "src/drawall.s").read_text()))
    noms |= set(re.findall(r"POP_\w+", (RACINE / "src/peel.s").read_text())) | set(re.findall(r"POP_\w+", (RACINE / "src/frame.s").read_text())) | set(re.findall(r"POP_\w+", (RACINE / "src/entree.s").read_text())) | set(re.findall(r"POP_\w+", (RACINE / "src/input_orig.s").read_text()))
    defs = "".join(f"{n} = $1000\n" for n in sorted(noms)) + f"ROOM_IMG = ${ro.ROOM_IMG:04x}\nPEEL_FIN = $A000\nPREV_BASE = $9F50\n"
    src.write_text(f'.cpu "6502"\n{defs}LIRE_TOUCHES = oric_input\nmsg_cle = $1000\n* = ${ro.HAL:04x}\n{inc}\n')
    sortie = tmp / "hal_all.bin"
    r = subprocess.run(["64tass", "-q", "-Wno-portable", "-C", "-a", "--nostart", "-o", str(sortie), str(src)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return sortie.stat().st_size


def blocs(modules, tmp):
    b = [(nom, adr, len(octets)) for nom, (adr, octets, _) in modules.items()]
    b += [("imlists", ro.DONNEES["imlists"], 0xA00),
          ("salle 0 + blueprnt", ro.DONNEES["blueprnt"] - 0x100, 0x100 + 2304),
          ("redbufs", ro.DONNEES["redbufs"], 310),
          ("mobtables+savedgame", ro.DONNEES["mobtables"], 0xF0 + 6),
          ("textline", ro.DONNEES["textline"], 40),
          ("remplacements rts", ro.DONNEES["stubs"], ro.STUBS_TAILLE),
          ("images de la salle", ro.ROOM_IMG, ro.ROOM_IMG_TAILLE),
          ("liste mid précédente", ro.PREV_BASE, ro.PREV_TAILLE),
          ("tampon d'une image de personnage", ro.IMG_BUF, 372),
          ("emplacements d'images (SLOTS)", 0xFA30, 4 * 0x160),
          ("antémémoire des dimensions (DIMC)", 0xFFB0, 64),
          ("fonds sauvegardés (peel)", ro.PEEL_BASE, ro.PEEL_FIN - ro.PEEL_BASE),
          ("changement de niveau (harnais)", ro.NIVEAU, 0xF068 - ro.NIVEAU),
          ("bibliothèques HAL", ro.HAL, taille_hal(tmp))]
    return b


def test_aucun_recouvrement(modules, tmp_path):
    ordre = sorted((a, a + n, nom) for nom, a, n in blocs(modules, tmp_path))
    for (a1, f1, n1), (a2, f2, n2) in zip(ordre, ordre[1:]):
        assert f1 <= a2, f"{n1} (${a1:04X}-${f1 - 1:04X}) recouvre {n2} (${a2:04X})"


def test_tout_tient_dans_la_ram(modules, tmp_path):
    for nom, a, n in blocs(modules, tmp_path):
        assert any(d <= a and a + n <= f for d, f in RAM), f"{nom} ${a:04X}-${a + n - 1:04X} hors de la RAM utile"


def test_les_variables_d_origine_ne_touchent_pas_la_loci():
    # les variables d'origine de $200-$3FF sont à $0400-$05FF : ni les registres de la LOCI ($03A4-$03B7),
    # ni le vecteur d'interruption ($0244)
    assert ro.VARS == 0x0400 and ro.VARS + 0x200 <= ro.VARS_FIN


def test_les_modules_s_assemblent_en_nmos(modules):
    assert len(modules) == 14
    for nom, (adr, octets, sym) in modules.items():
        assert octets, nom


def test_equivalences_non_portees():
    """Toute équivalence `nom = $adresse` d'un module que la carte n'a pas réadressée est connue."""
    connues = set(ro.carte())
    vues = set()
    for f in (ro.POP_NEO / "build/asm").glob("*.asm"):
        for ligne in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^([a-z][a-z0-9]*) = \$[0-9a-f]{3,4}\s*(;.*)?$", ligne)
            if m and m.group(1) != "org":
                vues.add(m.group(1))
    assert vues - connues == NON_PORTEES


def test_places_pour_les_personnages(modules, tmp_path):
    """Les fonds sauvegardés sous les personnages : au moins deux rectangles de prince (au plus 10 x 41 octets), et la
    plus grosse salle (4302 octets) tient dans le tampon des images de la salle."""
    assert ro.PEEL_FIN - ro.PEEL_BASE >= 2 * 10 * 41      # un prince et un garde
    assert ro.ROOM_IMG_TAILLE >= 4302
    assert ro.ROOM_IMG + ro.ROOM_IMG_TAILLE <= 0xA000
