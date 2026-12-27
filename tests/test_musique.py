"""E15-7 : airs du jeu (src/musique.s) et des scènes (tools/musique_oric.py, src/scene.s)."""
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import outils  # noqa: E402
outils.exiger("emulateur", "neo", "bin2tap")
import musique_oric as mu  # noqa: E402
import relocate_oric as ro  # noqa: E402
import scenes_oric as sc  # noqa: E402
import test_scenes as ts  # noqa: E402

VOIES = (2, 3, 4, 5, 9, 10)


def psg(e):
    r = dict(kv.split("=") for kv in e.cmd("peek psg").split()[1:] if kv.startswith("r"))
    return {int(k[1:]): int(v, 16) for k, v in r.items() if k[1:].isdigit()}


@pytest.fixture(scope="module")
def jeu():
    modules = ro.construire()
    e, lab = ts.lancer(modules, 2)
    e.cmd(f"write {ro.MUET:X} 0")
    yield e, lab, {n: ts.co.symbole(modules, n) for n in ("SongCue", "level", "NextLevel", "FrameCount")}
    e.fin()


def appeler(e, adresse, a=0):
    """Appelle une routine (retour sur une boucle en $0140) ; l'état du jeu importe peu."""
    e.cmd("write 1FE 3F")
    e.cmd("write 1FF 1")
    e.cmd("set SP FD")
    e.cmd(f"set A {a:X}")
    e.cmd(f"set PC {adresse:X}")
    ts.jusqu_a(e, 0x140)
    e.cmd("set PC 200")


def test_scenes_et_jeu_ont_les_airs_que_l_original_demande():
    assert set(mu.JEU) == set(range(1, 13)) and {3, 13, 14, 15, 16} <= set(mu.SCENES) and set(mu.OUVERTURE) == set(range(4, 13))
    for air in (*mu.JEU.values(), *mu.SCENES.values(), *mu.OUVERTURE.values()):
        chant, basse = (sum(d for _, d in mu.notes(v)) for v in air[1:])
        assert abs(chant - basse) <= 1, air
        assert all(mu.periode(n) < 4096 for v in air[1:] for n, _ in mu.notes(v) if n is not None)
    assert all(mu.unites(a) <= 40 for a in mu.JEU.values())            # moins de 3,5 secondes


@pytest.mark.parametrize("numero", sorted(mu.JEU))
def test_air_joue_note_a_note(jeu, numero):
    """CUESONG, puis une image après l'autre : les registres B et C du PSG suivent la partition ; à la fin, silence et SongCue à zéro."""
    e, _, s = jeu
    e.cmd("write 140 4C 40 01")
    appeler(e, ro.MUSIQUE + 3)
    assert psg(e)[9] == psg(e)[10] == 0
    appeler(e, ro.MUSIQUE + 6, numero)
    attendu = psg(e)
    for k, regs in enumerate(mu.ecritures(mu.JEU[numero])):
        assert ts.lire(e, s["SongCue"], 1)[0] == numero
        appeler(e, ro.MUSIQUE)
        attendu.update(regs)
        vu = psg(e)
        assert {r: vu[r] for r in VOIES} == {r: attendu[r] for r in VOIES}, k
    assert ts.lire(e, s["SongCue"], 1)[0] == 0 and vu[9] == vu[10] == 0


def test_musique_non_au_menu_aucun_air(jeu):
    e, _, s = jeu
    e.cmd("write 140 4C 40 01")
    e.cmd(f"write {ro.MUET:X} A5")
    appeler(e, ro.MUSIQUE + 6, 7)
    appeler(e, ro.MUSIQUE)
    assert ts.lire(e, s["SongCue"], 1)[0] == 0 and psg(e)[9] == psg(e)[10] == 0
    e.cmd(f"write {ro.MUET:X} 0")


def test_nouvelle_partie_air_du_danger_et_bruitages_en_meme_temps():
    """Niveau 1, temps à zéro : l'air du danger (StartGame d'origine), sans arrêter le jeu ; un bruitage garde la voie A."""
    modules = ro.construire()
    e, lab = ts.lancer(modules, 1)
    try:
        song, compte, table = (ts.co.symbole(modules, n) for n in ("SongCue", "FrameCount", "soundtable"))
        assert ts.lire(e, song, 1)[0] == 3
        t0 = ts.lire(e, compte, 1)[0]
        e.cmd(f"write {table:X} 01 08")
        for _ in range(2):
            ts.jusqu_a(e, lab["oric_frame"])
        r = psg(e)
        assert r[7] == 0x79 and r[9]
        assert ts.lire(e, compte, 1)[0] > t0                       # le jeu continue
        for _ in range(mu.unites(mu.JEU[3])):
            ts.jusqu_a(e, lab["oric_frame"])
        assert ts.lire(e, song, 1)[0] == 0 and psg(e)[9] == 0
    finally:
        e.fin()


def test_l_air_de_l_escalier_finit_avant_le_niveau_suivant():
    modules = ro.construire()
    e, lab = ts.lancer(modules, 2)
    try:
        s = {n: ts.co.symbole(modules, n) for n in ("SongCue", "NextLevel")}
        e.cmd(f"write {s['NextLevel']:X} 3")
        ts.jusqu_a(e, lab["rn_relance"])
        e.cmd(f"write {s['SongCue']:X} 9")
        dem = ts.co.assembler_bloc(modules, "musique")[1]["mu_dem"]
        e.cmd(f"write {dem:X} 9")
        debut = e.cycles()
        ts.jusqu_a(e, lab["rn_choisi"])
        attendu = (mu.unites(mu.JEU[9]) + 1) * 83_332
        assert 0.9 * attendu < e.cycles() - debut < 1.1 * attendu
        assert psg(e)[9] == psg(e)[10] == 0
    finally:
        e.fin()


