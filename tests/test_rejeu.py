"""Décor animé : images de tous les états d'une salle, et décor image après image égal au redessin complet, avec les images d'origine comme
avec celles de l'Oric (tools/rejeu_oric.py). Scènes tirées du balayage de 84 scènes du 2026-12-27."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo")
import images_oric as io  # noqa: E402
import rejeu_oric as rj  # noqa: E402
import relocate_oric as ro  # noqa: E402
from popdata import level, room  # noqa: E402

DROITE, GAUCHE, RIEN = (7, 0x10, 2), (5, 0x10, 2), (0, 0, 0)


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


@pytest.mark.parametrize("niveau,depart,touche,trames", [
    (1, (9, 11, 0), DROITE, 55), (4, (1, 13, 255), GAUCHE, 25), (13, (5, 8, 255), RIEN, 55),      # porte d'entrée qui se referme
    (3, (1, 0, 255), DROITE, 40), (6, (1, 19, 255), GAUCHE, 55),                                  # herse
    (4, (7, 12, 0), DROITE, 25)])                                                                 # planche tombée, au palais
def test_aucune_trace_du_decor(modules, niveau, depart, touche, trames):
    assert rj.ecarts(modules, niveau, depart, touche, trames) == ([], [])


@pytest.mark.parametrize("niveau,depart,touche,trames", [(3, (5, 5, 255), DROITE, 22), (2, (6, 11, 255), RIEN, 30), (4, (7, 12, 0), DROITE, 25)])
def test_toute_image_demandee_est_dans_le_fichier_de_la_salle(modules, niveau, depart, touche, trames):
    """Avant : le tranchoir du niveau 3 (salle 5) n'avait qu'une position, le trou d'une planche tombée au palais n'était pas dessiné."""
    releves, _ = rj.relever(modules, niveau, depart, touche, trames)
    images = io.lire_fichier(io.fichier_salle(niveau, depart[0], room.Data()))
    for n, r in enumerate(releves):
        if n and r[0]:
            break                                          # changement de salle, ou redessin final
        manque = {hex(e[0]) for e in (*r[2], *r[3]) if e[0] & 0x7F and (e[0] >> 7, e[0] & 0x7F) not in images}
        assert not manque, (n, manque)


def test_images_des_tranchoirs_piques_et_fioles():
    data = room.Data()
    t = data.t
    vus = set()
    for niveau in range(1, 15):
        for salle in level.load(niveau).rooms:
            pieces = {c.piece for c in salle.tiles} & {io.TRANCHOIR, io.PIQUES, io.FIOLE}
            if not pieces - vus:
                continue
            images = {i << 7 | k for i, k in io.images_de_salle(niveau, salle.number, data)}
            if io.TRANCHOIR in pieces:
                assert {v for n in ("slicertop", "slicerbot", "slicerbot2", "slicerfrnt") for v in t[n]} - {0} <= images
            if io.PIQUES in pieces:
                assert set(t["spikea"][:10]) - {0} <= images
            if io.FIOLE in pieces:
                assert set(data.bubble[:9]) <= images
            vus |= pieces
    assert vus == {io.TRANCHOIR, io.PIQUES, io.FIOLE}


def test_toutes_les_salles_tiennent_en_xram():
    data = room.Data()
    assert max(len(io.fichier_salle(n, k, data)) for n in range(1, 15) for k in range(1, 25)) <= io.X_GARDE - io.X_SALLE
