#!/usr/bin/env python3
"""Carte mémoire du jeu, mesurée sur l'assemblage réel. Usage : python3 tools/carte_oric.py (ou make carte) : réécrit docs/CARTE.md.
tests/test_carte.py vérifie avec `blocs` qu'aucun bloc n'en recouvre un autre, et que docs/CARTE.md est à jour."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construire as co  # noqa: E402
import phosphoric as ph  # noqa: E402
import relocate_oric as ro  # noqa: E402

DOC = co.RACINE / "docs/CARTE.md"
# zones de RAM utilisables : page 2 (avant lv_niv), sous l'écran, et au-dessus de l'écran avec l'overlay
RAM = [(0x0200, 0x0300), (0x0400, 0xA000), (0xC000, 0xFFF0)]


def blocs(modules):
    """[(nom, adresse, octets utilisés)] par adresse croissante ; tailles réelles pour tout ce qui est assemblé."""
    d = Path(tempfile.mkdtemp(prefix="carte-"))
    _, programme, _ = co.assembler_jeu(modules, d, 1)
    _, lab = ph.assembler(co.SOURCE, [*co.definitions(), "LIBS=1"], include=d)
    b = [(f"{nom} (code d'origine)", adr, ro.TAILLES_FIXES.get(nom, len(octets))) for nom, (adr, octets, _) in modules.items()]
    b += [("programme principal (`src/main.s`)", ro.HARNAIS, programme.stat().st_size),
          ("niveau en cours", 0x02F8, 1),
          ("niveau choisi au menu", ro.CHOIX, 2),
          ("variables d'origine de `$200-$3FF`", ro.VARS, ro.VARS_FIN - ro.VARS),
          ("`imlists` : listes de dessin", ro.DONNEES["imlists"], 0xA00),
          ("« salle 0 » (zéros) et `blueprnt` (niveau)", ro.DONNEES["blueprnt"] - 0x100, 0x100 + 2304),
          ("`redbufs`", ro.DONNEES["redbufs"], 310),
          ("`mobtables` et `savedgame`", ro.DONNEES["mobtables"], 0xF0 + 6),
          ("`textline`", ro.DONNEES["textline"], 40),
          ("remplacements `rts` des modules non portés", ro.DONNEES["stubs"], ro.STUBS_TAILLE),
          ("bibliothèques de l'Oric", ro.HAL, lab["fin_bibliotheques"] - ro.HAL),
          ("tampon d'une image de personnage", ro.IMG_BUF, 372),
          (f"décor sans personnages, lignes 0 à {ro.OMBRE1_LIGNES - 1}", ro.OMBRE1, 40 * ro.OMBRE1_LIGNES),
          (f"décor, lignes {ro.OMBRE1_LIGNES} à {ro.OMBRE1_LIGNES + ro.OMBRE2_LIGNES - 1}", ro.OMBRE2, 40 * ro.OMBRE2_LIGNES),
          (f"décor, lignes {192 - ro.OMBRE3_LIGNES} à 191", ro.OMBRE3, 40 * ro.OMBRE3_LIGNES),
          ("sons, message, changement de niveau", ro.NIVEAU, lab["fin_niveau"] - ro.NIVEAU)]
    return sorted(b, key=lambda x: x[1])


def repris(modules):
    """[(nom, adresse, octets, place)] des blocs logés dans du code d'origine jamais atteint."""
    return [(f"`src/{nom}.s`", adr, len(co.assembler_bloc(modules, nom)[0]), fin - adr)
            for nom, adr, fin in (("vite", ro.VITE, ro.VITE_FIN), ("regles", ro.SUITE, ro.SUITE_FIN), ("copies", ro.COPIES, ro.COPIES_FIN),
                                   ("airs", ro.AIRS, ro.AIRS_FIN), ("musique", ro.MUSIQUE, ro.MUSIQUE_FIN))]


def texte(modules):
    b = blocs(modules)
    lignes = ["# Carte mémoire du jeu", "",
              "Fichier généré par `make carte` (`tools/carte_oric.py`) à partir de l'assemblage réel : ne pas le modifier à la main.",
              "Les adresses sont définies dans `tools/relocate_oric.py`, `src/zp.s` et `src/loci.s`. Les cartes citées dans `MOTEUR.md` sont celles",
              "de leur époque.", "",
              "| Adresses | Octets | Contenu | Libres ensuite |", "|---|---|---|---|",
              "| `$0000-$00FF` | 256 | page zéro d'origine ; `$C0-$FF` partagés avec les bibliothèques (`src/zp.s`) | |"]
    total = 0
    for i, (nom, adr, n) in enumerate(b):
        zone = next(f for d, f in RAM if d <= adr < f)
        suivant = b[i + 1][1] if i + 1 < len(b) and b[i + 1][1] < zone else zone
        libre = suivant - adr - n
        total += libre
        lignes.append(f"| `${adr:04X}-${adr + n - 1:04X}` | {n} | {nom} | {libre or ''} |")
        if zone == 0x0300 and suivant == zone:
            lignes.append("| `$0300-$03FF` | 256 | registres : VIA, LOCI (`$03A4-$03B7`), overlay (`$0314`) | |")
        if zone == 0xA000 and suivant == zone:
            lignes.append("| `$A000-$BFFF` | 8192 | écran hires, lignes de texte du bas | |")
    lignes += ["| `$FFF0-$FFFF` | 16 | vecteurs, non utilisés | |", "",
               f"Total libre : {total} octets, en petits morceaux. La pile est en `$0100-$01FF`.", "",
               "Blocs logés dans du code d'origine que le jeu n'atteint jamais (`tools/atteint_oric.py` en donne la liste) :", "",
               "| Adresses | Octets | Contenu | Libres ensuite |", "|---|---|---|---|",
               *[f"| `${a:04X}-${a + n - 1:04X}` | {n} | {nom} | {p - n or ''} |" for nom, a, n, p in repris(modules)], ""]
    return "\n".join(lignes)


if __name__ == "__main__":
    DOC.write_text(texte(ro.construire()), encoding="utf-8")
    print(DOC)
