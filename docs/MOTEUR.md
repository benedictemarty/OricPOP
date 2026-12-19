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

## E6.2 (fait) : dessin des personnages (`src/lay.s`)
L'équivalent du `LAY` d'origine (HIRES.S) pour l'Oric : modes **ET, OU, STA, MASQUE**, **décalage** de 0 à 5
pixels par les tables de `dessin.s`, **image retournée** (miroir) et **découpe** de l'écran (colonnes et lignes),
avec les mêmes sémantiques que l'original : zone couverte par l'image pour STA et ET, halo d'un pixel limité à
l'octet pour MASQUE (`keeptab`, comme `MASKTAB`). Le décalage d'origine de 0 à 6 pixels Apple devient
0, 1, 2, 3, 3, 4, 5 pixels Oric (7 pixels Apple = 6 pixels Oric).

**Tests** (`tests/test_lay.py`, Phosphoric contre un oracle Python écrit avec des entiers, sans tables) : 48
combinaisons mode × décalage × miroir, **300 cas aléatoires** (tailles, positions qui débordent de tous les côtés,
découpes), et une scène complète (salle + cinq images du prince) identique à la référence.
Les images des personnages sont converties par `images_oric.fichier_table` (réduction au seuil) :
CHTAB1 9,0 Ko, CHTAB2 8,9 Ko, CHTAB3 6,0 Ko, CHTAB5 6,1 Ko, garde 5,3 Ko.

**Coûts mesurés** pour une image du prince (9 octets × 41 lignes), en cycles :

| Mode | normal | retourné (tampon) |
|---|---|---|
| OU | 24 700 | – |
| STA | 27 600 | – |
| MASQUE (personnages) | 31 600 | 43 700 |

C'est plus que les 14 200 de la bibliothèque `dessiner` (OU seul, sans découpe) : le coût vient surtout de la
préparation de chaque ligne (patch des opérandes, les deux octets de bord par la voie générale, ≈ 270 cycles
par ligne contre ≈ 330 pour les 9 octets utiles). **Risque pour le budget** (83 000 cycles par image à 12 images
par seconde, logique du jeu 25 000 à 39 000) : un prince en MASQUE retourné (44 000) plus la logique en combat
(39 000) laisse peu pour l'ombre, l'épée et l'adversaire. Pistes d'optimisation, à mesurer : boucles
spécialisées par mode sans patch, octets de bord en ligne, tables de décalage retournées (`hir`, `lor`, +3 Ko)
pour supprimer le tampon de retournement.

**Image** : `docs/prince-oric.png` (salle 1 du niveau 1 avec cinq images du prince, dont deux retournées).

**Mémoire** : les tables de personnages font 30 Ko pour le prince seul (CHTAB1, 2, 3, 5) : elles ne tiennent pas dans
les 5 à 6 Ko libres. Il faudra charger les images par pose (E6.4/E7) : décision à prendre avec le chargeur.

## E6.3 (fait) : la page zéro (`src/hal.s`)
Le code d'origine utilise la page zéro **en entier** (360 variables, 25 octets libres isolés) ; les routines de
dessin et de chargement ont besoin d'une cinquantaine d'octets. **Règle adoptée : chaque point d'entrée de la HAL
sauve sa zone de page zéro, travaille dedans, puis la restaure.** Le code d'origine ne voit jamais une de ses
variables modifiée. Les paramètres passent par des octets absolus (`P_LST`, `P_IMG`, `P_LAY`, `P_NIV`, `P_SAL`, `P_ERR`),
jamais en page zéro, puisque la zone de travail en recouvre.

| Point d'entrée | Zone sauvée | Octets | Surcoût |
|---|---|---|---|
| `hal_salle`, `hal_charger` | `$E0-$FF` | 32 | 450 cycles |
| `hal_lay` | `$C0-$EB` | 44 | 620 cycles |

Le surcoût (7 cycles par octet sauvé et autant restauré) vaut 2 % d'un dessin de personnage.
**Test** (`tests/test_zp.py`) : la page zéro est remplie de valeurs aléatoires (trois remplissages), on charge une
salle par la LOCI, on la dessine, on dessine deux images du prince dont une retournée : la page zéro est
**identique octet pour octet** après l'appel, et l'écran est celui de la référence quelles que soient ces valeurs.
Contrôle négatif : sans les points d'entrée de la HAL, la page zéro est modifiée, uniquement dans `$C0-$FF`.

## Suite de E6
- E6.4 : boucle `NextFrame`, clavier, prince immobile à l'écran ; SETINITIALS et le reste des modules.
