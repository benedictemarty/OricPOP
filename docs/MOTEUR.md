# Moteur d'origine sur l'Oric (US-006, étape E6)

Objectif de l'étape : faire tourner la boucle du jeu d'origine en 6502 NMOS sous Phosphoric, avec une HAL
Oric minimale. Elle se fait par paliers, chacun testé.

## E6.1 (fait) : le SURE d'origine tourne et produit les listes de dessin
`tools/relocate_oric.py` réadresse et réassemble en 6502 NMOS les modules d'origine traduits par
Neo6502POP (`build/asm/*.asm`), sans les modifier : le code désigne tout par des équivalences
(`grafix = $400`, `blueprnt = $b700`, blocs `.virtual $200`), il suffit de réécrire ces lignes.

| Zone | Adresses | Contenu |
|---|---|---|
| page zéro | $00-$FF | page zéro d'origine : elle est **entièrement utilisée** (25 octets libres seulement) |
| `VARS` | $0400-$05FF | variables d'origine de $200-$3FF, déplacées : elles recouvraient les registres de la LOCI ($03A4-$03B7), dont `keybuf` |
| GRAFIX, TABLES, FRAMEADV, GAMEBG, CTRLSUBS | $0600-$32FE | code d'origine de ce palier (11 Ko) |
| `imlists` | $3400-$3E0F | listes de dessin (bg, fore, mid, effacements) |
| zéro | $3E10-$3EFF | 256 octets à zéro : le code d'origine lit la « salle 0 » avant le niveau |
| `blueprnt` | $3F00-$47FF | niveau (blocs, liens, carte, départs) |
| écran | $A000-$BFFF | hires de l'Oric : le niveau d'origine ($B700) et les listes ($AC00) y étaient |

Seules les 4 instructions 65C02 de l'audit (US-001, code de vitesse de l'IIgs) sont remplacées par `nop`.

### Résultat
`tests/test_sure.py` : `GETSCRNS`, `ZEROLSTS` et `SURE` d'origine, exécutés sous Phosphoric sur les
**336 salles**, produisent exactement les listes bg, mid et fore de la référence Python
(`room.build_lists` de Neo6502POP), valeurs périmées comprises. Coût : moins de 400 000 cycles par salle.

### Pièges rencontrés
- le code d'origine lit la mémoire juste avant le niveau (« salle 0 ») : il faut un trou à zéro ;
- `SETINITIALS` (état de départ des portes, dalles, fioles) est dans `SUBS`, pas encore porté : le niveau
  est préparé par `roomtest_build.initialised_level` de Neo6502POP (réplique de la règle d'origine) ;
- la RAM de Phosphoric démarre avec un motif : les tests la mettent à zéro, comme l'émulateur de Neo.

## Suite de E6
- E6.2 : décalage, masques et modes de dessin du prince, avec les images de personnages ;
- E6.3 : la page zéro (HAL et bibliothèques sans collision avec le code d'origine) ;
- E6.4 : boucle `NextFrame`, clavier, prince immobile à l'écran ; SETINITIALS et le reste des modules.
