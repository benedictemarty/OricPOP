"""Bruitages de l'Oric : les 20 effets de SOUND.S d'origine, avec leur hauteur et leur durée (Neo6502POP/tools/hal_build.py : SOUNDS, relevé des
appels de `tone`). Le haut-parleur de l'Apple II bascule toutes les 13 + milieu x (9 x interne + 10) cycles de 1,023 MHz ; src/son.s fait
de même avec le volume de la voie A. Chaque ton : attente entre deux claquements (lo, hi), nombre de claquements. Rend les lignes
`.byte` : offsets des 20 sons (en octets, 3 par ton) puis les tons."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from neo import POP_NEO  # noqa: E402
sys.path.insert(0, str(POP_NEO / "tools"))
import hal_build as hb  # noqa: E402

CPU_APPLE, CPU_ORIC = 1_023_000, 1_000_000
FIXE = 46                                      # cycles d'un claquement de src/son.s, sans l'attente


def cycles_oric(lo, hi):
    """Cycles entre deux claquements de src/son.s (lo : 1 à 255)."""
    return FIXE + 5 * lo + 1284 * (hi - 1)


def attente(cycles):
    """(lo, hi) le plus proche."""
    return min(((lo, hi) for hi in range(1, 8) for lo in range(1, 256)), key=lambda p: abs(cycles_oric(*p) - cycles))


def tons():
    """Pour chaque son : [(lo, hi, claquements)]."""
    return [[(*attente(hb.tone_cycles(hauteur) * CPU_ORIC / CPU_APPLE), n) for hauteur, n in suite] for suite in hb.SOUNDS]


def lignes():
    """(offsets des 20 sons + fin, tons) : lignes `.byte`."""
    offsets, out = [0], []
    for suite in tons():
        out += [f"        .byte {lo}, {hi}, {n}" for lo, hi, n in suite]
        offsets.append(offsets[-1] + 3 * len(suite))
    return ["        .byte " + ", ".join(map(str, offsets))], out
