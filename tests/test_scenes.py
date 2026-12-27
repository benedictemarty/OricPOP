"""E15-6 : scènes de la princesse (src/scene.s, tools/scenes_oric.py) et leur enchaînement avec le jeu."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo", "bin2tap")
import boot_oric as bo  # noqa: E402
import construire as co  # noqa: E402
import relocate_oric as ro  # noqa: E402
import scenes_oric as sc  # noqa: E402


@pytest.fixture(scope="module")
def origine():
    return sc.modules_origine()


@pytest.fixture(scope="module")
def modules():
    bo.fichiers()
    return ro.construire()


def lire(e, adr, n):
    return b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x800, adr + n - a):X}")[3:].replace(" ", "")) for a in range(adr, adr + n, 0x800))


def jusqu_a(e, *adresses):
    """Reprend jusqu'à l'une des adresses ; rend le PC et A."""
    ids = [re.search(r"id=(\d+)", e.cmd(f"break {a:X}")).group(1) for a in adresses]
    e.p.stdin.write("continue\n")
    e.p.stdin.flush()
    e.attendre("EVT stopped")
    r = e.cmd("regs")
    for i in reversed(ids):
        e.cmd(f"unbreak {i}")
    return int(re.search(r"PC=([0-9A-F]+)", r).group(1), 16), int(re.search(r"\bA=([0-9A-F]+)", r).group(1), 16)


def lancer(modules, niveau):
    """Le jeu, chargé en mémoire, arrêté au début d'une image."""
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="scn-"))
    libs, programme, lab = co.assembler_jeu(modules, d, niveau)
    e = co.ph.Emu(co.cle_salles(niveau, range(1, 25)))
    co.charger(e, d, co.segments(modules, niveau, co.niveau_brut(niveau), libs, programme), lab["debut"])
    for _ in range(3):
        jusqu_a(e, lab["oric_frame"])
    return e, lab


def rejouer(table, depart):
    """Les écrans que donne la table lue par scene.s."""
    ecran, k = bytearray(depart), 4
    for _ in range(int.from_bytes(table[:2], "little")):
        duree, n = table[k], table[k + 1]
        k += 2
        for _ in range(n):
            ou, larg, haut, src = int.from_bytes(table[k:k + 2], "little") - 0xA000, table[k + 2], table[k + 3], int.from_bytes(table[k + 4:k + 6], "little") - sc.TABLE
            for j in range(haut):
                ecran[ou + 40 * j:ou + 40 * j + larg] = table[src + j * larg:src + (j + 1) * larg]
            k += 6
        yield duree, bytes(ecran)


@pytest.mark.parametrize("scene,etat,images", [(0, 3, 218), (1, 3, 52), (2, 4, 52), (4, 5, 72), (5, 7, 84), (8, 6, 110), (6, 3, 102), (7, 3, 74)])
def test_table_sans_perte(origine, scene, etat, images):
    """La table compacte redonne chaque écran composé ; le nombre d'images est celui de la scène d'origine sans musique."""
    composees = sc.composer(sc.relever(origine, scene, etat), scene)
    assert len(composees) == images
    assert list(rejouer(*sc.table(composees))) == composees


def test_chambre_vide():
    """Les deux dessins préparatoires concordent partout où ils n'ont ni personnage, ni sablier, ni fenêtre."""
    ch = sc.chambre()
    hg3 = sc.lignes(sc.deplier((sc.DESSINS / "PAC.HG3").read_bytes()))
    assert all(ch[y][c] == hg3[y][c] for y in range(192) for c in (*range(13, 18), *range(33, 40)) if not 100 <= y < 114)


def test_quand_une_scene_est_jouee(modules):
    """Avant les niveaux 2, 4, 6, 8, 9 et 12 (LoadNext1 d'origine), avec le sablier de getglass ; jamais après une mort."""
    e, lab = lancer(modules, 1)
    try:
        s = {n: co.symbole(modules, n) for n in ("NextLevel", "level", "MinLeft")}
        rn = lab["rn_relance"]
        getmin = ro.SUITE + 15
        vus = {}
        for niveau, minutes in [(n, 0x60) for n in range(1, 15)] + [(2, m) for m in (0x41, 0x40, 0x21, 0x20, 0x11, 0x10, 0x06, 0x05, 0x00)]:
            e.cmd(f"write {s['level']:X} {max(niveau - 1, 0) or 1:X}")
            e.cmd(f"write {s['NextLevel']:X} {niveau:X}")
            e.cmd(f"write {getmin:X} 60")            # le temps restant est donné ici
            e.cmd(f"write {s['MinLeft']:X} {minutes:X}")
            e.cmd(f"set PC {rn:X}")
            pc, a = jusqu_a(e, lab["rn_prog"], lab["rn_choisi"])
            vus[niveau, minutes] = a if pc == lab["rn_prog"] else None
        assert {n: v for (n, m), v in vus.items() if m == 0x60} == {**dict.fromkeys(range(1, 15)), 2: 13, 4: 23, 6: 33, 8: 83, 9: 43, 12: 53}
        assert [vus[2, m] for m in (0x41, 0x40, 0x21, 0x20, 0x11, 0x10, 0x06, 0x05, 0x00)] == [13, 14, 14, 15, 15, 16, 16, 17, 17]
        assert {n for n, *_ in sc.SCENES} == {10 * k + g for k in (1, 2, 3, 4, 5, 8) for g in range(3, 8)} | {60, 70, 90, 91, 92, 93}
    finally:
        e.fin()


