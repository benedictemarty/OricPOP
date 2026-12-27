"""E6.4b-2 : le début de niveau d'origine (SETINITIALS, initialguards, initCDbuf, STARTKID, PrepCut) tourne en NMOS
sur les 14 niveaux et place le prince là où l'INFO du niveau le dit."""
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import phosphoric as ph  # noqa: E402
import sons_oric as sn  # noqa: E402

POP_NEO = Path.home() / "Projets/Neo6502POP"
_absent = not (Path(ph.EMU).exists() and shutil.which("64tass") and (POP_NEO / "build/asm/SUBS.asm").exists())
pytestmark = pytest.mark.skipif(_absent, reason="Phosphoric, 64tass ou build/asm de Neo6502POP absent")
if not _absent:
    import relocate_oric as ro  # noqa: E402
    import salle_oric as so  # noqa: E402
    import images_oric as io  # noqa: E402
    sys.path.insert(0, str(ROOT / "tests"))
    import test_lay  # noqa: E402
    sys.path.insert(0, str(POP_NEO / "tools"))
    import popdata  # noqa: E402
    from popdata import room  # noqa: E402

NOMS = ["playback", "zerosound", "soundtable", "DoShad", "level", "NextLevel", "SETINITIALS", "BGset1", "yellowflag", "ShadFace", "gotsword", "ShadID",
        "initialguards", "MinLeft", "SecLeft", "cutorder", "soundon", "initCDbuf", "numtrans", "startkid", "KidScrn",
        "cutscrn", "VisScrn", "PrepCut", "ZEROLSTS", "SURE", "SCRNUM", "genCLS", "bgX", "bgY", "bgIMG",
        "bgOP", "fgX", "fgY", "fgIMG", "fgOP", "addchars", "fast", "midX", "midOFF", "midY", "midIMG", "midOP",
        "midTYP", "midTAB", "midCU", "midCD", "midCL", "midCR", "wipeX", "wipeY", "wipeH", "wipeW",
        "ChgKidStr", "ChgOppStr", "SongCue", "misctimers", "animmobs", "animtrans", "bonesrise", "checkalert",
        "LoadKidwOp", "rereadblocks", "unholy", "ctrlplayer", "invert", "CharLife", "redrawflg", "wtlessflash",
        "CharScrn", "animchar", "gravity", "addfall", "setupchar", "getedges", "firstguard", "checkbarr", "collisions",
        "checkgate", "checkfloor", "checkpress", "checkspikes", "checkimpale", "checkslice", "shakeloose", "SaveKid",
        "checkstrike", "checkstab", "chgmeters", "cutcheck", "cutguard", "cutplan", "CUTTIMER", "zeropeels", "zerored", "origstrength", "kbdX", "kbdY", "BTN0",
        "clrF", "clrB", "clrU", "clrD", "clrbtn", "JSTKX", "JSTKY", "btn", "clrSEL", "clrDESEL", "CharPosn"]
LECTURES = ["KidScrn", "KidFace", "KidX", "KidY", "CharBlockX", "CharBlockY", "VisScrn", "KidStrength", "CharLife", "CharPosn"]


@pytest.fixture(scope="module")
def modules():
    return ro.construire()


PREFERES = {"DoShad": "TOPCTRL"}      # symboles définis dans deux modules : celui de ce module est l'adversaire du jeu


def symbole(modules, nom):
    if nom in PREFERES:
        return modules[PREFERES[nom]][2][nom]
    vus = {m[2][nom] for m in modules.values() if nom in m[2]}
    assert len(vus) == 1, (nom, vus)
    return vus.pop()


