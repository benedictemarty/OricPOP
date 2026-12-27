"""E7 : routines d'entrée du module SPECIALK d'origine (FACEJSTK, SAVESELECT, LOADSELECT, SAVEDESEL, LOADDESEL, INITINPUT,
CLRJSTK), extraites telles quelles de build/asm/SPECIALK.asm de Neo6502POP, avec le préfixe POP_ sur les variables du
jeu. Le module SPECIALK entier (touches, sons, temps) ne tient pas en mémoire : ces sept routines, qui font le tri des
appuis « frais » et le sens avant/arrière selon la direction du prince, sont ce dont la boucle d'images a besoin.
`python3 tools/input_oric.py` régénère src/input_orig.s ; tests/test_clavier.py vérifie qu'il est à jour."""
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
from neo import POP_NEO  # noqa: E402
SOURCE = POP_NEO / "build/asm/SPECIALK.asm"
SORTIE = RACINE / "src/input_orig.s"
ROUTINES = ("FACEJSTK", "SAVESELECT", "LOADSELECT", "SAVEDESEL", "LOADDESEL", "INITINPUT", "CLRJSTK")
VARIABLES = ("clrF", "clrB", "clrU", "clrD", "clrbtn", "JSTKX", "JSTKY", "btn", "clrSEL", "clrDESEL")


def extraire(texte):
    """Les blocs des routines, de leur étiquette au `rts` final (inclus), dans l'ordre du fichier d'origine."""
    lignes = texte.splitlines()
    blocs = []
    for nom in ROUTINES:
        debut = next(i for i, l in enumerate(lignes) if l.split(";")[0].strip() == nom)
        fin = next(i for i in range(debut + 1, len(lignes)) if lignes[i].strip() == "rts" or lignes[i].lstrip().startswith("V_rts_") and lignes[i].rstrip().endswith("rts"))
        blocs.append((debut, fin))
    sortie = []
    for (debut, fin) in blocs:
        sortie += [l for l in lignes[debut:fin + 1] if l.split(";")[0].strip()]
    return sortie


def generer():
    lignes = extraire(SOURCE.read_text())
    motif = re.compile(r"\b(" + "|".join(VARIABLES) + r")\b")
    corps = []
    for l in lignes:
        code, _, com = l.partition(";")
        corps.append(motif.sub(lambda m: "POP_" + m.group(1), code).rstrip() + (" ;" + com if com.strip() else ""))
    entete = ("; GÉNÉRÉ par tools/input_oric.py : routines d'entrée d'origine (module SPECIALK), variables préfixées POP_.\n"
              "; Ne pas modifier à la main.\n")
    return entete + "\n".join(corps) + "\n"


if __name__ == "__main__":
    SORTIE.write_text(generer())
    print(SORTIE, len(SORTIE.read_text().splitlines()), "lignes", file=sys.stderr)
