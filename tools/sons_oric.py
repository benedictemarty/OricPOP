"""Sons de l'Oric (PSG AY-3-8912, horloge 1 MHz) : les 20 effets de SOUND.S d'origine, convertis comme dans le portage Neo6502
(Neo6502POP/tools/hal_build.py : SOUNDS, `tone(hauteur, durée)` du haut-parleur de l'Apple II = une bascule toutes les
13 + milieu x (9 x interne + 10) cycles).
Chaque ton : période du PSG (12 bits), durée en images du jeu (12 par seconde, au moins 1) ; un ton de moins de 10 ms (pas, plaques,
portes) devient un déclic de bruit (bit 7 de l'octet haut). Rend les lignes `.byte` : offsets des 20 sons (en octets, 3 par ton)
puis les tons."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from neo import POP_NEO  # noqa: E402
sys.path.insert(0, str(POP_NEO / "tools"))
import hal_build as hb  # noqa: E402

CPU_HZ = 1_023_000
IMAGES_PAR_SECONDE = 12
HORLOGE_PSG = 1_000_000


def tons():
    sons = []
    for suite in hb.SOUNDS:
        t = []
        for hauteur, duree in suite:
            cycles = hb.tone_cycles(hauteur)
            secondes = duree * cycles / CPU_HZ
            frequence = CPU_HZ / (2 * cycles)
            periode = min(4095, max(1, round(HORLOGE_PSG / (16 * frequence))))
            bruit = secondes < 0.01
            images = max(1, min(255, math.ceil(secondes * IMAGES_PAR_SECONDE)))
            t.append((periode, bruit, images))
        sons.append(t)
    return sons


def lignes():
    """(offsets des 20 sons + fin, tons) : lignes `.byte`."""
    sons = tons()
    offsets, n = [], 0
    for t in sons:
        offsets.append(3 * n)
        n += len(t)
    offsets.append(3 * n)
    out = []
    for t in sons:
        for periode, bruit, images in t:
            out.append(f"        .byte {periode & 255}, {(periode >> 8) | (0x80 if bruit else 0)}, {images}")
    return ["        .byte " + ", ".join(map(str, offsets))], out