def brut_salle(niveau):
    return (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()[2048 + 0x40]


def cle_personnages():
    """Clé USB de test : POP/Cn/NNN.IMG pour les tables de personnages (créée une fois, dans build/oric/cle)."""
    cle = ROOT / "build/oric/cle"
    if not (cle / "POP/C0/001.IMG").exists():
        io.ecrire_personnages(cle / "POP")
    return cle


def cle_salles(niveau, salles):
    """La clé de test, avec POP/NNSS.BIN des salles demandées, à jour (réécrits s'ils ont changé : le format des fichiers évolue),
    POP/NN00.BIN (le niveau) et les images de l'adversaire de ce niveau (POP/C3, C7, C8, C9 ou CA)."""
    cle = cle_personnages()
    marque = cle / f"POP/C{io.chiffre_garde(niveau)}/OK"
    if not marque.exists():
        io.ecrire_garde(cle / "POP", niveau)
        marque.write_text("1")
    data = room.Data()
    brut = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()      # le niveau lui-même : POP/NN00.BIN (changement de niveau)
    f0 = cle / f"POP/{niveau:02d}00.BIN"
    if not f0.exists() or f0.read_bytes() != brut:
        f0.write_bytes(brut)
    for k in salles:
        f = cle / f"POP/{niveau:02d}{k:02d}.BIN"
        voulu = io.fichier_salle(niveau, k, data)
        if not f.exists() or f.read_bytes() != voulu:      # (le jeu ne lit plus les listes .LST : seulement les images)
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(voulu)
    return cle


def texte_symboles(modules):
    """symboles.inc du harnais : adresses POP_*, et la macro des tables par niveau (fond du décor, dossier des images du garde)."""
    data = room.Data()
    bg = ", ".join(str(data.bgset1[n]) for n in range(15))
    gs = ", ".join(f"'{io.chiffre_garde(n)}'" for n in range(15))
    return ("".join(f"POP_{n} = ${symbole(modules, n):04x}\n" for n in NOMS)
            + "ADR_NIV = $02F8\nADR_NEUF = $02F9\n" + f"BLUEPRINT = ${ro.DONNEES['blueprnt']:04x}\n" + f"MAC_BG .macro\n.byte {bg}\n.endm\nMAC_GS .macro\n.byte {gs}\n.endm\n"
            + "MAC_SONS .macro\n" + "\n".join(sn.lignes()[0]) + "\n.endm\nMAC_TONS .macro\n" + "\n".join(sn.lignes()[1]) + "\n.endm\n")


def lire(e, adr, n):
    return bytes.fromhex(e.cmd(f"read {adr:X} {n:X}")[3:].replace(" ", ""))


def executer(modules, niveau, data, dessin=False, images=0, trames=0, touche=(0, 0, 0), cadence=0, salle_apres=0, depart=None):
    d = Path(tempfile.mkdtemp(prefix="start-"))
    (d / "symboles.inc").write_text(texte_symboles(modules))
    brut = d / "brut.bin"
    octets = bytearray((popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes())
    if depart:      # (salle, bloc, face) de départ du prince, à la place de ceux du niveau
        octets[2048 + 0x40:2048 + 0x43] = bytes(depart)
    brut.write_bytes(octets)
    libs, binf, lab = ph.assembler_en_deux(ROOT / "tests/start_test.s",
                             [f"LEVELNO={niveau}", f"BGSET={data.bgset1[niveau]}", f"KIDSWORD={0 if niveau == 1 else 1}", f"DRAW={int(dessin)}", "RUN=0", f"FRAMES={trames}", f"PACE={cadence}", f"KEYCOL={touche[0]}", f"KEYBIT={touche[1]}", f"KEYAFTER={touche[2]}",
                              f"ROOMIMG={ro.ROOM_IMG}", f"PEELBASE={ro.PEEL_BASE}", f"PREVBASE={ro.PREV_BASE}", f"HARNAIS={ro.HARNAIS}"],
                             d, dessin)
    (d / "zero.bin").write_bytes(bytes(0x9C00))
    adr_stubs, oct_stubs = ro.stubs(dessin)
    (d / "stubs.bin").write_bytes(oct_stubs)
    e = ph.Emu(cle_salles(niveau, [k for k in (salle_apres, depart[0] if depart else 0) if k]) if dessin else tempfile.mkdtemp(prefix="usb-"))
    try:
        e.overlay()
        e.cmd(f"load-mem {d / 'zero.bin'} 400")
        for nom, (adr, _, _) in modules.items():
            e.cmd(f"load-mem {ro.SORTIE / (nom + '.bin')} {adr:X}")
        e.cmd(f"load-mem {d / 'stubs.bin'} {adr_stubs:X}")
        e.cmd(f"load-mem {brut} {ro.DONNEES['blueprnt']:X}")
        if libs:
            e.cmd(f"load-mem {libs} C000")
        e.cmd(f"load-mem {binf} {ro.HARNAIS:X}")
        if dessin:     # fichier d'images de la salle de départ, chargé après (le binaire efface $A000-$BFFF)
            info = bytes(octets[2048 + 0x40:][:1])
            (d / "images.bin").write_bytes(io.fichier_salle(niveau, info[0], data))
            e.cmd(f"load-mem {d / 'images.bin'} {ro.ROOM_IMG:X}")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        listes = {}
        def lire_listes(point):    # les listes bg et fg sont vidées par le second ZEROLSTS : on les lit après le décor
            ident = re.search(r"id=(\d+)", e.cmd(f"break {point:X}")).group(1)
            e.cmd("continue")
            e.attendre("EVT stopped")
            res = {}
            for g in ("bg", "fg"):
                col = {c: symbole(modules, g + c) for c in ("X", "Y", "IMG", "OP")}
                n = lire(e, col["X"], 1)[0]
                v = {c: lire(e, a + 1, n) for c, a in col.items()}
                res[g] = [(v["IMG"][k] >> 7, v["IMG"][k] & 0x7F, v["X"][k], v["Y"][k], v["OP"][k]) for k in range(n)]
            e.cmd(f"unbreak {ident}")
            return res
        if dessin:
            listes = lire_listes(lab["deco"])
        e.cmd("continue")
        stop = e.attendre("EVT stopped")
        cycles = int(re.search(r"cycles=(\d+)", stop).group(1))
        if trames:       # écran après les trames, puis écran redessiné entièrement de l'état final
            lec = lambda: b"".join(lire(e, a, min(0x1000, 0xA000 + 7680 - a)) for a in range(0xA000, 0xA000 + 7680, 0x1000))
            apres = lec()
            mid = {c: lire(e, symbole(modules, "mid" + c), 1 + 46) for c in ("X", "OFF", "Y", "IMG", "OP", "TYP", "TAB", "CU", "CD", "CL", "CR")}
            globals()["DERNIER_MID"] = [{c: v[k] for c, v in mid.items()} for k in range(1, mid["X"][0] + 1)]
            bg = {c: lire(e, symbole(modules, "bg" + c), 1 + 46) for c in ("X", "Y", "IMG")}      # torches : bg, par `fast`
            globals()["DERNIER_BG"] = [(bg["X"][k], bg["Y"][k], bg["IMG"][k]) for k in range(1, bg["X"][0] + 1)]
            flammes = [(bg["X"][k], bg["Y"][k]) for k in range(1, bg["X"][0] + 1)
                       if bg["IMG"][k] & 0x7F in set(range(0x52, 0x57)) | set(range(0x61, 0x65))]
            etat = {n: lire(e, symbole(modules, n), 1)[0] for n in LECTURES}
            etat["porte_salle5"] = lire(e, ro.DONNEES["blueprnt"] + 720 + 4 * 30 + 9, 1)[0]    # état de la herse (salle 5, bloc 9)
            etat["numtrans"] = lire(e, symbole(modules, "numtrans"), 1)[0]
            e.cmd(f"break {lab['fin2']:X}")
            if salle_apres:      # le prince change de salle : l'écran est redessiné avec les images de la nouvelle salle
                e.cmd(f"write {symbole(modules, 'cutscrn'):X} {salle_apres:X}")
            e.cmd(f"set PC {lab['redo_salle' if salle_apres else 'redo']:X}")
            if salle_apres:
                globals()["DERNIER_LISTES"] = lire_listes(lab["of_fast"])
            e.cmd("continue")
            e.attendre("EVT stopped")
            globals()["DERNIER_IMAGES"] = lire(e, ro.ROOM_IMG, 0x1000) + lire(e, ro.ROOM_IMG + 0x1000, ro.ROOM_IMG_TAILLE - 0x1000)
            return apres, lec(), etat, cycles, flammes
        sym = {n: symbole(modules, n) for n in LECTURES}
        if dessin:
            ecran = b"".join(lire(e, a, min(0x1000, 0xA000 + 7680 - a)) for a in range(0xA000, 0xA000 + 7680, 0x1000))
            mid = {c: lire(e, symbole(modules, "mid" + c), 1 + 46) for c in ("X", "OFF", "Y", "IMG", "OP", "TYP", "TAB", "CU", "CD", "CL", "CR")}
            persos = [{c: v[k] for c, v in mid.items()} for k in range(1, mid["X"][0] + 1)]
            return ecran, cycles, listes, persos
        return {n: lire(e, a, 1)[0] for n, a in sym.items()}, cycles
    finally:
        e.fin()


@pytest.mark.parametrize("niveau", range(1, 15))
def test_debut_de_niveau(modules, niveau):
    data = room.Data()
    v, cycles = executer(modules, niveau, data)
    info = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()[2048 + 0x40:][:3]   # OFF_INFO + $40
    scrn, bloc, face = info
    if niveau == 7:      # le prince commence en bas de la salle 17 : CUTCHECK (AUTO) le fait passer dans la salle du dessous
        from popdata import level
        scrn = level.load(7).room(17).down
    assert v["KidScrn"] == scrn and v["VisScrn"] == scrn
    if niveau == 7:
        return
    assert (v["CharBlockX"], v["CharBlockY"]) == (bloc % 10, bloc // 10)
    # STARTKID écrit CharFace = INFO ^ $FF ; la séquence « turn » du départ normal le retourne, tandis que les
    # départs spéciaux des niveaux 1 (chute) et 13 (course) le laissent tel quel
    assert v["KidFace"] == (face ^ 0xFF if niveau in (1, 13) else face)
    assert v["CharLife"] == 0xFF
    assert cycles < 400_000


@pytest.mark.parametrize("niveau", [1, 2, 4, 6, 9, 12])
def test_decor_de_la_salle_de_depart_par_les_listes_d_origine(modules, niveau):
    """Niveau brut -> début de niveau d'origine -> ZEROLSTS + SURE d'origine -> `oric_drawall` : l'écran est celui
    de la référence Python de la salle où le prince commence."""
    data = room.Data()
    ecran, cycles, listes, persos = executer(modules, niveau, data, dessin=True)
    salle = (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes()[2048 + 0x40]
    # le décor est celui des listes d'origine (SURE : validé sur les 336 salles) ; les flammes des torches varient
    # d'une partie à l'autre, d'où l'oracle sur les listes lues en mémoire plutôt que sur la liste de la référence
    images = io.lire_fichier(io.fichier_salle(niveau, salle, data))
    attendu = so.rendre(listes["bg"], images)
    for p in persos:
        img, typ, off = p["IMG"] & 0x7F, p["TYP"], p["OFF"]
        if not img:
            continue
        cl, cr, cu, cd, tab = p["CL"], p["CR"], p["CU"], p["CD"], p["TAB"]
        if typ & 0x7F == 0:
            off, cl, cr, cu, cd, tab = 0, 0, 40, 0, 192, 0
        if typ & 0x80:
            f = (cle_personnages() / f"POP/C{tab}/{img:03d}.IMG").read_bytes()
            larg, haut, pix = f[0], f[1], f[2:]
        else:
            larg, haut, pix = images[(p["IMG"] >> 7, img)]
        mode = p["OP"] & 0x7F
        op = (1 if mode == 3 else mode) | (p["OP"] & 0x80)
        attendu = test_lay.oracle(attendu, pix, larg, haut, p["X"], p["Y"], [0, 1, 2, 3, 3, 4, 5][off], op, cl, cr, cu, cd)
    attendu = so.rendre(listes["fg"], images, attendu)
    assert ecran == attendu
    assert len(listes["bg"]) > 10
    assert persos, "le prince doit figurer dans la liste mid"
    assert cycles < 2_000_000


@pytest.mark.parametrize("niveau", [1, 4, 9])
def test_trames_sans_touche(modules, niveau):
    """60 images du jeu d'origine (prince sans touche) : l'écran obtenu image après image, avec fonds sauvegardés,
    est celui d'un redessin complet de l'état final ; le prince a bougé (niveau 1 : il tombe)."""
    data = room.Data()
    avant, _ = executer(modules, niveau, data)
    apres, complet, etat, cycles, flammes = executer(modules, niveau, data, dessin=True, trames=60)
    assert etat["KidStrength"] == 3 and etat["CharLife"] == 0xFF   # vivant, intact
    # les flammes de torche changent au hasard à chaque image : on ne compare pas leur rectangle (quelques octets au-dessus de la torche)
    def flamme(k):
        return any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)
    diff = [k for k in range(len(apres)) if apres[k] != complet[k] and not flamme(k)]
    assert not diff, diff[:20]
    assert (etat["KidY"], etat["KidScrn"], etat["KidX"]) != (avant["KidY"], avant["KidScrn"], avant["KidX"])


# Pose (CharPosn) et abscisse du prince après chaque trame, niveau 1, touche maintenue à partir de la 25e trame : relevés du
# portage Neo6502 (même code d'origine, tests/test_roomtest.py::play), le 2026-12-20.
NEO_DROITE = [(1, 77), (2, 77), (3, 77), (4, 77), (5, 85), (6, 88), (7, 91), (8, 96), (9, 97), (10, 99), (11, 103), (12, 108), (13, 110), (14, 113)]
NEO_GAUCHE = [(45, 71), (46, 70), (47, 68), (48, 69), (1, 70), (2, 70), (3, 70), (4, 70), (5, 62), (50, 68), (51, 68), (52, 68), (15, 68), (121, 68)]


@pytest.mark.parametrize("touche,attendu", [((7, 0x10, 24), NEO_DROITE), ((5, 0x10, 24), NEO_GAUCHE)], ids=["droite", "gauche"])
def test_touches_comme_le_portage_neo6502(modules, touche, attendu):
    """Flèche droite : le prince court vers la droite ; flèche gauche : il se retourne puis court à gauche, pose par pose
    comme dans le portage Neo6502 (ce qui suppose FACEJSTK, CLRJSTK, ... du module SPECIALK d'origine)."""
    data = room.Data()
    for k in (1, 6, len(attendu)):
        _, _, e, _, _ = executer(modules, 1, data, dessin=True, trames=24 + k, touche=touche)
        assert (e["CharPosn"], e["KidX"]) == attendu[k - 1], (k, e)


@pytest.mark.parametrize("touche", [(7, 0x10, 24), (5, 0x10, 24), (3, 0x10, 24)], ids=["droite", "gauche", "haut"])
def test_trames_en_marchant_ecran_incremental_egal_redessin(modules, touche):
    """Le prince court, se retourne ou saute pendant 40 trames : aucune traînée (écran image par image = redessin complet)."""
    data = room.Data()
    apres, complet, etat, _, flammes = executer(modules, 1, data, dessin=True, trames=64, touche=touche)

    def flamme(k):
        return any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)
    diff = [k for k in range(len(apres)) if apres[k] != complet[k] and not flamme(k)]
    assert not diff, (len(diff), diff[:20], etat)


def test_scene_immobile_ne_redessine_pas_le_prince(modules):
    """Niveau 9, prince immobile et loin des torches : une trame complète coûte plus de 65 000 cycles, une trame de scène
    immobile (ni remise du fond ni redessin du prince) moins de 40 000 ; l'écran reste celui d'un redessin complet."""
    data = room.Data()
    _, _, _, c20, _ = executer(modules, 9, data, dessin=True, trames=20)
    apres, complet, _, c60, flammes = executer(modules, 9, data, dessin=True, trames=60)
    assert (c60 - c20) / 40 < 40000, (c60 - c20) / 40

    def flamme(k):
        return any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)
    assert not [k for k in range(len(apres)) if apres[k] != complet[k] and not flamme(k)]


def test_cadence_douze_images_par_seconde(modules):
    """Avec la cadence (T2 du VIA), chaque image dure 83 332 cycles que la scène soit immobile (trame courte) ou non ; quand le dessin
    dépasse le budget (garde dans la salle), le retard est rattrapé en sautant un dessin sur deux : 12 images de logique par seconde en moyenne."""
    data = room.Data()
    _, _, _, c20, _ = executer(modules, 9, data, dessin=True, trames=20, cadence=1)
    _, _, _, c50, _ = executer(modules, 9, data, dessin=True, trames=50, cadence=1)
    assert abs((c50 - c20) / 30 - 83332) < 400, (c50 - c20) / 30
    _, _, _, d20, _ = executer(modules, 1, data, dessin=True, trames=40, cadence=1, touche=(7, 0x10, 1), depart=(3, 11, 0))
    _, _, _, d50, _ = executer(modules, 1, data, dessin=True, trames=120, cadence=1, touche=(7, 0x10, 1), depart=(3, 11, 0))
    # niveau 1, salle 3 : le garde fait dépasser 83 332 cycles au dessin ; la logique tourne à 10 à 12 images par seconde en moyenne (un dessin sauté sur deux au plus)
    assert 83332 - 400 < (d50 - d20) / 80 < 100000, (d50 - d20) / 80


def test_changement_de_salle_recharge_les_images(modules):
    """Niveau 1 : le prince est dans la salle 1 ; on la déclare changée en 2 : le redessin charge POP/0102.BIN dans
    la zone d'images (la clé de test) et l'écran est le décor de la salle 2 (flammes de torche exceptées)."""
    data = room.Data()
    _, ecran, _, _, _ = executer(modules, 1, data, dessin=True, trames=1, salle_apres=2)
    fichier = io.fichier_salle(1, 2, data)
    assert globals()["DERNIER_IMAGES"][:len(fichier)] == fichier
    # les listes d'origine (SURE) servent d'oracle : les motifs des murs et les flammes varient d'une partie à l'autre
    attendu = so.rendre(globals()["DERNIER_LISTES"]["bg"], io.lire_fichier(fichier))
    attendu = so.rendre(globals()["DERNIER_LISTES"]["fg"], io.lire_fichier(fichier), attendu)
    attendu = attendu if isinstance(attendu, (bytes, bytearray)) else bytes(b for l in attendu for b in l)
    flammes = [(x, y) for t, i, x, y, _ in globals()["DERNIER_LISTES"]["bg"] if i in set(range(0x52, 0x57)) | set(range(0x61, 0x65))]
    diff = [k for k in range(len(attendu)) if ecran[k] != attendu[k]
            and not any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)]
    assert not diff, diff[:20]


