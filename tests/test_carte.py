"""E6.4b : la carte mémoire complète de l'Oric. Aucun bloc ne se recouvre, tout tient dans la RAM utile
($0200-$02FF, $0400-$9FFF et $C000-$FFEF, l'écran hires occupant $A000-$BFFF), les modules assemblent en NMOS et la liste
des équivalences d'origine qui ne sont pas encore portées est connue et figée."""
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo")
import carte_oric as ca  # noqa: E402
import relocate_oric as ro  # noqa: E402

# équivalences d'origine sans équivalent sur l'Oric à ce stade (E6.4c les traite : images de personnages,
# tampons de fond, tables Apple de l'écran) ; si cette liste change, le test échoue et force à le dire
NON_PORTEES = {"chtable1", "chtable2", "chtable3", "chtable4", "chtable5", "chtable6", "chtable7", "bgtable1",
               "bgtable2", "menudata", "hrtables", "unpack", "rw18", "peelbuf1",
               "peelbuf2", "bluecopy", "debugs", "params", "spkr"}


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


def test_aucun_recouvrement(modules):
    ordre = sorted((a, a + n, nom) for nom, a, n in ca.blocs(modules))
    for (a1, f1, n1), (a2, f2, n2) in zip(ordre, ordre[1:]):
        assert f1 <= a2, f"{n1} (${a1:04X}-${f1 - 1:04X}) recouvre {n2} (${a2:04X})"


def test_docs_carte_est_a_jour(modules):
    assert ca.DOC.read_text(encoding="utf-8") == ca.texte(modules), "relancer make carte"


def test_tout_tient_dans_la_ram(modules):
    for nom, a, n in ca.blocs(modules):
        assert any(d <= a and a + n <= f for d, f in ca.RAM), f"{nom} ${a:04X}-${a + n - 1:04X} hors de la RAM utile"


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


def test_le_decor_en_ram_a_ses_192_lignes():
    """Trois zones (compo.s, omb_adr) : assez de lignes en tout, et chacune dans la RAM."""
    assert ro.OMBRE1_LIGNES + ro.OMBRE2_LIGNES + ro.OMBRE3_LIGNES == 192
    assert ro.OMBRE1 + 40 * ro.OMBRE1_LIGNES <= 0xA000 and ro.OMBRE3 + 40 * ro.OMBRE3_LIGNES <= 0xFFF0
    assert ro.FIN_BAS <= 0x9000         # au-dessus : écran et décor en RAM seulement (Emu.lire_xram y place son programme)
