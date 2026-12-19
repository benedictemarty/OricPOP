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
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
POP_NEO = Path(os.environ.get("POP_NEO", Path.home() / "Projets/Neo6502POP"))
SORTIE = RACINE / "build/oric/asm"

VARS = 0x0400
# nom du module -> (symbole d'équivalence, adresse). Seuls les modules d'une salle (E6.1) pour l'instant.
MODULES = {
    "GRAFIX":   ("grafix",   0x0600),
    "TABLES":   ("tables",   0x1000),
    "FRAMEADV": ("frameadv", 0x1500),
    "GAMEBG":   ("gamebg",   0x2300),
    "CTRLSUBS": ("ctrlsubs", 0x2A00),
    "SUBS":     ("subs",     0x4800),
    # E6.4b : le reste du jeu pour une salle jouable (pas TOPCTRL, AUTO, SPECIALK, SOUND, MASTER : voir STUBS)
    "FRAMEDEF": ("seqtable", 0x5200),   # Fdef, altset1, altset2, swordtab : 2042 octets ; FRAMEDEF.asm l'appelle `bof`
    "SEQTABLE": ("seqtab",   0x5A00),
    "CTRL":     ("ctrl",     0x6400),
    "COLL":     ("coll",     0x6F00),
    "MOVER":    ("mover",    0x7600),
    "MISC":     ("misc",     0x8100),
}
# zones de données (sans code) : équivalence -> adresse
DONNEES = {
    "imlists": 0x3400,
    "blueprnt": 0x3F00,     # 256 octets à zéro avant le niveau : le code d'origine lit la « salle 0 »
    "redbufs": 0x8700,      # 310 octets : tampons de réécriture par bloc (2 pages)
    "mobtables": 0x8900,    # 225 octets ; savedgame à +$F0 : une page
    "savedgame": 0x89F0,
    "textline": 0x8A00,     # ligne de texte (40 octets) ; l'emplacement d'origine ($DFD8) est hors de la RAM
}
# modules de l'original remplacés par des « rts » (les points d'entrée sont des tables de sauts de 3 octets) :
# équivalence -> adresse du bloc de remplacement, une page commune $8B00-$8BFF
STUBS = {"topctrl": 0x8B00, "auto": 0x8B20, "specialk": 0x8B40, "sound": 0x8B80, "msys": 0x8B90, "master": 0x8BA0}
DONNEES.update(STUBS)
# une équivalence qui en suit une autre (FRAMEDEF.asm nomme `bof` ce que les autres nomment `seqtable`)
ALIAS = {"bof": "seqtable"}
# bibliothèques de l'Oric (dessin, décor, lay, loci, hal) : 6731 octets (27 pages), tables alignées sur une page
HAL = 0xC000
ROOM_IMG = 0x8C00      # images de la salle courante (16 pages : la plus grosse fait 4083 octets)
ROOM_LST = 0x9C00      # liste de dessin de la salle (3 pages : 4 x 182 + 1 octets au plus)
VARS_FIN = 0x0600
VIRTUELS = {"$200": VARS, "$3c0": VARS + 0x1C0, "$3f0": VARS + 0x1F0}


def carte():
    adr = {sym: a for sym, a in MODULES.values()}
    adr.update(DONNEES)
    adr.update({alias: adr[cible] for alias, cible in ALIAS.items()})
    return adr


def reecrire(texte, nom):
    """Texte du module réadressé."""
    adr = carte()
    texte = texte.replace('.cpu "w65c02"', '.cpu "6502"')
    for sym, a in adr.items():
        texte = re.sub(rf"(?m)^{sym} = \$[0-9a-f]+", f"{sym} = ${a:04x}", texte)
    if nom in MODULES:
        texte = re.sub(r"(?m)^org = \$[0-9a-f]+", f"org = ${MODULES[nom][1]:04x}", texte, count=1)
    # les 4 instructions 65C02 de l'audit (US-001) sont dans le code propre à l'Apple IIgs (drapeau IIGS = 0) :
    # elles ne s'exécutent jamais, on les remplace par nop pour que l'assemblage NMOS passe
    texte = re.sub(r"(?m)^ (tsb|trb) \$c036\b", " nop", texte, flags=re.I)
    texte = re.sub(r"(?m)^ phy\s*$", " nop", texte)
    for ancien, nouveau in VIRTUELS.items():
        texte = re.sub(rf"(?m)^(\s*\.virtual) {re.escape(ancien)}\s*$", rf"\1 ${nouveau:04x}", texte)
    return texte


def symboles(chemin):
    sortie = {}
    for ligne in Path(chemin).read_text().splitlines():
        m = re.match(r"(\w+)\s*=\s*\$([0-9a-fA-F]+)", ligne)
        if m:
            sortie[m.group(1)] = int(m.group(2), 16)
    return sortie


def construire(modules=None):
    """Assemble les modules ; rend {module: (adresse, octets, symboles)}."""
    SORTIE.mkdir(parents=True, exist_ok=True)
    resultat = {}
    for nom in modules or MODULES:
        src = (POP_NEO / "build/asm" / f"{nom}.asm").read_text(encoding="utf-8")
        asm = SORTIE / f"{nom}.asm"
        asm.write_text(reecrire(src, nom), encoding="utf-8")
        r = subprocess.run(["64tass", "-q", "-Wno-portable", "-C", "-a", "--nostart", "-L", str(SORTIE / f"{nom}.lst"),
                            "-l", str(SORTIE / f"{nom}.sym"), "-o", str(SORTIE / f"{nom}.bin"), str(asm)],
                           capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"{nom} : {r.stderr[:2000]}")
        resultat[nom] = (MODULES[nom][1], (SORTIE / f"{nom}.bin").read_bytes(), symboles(SORTIE / f"{nom}.sym"))
    return resultat


if __name__ == "__main__":
    for nom, (adr, octets, sym) in construire(sys.argv[1:] or None).items():
        print(f"{nom:10s} ${adr:04X}-${adr + len(octets) - 1:04X}  {len(octets):5d} octets")
