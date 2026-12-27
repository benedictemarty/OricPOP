#!/usr/bin/env python3
"""Code des modules d'origine que le jeu peut atteindre, par parcours statique depuis les appels de src/*.s (sauts, branchements, tables de
sauts). Le reste (disque, musique, écrans de l'Apple II) est de la place à reprendre : voir SUITE dans relocate_oric.py.
Usage : python3 tools/atteint_oric.py : zones non atteintes d'au moins 64 octets."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construire as co  # noqa: E402
import relocate_oric as ro  # noqa: E402


def longueur(o):
    """Octets de l'instruction 6502 de code O."""
    if o == 0x20:
        return 3
    if o in (0x00, 0x40, 0x60) or o & 0x0F in (8, 0x0A):
        return 1
    return 3 if o & 0x0F >= 0x0C or o & 0x1F == 0x19 else 2


def parcourir(modules):
    """(adresses de code atteintes, adresses désignées en absolu par ce code)."""
    mem = {a + i: b for a, octets, _ in modules.values() for i, b in enumerate(octets)}
    source = "".join(f.read_text(encoding="utf-8") for f in (co.RACINE / "src").glob("*.s"))
    a_faire = [co.symbole(modules, n) for n in co.NOMS if re.search(rf"\bj(sr|mp)\s+POP_{n}\b", source)]
    a_faire += [modules["FRAMEADV"][2][n] for n in co.NOMS_FA if re.search(rf"\bj(sr|mp)\s+FA_{n}\b", source)]
    vus = {ro.SUITE + 3 * i for i in range(len(ro.ENTREES_SUITE))} | {ro.VITE + 3 * i for i in range(len(ro.ENTREES_VITE))}
    vus |= {ro.COPIES + 3 * i for i in range(len(ro.ENTREES_COPIES))}      # les détours y mènent : ce n'est plus le code d'origine
    vus |= {ro.MUSIQUE, ro.MUSIQUE + 3, ro.MUSIQUE + 6}
    code, donnees = set(), set()
    while a_faire:
        p = a_faire.pop()
        while p in mem and p not in vus:
            vus.add(p)
            o, n = mem[p], longueur(mem[p])
            code.update(range(p, p + n))
            mot = mem.get(p + 1, 0) | mem.get(p + 2, 0) << 8
            assert o != 0x6C, f"saut indirect en {p:04X}"
            if o == 0x4C:
                p = mot
                continue
            if o in (0x00, 0x40, 0x60):
                break
            if o == 0x20:
                a_faire.append(mot)
            elif o & 0x1F == 0x10:
                a_faire.append(p + 2 + ((mem[p + 1] ^ 0x80) - 0x80))
            elif n == 3:
                donnees.add(mot)
            p += n
    return code, donnees


def libres(modules, mini=64):
    """[(module, adresse, octets)] des zones non atteintes, tables comprises : à vérifier avant de s'en servir."""
    code, _ = parcourir(modules)
    sortie = []
    for nom, (adr, octets, _) in modules.items():
        if nom in ("TABLES", "FRAMEDEF", "SEQTABLE"):
            continue
        debut = adr
        for p in range(adr, adr + len(octets) + 1):
            if p in code or p == adr + len(octets):
                if p - debut >= mini:
                    sortie.append((nom, debut, p - debut))
                debut = p + 1
    return sortie


if __name__ == "__main__":
    for nom, debut, n in libres(ro.construire()):
        print(f"{nom:10s} ${debut:04X}-${debut + n - 1:04X} {n:5d}")
