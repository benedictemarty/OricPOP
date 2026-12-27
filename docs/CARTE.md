# Carte mémoire du jeu

Fichier généré par `make carte` (`tools/carte_oric.py`) à partir de l'assemblage réel : ne pas le modifier à la main.
Les adresses sont définies dans `tools/relocate_oric.py`, `src/zp.s` et `src/loci.s`. Les cartes citées dans `MOTEUR.md` sont celles
de leur époque.

| Adresses | Octets | Contenu | Libres ensuite |
|---|---|---|---|
| `$0000-$00FF` | 256 | page zéro d'origine ; `$C0-$FF` partagés avec les bibliothèques (`src/zp.s`) | |
| `$0200-$02ED` | 238 | programme principal (`src/main.s`) | 10 |
| `$02F8-$02F9` | 2 | niveau en cours, drapeau de changement | 6 |
| `$0300-$03FF` | 256 | registres : VIA, LOCI (`$03A4-$03B7`), overlay (`$0314`) | |
| `$0400-$05FF` | 512 | variables d'origine de `$200-$3FF` |  |
| `$0600-$0FCE` | 2511 | GRAFIX (code d'origine) | 17 |
| `$0FE0-$1468` | 1161 | TABLES (code d'origine) | 7 |
| `$1470-$2189` | 3354 | FRAMEADV (code d'origine) | 6 |
| `$2190-$27A5` | 1558 | GAMEBG (code d'origine) | 10 |
| `$27B0-$30AE` | 2303 | CTRLSUBS (code d'origine) | 1 |
| `$30B0-$3A15` | 2406 | SUBS (code d'origine) | 10 |
| `$3A20-$4219` | 2042 | FRAMEDEF (code d'origine) | 6 |
| `$4220-$4C11` | 2546 | SEQTABLE (code d'origine) | 14 |
| `$4C20-$571E` | 2815 | CTRL (code d'origine) | 1 |
| `$5720-$5E11` | 1778 | COLL (code d'origine) | 14 |
| `$5E20-$6883` | 2660 | MOVER (code d'origine) | 12 |
| `$6890-$6DBB` | 1324 | MISC (code d'origine) | 4 |
| `$6DC0-$75B8` | 2041 | TOPCTRL (code d'origine) | 71 |
| `$7600-$7FFF` | 2560 | `imlists` : listes de dessin |  |
| `$8000-$89FF` | 2560 | « salle 0 » (zéros) et `blueprnt` (niveau) |  |
| `$8A00-$8B35` | 310 | `redbufs` | 202 |
| `$8C00-$8CF5` | 246 | `mobtables` et `savedgame` | 10 |
| `$8D00-$8D27` | 40 | `textline` | 8 |
| `$8D30-$8E4F` | 288 | remplacements `rts` des modules non portés |  |
| `$8E50-$9FFF` | 4528 | images de la salle |  |
| `$A000-$BFFF` | 8192 | écran hires, lignes de texte du bas | |
| `$C000-$E6B6` | 9911 | bibliothèques de l'Oric | 37 |
| `$E6DC-$E713` | 56 | liste mid précédente |  |
| `$E714-$E887` | 372 | tampon d'une image de personnage |  |
| `$E888-$EE87` | 1536 | fonds sauvegardés (peel) |  |
| `$EE88-$F058` | 465 | sons, message, changement de niveau | 15 |
| `$F068-$FA28` | 2497 | AUTO (code d'origine) | 7 |
| `$FA30-$FFAF` | 1408 | emplacements d'images (SLOTS) |  |
| `$FFB0-$FFEF` | 64 | antémémoire des dimensions (DIMC) |  |
| `$FFF0-$FFFF` | 16 | vecteurs, non utilisés | |

Total libre : 468 octets, en petits morceaux. La pile est en `$0100-$01FF`.
