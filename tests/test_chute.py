"""Planche en chute (DrawFF : quatre images de la liste mid, dont une de type 1) : pas de traînée, et la planche a la forme voulue."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo")
import images_oric as io  # noqa: E402
import relocate_oric as ro  # noqa: E402
import salle_oric as so  # noqa: E402
import test_start as ts  # noqa: E402
from popdata import room  # noqa: E402

SCENE = dict(touche=(5, 0x10, 2), depart=(2, 4, 255))      # niveau 3 : le prince passe salle 1 et tombe avec la planche
COLONNES, LIGNES = range(32, 40), range(63, 192)


@pytest.fixture(scope="module")
def modules():
    ts.cle_salles(3, range(1, 25))
    return ro.construire()


@pytest.mark.parametrize("trames", [44, 45, 46, 47, 48, 50, 55])
def test_planche_sans_trainee(modules, trames):
    """Autour de la planche, l'écran est le décor nu (redessin complet, sans planche) où ses quatre images sont posées ; rien d'autre."""
    data = room.Data()
    ecran, decor, _, _, _ = ts.executer(modules, 3, data, dessin=True, trames=trames, **SCENE)
    images = io.lire_fichier(io.fichier_salle(3, 1, data))
    planche = [(p["IMG"] >> 7, p["IMG"] & 0x7F, p["X"], p["Y"], p["OP"]) for p in ts.DERNIER_MID if p["X"] in (32, 36)]
    assert len(planche) == (4 if trames < 50 else 0)
    voulu = so.rendre(planche, images, bytes(decor)) if planche else decor
    faux = [(y, c) for y in LIGNES for c in COLONNES if ecran[y * 40 + c] != voulu[y * 40 + c]]
    assert faux == []
