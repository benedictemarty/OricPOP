"""Règles de la partie (src/regles.s) : sorties des niveaux 6 et 12, points de vie et temps gardés, fin du temps, ligne d'état."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo")
import construire as co  # noqa: E402
import etat_oric as et  # noqa: E402
import relocate_oric as ro  # noqa: E402
from test_start import _jeu_jusqu_a, _lancer_avec_etiquettes  # noqa: E402

DEBUT = 0xA000 + 192 * 40


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


class Partie:
    def __init__(self, modules, niveau):
        self.m = modules
        for n in (1, niveau, min(14, niveau + 1)):
            co.cle_salles(n, range(1, 25))
        self.e, self.lab = _lancer_avec_etiquettes(niveau)
        self.image()

    def image(self, n=1):
        for _ in range(n):
            _jeu_jusqu_a(self.e, self.lab["oric_frame"])

    def __getitem__(self, nom):
        return int(self.e.cmd(f"read {co.symbole(self.m, nom):X} 1")[3:].strip(), 16)

    def __setitem__(self, nom, v):
        self.e.cmd(f"write {co.symbole(self.m, nom):X} {v:X}")

    def temps(self, images=None):
        a = co.symbole(self.m, "FrameCount")
        if images is not None:
            self.e.cmd(f"write {a:X} {images & 255:X} {images >> 8:X}")
        return int.from_bytes(bytes.fromhex(self.e.cmd(f"read {a:X} 2")[3:].replace(" ", "")), "little")

    def cellules(self, c, n):
        """Dessins (7 octets) des cellules C à C + N - 1 de la ligne d'état."""
        lignes = [bytes.fromhex(self.e.cmd(f"read {DEBUT + 40 * y:X} 28")[3:].replace(" ", "")) for y in range(7)]
        return [bytes(l[k] for l in lignes) for k in range(c, c + n)]

    def message(self):
        d = et.dessins()
        return " ".join("".join(et.CARACTERES[d.index(c)] for c in self.cellules(14, 12)).split())


@pytest.fixture()
def jouer(modules):
    parties = []

    def f(niveau):
        parties.append(Partie(modules, niveau))
        return parties[-1]
    yield f
    for p in parties:
        p.e.fin()


def test_ligne_d_etat_niveau_puis_temps_et_points_de_vie(jouer):
    p = jouer(1)
    p.image(4)
    assert p.message() == "NIVEAU 1"
    for _ in range(60):
        p.image()
        if "MINUTES" in p.message():
            break
    assert p.message() == "60 MINUTES"
    plein, vide, adv = et.dessins()[-3:]
    espace = et.dessins()[et.CARACTERES.index(" ")]
    assert p.cellules(0, 12) == [plein] * 3 + [espace] * 9
    p["redrawflg"] = 1                                # redessin complet : la ligne d'état revient à l'image suivante
    p.image(2)
    assert p.cellules(0, 12) == [plein] * 3 + [espace] * 9
    p["KidStrength"], p["MaxKidStr"] = 2, 5
    p["OppStrength"], p["ShadID"] = 4, 2
    p.image()
    assert p.cellules(0, 12) == [plein] * 2 + [vide] * 3 + [espace] * 7
    assert p.cellules(28, 12) == [espace] * 8 + [adv] * 4
    p["ShadID"] = 4                                   # squelette : pas de points de vie
    p.image()
    assert p.cellules(28, 12) == [espace] * 12


def test_niveau_6_sortie_par_le_bas_de_la_salle_1(jouer):
    p = jouer(6)
    p["NextTimeMsg"] = 36
    p["MaxKidStr"] = 5
    t = p.temps()
    _jeu_jusqu_a(p.e, ro.SUITE)                       # rg_regles, après la logique de l'image
    p["KidScrn"], p["KidY"] = 1, 10
    _jeu_jusqu_a(p.e, p.lab["rn_relance"])
    p.image(3)
    assert p["level"] == 7 and p["MaxKidStr"] == 5 and p["KidStrength"] == 5      # le maximum de points de vie est gardé
    assert t < p.temps() < t + 10                     # le temps aussi


def test_niveau_12_la_salle_23_mene_au_13_sans_annonce(jouer):
    p = jouer(12)
    _jeu_jusqu_a(p.e, ro.SUITE)
    p["KidScrn"] = 23
    p.image(2)
    assert p["level"] == 13 and p["message"] != 1


def test_mort_les_points_de_vie_gagnes_dans_le_niveau_sont_perdus(jouer, modules):
    p = jouer(2)
    p.temps(5000)
    p["MaxKidStr"] = 6
    p.e.cmd(f"set PC {co.symbole(modules, 'restart') if 'restart' in modules['TOPCTRL'][2] else modules['TOPCTRL'][2]['RESTART']:X}")
    p.image(2)
    assert p["level"] == 2 and p["MaxKidStr"] == 3
    assert 5000 <= p.temps() < 5010


def test_temps_ecoule_nouvelle_partie_au_niveau_1(jouer):
    p = jouer(2)
    p.image(25)                                       # l'annonce du niveau est passée
    p.temps(59 * 725 + 100)                           # dernière minute : les secondes défilent
    p["NextTimeMsg"], p["timerequest"] = 32, 2
    vus = set()
    for _ in range(40):
        p.image()
        vus.add(p.message())
    secondes = sorted(int(v.split()[0]) for v in vus if v.endswith("SECONDES"))
    assert len(secondes) >= 3 and secondes[-1] <= 60 and secondes == list(range(secondes[0], secondes[-1] + 1))
    p.temps(60 * 725 + 4)
    _jeu_jusqu_a(p.e, p.lab["rn_partie"])
    p.image(2)
    assert p["level"] == 1 and p.temps() < 10 and p["MaxKidStr"] == 3
