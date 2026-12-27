"""E15-8 : les bruitages d'origine (SOUND.S), claquement par claquement (src/son.s, tools/sons_oric.py)."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo", "bin2tap")
import relocate_oric as ro  # noqa: E402
import sons_oric as sn  # noqa: E402
import test_musique as tm  # noqa: E402
import test_scenes as ts  # noqa: E402

SOURCE = sn.POP_NEO / "upstream/Prince-of-Persia-Apple-II/01 POP Source/Source"


@pytest.fixture()
def jeu():
    modules = ro.construire()
    e, lab = ts.lancer(modules, 2)
    yield e, lab, ts.co.symbole(modules, "soundtable")
    e.fin()


def test_hauteurs_et_durees_a_trois_pour_cent():
    for suite, tons in zip(sn.hb.SOUNDS, sn.tons()):
        assert len(suite) == len(tons)
        for (hauteur, n), (lo, hi, claquements) in zip(suite, tons):
            attendu = sn.hb.tone_cycles(hauteur) / 1.023
            assert claquements == n and abs(sn.cycles_oric(lo, hi) - attendu) <= 0.03 * attendu


def test_la_table_vient_du_source_d_origine():
    """Pas, plaque, porte : hauteur et nombre de claquements lus dans SOUND.S."""
    texte = (SOURCE / "SOUND.S").read_text(errors="replace")
    noms = dict(re.findall(r"^(\w+) = (\d+)", (SOURCE / "SOUNDNAMES.S").read_text(errors="replace"), re.M))
    for nom, routine in (("PlateDown", "DoPlateDown"), ("PlateUp", "DoPlateUp"), ("GateDown", "DoGateDown"), ("Footstep", "DoFootstep"),
                         ("RaisingExit", "DoRaisingExit"), ("RaisingGate", "DoRaisingGate"), ("LoweringGate", "DoLowerGate"), ("JawsClash", "DoJawsClash")):
        y, x, a = map(int, re.search(rf"^{routine}\s+ldy #(\d+)\s+ldx #(\d+)\s+lda #(\d+)\s+jmp tone", texte, re.M).groups())
        assert sn.hb.SOUNDS[int(noms[nom])] == [(y + 256 * x, a)], nom


def test_tous_les_sons_demandes_du_dernier_au_premier(jeu):
    """Deux sons dans la même image : les deux sont joués, au rythme d'origine, sur le volume de la voie A."""
    e, lab, table = jeu
    e.cmd(f"write {table:X} 02 0D 09")                                   # choc contre un mur, puis pas : le pas est joué d'abord
    attendus = [sn.cycles_oric(lo, hi) for son in (9, 13) for lo, hi, n in sn.tons()[son] for _ in range(n)]
    instants, niveaux = [], []
    for _ in attendus:
        ts.jusqu_a(e, lab["st_lo"])
        instants.append(e.cycles())
        r = tm.psg(e)
        niveaux.append(r[8])
        assert r[7] & 9 == 9                                             # voie A sans ton ni bruit : sa sortie suit son volume
    ecarts = [b - a for a, b in zip(instants, instants[1:])]
    assert all(abs(x - y) <= 4 for x, y in zip(ecarts[:2], attendus[:2])) and all(abs(x - y) <= 4 for x, y in zip(ecarts[3:], attendus[3:]))
    assert niveaux == [15, 0] * (len(niveaux) // 2)
    ts.jusqu_a(e, ro.MUSIQUE)                                            # juste après ZEROSOUND
    assert ts.lire(e, table, 1) == b"\0"


def test_le_son_le_plus_long_est_rattrape_par_la_cadence(jeu):
    """Le message clignotant dure 110 ms : l'image s'allonge d'autant, puis les suivantes n'attendent pas."""
    e, lab, table = jeu
    ts.jusqu_a(e, lab["oric_frame"])
    e.cmd(f"write {table:X} 01 10")
    debut = e.cycles()
    ts.jusqu_a(e, lab["oric_cadence"])
    duree = sum(sn.cycles_oric(lo, hi) * n for lo, hi, n in sn.tons()[16])
    assert 100_000 < duree < 120_000 and e.cycles() - debut > duree
    for _ in range(12):
        ts.jusqu_a(e, lab["oric_frame"])
    assert e.cycles() - debut < 12 * 83_332 + duree