def test_la_herse_voisine_de_la_salle_de_depart_descend_et_s_affiche(modules):
    """Niveau 1 : la herse de la salle 5 se referme en quelques images (état 148 -> 0) et son bord, visible à gauche de la
    salle de départ, est dessiné : le fichier d'images de la salle contient les images de herse (sinon elles sont ignorées)."""
    data = room.Data()
    images = io.lire_fichier(io.fichier_salle(1, 1, data))
    assert (0, 55) in images and (0, 62) in images, "images de herse absentes du fichier de la salle 1"
    _, complet, etat, _, _ = executer(modules, 1, data, dessin=True, trames=30)
    assert etat["porte_salle5"] == 0
    # herse refermée : le treillis occupe les colonnes 0 à 2, des lignes 0 à 50 : au moins 150 pixels allumés de plus que barre seule
    allumes = sum(bin(complet[y * 40 + x] & 0x3F).count("1") for y in range(0, 50) for x in range(0, 3))
    assert allumes > 250, allumes


def test_le_garde_du_niveau_1_est_dessine_et_ne_laisse_pas_de_trace(modules):
    """Salle 3 du niveau 1 (garde au bloc 17) : AUTO crée le garde, ses images (table 3) sont lues sur la clé, l'écran image
    par image est celui du redessin complet."""
    data = room.Data()
    apres, complet, etat, _, flammes = executer(modules, 1, data, dessin=True, trames=40, depart=(3, 11, 0))
    assert any(p["TAB"] == 3 and p["IMG"] & 0x7F for p in DERNIER_MID), DERNIER_MID
    def flamme(k):
        return any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)
    diff = [k for k in range(len(apres)) if apres[k] != complet[k] and not flamme(k)]
    assert not diff, (len(diff), diff[:20], etat)