@pytest.mark.parametrize("passer", [False, True])
def test_du_niveau_1_au_niveau_2_par_la_scene(modules, passer):
    """La scène est jouée jusqu'à sa dernière image (ou passée par RETURN), puis le jeu reprend au niveau 2, avec ses points de vie et son temps."""
    e, lab = lancer(modules, 1)
    try:
        s = {n: co.symbole(modules, n) for n in ("NextLevel", "level", "MaxKidStr", "KidStrength", "FrameCount")}
        e.cmd(f"write {s['MaxKidStr']:X} 5")
        e.cmd(f"write {s['FrameCount']:X} 88")
        e.cmd(f"write {s['FrameCount'] + 1:X} 13")      # 5 000 images : environ 7 minutes, sablier dans l'état 3
        e.cmd(f"write {s['NextLevel']:X} 2")
        assert jusqu_a(e, lab["rn_prog"])[1] == 13
        ecrans = [x for _, x in rejouer(*_scene(13))]
        assert e.tourner(60_000_000, lambda: lire(e, 0xA000, 7680) in ecrans), "la scène n'apparaît pas"
        debut = e.cycles()
        if passer:
            e.cmd("keys \\n")
        else:
            assert e.tourner(20_000_000, lambda: lire(e, 0xA000, 7680) == ecrans[-1]), "la dernière image n'apparaît pas"
        jusqu_a(e, lab["oric_frame"])
        if passer:
            assert e.cycles() - debut < 52 * 90_000     # sans attendre les 52 images de 9 centièmes, au moins
        jusqu_a(e, lab["oric_frame"])
        assert lire(e, s["level"], 1)[0] == 2
        assert lire(e, s["MaxKidStr"], 1)[0] == lire(e, s["KidStrength"], 1)[0] == 5
        assert 5000 <= int.from_bytes(lire(e, s["FrameCount"], 2), "little") <= 5003
    finally:
        e.fin()


def _scene(numero):
    """(table, écran de départ) dans POP/SCnn.BIN."""
    octets, k, blocs = (co.CLE / f"POP/SC{numero}.BIN").read_bytes(), 0, {}
    while octets[k] == 0:
        adr, n = int.from_bytes(octets[k + 1:k + 3], "little"), int.from_bytes(octets[k + 3:k + 5], "little")
        blocs[adr] = octets[k + 6:k + 6 + n]
        k += 6 + n
    table, a = b"", sc.TABLE
    while a in blocs and a < 0xA000:                   # une longue table est en plusieurs morceaux
        table += blocs[a]
        a += len(blocs[a])
    return table, blocs[0xA000][:7680]


def test_temps_ecoule_sablier_vide_puis_titre(modules):
    e, lab = lancer(modules, 2)
    try:
        t = co.symbole(modules, "FrameCount")
        n = 60 * 725 + 4
        e.cmd(f"write {t:X} {n & 255:X}")
        e.cmd(f"write {t + 1:X} {n >> 8:X}")
        assert jusqu_a(e, lab["rn_prog"])[1] == 60
        ecrans = [x for _, x in rejouer(*_scene(60))]
        assert e.tourner(60_000_000, lambda: lire(e, 0xA000, 7680) in ecrans)
        e.tourner(400_000)
        e.cmd("keys \\n")
        titre = bo.to.image()[:40 * 50]
        assert e.tourner(60_000_000, lambda: lire(e, 0xA000, 2000) == titre), "l'écran titre ne revient pas"
    finally:
        e.fin()


def test_eclairs_dans_le_fichier_de_la_scene_d_ouverture(modules):
    """POP/SC90.BIN : cinq fois un écran blanc (attribut en première case de chaque ligne), et l'image intacte ensuite."""
    ecrans = [x for _, x in rejouer(*_scene(90))]
    blancs = [n for n, x in enumerate(ecrans) if x[::40] == b"\x17" * 192]
    assert len(blancs) == 5 and [b - a for a, b in zip(blancs, blancs[1:])] == [2] * 4
    assert all(ecrans[n + 1][::40] == ecrans[0][::40] and len(ecrans[n]) == 7680 for n in blancs)
