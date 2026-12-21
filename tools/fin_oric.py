#!/usr/bin/env python3
"""E12 : programme de fin indépendant (FIN.TAP + POP/FIN.BIN). Fond de nuit (étoiles, lune, corniche, mot FIN) ; l'étreinte de la
princesse (séquence Pembrace d'origine, images 46 à 58 de IMG.CHTAB6.B, réduites au seuil) est jouée dessus.
Les images sont composées ici (OU sur le fond) : le programme src/fin.s ne fait que recopier des rectangles à l'écran.
Usage : python3 tools/fin_oric.py [--lancer]"""
import argparse
import random
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
sys.path.insert(0, str(RACINE / "tests"))
import images_oric as io  # noqa: E402
import boot_oric as bo  # noqa: E402
from popdata import imgtab  # noqa: E402

L, H = 240, 200
SOL = 168                       # ligne de la corniche : les pieds du personnage y reposent
COL = 20                        # colonne (octet) du centre des images
IMAGES = range(46, 59)          # Pembrace : frames 21 à 33 de la table 2 (embrace-2 à embrace-14)
TEMPO = 40                      # ~0,05 s par unité de TEMPO / 40
POLICE = {"F": ("11111", "10000", "11110", "10000", "10000", "10000", "10000"),
          "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
          "N": ("10001", "11001", "10101", "10101", "10011", "10001", "10001")}


def fond():
    """Ciel de nuit : matrice L x H de 0/1."""
    px = [[0] * L for _ in range(H)]
    hasard = random.Random(1812)
    for _ in range(70):
        x, y = hasard.randrange(2, L - 2), hasard.randrange(2, SOL - 6)
        if 50 < x < 190 and 40 < y < SOL:      # le centre reste libre pour le texte et les personnages
            continue
        px[y][x] = 1
        if hasard.random() < 0.25:
            px[y][x + 1] = 1
    for y in range(H):                           # lune : disque moins un disque décalé (croissant)
        for x in range(L):
            if (x - 205) ** 2 + (y - 32) ** 2 <= 100 and (x - 211) ** 2 + (y - 29) ** 2 > 90:
                px[y][x] = 1
    for x in range(L):                           # corniche de pierre
        px[SOL][x] = 1
    for y in range(SOL + 1, H):
        for x in range(L):
            px[y][x] = 1 if (x + y) % 2 == 0 and (y - SOL) % 6 else 0
    for i, c in enumerate("FIN"):                # mot FIN, lettres agrandies 4 fois
        for j, ligne in enumerate(POLICE[c]):
            for k, bit in enumerate(ligne):
                if bit == "1":
                    for dy in range(4):
                        for dx in range(4):
                            px[60 + j * 4 + dy][84 + i * 24 + k * 4 + dx] = 1
    return px


def octets(px, x0, y0, w, h):
    """Octets hires du rectangle (x0 en octets, largeur en octets)."""
    return bytes(0x40 | sum(px[y][(x0 + c) * 6 + p] << (5 - p) for p in range(6)) for y in range(y0, y0 + h) for c in range(w))


def poser(px, img):
    """OU de l'image (réduite au seuil) sur px, pieds sur la corniche, centrée sur COL ; rend (x, y, w, h) en octets / lignes."""
    lignes = io.reduire(img, "seuil")
    w, h = len(lignes[0]) // 6, len(lignes)
    x0, y0 = COL - w // 2, SOL - h
    for j, l in enumerate(lignes):
        for i, v in enumerate(l):
            px[y0 + j][x0 * 6 + i] |= v
    return x0, y0, w, h


def construire():
    """Rend (écran initial 8000 octets, table d'images, écran final attendu 8000 octets)."""
    base = fond()
    ecran = [l[:] for l in base]
    tables = {i.index: i for i in imgtab.load("IMG.CHTAB6.B")}
    table, precedent = bytearray(), None
    n = 0
    for k in IMAGES:
        cur = [l[:] for l in base]
        x, y, w, h = poser(cur, tables[k])
        zone = (x, y, w, h) if precedent is None else (min(x, precedent[0]), min(y, precedent[1]),
                                                       max(x + w, precedent[0] + precedent[2]) - min(x, precedent[0]),
                                                       max(y + h, precedent[1] + precedent[3]) - min(y, precedent[1]))
        zx, zy, zw, zh = zone
        table += (0xA000 + zy * 40 + zx).to_bytes(2, "little") + bytes((zw, zh)) + octets(cur, zx, zy, zw, zh) + bytes((TEMPO,))
        for j in range(zy, zy + zh):
            ecran[j][zx * 6:(zx + zw) * 6] = cur[j][zx * 6:(zx + zw) * 6]
        precedent = (x, y, w, h)
        n += 1
    return octets(base, 0, 0, 40, H), bytes((n,)) + bytes(table), octets(ecran, 0, 0, 40, H)


def fabriquer():
    """Écrit build/boot/FIN.TAP et POP/FIN.BIN dans la clé de test ; rend (tap, clé, écran final attendu)."""
    initial, table, final = construire()
    bo.SORTIE.mkdir(parents=True, exist_ok=True)
    subprocess.run(["64tass", "-q", "--nostart", "-o", str(bo.SORTIE / "fin.bin"), str(RACINE / "src/fin.s")], check=True)
    code = (bo.SORTIE / "fin.bin").read_bytes()
    assert 0x0600 + len(code) < 0x2000 and 0x2000 + len(table) < 0x9FFF
    cle = bo.ts.cle_personnages()
    (cle / "POP").mkdir(parents=True, exist_ok=True)
    (cle / "POP/FIN.BIN").write_bytes(bo.enregistrements([("zero", 0x0400, 0x0100), (0x0600, code), (0x2000, table), (0xA000, initial)], 0x0600))
    chargeur = bo.SORTIE / "bootfin.bin"
    subprocess.run(["64tass", "-q", "--nostart", "-DFIN=1", "-o", str(chargeur), str(RACINE / "src/boot.s")], check=True)
    tap = bo.SORTIE / "FIN.TAP"
    subprocess.run([bo.BIN2TAP, str(chargeur), "--start", "0x0500", "--exec", "0x0500", "-o", str(tap), "--name", "FIN"],
                   check=True, stdout=subprocess.DEVNULL)
    return tap, cle, final


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lancer", action="store_true")
    a = ap.parse_args()
    tap, cle, _ = fabriquer()
    print(tap, tap.stat().st_size, "octets")
    if a.lancer:
        p = bo.lancer(tap, cle)
        try:
            p.wait()
        except KeyboardInterrupt:
            p.terminate()