def test_dessin_saute_ne_laisse_pas_de_trace(modules):
    """Avec la cadence et le garde, un dessin sur deux est sauté : après l'une des deux images consécutives (celle dont le dessin a eu lieu)
    l'écran est celui du redessin complet de l'état du jeu."""
    data = room.Data()
    mini = None
    for n in (90, 91):
        apres, complet, etat, _, flammes = executer(modules, 1, data, dessin=True, trames=n, cadence=1, touche=(7, 0x10, 1), depart=(3, 11, 0))
        def flamme(k, flammes=flammes):
            return any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)
        diff = [k for k in range(len(apres)) if apres[k] != complet[k] and not flamme(k)]
        mini = len(diff) if mini is None else min(mini, len(diff))
    assert mini == 0, mini


def test_combat_niveau_2_sans_trace(modules):
    """Niveau 2, salle 4 : le prince tire l'épée devant le garde, qui attaque (DoShad : AUTO). Trois à quatre personnages
    (prince, garde, épées), dont des fonds de plus de 255 octets : l'écran de chaque image est celui du redessin complet."""
    data = room.Data()
    for n in (4, 10, 22, 40, 60):
        apres, complet, etat, _, flammes = executer(modules, 2, data, dessin=True, trames=n, depart=(4, 12, 255))
        def flamme(k, flammes=flammes):
            return any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)
        diff = [k for k in range(len(apres)) if apres[k] != complet[k] and not flamme(k)]
        assert not diff, (n, len(diff), diff[:10])
    assert any(p["TAB"] == 3 and p["IMG"] & 0x7F for p in DERNIER_MID), DERNIER_MID     # le garde est dessiné


