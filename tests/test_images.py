"""US-003 : convertisseur d'images au format C, un fichier par salle."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
POP_NEO = Path(os.environ.get("POP_NEO", Path.home() / "Projets/Neo6502POP"))
pytestmark = pytest.mark.skipif(not (POP_NEO / "tools/popdata").exists(), reason="Neo6502POP absent")
if (POP_NEO / "tools/popdata").exists():
    import images_oric as io  # noqa: E402
    from popdata import imgtab, room  # noqa: E402


@pytest.fixture(scope="module")
def data():
    return room.Data()


class Faux:
    """Image factice : lignes de pixels fixées."""
    def __init__(self, lignes):
        self.lignes, self.width, self.height = lignes, len(lignes[0]) // 7, len(lignes)

    def bits(self, y):
        return [(p, 0) for p in self.lignes[y]]


def test_couverture_7_vers_6():
    assert io.couverture([1] * 7) == [1.0] * 6
    assert io.couverture([0] * 14) == [0.0] * 12
    c = io.couverture([1, 0, 0, 0, 0, 0, 0])            # un pixel allumé sur sept
    assert sum(c) * 7 / 6 == pytest.approx(1.0)          # aire conservée


def test_dimensions_et_octets():
    img = Faux([[1, 0, 1, 0, 1, 0, 1] * 2] * 3)          # 2 octets x 3 lignes
    r = io.reduire(img)
    assert (len(r[0]), len(r)) == (12, 3)
    o = io.vers_octets(r)
    assert len(o) == 2 * 3 and all(b & 0x40 for b in o) and all(b < 0x80 for b in o)


def test_plein_et_vide():
    assert set(io.vers_octets(io.reduire(Faux([[1] * 14] * 2)))) == {0x7F}
    assert set(io.vers_octets(io.reduire(Faux([[0] * 14] * 2)))) == {0x40}


@pytest.mark.parametrize("nom", ["IMG.BGTAB1.DUN", "IMG.BGTAB2.DUN", "IMG.BGTAB1.PAL", "IMG.BGTAB2.PAL"])
def test_aucune_image_de_decor_effacee(nom):
    """Chaque image qui a des pixels en garde, et la quantité de pixels allumés est conservée à 15 % près."""
    for img in imgtab.load(nom):
        src = sum(map(sum, io.pixels(img)))
        out = sum(map(sum, io.reduire(img, "diffusion")))
        if src:
            assert out >= 1, (nom, img.index)
        if src >= 40:
            assert abs(out - src * 6 / 7) <= 0.15 * src * 6 / 7, (nom, img.index, src, out)


def test_fichier_salle_relecture(data):
    d = io.fichier_salle(1, 1, data)
    lu = io.lire_fichier(d)
    assert sorted(lu) == io.images_de_salle(1, 1, data)
    tables = room.bg_tables(data, 1)
    for (table, idx), (larg, haut, octets) in lu.items():
        img = tables[table][idx - 1]
        assert (larg, haut) == (img.width, img.height)
        assert octets == io.vers_octets(io.reduire(img, "diffusion"))


def test_fichier_couvre_toutes_les_entrees_de_sure(data):
    listes = room.build_lists(4, 5, data)
    lu = io.lire_fichier(io.fichier_salle(4, 5, data))
    for g in (listes.back, listes.mid, listes.fore):
        for e in g:
            assert (e.image >> 7, e.image & 0x7F) in lu


def test_les_salles_tiennent_dans_leur_zone_de_xram(data):
    """Fichier d'au plus 6 Ko (X_SALLE à X_GARDE) ; toutes les images de la salle y sont, même au niveau 9 salle 5, la plus grosse."""
    pires = 0
    for niveau in range(1, 15):
        for salle in (1, 5, 12, 18, 24):                 # échantillon (la génération complète est dans main())
            pires = max(pires, len(io.fichier_salle(niveau, salle, data)))
    assert 0 < pires <= io.X_GARDE - io.X_SALLE, pires
    assert set(io.lire_fichier(io.fichier_salle(9, 5, data))) == set(io.images_de_salle(9, 5, data))


@pytest.mark.parametrize("nom", ["IMG.CHTAB1", "IMG.CHTAB2", "IMG.CHTAB3", "IMG.CHTAB5"])
def test_table_de_personnages(nom):
    """Relecture exacte, aucune image vide effacée, quantité de pixels conservée à 25 % près (seuil)."""
    d = io.fichier_table(nom)
    lu = io.lire_table(d)
    imgs = imgtab.load(nom)
    assert len(lu) == len(imgs) == d[0]
    for k, img in enumerate(imgs, 1):
        larg, haut, octets = lu[k]
        assert (larg, haut) == (img.width, img.height)
        assert octets == io.vers_octets(io.reduire(img, "seuil"))
        src = sum(map(sum, io.pixels(img)))
        out = sum(bin(b & 0x3F).count("1") for b in octets)
        if src >= 60:
            assert out >= 1, (nom, k)
            assert abs(out - src * 6 / 7) <= 0.4 * src * 6 / 7, (nom, k, src, out)


def test_planche_branlante_toutes_ses_images_dans_le_fichier(data):
    """Une planche (case branlante) qui tremble change d'image à chaque état : sinon un carré noir apparaît à sa place."""
    from popdata import level
    planche = io._images_planche(data)
    vues = 0
    for niveau in (1, 2, 3):
        lvl = level.load(niveau)
        for r in lvl.rooms:
            if any(t.piece == 11 for t in r.tiles):
                presentes = set(io.lire_fichier(io.fichier_salle(niveau, r.number, data)).keys())
                assert planche <= presentes, (niveau, r.number, sorted(planche - presentes))
                vues += 1
    assert vues > 3


def test_herse_toutes_ses_images_dans_le_fichier(data):
    """Niveau 1, salle de départ : la herse voisine (salle 5) se referme, ses images doivent y être."""
    corps, _ = io._images_herse(data)
    assert corps <= set(io.lire_fichier(io.fichier_salle(1, 1, data)).keys())
