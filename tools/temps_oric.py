#!/usr/bin/env python3
"""Extrait de SPECIALK (Neo6502POP/build/asm) le compte du temps d'origine : GETMINLEFT, la table des messages et KEEPTIME.
Usage : python3 tools/temps_oric.py : réécrit src/temps_orig.s."""
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
from neo import POP_NEO  # noqa: E402
SOURCE = POP_NEO / "build/asm/SPECIALK.asm"
SORTIE = RACINE / "src/temps_orig.s"
VARIABLES = ("MinLeft", "SecLeft", "FrameCount", "NextTimeMsg", "KidLife", "msgtimer", "timerequest", "level")


def generer():
    lignes = [l.rstrip() for l in SOURCE.read_text(encoding="utf-8").splitlines()]
    code = [l.split(";")[0].rstrip() for l in lignes]
    d, f = code.index("GETMINLEFT"), code.index("SHORTENTIME")
    cst = [next(l for l in code if re.match(rf"{n} = ", l)) for n in ("min", "m_sec", "t")]
    cst = [l.replace("//", "/") for l in cst]      # en 64tass, // est le modulo : 725 // 60 vaut 5, et non 12 images par seconde
    corps = [l for l in code[d:f] if l]
    motif = re.compile(r"\b(" + "|".join(VARIABLES) + r")\b")
    corps = [motif.sub(lambda m: "POP_" + m.group(1), l) for l in corps]
    return ("; GÉNÉRÉ par tools/temps_oric.py : le temps de la partie, repris de SPECIALK d'origine (725 images par « minute », 60 minutes).\n"
            "; Ne pas modifier à la main.\n" + "\n".join(cst) + "\nV_count_1344 .word 0\nV_rts_2434 rts\n" + "\n".join(corps) + "\n")


if __name__ == "__main__":
    SORTIE.write_text(generer(), encoding="utf-8")
    print(SORTIE)