def test_changement_de_niveau_charge_le_niveau_suivant(modules):
    """Le jeu (harnais RUN) tourne au niveau 1 ; NextLevel = 3 (sortie du niveau) : le niveau 3 est lu sur la clé (POP/0300.BIN),
    le début de niveau d'origine est refait (salle de départ, décor de cette salle) et le jeu reprend."""
    import time
    import run_oric
    data = room.Data()
    e = run_oric.lancer(1, fenetre=False, suivants=(2,))
    try:
        def arret():
            e.p.stdin.write("pause\n")
            e.p.stdin.flush()
            e.attendre("EVT stopped")

        def reprise():
            e.p.stdin.write("continue\n")
            e.p.stdin.flush()
        time.sleep(1.5)
        arret()
        assert lire(e, symbole(modules, "level"), 1)[0] == 1
        e.cmd(f"write {symbole(modules, 'NextLevel'):X} 03", prefixe="OK")
        reprise()
        brut = (popdata.LEVELS_DIR / "LEVEL3").read_bytes()
        for _ in range(40):
            time.sleep(0.5)
            arret()
            vu = (lire(e, symbole(modules, "level"), 1)[0], lire(e, symbole(modules, "VisScrn"), 1)[0])
            if vu == (3, brut[2048 + 64]):
                break
            reprise()
        else:
            raise AssertionError(f"le niveau 3 n'est pas atteint : (niveau, salle) = {vu}")
        assert lire(e, symbole(modules, "level"), 1)[0] == 3
        assert lire(e, ro.DONNEES["blueprnt"], 64) == brut[:64]
        depart = brut[2048 + 64]
        assert lire(e, symbole(modules, "VisScrn"), 1)[0] == depart
        reprise()
        time.sleep(1.0)
        arret()
        fichier = io.fichier_salle(3, depart, data)
        assert lire(e, ro.ROOM_IMG, len(fichier)) == fichier           # les images de la salle de départ du niveau 3
    finally:
        e.p.terminate()