def jouer_partition(octets):
    """{centième: {registre: valeur}} de ce que lit src/scene.s."""
    t, k, sortie = -1, 0, {}
    while octets[k]:
        t += octets[k]
        n = octets[k + 1]
        if n:
            sortie[t] = dict(zip(octets[k + 2:k + 2 + 2 * n:2], octets[k + 3:k + 3 + 2 * n:2]))
        k += 2 + 2 * n
    return sortie


def test_partition_des_scenes():
    airs = [(18, mu.OUVERTURE[7]), (900, mu.OUVERTURE[8])]
    lue = jouer_partition(mu.partition(airs))
    for debut, air in airs:
        for k, regs in enumerate(mu.ecritures(air)):
            assert not regs or lue[debut + 8 * k] == regs


@pytest.mark.parametrize("scene,etat", [(0, 3), (1, 3), (5, 7), (6, 3), (7, 3)])
def test_une_scene_attend_la_fin_de_ses_airs(scene, etat):
    images = sc.relever(sc.modules_origine(), scene, etat)
    suite, airs = sc.mettre_en_musique(images, scene)
    total = sum(map(sc.duree, suite))
    assert airs and [im for k, im in enumerate(suite) if k == 0 or im is not suite[k - 1]] == images      # rien d'ôté, rien de déplacé
    fins = [t + 8 * mu.unites(a) for t, a in airs]
    assert all(f <= t for f, (t, _) in zip(fins, airs[1:])) and fins[-1] <= total + 8


def test_tonnerre_et_eclairs_quand_le_sablier_apparait():
    """Scène d'ouverture : à l'image où le sablier apparaît, cinq écrans blancs et le bruit de la voie A, qui finit par se taire."""
    images, _ = sc.mettre_en_musique(sc.relever(sc.modules_origine(), 0, 3), 0)
    k, t = sc.apparition(images)
    assert not any(im["bg"] for im in images[:k]) and images[k]["bg"]
    faux = [(sc.duree(im), bytes([0x40 + n % 32]) * 7680) for n, im in enumerate(images)]
    suite = sc.eclairs(faux, k)
    blancs = [n for n, (_, x) in enumerate(suite) if x[0] == 0x17]
    assert blancs == [k, k + 2, k + 4, k + 6, k + 8] and all(suite[n][1][::40] == b"\x17" * 192 for n in blancs)
    assert sum(d for d, _ in suite) == sum(d for d, _ in faux) and [x for _, x in suite if x[0] != 0x17] == [x for _, x in faux]
    lue = jouer_partition(mu.partition([(t + 45, mu.OUVERTURE[11])], t))
    bruit = [(m, r[6], r[8]) for m, r in sorted(lue.items()) if 8 in r]
    assert bruit[0] == (t, 3, 15) and bruit[-1][2] == 0 and 150 < bruit[-1][0] - t < 220
    assert len({m for m, *_ in bruit}) == len(mu.TONNERRE)


@pytest.mark.parametrize("numero", [13, 57, 60, 70, 90, 91, 92, 93])
def test_musique_entiere_jouee_par_le_lecteur(jeu, numero):
    """La routine de src/scene.s, appelée centième après centième sur la table du fichier de la clé : chaque écriture de la partition arrive
    dans le PSG à son instant, long silence ou non."""
    e, _, _ = jeu
    ts.bo.fichiers()
    code, lab = sc.lecteur(numero, "BOOT")[1:]
    table = ts._scene(numero)[0]
    debut = int.from_bytes(table[2:4], "little")
    partition = table[debut - sc.TABLE:]
    attendu = jouer_partition(partition)
    d = Path(tempfile.mkdtemp(prefix="mus-"))
    # au bout de chaque note de la partition, un arrêt : boucle en $0140 qui appelle la routine Y:X fois
    boucle = bytes([0x20, lab["musique"] & 255, lab["musique"] >> 8, 0xC6, 0xF0, 0xD0, 0xF9, 0xC6, 0xF1, 0xD0, 0xF5, 0x4C, 0x4B, 0x01])
    for nom, adr, octets in (("code", 0x600, code), ("part", debut, partition), ("boucle", 0x140, boucle),
                             ("var", lab["mus"], debut.to_bytes(2, "little") + partition[:1])):
        (d / nom).write_bytes(octets)
        e.cmd(f"load-mem {d / nom} {adr:X}")
    for r in (6, 8, 9, 10):
        appeler_ay(e, lab["ay_w"], r, 0)
    etat, avant = {6: 0, 8: 0, 9: 0, 10: 0}, -1
    for instant, regs in sorted(attendu.items()):
        n = instant - avant
        e.cmd(f"write F0 {n & 255:X}")
        e.cmd(f"write F1 {(n >> 8) + 1:X}")
        e.cmd("set SP FF")
        e.cmd("set PC 140")
        ts.jusqu_a(e, 0x14B)
        etat.update(regs)
        vu = psg(e)
        assert {r: vu[r] for r in etat} == etat, (numero, instant)
        avant = instant
    assert vu[8] == vu[9] == vu[10] == 0


def appeler_ay(e, ay_w, registre, valeur):
    e.cmd("write 14B 4C 4B 01")
    e.cmd("write 1FE 4A")
    e.cmd("write 1FF 1")
    e.cmd("set SP FD")
    e.cmd(f"set X {registre:X}")
    e.cmd(f"set A {valeur:X}")
    e.cmd(f"set PC {ay_w:X}")
    ts.jusqu_a(e, 0x14B)
