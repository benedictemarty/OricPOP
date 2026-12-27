"""Construction du jeu (src/main.s) : assemblage, contenu de la RAM au lancement et fichiers de la clé USB. Utilisé par
run_oric.py, boot_oric.py, fin_oric.py, mesure_trames.py et par les essais."""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402
import sons_oric as sn  # noqa: E402

sys.path.insert(0, str(ro.POP_NEO / "tools"))
import images_oric as io  # noqa: E402
import popdata  # noqa: E402
from popdata import level, room  # noqa: E402

SOURCE = RACINE / "src/main.s"
CLE = RACINE / "build/oric/cle"
OFF_DEPART = 2048 + 0x40        # dans un fichier de niveau : salle, bloc et face de départ du prince

# symboles du code d'origine dont le jeu a besoin (POP_* dans symboles.inc)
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
PREFERES = {"DoShad": "TOPCTRL"}      # symboles définis dans deux modules : celui de ce module est l'adversaire du jeu


def symbole(modules, nom):
    if nom in PREFERES:
        return modules[PREFERES[nom]][2][nom]
    vus = {m[2][nom] for m in modules.values() if nom in m[2]}
    assert len(vus) == 1, (nom, vus)
    return vus.pop()


def cle_personnages():
    """Clé USB du jeu : POP/Cn/NNN.IMG pour les tables de personnages (créée une fois, dans build/oric/cle)."""
    cle = CLE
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


def niveau_brut(niveau, salle=0, depart=None):
    """Le fichier LEVELn d'origine. DEPART = (salle, bloc, face) du prince ; SALLE seule : première case de sol de la rangée du
    milieu (blocs 10 à 19) de cette salle."""
    brut = bytearray((popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes())
    if salle:
        tuiles = level.load(niveau).room(salle).tiles
        depart = (salle, next((b for b in range(10, 20) if tuiles[b] in (1, 2)), 10), 0)
    if depart:
        brut[OFF_DEPART:OFF_DEPART + 3] = bytes(depart)
    return bytes(brut)


def definitions(niveau=1, jeu=True, dessin=True, trames=0, cadence=0, touche=(0, 0, 0)):
    """Les paramètres d'assemblage (-D) de src/main.s."""
    defs = {"LEVELNO": niveau, "BGSET": room.Data().bgset1[niveau], "DRAW": int(dessin), "RUN": int(jeu),
            "FRAMES": trames, "PACE": cadence, "KEYCOL": touche[0], "KEYBIT": touche[1], "KEYAFTER": touche[2],
            "ROOMIMG": ro.ROOM_IMG, "PEELBASE": ro.PEEL_BASE, "PREVBASE": ro.PREV_BASE, "HARNAIS": ro.HARNAIS}
    return [f"{n}={v}" for n, v in defs.items()]


def assembler_jeu(modules, dossier, niveau, jeu=True, dessin=True, trames=0, cadence=0, touche=(0, 0, 0)):
    """Assemble src/main.s dans DOSSIER ; rend (bibliothèques ou None, programme, étiquettes). JEU : la boucle sans fin ; sinon un
    essai de TRAMES images, avec la touche (colonne, bit, image) de la matrice du clavier."""
    dossier = Path(dossier)
    (dossier / "symboles.inc").write_text(texte_symboles(modules))
    return ph.assembler_en_deux(SOURCE, definitions(niveau, jeu, dessin, trames, cadence, touche), dossier, dessin)


def segments(modules, niveau, brut, libs, programme):
    """Ce qui doit être en RAM au lancement : [(adresse, octets)]. Sans bibliothèques (LIBS = None) : essai sans dessin."""
    s = [(adr, octets) for adr, octets, _ in modules.values()]
    s += [ro.stubs(bool(libs)), (ro.DONNEES["blueprnt"], bytes(brut))]
    if libs:
        s.append((ro.HAL, Path(libs).read_bytes()))
    s.append((ro.HARNAIS, Path(programme).read_bytes()))
    if libs:
        s.append((ro.ROOM_IMG, io.fichier_salle(niveau, brut[OFF_DEPART], room.Data())))
    return s


def charger(e, dossier, segs, lancement):
    """Écrit les segments dans la RAM de l'émulateur (overlay actif, $0400-$9FFF à zéro) et place PC sur LANCEMENT."""
    e.overlay()
    for n, (adr, octets) in enumerate([(0x0400, bytes(0x9C00)), *segs]):
        f = Path(dossier) / f"segment{n}.bin"
        f.write_bytes(octets)
        e.cmd(f"load-mem {f} {adr:X}")
    e.cmd(f"set PC {lancement:X}")