def _jeu_jusqu_a(e, adresse, delai=20):
    """Le jeu tourne jusqu'à l'adresse (point d'arrêt retiré ensuite) ; échoue si elle n'est pas atteinte."""
    import threading
    ident = re.search(r"id=(\d+)", e.cmd(f"break {adresse:X}")).group(1)
    garde = threading.Timer(delai, e.p.kill)      # l'attente est bloquante : l'émulateur est tué si rien n'arrive
    garde.start()
    try:
        e.cmd("continue")
        e.attendre("EVT stopped")
    finally:
        garde.cancel()
    e.cmd(f"unbreak {ident}")


def _lancer_avec_etiquettes(niveau):
    import run_oric
    labs, ancien = {}, ph.assembler

    def capture(src, defs=(), include=None):
        b, lab = ancien(src, defs, include)
        labs.update(lab)
        return b, lab
    ph.assembler = capture
    try:
        e = run_oric.lancer(niveau, fenetre=False, suivants=())
    finally:
        ph.assembler = ancien
    e.p.stdin.write("pause\n")
    e.p.stdin.flush()
    e.attendre("EVT stopped")
    return e, labs


def test_mort_puis_bouton_relance_le_niveau(modules):
    """Niveau 2 : le prince perd ses points de vie (ChgKidStr = -3, compté par `chgmeters` d'origine) et meurt par le code d'origine ;
    ESPACE au clavier relance le niveau (RESTART) : niveau relu sur la clé, prince vivant à sa salle de départ, boucle de l'Oric
    en marche, et la table de sauts de $C000 (là où l'Apple II a ses commutateurs) intacte."""
    data = room.Data()
    s = lambda n: symbole(modules, n)     # noqa: E731
    brut = (popdata.LEVELS_DIR / "LEVEL2").read_bytes()
    e, labs = _lancer_avec_etiquettes(2)
    try:
        _jeu_jusqu_a(e, labs["oric_frame"])
        table = lire(e, 0xC000, 24)
        assert table[::3] == bytes([0x4C]) * 8
        _jeu_jusqu_a(e, s("chgmeters"))
        e.cmd(f"write {s('ChgKidStr'):X} FD")
        for _ in range(80):
            _jeu_jusqu_a(e, labs["oric_frame"])
            if lire(e, s("KidLife"), 1)[0] == 4:        # mort, et l'attente d'origine (deadenough) est finie
                break
        else:
            raise AssertionError("le prince ne meurt pas")
        assert lire(e, s("KidStrength"), 1)[0] == 0
        e.cmd(f"write {ro.DONNEES['blueprnt']:X} EE")   # niveau abîmé : il doit être relu
        e.cmd("keys a a")                               # ESPACE entre deux touches sans effet (une espace seule est refusée)
        _jeu_jusqu_a(e, labs["rn_relance"])
        for _ in range(5):
            _jeu_jusqu_a(e, labs["oric_frame"])
        assert lire(e, 0xC000, 24) == table
        assert lire(e, s("level"), 1)[0] == 2 and lire(e, s("KidLife"), 1)[0] == 0xFF
        assert lire(e, s("KidStrength"), 1)[0] == 3
        assert lire(e, s("VisScrn"), 1)[0] == brut[2048 + 64]
        assert lire(e, ro.DONNEES["blueprnt"], 64) == brut[:64]
        fichier = io.fichier_salle(2, brut[2048 + 64], data)
        assert lire(e, ro.ROOM_IMG, len(fichier)) == fichier
    finally:
        e.p.terminate()


