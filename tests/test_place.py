"""Les blocs SUITE (src/regles.s), VITE (src/vite.s), COPIES (src/copies.s), MUSIQUE et AIRS (src/musique.s, src/airs.s) prennent la place de code d'origine que le jeu n'atteint jamais."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import outils  # noqa: E402
outils.exiger("neo")
import atteint_oric as at  # noqa: E402
import construire as co  # noqa: E402
import relocate_oric as ro  # noqa: E402


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


def test_suite_n_est_pas_du_code_d_origine_atteint(modules):
    code, donnees = at.parcourir(modules)
    assert len(code) > 14000
    for zone in (range(ro.SUITE, ro.SUITE_FIN), range(ro.VITE, ro.VITE_FIN), range(ro.COPIES, ro.COPIES_FIN),
                 range(ro.MUSIQUE, ro.MUSIQUE_FIN), range(ro.AIRS, ro.AIRS_FIN)):
        assert not [hex(a) for a in code if a in zone]
        assert not [hex(a) for a in donnees if a in zone]
    subs = modules["SUBS"]
    assert subs[0] <= ro.SUITE and ro.SUITE_FIN <= subs[0] + len(subs[1])
    assert ro.SUITE == subs[2]["ptorchx"]


def test_regles_tiennent_et_leur_table_est_exacte(modules):
    octets, lab = co.assembler_bloc(modules)
    assert len(octets) <= ro.SUITE_FIN - ro.SUITE
    for i, nom in enumerate(("rg_regles", "rg_debut", "rg_entree", "rg_sauver", "rg_nouvelle", "GETMINLEFT", "KEEPTIME", "rg_continuer", "rg_niveau", "rg_temps", "rg_oubli")):
        assert octets[3 * i] == 0x4C and int.from_bytes(octets[3 * i + 1:3 * i + 3], "little") == lab[nom], nom


def test_detours_et_entrees_de_specialk(modules):
    for (module, nom), cible in ro.DETOURS.items():
        adr, octets, sym = modules[module]
        o = sym[nom] - adr
        assert octets[o:o + 3] == bytes([0x4C, *cible.to_bytes(2, "little")]) if cible else octets[o] == 0x60, nom
    adr, octets = ro.stubs(True)
    for nom in ("getminleft", "keeptime"):
        o = co.symbole(modules, nom) - adr
        assert octets[o:o + 3] == bytes([0x4C, *(ro.SUITE + 3 * ro.ENTREES_SUITE.index(nom.upper())).to_bytes(2, "little")])
    o = co.symbole(modules, "cuesong") - adr                         # les airs (src/musique.s)
    assert octets[o] == 0x4C and int.from_bytes(octets[o + 1:o + 3], "little") == ro.MUSIQUE + 6


def test_le_temps_vient_du_source_d_origine():
    import temps_oric
    texte = temps_oric.generer()
    assert (ROOT / "src/temps_orig.s").read_text(encoding="utf-8") == texte
    assert "m_sec = min / 60" in texte
