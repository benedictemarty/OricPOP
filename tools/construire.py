"""Construction du jeu (src/main.s) : assemblage, contenu de la RAM au lancement et fichiers de la clé USB. Utilisé par
run_oric.py, boot_oric.py, fin_oric.py, mesure_trames.py et par les essais."""
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import phosphoric as ph  # noqa: E402
import etat_oric as et  # noqa: E402
import musique_oric as mu  # noqa: E402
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
        "clrF", "clrB", "clrU", "clrD", "clrbtn", "JSTKX", "JSTKY", "btn", "clrSEL", "clrDESEL", "CharPosn",
        "addmobs", "addsfx", "rnd", "entrance", "dispmsg", "SHOWTIME", "getlevelno", "message", "msgtimer", "timerequest", "milestone",
        "FrameCount", "NextTimeMsg", "KidLife", "KidY", "KidStrength", "MaxKidStr", "OppStrength", "exitopen",
        "BlueType", "BlueSpec", "calcmenu", "tempblockx", "tempblocky", "tempscrn", "Mult10", "handler", "wipebuf", "redbuf", "movebuf", "floorbuf",
        "halfbuf", "objbuf", "fredbuf", "topbuf", "BlockBot", "XCO", "Kid", "Shad", "Char", "Op"]
# ceux de FRAMEADV seulement (FA_* dans symboles.inc)
NOMS_FA = ("yindex", "drawobjs", "rowno", "setback", "L_FAST_cont", "colno", "getprev", "Dy", "Ay", "getbelow", "PREV", "PRECED", "sprev", "spreced",
           "getobjid", "state", "blockxco", "objid", "RedBlockFast")
PREFERES = {"DoShad": "TOPCTRL"}      # symboles définis dans deux modules : celui de ce module est l'adversaire du jeu


def symbole(modules, nom):
    if nom in PREFERES:
        return modules[PREFERES[nom]][2][nom]
    vus = {m[2][nom] for m in modules.values() if nom in m[2]}
    assert len(vus) == 1, (nom, vus)
    return vus.pop()


def ecrire(chemin, octets):
    """Écrit le fichier s'il a changé (le format ou les images évoluent)."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if not chemin.exists() or chemin.read_bytes() != octets:
        chemin.write_bytes(octets)


def cle_personnages():
    """Clé USB du jeu (build/oric/cle), avec les images des personnages : POP/0000.BIN (communs), POP/0001.BIN à 0005.BIN (adversaires)."""
    ecrire(CLE / "POP/0000.BIN", io.fichier_persos())
    for k in range(1, len(io.CHSETS_GARDE) + 1):
        ecrire(CLE / f"POP/{k:04d}.BIN", io.fichier_garde(k))
    return CLE


def cle_salles(niveau, salles):
    """La clé du jeu, avec POP/NNSS.BIN des salles demandées et POP/NN00.BIN (le niveau), à jour."""
    cle = cle_personnages()
    data = room.Data()
    ecrire(cle / f"POP/{niveau:02d}00.BIN", (popdata.LEVELS_DIR / f"LEVEL{niveau}").read_bytes())
    for k in salles:
        ecrire(cle / f"POP/{niveau:02d}{k:02d}.BIN", io.fichier_salle(niveau, k, data))
    return cle


def texte_symboles(modules):
    """symboles.inc du harnais : adresses POP_*, et la macro des tables par niveau (fond du décor, numéro du fichier des images du garde)."""
    data = room.Data()
    bg = ", ".join(str(data.bgset1[n]) for n in range(15))
    gs = ", ".join(str(io.numero_garde(n)) for n in range(15))
    return ("".join(f"POP_{n} = ${symbole(modules, n):04x}\n" for n in NOMS)
            + "".join(f"FA_{n} = ${modules['FRAMEADV'][2][n]:04x}\n" for n in NOMS_FA)
            + "ADR_NIV = $02F8\n" + f"BLUEPRINT = ${ro.DONNEES['blueprnt']:04x}\n" + f"MAC_BG .macro\n.byte {bg}\n.endm\nMAC_GS .macro\n.byte {gs}\n.endm\n"
            + "MAC_SONS .macro\n" + "\n".join(sn.lignes()[0]) + "\n.endm\nMAC_TONS .macro\n" + "\n".join(sn.lignes()[1]) + "\n.endm\n" + et.macro() + mu.macro())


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
            **ro.DEFINITIONS}
    return [f"{n}={v}" for n, v in defs.items()]


def assembler_jeu(modules, dossier, niveau, jeu=True, dessin=True, trames=0, cadence=0, touche=(0, 0, 0)):
    """Assemble src/main.s dans DOSSIER ; rend (bibliothèques ou None, programme, étiquettes). JEU : la boucle sans fin ; sinon un
    essai de TRAMES images, avec la touche (colonne, bit, image) de la matrice du clavier."""
    dossier = Path(dossier)
    (dossier / "symboles.inc").write_text(texte_symboles(modules))
    return ph.assembler_en_deux(SOURCE, definitions(niveau, jeu, dessin, trames, cadence, touche), dossier, dessin)


def assembler_bloc(modules, nom="regles"):
    """(octets, étiquettes) de src/regles.s (bloc SUITE) de src/vite.s (VITE) de src/copies.s (COPIES) ou de src/musique.s (MUSIQUE)."""
    with tempfile.TemporaryDirectory(prefix="bloc-") as d:
        (Path(d) / "symboles.inc").write_text(texte_symboles(modules))
        b, lab = ph.assembler(RACINE / f"src/{nom}.s", definitions(), include=d)
        return b.read_bytes(), lab


_blocs = {}


def blocs(modules):
    """[(adresse, octets)] des blocs logés dans du code d'origine jamais atteint, où mènent les détours de relocate_oric.py : à charger après
    les modules."""
    cle = texte_symboles(modules)
    if cle not in _blocs:
        _blocs[cle] = [(adr, assembler_bloc(modules, nom)[0]) for adr, nom in ((ro.SUITE, "regles"), (ro.VITE, "vite"), (ro.COPIES, "copies"), (ro.MUSIQUE, "musique"),
                                                                       (ro.AIRS, "airs"))]
    return _blocs[cle]


def segments(modules, niveau, brut, libs, programme):
    """Ce qui doit être en RAM au lancement : [(adresse, octets)]. Sans bibliothèques (LIBS = None) : essai sans dessin."""
    s = [(adr, octets) for adr, octets, _ in modules.values()]
    s += [ro.stubs(bool(libs)), *blocs(modules), (ro.DONNEES["blueprnt"], bytes(brut))]
    if libs:
        s.append((ro.HAL, Path(libs).read_bytes()))
    s.append((ro.HARNAIS, Path(programme).read_bytes()))
    return s


def charger(e, dossier, segs, lancement):
    """Écrit les segments dans la RAM de l'émulateur (overlay actif, $0400-$9FFF à zéro) et place PC sur LANCEMENT."""
    e.overlay()
    for n, (adr, octets) in enumerate([(0x0400, bytes(0x9C00)), *segs]):
        f = Path(dossier) / f"segment{n}.bin"
        f.write_bytes(octets)
        e.cmd(f"load-mem {f} {adr:X}")
    e.cmd(f"set PC {lancement:X}")
