"""E14-1 : les images du jeu restent dans la mémoire de la LOCI (XRAM) : plan commun à l'Oric et aux outils, et relecture quand le menu
de la LOCI l'a recouverte."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo")
import test_start as ts  # noqa: E402
from test_start import co, io, ph, ro, symbole  # noqa: E402


def test_plan_de_la_xram_identique_dans_les_sources_et_les_outils():
    source = (ROOT / "src/loci.s").read_text(encoding="utf-8")
    for nom in ("X_PERSO", "X_MARQUE", "X_SALLE", "X_GARDE", "X_TMP"):
        assert int(re.search(rf"^{nom}\s*= \$([0-9A-F]+)", source, re.M).group(1), 16) == getattr(io, nom), nom


def test_les_fichiers_ne_se_recouvrent_pas_et_evitent_la_zone_du_menu():
    zones = [(io.X_PERSO, len(io.fichier_persos())), (io.X_SALLE, io.X_GARDE - io.X_SALLE), (io.X_TMP, 2304)]
    zones += [(io.X_GARDE, len(io.fichier_garde(k))) for k in range(1, 6)]
    for debut, n in zones:
        assert debut + n <= 0x8000 or (debut >= 0x8200 and debut + n <= io.X_FIN), (hex(debut), n)
        assert all(debut + n <= d for d, _ in zones if d > debut)
    assert io.fichier_persos()[io.X_MARQUE:io.X_MARQUE + 4] == io.MARQUE


def test_repertoire_de_chaque_table(tmp_path):
    """La table x_pg de l'Oric désigne les répertoires écrits par les outils."""
    (tmp_path / "symboles.inc").write_text(co.texte_symboles(ro.construire()))
    binf, lib = ph.assembler(co.SOURCE, [*co.definitions(), "LIBS=1"], include=tmp_path)
    o = lib["x_pg"] - ro.HAL
    pages = [io.X_PERSO // 256 + io.PAGES_PERSO.get(t, 7) for t in range(7)] + [io.X_SALLE // 256, io.X_SALLE // 256 + 2]
    pages[3] = io.X_GARDE // 256
    assert list(binf.read_bytes()[o:o + 9]) == pages


def test_relecture_exacte_des_personnages():
    for table, nom in io.PERSOS.items():
        for img in io.imgtab.load(nom):
            assert io.image_perso(table, img.index) == (img.width, img.height, io.vers_octets(io.reduire(img)))
    with pytest.raises(KeyError):
        io.image_perso(5, 1)


def test_aucun_fichier_ouvert_pendant_les_images_du_jeu():
    """Du début à la fin de 60 images du jeu avec le garde (niveau 1, salle 3), la LOCI n'ouvre aucun fichier."""
    modules = ro.construire()
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="xram-"))
    brut = co.niveau_brut(1, depart=(3, 11, 0))
    libs, programme, lab = co.assembler_jeu(modules, d, 1, jeu=False, trames=60, touche=(7, 0x10, 1))
    _, lib = ph.assembler(co.SOURCE, [*co.definitions(1, False, True, 60, 0, (7, 0x10, 1)), "LIBS=1"], include=d)
    e = ph.Emu(co.cle_salles(1, [3]))
    try:
        co.charger(e, d, co.segments(modules, 1, brut, libs, programme), lab["debut"])
        def jusqu_a(*noms):
            ids = [re.search(r"id=(\d+)", e.cmd(f"break {a:X}")).group(1) for a in noms]
            e.cmd("continue")
            pc = int(re.search(r"pc=([0-9A-Fa-f]+)", e.attendre("EVT stopped")).group(1), 16)
            for i in reversed(ids):                                         # (les numéros suivants changent quand un point est retiré)
                e.cmd(f"unbreak {i}")
            return pc
        assert jusqu_a(lib["x_lire"], lab["fin"]) == lib["x_lire"]          # contrôle : le début de niveau, lui, lit la clé
        jusqu_a(lab["of_boucle"])
        assert jusqu_a(lib["x_lire"], lab["fin"]) == lab["fin"]
    finally:
        e.fin()


def test_xram_recouverte_par_le_menu_de_la_loci(tmp_path):
    """Le menu de la LOCI sauve la RAM à partir de $0000 : à l'image suivante, le jeu voit que sa marque manque et relit tous ses fichiers."""
    e, labs = ts._lancer_avec_etiquettes(1)
    try:
        ts._jeu_jusqu_a(e, labs["oric_frame"])
        # programme en $9000 : $AA dans toute la XRAM sauf $BFFC et au-delà, puis retour au jeu
        code = bytes([0xA9, 0, 0x8D, 0xA6, 3, 0x8D, 0xA7, 3, 0xA9, 1, 0x8D, 0xA5, 3, 0xA0, 0xBF, 0xA2, 0, 0xA9, 0xAA,
                      0x8D, 0xA4, 3, 0xCA, 0xD0, 0xFA, 0x88, 0xD0, 0xF7, 0x4C, labs["oric_frame"] & 255, labs["oric_frame"] >> 8])
        (tmp_path / "c.bin").write_bytes(code)
        e.cmd(f"load-mem {tmp_path / 'c.bin'} 9000")
        e.cmd("set PC 9000")
        ts._jeu_jusqu_a(e, labs["oric_redessin"])                            # écran redessiné en entier, sans demande du jeu
        ts._jeu_jusqu_a(e, labs["oric_frame"])
        salle = ts.lire(e, symbole(ro.construire(), "VisScrn"), 1)[0]
        for base, voulu in ((io.X_PERSO, io.fichier_persos()), (io.X_GARDE, io.fichier_garde(io.numero_garde(1))),
                            (io.X_SALLE, io.fichier_salle(1, salle))):
            assert e.lire_xram(base, len(voulu)) == voulu, hex(base)
    finally:
        e.p.terminate()