def _message(e):
    """Vrai si « CLE USB? » (src/erreur.s) est à l'écran."""
    octets = bytes(int(v, 16) for v in re.findall(r"\$([0-9A-F]{2})\b", (ROOT / "src/erreur.s").read_text().split("msg_cle:")[1]))
    assert len(octets) == 56
    pos = 0xA000 + 192 * 40 + 16
    return b"".join(lire(e, pos + 40 * y, 8) for y in range(7)) == octets


@pytest.mark.parametrize("cas", ["salle", "niveau"])
def test_fichier_illisible_message_puis_reprise(modules, cas):
    """Le fichier de la salle (ou du niveau) suivant manque sur la clé : le jeu affiche « CLE USB? » et recommence la lecture ; le fichier
    revenu, il reprend avec les bonnes données et le message disparaît. (Avant : décor de la salle précédente, ou niveau abîmé.)"""
    data = room.Data()
    s = lambda n: symbole(modules, n)     # noqa: E731
    cle_salles(2, range(1, 25))
    brut = (popdata.LEVELS_DIR / "LEVEL2").read_bytes()
    e, labs = _lancer_avec_etiquettes(1)
    absent = ROOT / ("build/oric/cle/POP/0102.BIN" if cas == "salle" else "build/oric/cle/POP/0200.BIN")
    cache = absent.with_suffix(".ABS")
    try:
        _jeu_jusqu_a(e, labs["oric_frame"])
        assert not _message(e)
        absent.rename(cache)
        if cas == "salle":
            _jeu_jusqu_a(e, s("PrepCut"))
            e.cmd(f"write {s('cutscrn'):X} 02")
        else:
            e.cmd(f"write {s('NextLevel'):X} 02")
        for _ in range(3):                             # plusieurs essais, tous en échec
            _jeu_jusqu_a(e, labs["cs_msg"])
        assert _message(e)
        cache.rename(absent)
        _jeu_jusqu_a(e, labs["oric_frame"])
        assert not _message(e)
        niveau, salle = (1, 2) if cas == "salle" else (2, brut[2048 + 64])
        assert lire(e, s("level"), 1)[0] == niveau
        fichier = io.fichier_salle(niveau, salle, data)
        assert lire(e, ro.ROOM_IMG, len(fichier)) == fichier
        if cas == "niveau":
            assert lire(e, ro.DONNEES["blueprnt"], 64) == brut[:64]
    finally:
        if cache.exists():
            cache.rename(absent)
        e.p.terminate()


