#!/usr/bin/env python3
"""E6 : réadresse les modules d'origine traduits (Neo6502POP/build/asm/*.asm) pour la carte mémoire de l'Oric
et les assemble en 6502 NMOS.

Le code d'origine désigne tout par des équivalences symboliques (`grafix = $400`, `blueprnt = $b700`,
blocs `.virtual $200`) : réadresser, c'est réécrire ces lignes, puis réassembler. Les copies sont dans
`build/oric/asm`, les sources de Neo6502POP ne sont pas touchées.

Carte mémoire de l'Oric (hires en $A000-$BFFF, LOCI en $03A4-$03B7, vecteurs en $0244) :
  $0000-$00FF  page zéro d'origine (elle va jusqu'à $FF)
  VARS $0400-$05FF  variables d'origine de $200-$3FF (qui recouvraient les registres de la LOCI)
  puis les modules, voir MODULES.
Usage : python3 tools/relocate_oric.py [MODULE ...]"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from neo import POP_NEO  # noqa: E402
SORTIE = RACINE / "build/oric/asm"

VARS = 0x0400
VARS_FIN = 0x0600
HARNAIS = 0x0200       # programme principal (src/main.s) : page 2, assemblé à part des bibliothèques (248 octets au plus)
NIVEAU = 0xEE88        # changement de niveau (src/main.s) : $EE88-$F067
ENTREES_NIVEAU = 9     # dans la table de sauts en tête du bloc NIVEAU (src/son.s) : +9 niveau relancé, +12 nouvelle partie, +15 victoire, +18 temps écoulé
# décor sans personnages, 192 lignes de 40 octets en trois zones (src/compo.s) : OMBRE1 suit les données d'origine, jusqu'à l'écran
OMBRE2, OMBRE2_LIGNES = NIVEAU - 43 * 40, 43
OMBRE3 = 0xFA30        # après AUTO : 36 lignes, jusqu'à $FFCF
IMG_BUF = OMBRE2 - 372 # une image de personnage : 2 + 9 x 41 = 371 octets au plus
CHOIX = 0x02FA         # niveau choisi au menu (src/titre.s), suivi de son complément à $5A ; lu une fois par src/main.s
# règles de la partie et ligne d'état (src/regles.s), à la place d'effets de SUBS jamais atteints sur l'Oric (de ptorchx à initit :
# tests/test_place.py le vérifie) ; en tête, sa table de sauts
SUITE, SUITE_FIN = 0x31F0, 0x3758
ENTREES_SUITE = ("SUITE_REGLES", "SUITE_DEBUT", "SUITE_ENTREE", "SUITE_SAUVER", "SUITE_NOUVELLE", "GETMINLEFT", "KEEPTIME", "CONTINUEMSG", "PRINTLEVEL", "TIMELEFTMSG",
                 "SUITE_OUBLI", "SUITE_GARDER", "SUITE_RENDRE")
# remplacements rapides de routines d'origine (src/vite.s), à la place du dessin de l'Apple II dans GRAFIX (DRAWALL et la suite)
VITE, VITE_FIN = 0x0826, 0x0A62
ENTREES_VITE = (("GRAFIX", "calcblue"), ("CTRLSUBS", "RDBLOCK1"), ("FRAMEADV", "FAST"))      # calcblue : dans la table de sauts de GRAFIX
# copies des personnages, déroulées (src/copies.s), à la place de la boucle principale de l'Apple II dans TOPCTRL
COPIES, COPIES_FIN = 0x6EA5, 0x710D
ENTREES_COPIES = tuple(("CTRLSUBS", n) for n in ("LOADKID", "SAVEKID", "LOADSHAD", "SAVESHAD", "LOADKIDWOP", "SAVEKIDWOP", "LOADSHADWOP", "SAVESHADWOP"))
# airs du jeu (src/musique.s), à la place du clavier et de la synchronisation de l'Apple II dans GRAFIX (CALLMINIT, MUSICKEYS, VBLANK...)
MUSIQUE, MUSIQUE_FIN = 0x0E8F, 0x0FCF
AIRS, AIRS_FIN = 0x0C73, 0x0D78          # leurs notes (src/airs.s), à la place des entrées de MASTER et de HIRES
MUET = 0x02FC          # $A5 : « MUSIQUE : NON » au menu (src/titre.s)
HAL = 0xC000           # bibliothèques de l'Oric (dessin, décor, lay, loci, hal) : 6731 octets, tables alignées sur une page

# Les modules d'origine se suivent sans trou (l'original lui-même place FRAMEADV en $1290 : aucun besoin d'alignement
# sur une page). Ordre : (module, équivalence). Les tailles viennent des .bin de Neo6502POP ; FRAMEDEF occupe 2042
# octets (`.virtual`) bien que 2001 soient assemblés.
ORDRE = [("GRAFIX", "grafix"), ("TABLES", "tables"), ("FRAMEADV", "frameadv"), ("GAMEBG", "gamebg"),
         ("CTRLSUBS", "ctrlsubs"), ("SUBS", "subs"), ("FRAMEDEF", "seqtable"), ("SEQTABLE", "seqtab"),
         ("CTRL", "ctrl"), ("COLL", "coll"), ("MOVER", "mover"), ("MISC", "misc"), ("TOPCTRL", "topctrl"),
         ("AUTO", "auto")]
# modules placés à une adresse fixe, hors de la zone basse (pleine) : AUTO (garde, 2497 octets) dans la RAM haute
ABSOLUS = {"AUTO": 0xF068}
ALIGNES = set()
# le code d'origine suppose ces zones alignées sur une page (blueprnt = $B700, imlists = $AC00, etc.)
PAGES = {"imlists", "salle0", "redbufs", "mobtables"}
TAILLES_FIXES = {"FRAMEDEF": 2042}
# zones de données qui suivent, en octets : (équivalence, taille)
STUBS_TAILLE = 0x120
ZONES = [("imlists", 0xA00), ("salle0", 256), ("blueprnt", 2304), ("redbufs", 310), ("mobtables", 0xF0),
         ("savedgame", 6), ("textline", 40), ("stubs", STUBS_TAILLE)]
# modules de l'original remplacés par des « rts » (tables de sauts de 3 octets), au sein du bloc `stubs`
# (tables de sauts : SPECIALK 0x42, SOUND 3, msys 6, MASTER 0x60, HIRES 0x40 octets au plus)
STUB_DECALAGES = {"specialk": 0x10, "sound": 0x60, "msys": 0x70, "master": 0x80, "hires": 0xE0}
# une équivalence qui en suit une autre (FRAMEDEF.asm nomme `bof` ce que les autres nomment `seqtable`)
# entrées de la table de sauts de SPECIALK reprises du code d'origine : position dans la table de hooks.s -> position dans SPECIALK
ENTREES_SPECIALK = {1: 4, 2: 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 1}     # facejstk, saveselect, loadselect, savedesel, loaddesel, initinput, clrjstk
ALIAS = {"bof": "seqtable"}


def _taille(nom):
    return TAILLES_FIXES.get(nom) or (POP_NEO / "build/asm" / f"{nom}.bin").stat().st_size


def _plan():
    """Adresses de tout : modules, puis données, à la suite de $0600."""
    cur, adr, pris = VARS_FIN, {}, {}
    for nom, sym in ORDRE:
        if nom in ABSOLUS:
            adr[sym] = ABSOLUS[nom]
            pris[nom] = (ABSOLUS[nom], _taille(nom))
            continue
        if nom in ALIGNES:
            cur = (cur + 255) & ~255
        adr[sym] = cur
        pris[nom] = (cur, _taille(nom))
        cur = (cur + _taille(nom) + (255 if nom in ALIGNES else 15)) & (~255 if nom in ALIGNES else ~15)
    for sym, n in ZONES:
        if sym in PAGES:
            cur = (cur + 255) & ~255
        adr[sym] = cur
        pris[sym] = (cur, n)
        cur += n
        if sym not in ("salle0", "mobtables"):      # salle0 précède blueprnt, savedgame suit mobtables à +$F0
            cur = (cur + 15) & ~15
    for nom, d in STUB_DECALAGES.items():
        adr[nom] = adr["stubs"] + d
    return adr, cur


_ADR, FIN_BAS = _plan()
MODULES = {nom: (sym, _ADR[sym]) for nom, sym in ORDRE}
DONNEES = {sym: _ADR[sym] for sym, _ in ZONES if sym != "salle0"}
DONNEES.update({n: _ADR[n] for n in STUB_DECALAGES})
STUBS = {n: _ADR[n] for n in STUB_DECALAGES}
OMBRE1 = FIN_BAS
OMBRE1_LIGNES = (0xA000 - OMBRE1) // 40
OMBRE3_LIGNES = 192 - OMBRE1_LIGNES - OMBRE2_LIGNES
DEFINITIONS = {"CHOIX": CHOIX, "HARNAIS": HARNAIS, "NIVEAU": NIVEAU, "IMG_BUF": IMG_BUF, "OMBRE1": OMBRE1, "OMBRE2": OMBRE2, "OMBRE2_FIN": NIVEAU,
               "OMBRE3": OMBRE3, "SUITE": SUITE, "SUITE_FIN": SUITE_FIN, "VITE": VITE, "VITE_FIN": VITE_FIN, "COPIES": COPIES, "COPIES_FIN": COPIES_FIN,
               "MUSIQUE": MUSIQUE, "MUSIQUE_FIN": MUSIQUE_FIN, "AIRS": AIRS, "AIRS_FIN": AIRS_FIN, "MUET": MUET,
               **{n: SUITE + 3 * i for i, n in enumerate(ENTREES_SUITE) if n.startswith("SUITE_")}}      # adresses passées à l'assembleur (-D) : définies ici seulement
# toutes les variables d'origine de $200-$3FF (page 2 et page 3 de l'Apple) vont à partir de VARS, décalage conservé
VIRTUELS = {f"${a:x}": VARS + a - 0x200 for a in (0x200, 0x212, 0x300, 0x320, 0x3C0, 0x3F0)}


def carte():
    adr = {sym: a for sym, a in MODULES.values()}
    adr["endimspace"] = DONNEES["imlists"] + 0xA00
    adr.update(DONNEES)
    adr.update({alias: adr[cible] for alias, cible in ALIAS.items()})
    return adr


# sorties d'origine de TOPCTRL (étiquette -> entrée du bloc NIVEAU) : elles finissaient dans la MainLoop de l'Apple II, avec ses
# écrans et ses fichiers ; sur l'Oric, elles reviennent à la boucle du jeu. Mort + bouton : niveau relancé ; fin de partie : niveau 1 ; victoire et temps écoulé : scènes.
SORTIES = {"RESTART": 0, "START": 3, "GOATTRACT": 3, "YouLose": 9, "YouWin": 6}
# commutateurs de l'Apple II écrits par le code d'origine : en $C0xx se trouvent ici les bibliothèques de l'Oric
COMMUTATEURS = r"(?:ALTZPon|ALTZPoff|RAMWRTaux|RAMWRTmain|RAMRDaux|RAMRDmain|ADSTOREon|ADSTOREoff|\$c0[0-9a-f]{2})"


def sans_commutateurs(texte):
    """Les écritures dans les commutateurs deviennent trois nop : même taille, drapeaux intacts (les lectures sont sans effet)."""
    return re.sub(rf"(?mi)^(\w*)[ \t]+sta {COMMUTATEURS}(?=\s|$)", r"\1 nop\n nop\n nop", texte)


def reecrire(texte, nom):
    """Texte du module réadressé."""
    adr = carte()
    texte = texte.replace('.cpu "w65c02"', '.cpu "6502"')
    if nom == "GRAFIX":      # DIMCHAR d'origine passe par le module HIRES : remplacé par oric_dimchar (src/hooks.s)
        assert texte.count(" jmp DIMCHAR\n") == 1
        texte = texte.replace(" jmp DIMCHAR\n", f" jmp ${HAL:04x} ; oric_dimchar\n")
    for sym, a in adr.items():
        texte = re.sub(rf"(?m)^{sym} = \$[0-9a-f]+", f"{sym} = ${a:04x}", texte)
    if nom in MODULES:
        texte = re.sub(r"(?m)^org = \$[0-9a-f]+", f"org = ${MODULES[nom][1]:04x}", texte, count=1)
    # les 4 instructions 65C02 de l'audit (US-001) sont dans le code propre à l'Apple IIgs (drapeau IIGS = 0) :
    # elles ne s'exécutent jamais, on les remplace par nop pour que l'assemblage NMOS passe
    texte = re.sub(r"(?m)^ (tsb|trb) \$c036\b", " nop", texte, flags=re.I)
    texte = re.sub(r"(?m)^ phy\s*$", " nop", texte)
    texte = sans_commutateurs(texte)
    for ancien, nouveau in VIRTUELS.items():
        texte = re.sub(rf"(?m)^(\s*\.virtual) {re.escape(ancien)}\s*$", rf"\1 ${nouveau:04x}", texte)
    return texte


# routines d'origine remplacées : (module, étiquette) -> adresse de la nouvelle, ou None (rts). Les messages et les points de vie sont
# dans la ligne d'état (src/regles.s) : les cases du décor qui les portaient n'ont plus à être redessinées
DETOURS = {("TOPCTRL", nom): NIVEAU + ENTREES_NIVEAU + entree for nom, entree in SORTIES.items()}
DETOURS.update({("GAMEBG", nom): SUITE + 3 * ENTREES_SUITE.index(nom) for nom in ("CONTINUEMSG", "PRINTLEVEL", "TIMELEFTMSG")})
DETOURS.update({cle: VITE + 3 * i for i, cle in enumerate(ENTREES_VITE)})
DETOURS.update({cle: COPIES + 3 * i for i, cle in enumerate(ENTREES_COPIES)})
DETOURS.update({("MISC", nom): None for nom in ("MARKKIDMETER", "MARKOPPMETER")})


def detourner(nom, octets, sym):
    """Module assemblé, avec un saut (ou un rts) en tête de chaque routine de DETOURS (taille inchangée)."""
    octets = bytearray(octets)
    for (module, etiquette), cible in DETOURS.items():
        if module == nom:
            o = sym[etiquette] - MODULES[nom][1]
            neuf = b"\x60" if cible is None else bytes([0x4C, *cible.to_bytes(2, "little")])
            octets[o:o + len(neuf)] = neuf
    return bytes(octets)


def stubs(son=False):
    """Remplacement des modules non portés (AUTO, SPECIALK, SOUND, MASTER) : des `rts` ; rend (adresse, octets).
    Toute entrée de leurs tables de sauts (3 octets) tombe sur un `rts`."""
    octets = bytearray([0x60]) * STUBS_TAILLE
    # SPECIALK : les routines d'entrée (FACEJSTK, SAVESELECT, ..., CLRJSTK) sont reprises du code d'origine (src/input_orig.s)
    # et atteintes par la table de sauts de src/hooks.s : l'entrée i de la table de SPECIALK saute en HAL + 3 * (i - 3)
    for entree, i in ENTREES_SPECIALK.items():
        o = STUB_DECALAGES["specialk"] + 3 * i
        octets[o:o + 3] = bytes([0x4C, *(HAL + 3 * entree).to_bytes(2, "little")])
    for entree, nom in ((13, "GETMINLEFT"), (14, "KEEPTIME")):      # le temps (src/regles.s)
        o = STUB_DECALAGES["specialk"] + 3 * entree
        octets[o:o + 3] = bytes([0x4C, *(SUITE + 3 * ENTREES_SUITE.index(nom)).to_bytes(2, "little")])
    o = STUB_DECALAGES["specialk"] + 3 * 16                          # CUESONG (src/musique.s)
    octets[o:o + 3] = bytes([0x4C, *(MUSIQUE + 6).to_bytes(2, "little")])
    if son:     # sons (src/son.s, en tête du bloc NIVEAU) : ZEROSOUND, ADDSOUND (entrées de SPECIALK), PLAYBACK (entrée de SOUND)
        for o, entree in ((STUB_DECALAGES["specialk"] + 6, 0), (STUB_DECALAGES["specialk"] + 9, 3), (STUB_DECALAGES["sound"], 6)):
            octets[o:o + 3] = bytes([0x4C, *(NIVEAU + entree).to_bytes(2, "little")])
    return DONNEES["stubs"], bytes(octets)


def symboles(chemin):
    sortie = {}
    for ligne in Path(chemin).read_text().splitlines():
        m = re.match(r"(\w+)\s*=\s*\$([0-9a-fA-F]+)", ligne)
        if m:
            sortie[m.group(1)] = int(m.group(2), 16)
    return sortie


def construire(modules=None):
    """Assemble les modules ; rend {module: (adresse, octets, symboles)}. Le travail est fait dans un dossier privé, dont les fichiers
    remplacent un à un ceux de SORTIE : plusieurs constructions peuvent tourner en même temps."""
    SORTIE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="asm-", dir=SORTIE.parent) as travail:
        resultat = _construire(modules, Path(travail))
        for f in Path(travail).iterdir():
            os.replace(f, SORTIE / f.name)
    return resultat


def _construire(modules, sortie):
    resultat = {}
    for nom in modules or MODULES:
        src = (POP_NEO / "build/asm" / f"{nom}.asm").read_text(encoding="utf-8")
        asm = sortie / f"{nom}.asm"
        asm.write_text(reecrire(src, nom), encoding="utf-8")
        r = subprocess.run(["64tass", "-q", "-Wno-portable", "-C", "-a", "--nostart", "-L", str(sortie / f"{nom}.lst"),
                            "-l", str(sortie / f"{nom}.sym"), "-o", str(sortie / f"{nom}.bin"), str(asm)],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"{nom} : {r.stderr[:2000]}")
        sym, binaire = symboles(sortie / f"{nom}.sym"), sortie / f"{nom}.bin"
        binaire.write_bytes(detourner(nom, binaire.read_bytes(), sym))
        resultat[nom] = (MODULES[nom][1], binaire.read_bytes(), sym)
    return resultat


if __name__ == "__main__":
    for nom, (adr, octets, sym) in construire(sys.argv[1:] or None).items():
        print(f"{nom:10s} ${adr:04X}-${adr + len(octets) - 1:04X}  {len(octets):5d} octets")