@pytest.mark.parametrize("sortie", ["YouWin", "YouLose", "GOATTRACT", "START"])
def test_fin_de_partie_revient_au_niveau_1(modules, sortie):
    """Les autres sorties d'origine (victoire au niveau 14, temps écoulé, démonstration) reviennent au niveau 1 au lieu de la boucle Apple."""
    cle_salles(1, range(1, 25))
    e, labs = _lancer_avec_etiquettes(2)
    try:
        _jeu_jusqu_a(e, labs["oric_frame"])
        table = lire(e, 0xC000, 24)
        e.cmd(f"set PC {symbole(modules, sortie):X}")
        for _ in range(3):
            _jeu_jusqu_a(e, labs["oric_frame"])
        assert lire(e, symbole(modules, "level"), 1)[0] == 1
        assert lire(e, 0xC000, 24) == table
    finally:
        e.p.terminate()


def test_aucune_ecriture_dans_les_commutateurs_de_l_apple(modules):
    """En $C0xx, l'Apple II a ses commutateurs et l'Oric ses bibliothèques : le code d'origine réadressé n'y écrit plus."""
    motif = re.compile(r"\t(?:st[axy]|inc|dec|asl|lsr|rol|ror)\s+\$c0[0-9a-f]{2}\b")       # colonne « instruction assemblée » du listing

    def ecritures(dossier, nom):
        return [l for l in (dossier / f"{nom}.lst").read_text(encoding="utf-8").splitlines() if motif.search(l)]
    assert ecritures(POP_NEO / "build/asm", "TOPCTRL"), "contrôle : le motif doit voir les écritures du code non corrigé"
    for nom in modules:
        assert not ecritures(ro.SORTIE, nom), nom
    octets = modules["TOPCTRL"][1]
    for nom, entree in ro.SORTIES.items():
        o = modules["TOPCTRL"][2][nom] - modules["TOPCTRL"][0]
        assert octets[o:o + 3] == bytes([0x4C, *(ro.NIVEAU + ro.ENTREES_NIVEAU + entree).to_bytes(2, "little")]), nom


def test_prince_qui_tombe_au_bord_gauche_sans_trace(modules):
    """Niveau 5, salle 9 : le prince tombe contre le bord gauche (X = 255, c'est-à-dire -1 : seule sa seconde colonne est à l'écran) ;
    le rectangle sauvegardé doit tenir compte du bord gauche négatif."""
    data = room.Data()
    from popdata import level
    tuiles = level.load(5).room(9).tiles
    bloc = next((b for b in range(10, 20) if tuiles[b] in (1, 2)), 10)
    for n in (14, 16, 20):
        apres, complet, _, _, flammes = executer(modules, 5, data, dessin=True, trames=n, depart=(9, bloc, 255))
        diff = [k for k in range(len(apres)) if apres[k] != complet[k]
                and not any(x - 1 <= k % 40 <= x + 3 and y - 20 <= k // 40 <= y + 1 for x, y in flammes)]
        assert not diff, (n, len(diff), diff[:10])


def test_son_demande_joue_sur_le_psg(modules):
    """Un son ajouté à `soundtable` (ici 8 : message clignotant, premier ton 500/15) est joué par PLAYBACK à l'image suivante : voie A du PSG,
    période de `tools/sons_oric.py`, volume 12, mélangeur « tonalité seule » ; la table est ensuite vidée."""
    import time
    import run_oric
    labs = {}
    ancien = ph.assembler

    def capture(src, defs=(), include=None):
        b, lab = ancien(src, defs, include)
        labs.update(lab)
        return b, lab
    ph.assembler = capture
    try:
        e = run_oric.lancer(1, fenetre=False, suivants=())
    finally:
        ph.assembler = ancien
    try:
        time.sleep(1.2)
        e.p.stdin.write("pause\n")
        e.p.stdin.flush()
        e.attendre("EVT stopped")
        e.cmd(f"write {symbole(modules, 'soundtable'):X} 01 08")
        e.cmd(f"break {labs['snd_play']:X}")
        e.p.stdin.write("continue\n")
        e.p.stdin.flush()
        e.attendre("EVT stopped")
        e.cmd("delete-all-breaks") if False else None
        for _ in range(230):
            e.p.stdin.write("step\n")
            e.p.stdin.flush()
            e.attendre("EVT stopped")
        psg = dict(kv.split("=") for kv in e.cmd("peek psg").split()[1:] if kv.startswith("r"))
        periode = sn.tons()[8][0][0]
        assert (int(psg["r0"], 16), int(psg["r1"], 16)) == (periode & 255, periode >> 8)
        assert (psg["r7"], psg["r8"]) == ("7E", "0C")
    finally:
        e.p.terminate()
