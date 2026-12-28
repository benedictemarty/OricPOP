# Moteur d'origine sur l'Oric : journal technique (E6 à E13)

> Ce fichier est un **journal** : chaque section décrit l'état au moment de l'étape. Les adresses, tailles et cadences des sections anciennes
> ne sont plus à jour. Carte mémoire actuelle : `docs/CARTE.md` (générée par `make carte`). État des fonctions : `README.md`.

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

## E6.4a (fait) : le début de niveau d'origine (`SETINITIALS`)
Le module `SUBS` est réadressé en `$4800` et son `SETINITIALS` d'origine tourne en 6502 NMOS. Sur les **14 niveaux**
bruts, il produit exactement le niveau initialisé de la réplique Python de Neo6502POP (`tests/test_initials.py`) :
portes, dalles branlantes, fioles, liens. Un seul écart de méthode, sans conséquence : l'original n'initialise que les
salles 1 à `INFO[0]`-1 (les salles au-delà sont inatteignables, p. ex. la salle 22 du niveau 10), la réplique les
initialise toutes ; le test vérifie que ces salles restent brutes.
`tests/test_sure.py` enchaîne maintenant **niveau brut → SETINITIALS → GETSCRNS → SURE** et retrouve les listes de la
référence pour les 310 salles atteignables, sans plus rien emprunter à la réplique Python.
Piège : `SETINITIALS` utilise `SCRNUM` (il le laisse à 0) : l'appeler avant de régler la salle.

**Bilan mémoire du jeu complet** (calculé, pas encore construit) : le code d'origine nécessaire à la partie fait environ
32 Ko (17 modules : 34,5 Ko moins MASTER, SOUND et MISC réduit), à quoi s'ajoutent environ 5 Ko de données (listes de
dessin, niveau, tampons) et 6 Ko de bibliothèques de la HAL (dont 3 Ko de tables de décalage et 1 Ko de tables de
miroir et de masque), soit environ 43 Ko pour 47,5 Ko de RAM hors écran (`$0600-$9FFF` et `$C000-$DFFF`). Il restera
4 Ko pour les images : une salle (au plus 4 Ko) mais pas une pose du prince en plus : **les poses se chargeront une
à une** (le prince fait 30 Ko), c'est le sujet du chargeur de poses.

## E6.4b (en cours) : la carte mémoire et le début de niveau d'origine
`tools/relocate_oric.py` calcule la carte (`_plan`) et réadresse 13 modules d'origine : GRAFIX, TABLES, FRAMEADV, GAMEBG,
CTRLSUBS, SUBS, FRAMEDEF, SEQTABLE, CTRL, COLL, MOVER, MISC, **TOPCTRL** (indispensable : `PrepCut`, `ctrlplayer`).
Tous assemblent en NMOS. AUTO, SPECIALK, SOUND et MASTER sont remplacés par des `rts` (`ro.stubs()`).
`tests/test_carte.py` vérifie : aucun recouvrement, tout dans la RAM utile (`$0600-$9FFF` et `$C000-$DFFF`), liste
figée des équivalences d'origine non encore portées (`chtable1-7`, `bgtable1-2`, `peelbuf1/2`, `hrtables`, `hires`,
`unpack`, etc. : E6.4c).

**Trois pièges trouvés en changeant la carte** (le test SURE sur 336 salles les a tous révélés) :
1. **Les zones de données doivent rester alignées sur une page** (`blueprnt = $B700`, `imlists = $AC00`,
   `redbufs`, `mobtables`) : le code d'origine ne manipule que l'octet haut. Les modules, eux, n'ont pas besoin
   d'alignement (l'original place FRAMEADV en `$1290`) : ils se suivent sans trou.
2. **`imlists` fait 2560 octets** (de `imlists` à `endimspace`), pas 1990 : le total des tableaux de dessin
   (fond, avant-plan, essuyage, fonds, mid, objets, messages) est plus grand que fond+avant+mid. Trop petit, la liste
   du fond perdait des entrées.
3. **Toutes les variables d'origine de `$200-$3FF` doivent être déplacées** (`$200, $212, $300, $320, $3C0, $3F0`),
   pas seulement trois : `BGset1` était à `$0303`, sur le VIA de l'Oric.

Carte à cette étape (périmée, voir `docs/CARTE.md`) :

| Zone | Contenu |
|---|---|
| `$0400-$05FF` | variables d'origine |
| `$0600-$6DB6` | 13 modules à la suite : GRAFIX `$0600` … TOPCTRL `$6DC0` |
| `$7600-$7FFF` | `imlists` (2560) |
| `$8000-$8A00` | « salle 0 » à zéro (256), `blueprnt` (2304) à `$8100`, `redbufs` |
| `$8C00-$8DDF` | `mobtables`, `savedgame`, `textline`, remplacements `rts` |
| `$8DE0-$9DDF` | images de la salle courante (4096) |
| `$9E00-$9FFF` | harnais d'essai |
| `$A000-$BFFF` | écran hires |
| `$C000-$DA4A` | bibliothèques de l'Oric (dessin, décor, lay, loci, hal : 6731) |
| `$DB00-$DDFF` | liste de dessin de la salle (768) |
| `$DE00-$DFFF` + trous | **libre : environ 1,6 Ko** |

**Budget : le problème est confirmé.** Avec les 13 modules, il reste environ 1,6 Ko pour les tampons de fond sous les
personnages et les images des poses (une pose du prince : 369 octets au plus). C'est juste pour un prince seul, **et
sans AUTO (gardes), sans SPECIALK ni la partie scènes de TOPCTRL**. Pistes pour E6.4c : ne réserver pour les images
de la salle que la taille réelle de la salle (1,9 Ko en moyenne) ; ne garder SUBS (2,4 Ko, surtout du démarrage de
niveau) en mémoire qu'au démarrage ; alléger les tables de décalage ; charger AUTO à la demande.

**Début de niveau d'origine (`tests/test_start.py`).** Sur les 14 niveaux, `SETINITIALS`, `initialguards`, `initCDbuf`,
`STARTKID` et `PrepCut` du code d'origine tournent en NMOS (moins de 400 000 cycles). Le prince est à la salle, à la
case et au sens que dit l'INFO du niveau ; niveaux 1 (chute) et 13 (course) ont un départ spécial vérifié.

## E6.4c-1 (fait) : `oric_drawall`, le décor à partir des listes d'origine
`src/drawall.s` parcourt les listes bg puis fg **que le code d'origine a construites en mémoire** (`bgX/bgY/bgIMG/bgOP`,
l'octet 0 de chaque colonne donne le nombre d'entrées), cherche chaque image `(table, numéro)` dans l'en-tête du
fichier d'images de la salle et la pose avec `salle` (`decor.s`). Plus de fichier `.LST` : la liste vient de SURE.
`tests/test_start.py` enchaîne niveau brut, début de niveau d'origine, `ZEROLSTS`, `SURE`, `oric_drawall`, et compare
l'écran à un rendu Python des **listes lues en mémoire** (6 niveaux, 480 000 à 590 000 cycles effacement compris).

Trois points appris :
- **Les flammes des torches** : l'original en tire une au hasard par torche (`torchflame`, 9 images). Le fichier d'images
  d'une salle contient maintenant les 9 flammes dès qu'une torche y figure (`images_oric.FLAMMES`), sinon la flamme
  tirée était absente et ignorée. Une salle peut avoir jusqu'à 48 images : **le décalage d'en-tête sur un octet de
  `salle` était trop petit**, `decor.s` utilise maintenant un pointeur `D_HDR` de 16 bits.
- **L'overlay se règle avant le chargement** : `load-mem` vers `$C000-$DFFF` est perdu tant que `$0314` n'a pas reçu `$80`
  (méthode `Emu.overlay()`, commande `write 314 80`). La HAL en `$C000` suppose cet overlay (RAM de `$C000` à `$FFEF`, vérifié par du code exécuté en `$E000`, `$E800`, `$F000`, `$F800`, `$FFEF`).
- Le flux d'un écran complet coûte 500 000 cycles : c'est le dessin d'un changement de salle, pas d'une trame.

## E6.4c-2 (fait) : le prince à l'écran, par le code d'origine
`oric_drawall` (`src/drawall.s`) dessine maintenant, dans l'ordre d'origine, les listes **bg, mid, fg**. La liste mid
(`midX`, `midOFF`, `midY`, `midIMG`, `midOP`, `midTYP`, `midTAB`, fenêtre `midCU/CD/CL/CR`) est celle que l'`addchars` et le
`fast` d'origine construisent : chaque personnage passe par `lay` avec le décalage `0,1,2,3,3,4,5` (pixels Apple -> Oric),
le miroir (bit 7 du mode), la découpe, et le mode d'origine (0 ET, 1 OU, 2 STA, 4 MASQUE ; **3, l'ombre, est dessinée en OU
pour l'instant**). Une image de type « décor » vient du fichier de la salle, une image de personnage de la clé.
- **Images de personnages sur la clé** : `POP/Cn/NNN.IMG` (largeur, hauteur, pixels), 266 fichiers pour les tables
  0, 1, 2, 4 et 6 (CHTAB1, 2, 3, 5, 7), `images_oric.ecrire_personnages`. Les tables 3 et 5 (CHTAB4 et CHTAB6 :
  gardes, selon le niveau) ne sont pas encore écrites. `loci.s` : `charger_image` (A = table, X = image) lit dans
  `IMG_BUF` (`$DE00`, 512 octets).
- **`DIMCHAR` d'origine** lisait la taille de l'image dans les tables Apple par le module HIRES : redirigé vers
  `oric_dimchar` (`src/hooks.s`, à `$C000`), qui lit l'en-tête du fichier de l'image et rend la page zéro `$E0-$FF`
  intacte. Les appels au module HIRES et à MASTER tombent sur des `rts` (bloc de remplacement de 288 octets).
- **Vérification** : `tests/test_start.py` rejoue, avec l'oracle de `lay` en Python, la liste bg lue en mémoire, les
  personnages de la liste mid lue en mémoire, puis la liste fg : l'écran de l'Oric est identique, sur 6 niveaux.
  Le prince est visible : `docs/run-oric-niveau1.png` (il tombe, départ spécial du niveau 1) et
  `docs/run-oric-niveau4.png` (devant la porte).
- Pas encore : la boucle d'images, le clavier (voir E6.4c-3 pour le fond sauvegardé et les essuyages).

## E6.4c-3 (fait) : fond sauvegardé sous les personnages, essuyages, et 1,8 Ko de mémoire regagnés
`src/peel.s` : un personnage de type 2 (`lay` + `layrsave` d'origine) laisse derrière lui le fond du rectangle qu'il couvre
(`peel_save`, colonnes et lignes que `lay` peut modifier, découpe comprise) ; à la trame suivante `peel_restore` le remet,
dans l'ordre inverse, avant les essuyages (`oda_wipes` : rectangles noirs de la liste wipe) et les listes bg, mid, fg.
`genCLS` efface l'écran (200 lignes) et vide les fonds. Si le tampon est plein, le fond n'est pas sauvegardé (trace) ;
6 rectangles au plus.
`tests/test_peel.py` : 12 scénarios aléatoires de deux trames (personnages déplacés, miroirs, découpes, essuyages,
sur un fond aléatoire) : le fond de la trame 1 réapparaît et la trame 2 est celle de l'oracle ; plus l'effacement.

**Mémoire.** Les tables de décalage ne gardent que 128 entrées (les octets d'image valent au plus `$7F`) : une page par
décalage (partie haute en `+$00`, basse en `+$80`) au lieu de deux, et `revtab`/`keeptab` à 128 entrées : **1,8 Ko
regagnés**. Le fichier `.LST` de la salle n'est plus chargé. Carte du haut (en `$C000-$DFFF`, overlay) :

| Zone | Contenu |
|---|---|
| `$C000-$DA01` | bibliothèques (hooks, dessin, lay, loci, decor, peel, drawall, frame, hal) : 6657 octets |
| `$DA02-$DAFF` | harnais d'essai (250 octets au plus ; libre dans le jeu) |
| `$DB00-$DC7F` | `IMG_BUF` : une image de personnage lue sur la clé (384) |
| `$DC80-$DFFF` | fonds sauvegardés (896 octets : deux rectangles de prince de 10 x 41) |

La plus grosse salle (4302 octets) tient dans les 4352 octets réservés `$8E50-$9F4F`.

## E6.4d (fait) : la boucle d'images (`src/frame.s`)
`oric_frame` reprend `NextFrame` d'origine sans gardes, sons ni messages (comme le portage Neo6502) : minuteries, animations,
`ctrlplayer` (sans touche pour l'instant), `animchar`, gravité, collisions, sols, pointes, `SaveKid`, `cutcheck`, `PrepCut`,
puis le dessin : si la salle change (`cutplan`) ou si un redessin est demandé (`redrawflg`), `oric_redessin` (ZEROLSTS, SURE,
`oric_drawall` du décor) ; dans tous les cas `ZEROLSTS`, `addchars`, `fast` et `oric_drawall` des personnages.
Coût mesuré, prince immobile : environ 60 000 à 80 000 cycles par image (soit 12 à 15 images par seconde à 1 MHz).
**Piège trouvé :** les routines de dessin écrivent en page zéro `$C0-$FF`, où le code d'origine a des variables (`VisScrn`
en `$CB`...) : `oric_drawall` sauvegarde et rétablit ces 64 octets.
`tests/test_start.py::test_trames_sans_touche` (niveaux 1, 4, 9) : 60 images ; l'écran obtenu image après image (fonds
sauvegardés, essuyages) est identique à un redessin complet de l'état final (hors rectangle des flammes de torche, tirées au
hasard à chaque image), le prince est vivant et a bougé.
Limite : le fichier d'images de la salle n'est pas rechargé quand le prince change de salle.
Tests : les répertoires temporaires sont tous créés sous un répertoire unique supprimé en fin de session
(`tests/conftest.py`) : 52 000 répertoires avaient rempli `/tmp`.

## E7-1 (fait) : clavier et commandes du prince
- `src/clavier.s` : balayage direct de la matrice (VIA 6522 + PSG, sans la ROM ni les interruptions). Le registre 7 du PSG doit
  avoir son bit 6 à 1 (port A en entrée), sinon rien n'est vu. `kb_mat` : un octet par colonne PSG, bit n = ligne VIA n.
- `src/entree.s` : flèches gauche (colonne 5), droite (7), haut (3), bas (6) et ESPACE (colonne 0), toutes en ligne 4, d'après la
  table des touches de la ROM Atmos (`$FF78`, octet [colonne][ligne]) ; `kbdX`, `kbdY`, `BTN0` comme `read_input` de Neo6502POP.
- **Découverte :** le module SPECIALK d'origine n'était remplacé que par des `rts`, or il contient `CLRJSTK` (tri des appuis
  « frais ») et `FACEJSTK` (sens avant/arrière selon la direction du prince), indispensables à `ctrlplayer` : sans eux, la flèche
  droite était ignorée et la gauche faisait courir le prince à droite. `tools/input_oric.py` en extrait telles quelles sept routines
  (`src/input_orig.s`, généré) ; `src/hooks.s` en fait une table de sauts à `$C000`, et `stubs()` y renvoie les entrées de SPECIALK.
- Contrôle : `tests/test_start.py` compare, pose par pose et abscisse par abscisse, la course à droite et le demi-tour à gauche
  avec les relevés du portage Neo6502 (même code d'origine) ; 64 trames en courant, en se retournant ou en sautant : écran
  incrémental = redessin complet.
- Mémoire : voir E7-2.
- Pas fait : cadence, synchronisation avec le balayage (le prince disparaît un instant à chaque image : l'écran clignote),
  rechargement des images à un changement de salle, sons, temps, gardes.

## E7-2 (fait) : mesure de l'image, scène immobile, cadence
**Mesure** (`python3 tools/mesure_trames.py [niveau] [trames] [colonne bit]`, cycles médians d'une image du niveau 1) : période
70 000 à 83 000 cycles (12 images/s) ; le prince est **absent de l'écran** pendant 36 000 à 41 000 cycles de chaque image
(remise du fond 5 500, liste bg 4 800, lecture de l'image sur la clé 2 300, sauvegarde du fond 5 400, `lay` 18 500) : il
clignote environ une image sur deux. Il n'y a pas de double tampon sur l'Oric (un seul écran hires, en `$A000`) ; la solution
complète (composer le rectangle hors écran puis le recopier) demande ~1,2 Ko de mémoire que l'on n'a pas encore.
- **Scène immobile** (`oda_idem`, `drawall.s`) : si la liste mid est identique à celle de la trame précédente (11 colonnes,
  4 personnages au plus, mémorisées en `PREV_BASE`, avant `IMG_BUF`, 56 octets), qu'elle ne contient que
  des types 2, qu'il n'y a pas d'essuyage et qu'aucune image de la liste bg (flammes) ne touche un fond sauvegardé, ni remise
  du fond ni redessin des personnages : plus de clignotement à l'arrêt, et l'image coûte moitié moins (niveau 9 : 32 000 cycles).
  Au niveau 1 le prince se tient devant une torche : la scène n'est pas jugée immobile (la flamme repasserait sur lui).
- **Cadence** (`src/cadence.s`) : T2 du VIA décompte librement ; en fin d'image on en déduit le travail (compteur + drapeau)
  et on attend ce qui manque pour 83 332 cycles = 12,0 images/s (testé : 83 333 cycles par image, scène immobile). Une image
  plus longue (le prince qui court : 92 000 cycles) n'est pas rattrapée.
- **Mémoire** (bibliothèques sans `hal.s`, qui n'est pas dans le jeu : le test de la carte le comptait à tort, 1 180 octets) :
  `$C000-$D93B` bibliothèques (6 460 octets), `$D980` `IMG_BUF` (384), `$DB00-$DFFF` fonds sauvegardés (1 280 octets),
  `$9F50` liste mid précédente (100 octets).

## E7-3 (fait) : changement de salle
`oric_redessin` compare `VisScrn` à `oric_salle` (salle dont les images sont en mémoire) : si elles diffèrent, `charger_decor`
(`src/changesalle.s`) lit `POP/NNSS.BIN` par la LOCI directement dans `ROOM_IMG`, puis le décor est redessiné. La routine
conserve `$E0-$E4` (variables du code d'origine). Test : niveau 1, salle 1 -> 2 (`PrepCut` comme dans le jeu, pour les salles
voisines) : la zone d'images contient `0102.BIN` et l'écran est le décor de la salle 2 (oracle : les listes d'origine).
Mémoire : `$C000-$D982` bibliothèques (6 531 octets), `IMG_BUF` `$DA00`, fonds sauvegardés `$DB80-$DFFF` (1 152 octets).
`make run_oric` écrit sur la clé de test les 24 salles du niveau. Reste : l'écran n'est pas effacé avant le rechargement
(le chargement dure environ 0,1 s, le temps d'une lecture de 4 Ko), le chargement n'est pas masqué.

## E7-5 (fait) : herses
La herse de la salle 5 (niveau 1), voisine de la salle de départ, se referme dans les premières images (état 188 -> 0) et son
bord est visible à gauche de la salle 1. Ses images changent à chaque image (une par hauteur) mais n'étaient pas dans le fichier
d'images de la salle, qui ne contenait que celles de la liste de départ : une image absente est ignorée, la herse restait
invisible. `tools/images_oric.py` ajoute désormais à toute salle où une herse est visible les images du corps (gate8b, pied,
tête, masque) et, si la herse est sous une case vide, celles du bord (gate8c). Une salle (niveau 9, salle 5) dépasse alors la
mémoire : on omet ses images de bord (un bord de herse manquera quand elle bouge). Pire salle : 4 512 octets.
Mémoire : `ROOM_IMG_TAILLE` = `$A000 - $8E50` (4 528 octets, la liste mid mémorisée n'y est plus), liste mid mémorisée
(`PREV_MAX` = 4 personnages, 56 octets) juste avant `IMG_BUF` (`$DA00`) : les bibliothèques doivent finir avant `$D9C8`.
Pas fait : `entrance` (fermeture de la porte d'entrée, appelée par la version Neo6502) : aux niveaux 4 et 9 la porte qui se
ferme donne un écran incrémental différent du redessin complet ; à traiter avec les portes de sortie.

## E7-6 (fait) : planche branlante, prince en mouvement
- **Planche** : quand une case branlante (LOOSE) tremble, son image change à chaque état ; les 11 images « dessus » et « dessous »
  et la tranche n'étaient pas dans le fichier de la salle (ignorées : un carré noir). `tools/images_oric.py` les ajoute à toute
  salle qui a une planche (la salle 5 du niveau 9, trop grosse, s'en passe, comme des bords de herse : elles manqueront là).
  Les images de la liste de départ viennent d'abord dans l'en-tête (la liste `.LST` code leur décalage sur un octet).
- **Clignotement du prince en mouvement** : l'image du personnage est lue sur la clé avant l'effacement de l'ancien prince
  (cache `oda_charge` / `oda_preload`) et les flammes sont dessinées avant l'effacement quand elles ne touchent aucun fond
  sauvegardé : absence du prince 30 400 cycles par image (36 000 à 41 000 avant), sur une période de 72 000.
  Reste `peel_restore` 5 500, `peel_save` 5 200, `lay` 18 700.
- **Mémoire** : bibliothèques `$C000-$D9FA` (6 650 octets), liste mid mémorisée 56 octets en `$DA60`, `IMG_BUF` `$DA98` (372),
  fonds sauvegardés `$DC10-$DFFF` (1 008 octets) ; images de salle `$8E50-$9FFF` (4 528 octets, pire salle : 4 512).

## Suite de E6
- E6.4b : réadresser les 17 modules, porter en NMOS le début de niveau (`level_start` de Neo6502POP : STARTKID, addchars, fast), chargeur de poses, puis dessiner le prince ;
- E6.4c : boucle `NextFrame`, clavier de l'Oric, prince immobile puis qui marche (E7).

## E8-1 : carte mémoire élargie à `$FFEF`

Avec l'overlay (`$0314 = $80`), Phosphoric expose de la RAM de `$C000` à `$FFEF` (essai : écriture puis relecture par le CPU en six adresses).
Les bibliothèques gardent `$C000-$DFFF` (8 Ko) ; au-dessus : liste mid précédente `$E008`, tampon d'image `$E040`, fonds sauvegardés
`$E200-$E7FF` (1536 octets). `$FFF0-$FFFF` (vecteurs) n'est pas utilisé.

## E8-2 : redessin du prince par bandes (`src/bandes.s`)

Sur l'Apple II, `PageFlip` (`SUBS.S:397`) échange deux pages hires : l'image n'est jamais vue à moitié dessinée. L'Oric n'a qu'un écran
(`$A000`, adresse fixe de l'ULA). Au lieu de tout effacer puis tout redessiner (prince absent ~30 000 cycles), `cmp_draw` traite des
**bandes de 6 lignes** : pour chaque bande, remise de l'ancien fond, sauvegarde du fond du nouveau rectangle, dessin par `lay` (fenêtre
`LY_CU/LY_CD`). Deux emplacements de `SLOT` = `$150` octets du tampon peel alternent (ancien fond, nouveau fond).
Conditions (`oda_cmp_elig`) : au plus un fond sauvegardé, aucun essuyage, aucune flamme sur un fond, et la première entrée non vide de la
liste mid est l'unique personnage de type 2. Sinon : voie ordinaire. Mesure (`tools/mesure_trames.py 1 40 3 16`) : 14 redessins par
bandes sur 28 trames, 28 758 cycles chacun, mais une seule bande de 6 lignes est incomplète à la fois. La planche qui tremble (essuyages) reste sur la voie
ordinaire.

## E8-3 : essuyages composés hors écran (planche qui tremble, flammes)

Avant : tous les rectangles essuyés étaient remplis de noir à l'écran, puis les images `bg` redessinées par-dessus (noir visible 6 000 à
8 000 cycles). Maintenant (`oda_wcomp`, `drawall.s`) : pour chaque rectangle, `WBUF` (`$E800`, 2 Ko) est rempli de noir, les images `bg`
y sont posées coupées au rectangle (`decor.s` `s_buf` : fenêtre `DB_XL/DB_XR/DB_TOP/DB_BOT`, destination redirigée, pas de ligne `DB_W`
par patch de `p_st`), puis le rectangle est recopié à l'écran d'un coup (noir réduit à la recopie). Les images `bg` sont ensuite rejouées
en entier à l'écran comme avant, pour celles qui ne sont dans aucun rectangle. Un rectangle de plus de 2 Ko est essuyé à l'écran.
Période mesurée en marchant : 75 000 à 77 000 cycles pour 83 332 de budget (12 images/s) : la marge est étroite.

## E9-1 : le garde (module AUTO)

`AUTO` (2497 octets : intelligence du garde, `CUTCHECK`, création du garde de la salle) n'est plus remplacé par des `rts` : il est assemblé à
`$F000` (`ABSOLUS` dans `tools/relocate_oric.py`), dans la RAM haute. Les images de l'adversaire (table de personnages 3) sont lues sur la clé
dans `POP/C3/NNN.IMG`, un jeu par niveau (`images_oric.ecrire_garde`, jeu donné par `chset` de `MISC.S`) : `cle_salles` les réécrit quand le niveau
change. Effet de bord attendu : au niveau 7, `CUTCHECK` fait passer le prince dans la salle du dessous au départ (comme le portage Neo6502,
`tests/test_roomtest.py` ligne 1319). `make run_oric LEVEL=1 ROOM=3` fait partir le prince de la salle 3, où se trouve le premier garde.
Limites : table 5 (cinématiques) non portée ; le jeu d'images n'est pas rechargé au changement de niveau en cours de partie ; sons et épée
du prince (`KIDSWORD` = 0 au niveau 1) comme avant.

## E9-2 : redessin par bandes de tous les personnages (prince, épée, garde)

`bandes.s` (réécrit) : la phase 1 (`oda_mid` avec `oda_cmp` = 1) lit l'image de chaque personnage dans son emplacement (`SLOTS`, `$FA00`,
4 x `$160` octets, conservés d'une trame à l'autre : un garde immobile n'est pas relu), mémorise ses paramètres `LY_*` (`cm_store`) et son
rectangle ; la phase 2 (`cmp_frame`) traite chaque bande de 6 lignes : remise des anciens fonds (du dernier au premier), puis pour chaque
personnage, dans l'ordre, sauvegarde du fond de la bande et dessin de la bande par `lay`. Chaque opération ne touche que des lignes
d'écran : le résultat est celui de la voie ordinaire, mais seule une bande est incomplète à la fois (le garde immobile ne clignote plus
quand le prince bouge). Le tampon peel (2 Ko, `$E300-$EAFF`) est coupé en deux moitiés (anciens / nouveaux fonds) ; voie ordinaire si plus
de 4 personnages, un type différent de `$82`, ou des fonds de plus d'une moitié. Carte : bibliothèques `$C000-$E0FA`, liste précédente `$E108`,
tampon d'image `$E140`, peel `$E300-$EAFF`, `WBUF` `$EB00` (1280 octets), `AUTO` `$F000`, `SLOTS` `$FA00`.
Mesure (niveau 1, salle 3, prince qui court vers le garde) : 174 000 cycles par image contre 151 000 sans les bandes (le prince, l'épée et le
garde sont redessinés tous les trois ; la logique d'`AUTO` pèse ~65 000). Le jeu y tourne donc à ~6 images/s, contre 12 prévues :
piste suivante, ne pas redessiner un personnage identique à la trame précédente et sans recouvrement.

### E9-3 : personnages immobiles non redessinés

Dans le redessin par bandes, un personnage identique à celui de la trame précédente (mêmes paramètres `LY_*`, emplacement d'image non relu)
et qui ne recouvre aucun rectangle (ancien ou nouveau) d'un personnage qui bouge reste à l'écran tel quel : ni remis, ni sauvegardé, ni dessiné ; son
fond sauvegardé est recopié dans la nouvelle moitié du tampon (`cm_statiques`, `cm_recopie`). Les personnages immobiles qui se recouvrent
entre eux (garde et épée) restent immobiles ensemble. Mesure (garde immobile, prince qui s'éloigne) : dessin 112 000 -> 62 000 cycles.
Les trames où une flamme de torche touche un fond sauvegardé (prince près d'une torche) restent sur la voie ordinaire (~85 000 cycles).
Carte révisée : bibliothèques `$C000-$E2EF`, liste précédente `$E408`, tampon d'image `$E440`, peel `$E600-$EDFF`, `WBUF` `$EE00` (512 octets).

### E9-4 : flammes de torche dans les bandes

Quand une flamme (`bg`) touche un fond sauvegardé (prince près d'une torche), la voie ordinaire remettait tout, puis redessinait tout (~85 000
cycles, personnages absents). Maintenant `cmp_frame` accepte ce cas (`cm_bgb` = 1) : les en-têtes des images `bg` sont cherchés une fois par trame
(`cm_bgprep`), leurs rectangles rangés dans `cm_s` (structures `60 + 6 x b`), et dans chaque bande, après la remise des anciens fonds,
les images `bg` qui touchent la bande sont dessinées à l'écran coupées à ses lignes (`decor.s` `s_win`, `DB_ON` = 2), puis les personnages. Un personnage
immobile qui touche une image `bg` n'est plus considéré immobile. Plus de 16 images `bg`, ou des essuyages (planche, herses) : voie ordinaire.
Carte révisée : bibliothèques `$C000-$E5FF` (au plus), liste précédente `$E608`, tampon d'image `$E640`, peel `$E800-$EFFF`, `AUTO` `$F000`,
`SLOTS` `$FA00` ; `WBUF` (composition des essuyages, 255 octets) est le 4e emplacement d'image (`$FE20`).
Mesure (niveau 1, salle 3, prince qui court vers le garde) : plus aucune trame sur la voie ordinaire ; dessin ~74 000 cycles ; période 136 000
(la logique d'origine et d'`AUTO` pèse ~62 000 cycles).

### E9-5 : profil d'une trame et premières optimisations

Profil pas à pas d'une trame (niveau 1, salle 3, prince qui court vers le garde, 155 000 cycles) : jeu d'origine 36 000 (23 %), code Oric 119 000 (77 %).
Postes principaux du code Oric : lecture des images sur la clé (`l_reste`, `charger`, `oc_s`, ~22 000), copie ligne par ligne des fonds (`cb_l`, ~18 000),
`lay` et ses boucles (~25 000), multiplications par additions répétées (`cm_mul`, ~9 000).
Faits : multiplication 8 x 8 par décalages ; copie des fonds en comptant à rebours avec opérandes patchés (14 cycles/octet au lieu de 19).
Mesure : période médiane 136 000 -> 130 700 cycles. Reste à voir : lecture des images (boucle de 18 cycles/octet), sauvegarde des fonds, `lay`.

Lecture des images : la copie XRAM -> RAM se fait par groupes de 4 octets avec opérandes patchés (12 cycles par octet au lieu de 18) ;
période médiane 130 700 -> 127 900 cycles. Carte : tampon d'image `$E680-$E7FF`, liste précédente `$E648`.

### E9-6 : cadence à 8 images par seconde

Mesure : le jeu avec un garde coûte ~128 000 cycles par image (12 images/s demandent 83 000). La période visée passe à 125 000 cycles (8 images/s) :
le jeu va moins vite que l'original mais à un rythme régulier tant que l'image tient dans 125 000 cycles. Les images plus longues ne sont pas rattrapées.
T2 ne compte que 16 bits : `oric_tick` (appelée à chaque bande de `cmp_frame`) compte ses passages par 0, ce qui permet de mesurer correctement
des images de plus de 131 000 cycles (avant : une attente parasite). Test : `test_cadence_huit_images_par_seconde`.

### E9-7 : antémémoire des dimensions d'images

Le profil (points d'arrêt sur `charger_image`) a montré que le code d'origine demande les dimensions d'une image (`DIMCHAR` -> `oric_dimchar`) 3 fois par image,
et que chaque demande ouvrait, lisait et fermait le fichier sur la clé (prince, garde, prince). `oric_dimchar` consulte maintenant une antémémoire de 16 entrées
(`DIMC`, `$FF80`, 4 octets : image, table, largeur, hauteur ; indice = (5 x table + image) & 15), vidée par `cm_inval` à chaque redessin de salle.
Mesure (garde dans la salle, prince qui court) : période médiane 127 900 -> 117 300 cycles. Tampon d'image déplacé à `$E68C` (372 octets).

### E9-8 : images retournées pré-calculées

`lay` retournait chaque ligne d'une image tournée vers la gauche (table `revtab`, ~6 500 cycles par trame avec un garde). L'outil écrit maintenant la variante
retournée de chaque image (`POP/Dn/NNN.IMG`, lignes lues de droite à gauche, bits inversés comme `revtab`). `charger_image` lit `POP/Dn` quand le bit 7 de la table est levé ;
l'emplacement d'image de `bandes.s` est repéré par (table + bit 7, image) ; `LY_OP` bit 6 dit à `lay` que l'image est déjà retournée. La voie ordinaire
(`oda_cmp` = 0) garde le retournement par `lay`. Mesure : période médiane 117 300 -> 113 600 cycles.
Carte : tampon d'image `$E6B0`, peel `$E840-$F03F`, `AUTO` `$F040-$F9FF`, `SLOTS` `$FA10`, `DIMC` `$FF90`.

### E9-9 : cadence à 9 images par seconde

Après E9-5 à E9-8 la période médiane avec un garde est de 113 600 cycles : la cadence passe de 8 à 9 images par seconde (111 111 cycles). Test : `test_cadence_neuf_images_par_seconde`.

### E9-10 : logique à 12 images par seconde, dessin sauté en cas de retard

Avec un garde, une image complète (logique 36 000 + dessin 75 000 cycles) dépasse le budget de 83 332 cycles. Au lieu de ralentir le jeu (E9-6, E9-9),
la cadence accumule le retard (`cad_d`/`cad_dh`, 16 bits, rattrapé par les images suivantes qui n'attendent pas) et `oric_frame` saute le `oric_drawall` de l'image
quand le retard dépasse 16 000 cycles, si l'image précédente a été dessinée, s'il n'y a pas d'essuyage et si le décor ne demande que des flammes (`fg` : avant-plans des
personnages, refaits à chaque image, sans conséquence). L'écran reste celui de l'image précédente, les fonds sauvegardés aussi : le dessin suivant est correct.
Mesures (niveau 1, salle 3, prince qui court vers le garde) : images alternées ~55 000 (sautée) et ~112 000 (dessinée) : 83 000 en moyenne = 12 images de logique par seconde,
affichage ~6 images par seconde. Test : `test_cadence_douze_images_par_seconde`, `test_dessin_saute_ne_laisse_pas_de_trace`.
Carte : tampon d'image `$E6EC`, peel `$E860-$F05F`, `AUTO` `$F060`, `SLOTS` `$FA30`, `DIMC` `$FFB0`.

### E10-1 : le combat (DoShad) et un défaut des fonds de plus de 255 octets

`oric_frame` appelle maintenant `DoShad` de TOPCTRL (adversaire : AUTO `ShadCtrl`, physique, collisions d'épée) comme le `NextFrame` d'origine : le garde bouge,
attaque, pare et meurt. (`DoShad` existe aussi dans SUBS : `tests/test_start.py` choisit celui de TOPCTRL.)
Le combat a révélé un défaut du redessin par bandes (E9-2) : l'adresse du fond sauvegardé du personnage suivant n'ajoutait que l'octet bas de l'aire du précédent ;
au-delà de 255 octets (le garde : 7 colonnes x 38 lignes = 266), les fonds de l'épée et du prince recouvraient celui du garde, d'où des traces au prince.
Corrigé (`cf_p`, addition sur 16 bits). Test : `test_combat_niveau_2_sans_trace` (niveau 2, salle 4, 5 longueurs de partie, écran = redessin complet).

### E10-2 : changement de niveau

La boucle du jeu (harnais `RUN=1`) compare `NextLevel` à `level` après chaque image, comme le `MainLoop` d'origine. Quand ils diffèrent (le prince
a gravi l'escalier de sortie), `rn_niveau` lit le niveau sur la clé, **`POP/NN00.BIN`** (2304 octets, copie du `LEVELn` d'origine) dans `blueprnt`,
puis le harnais refait le début de niveau d'origine (`redebut` : `SETINITIALS`, `STARTKID`, `PrepCut`, ...), recharge les images de la salle de départ
(`charger_decor`) et vide les emplacements d'images (`cm_inval`). Un numéro hors de 1 à 14 relance le niveau en cours (comme l'original). Les scènes
intermédiaires (princesse, durée restante) ne sont pas faites.
- **Images de l'adversaire par niveau.** Il y a cinq jeux (garde, squelette, gros garde, ombre, vizir). Ils sont désormais tous sur la clé, chacun dans son
  dossier : `POP/C3` (garde), `C7` (squelette), `C8` (gros), `C9` (ombre), `CA` (vizir), et leurs variantes retournées `D3`, `D7`, ... (`images_oric.chiffre_garde`).
  `charger_image` remplace le chiffre de la table 3 par `gset`, que le début de niveau règle d'après la table `tb_gs` (par niveau).
  (Le jeu d'images précédent était écrasé à chaque niveau : un seul `POP/C3`.)
- **Mémoire.** Le tampon des fonds sauvegardés passe de 2 Ko à 1,5 Ko (moitiés de 768 octets, `HALF = $0300`) : le jeu d'un combat (garde 266 octets, prince 160,
  deux épées) tient largement, sinon le dessin ordinaire prend le relais. Les 512 octets libérés (`$EE88-$F067`, après un décalage de la carte : `IMG_BUF` `$E714`) reçoivent `rn_niveau` et les deux tables par
  niveau (fond du décor, dossier du garde), car la page 2 du harnais ne dépasse pas `$02FF` (`$0300-$03FF` : VIA et LOCI) ; `IMG_BUF` `$E6F4`, AUTO `$F068`.
- Test : `test_changement_de_niveau_charge_le_niveau_suivant` (niveau 1, `NextLevel` = 3 : niveau, salle de départ, `blueprnt` et images de la salle du niveau 3).

### E10-3 : combat aux niveaux suivants, prince à moitié hors de l'écran à gauche
Balayage des salles à garde des niveaux 4, 5, 6, 7, 9, 13 et 14 (prince posé dans la salle du garde, 8 à 40 images, écran incrémental = redessin complet).
Un seul défaut : niveau 5, salle 9, le prince tombe contre le bord gauche (X = 255, soit -1). `peel_rect` prenait X pour la colonne 255 et jugeait le
rectangle vide : ni fond sauvegardé, ni remise. Corrigé (bord gauche négatif : première colonne 0, dernière = X + largeur - 255). Test : `test_prince_qui_tombe_au_bord_gauche_sans_trace`.

### E10-4 : les sons (PSG AY-3-8912)
(Principe remplacé en E15-8 : voir plus bas.) `src/son.s` remplace `SOUND.S` d'origine : `ZEROSOUND`, `ADDSOUND` (entrées de SPECIALK, `ro.stubs(son=True)`) et `PLAYBACK` (entrée de SOUND) sautent en tête du
bloc `NIVEAU` (`$EE88`). `oric_frame` appelle `playback` puis `zerosound` en début d'image, comme `MainLoop`. Le dernier son demandé démarre ; ses tons
(`tools/sons_oric.py` : les 20 effets de `hal_build.SOUNDS` du portage Neo6502, bascule du haut-parleur = 13 + milieu x (9 x interne + 10) cycles) sont joués
sur la voie A, un par durée en images du jeu (12 par seconde : un ton dure au moins 83 ms) ; un ton de moins de 10 ms devient un déclic de bruit.
Le mélangeur du PSG (registre 7) est mémorisé dans `snd_mix` (`clavier.s`), car le balayage du clavier le réécrit à chaque image.
La musique (`cuesong`) n'est pas faite. Le bloc `NIVEAU` finit en `$F010` (limite `$F068`).
Test : `test_son_demande_joue_sur_le_psg` (registres du PSG relus dans l'émulateur). Non vérifié à l'oreille.

### E11 : démarrage réel (POP.TAP)

Jusqu'ici le jeu n'existait que chargé par `run_oric.py` (écritures mémoire par l'émulateur). Désormais :

- `src/boot.s` : chargeur de 250 octets environ en `$0500` (le seul contenu de `POP.TAP`, lancé seul par le chargement rapide de Phosphoric). Il active l'overlay (`$0314`), ouvre `1:/POP/BOOT.BIN` par l'API de la LOCI et le lit par enregistrements : type (0 données, 1 remplissage, 2 lancement), adresse, longueur, valeur. Les données passent par la XRAM (blocs de `$4000` au plus) puis sont recopiées en RAM.
- `tools/boot_oric.py` : fabrique `build/boot/POP.TAP` et `POP/BOOT.BIN` (zéros de `$0400-$04FF` et `$0600-$9FFF`, modules d'origine, stubs, niveau, bibliothèques `$C000`, harnais `$0200`, images de la salle, lancement à `debut`). Il refuse tout segment sur `$0300-$03FF` (registres VIA et LOCI).
- `make boot [LEVEL=n] [ROOM=k]` fabrique, `make run_boot` ouvre Phosphoric. Le jeu lit ensuite ses salles et ses images dans `POP/` sur la même clé (`build/oric/cle`).
- Test : `tests/test_boot.py` démarre depuis le TAP et compare l'écran à celui de `run_oric.py` (seules les flammes animées diffèrent).
- Limite : le niveau et la salle de départ sont fixés à la fabrication de `BOOT.BIN` ; pas encore de menu ni d'écran titre.

### E12 : programme de fin indépendant (FIN.TAP)

Le fond du décor de la princesse (`pacProom`) n'est pas dans le dépôt d'origine, et les bibliothèques du jeu sont pleines : la fin est donc un **programme à part**, avec un fond de nuit conçu pour l'occasion (choix de bmarty).

- `tools/fin_oric.py` compose l'écran : ciel (70 étoiles, lune en croissant), corniche de pierre, mot FIN, puis l'étreinte `Pembrace` d'origine (frames 21 à 33 de la table 2 = images 46 à 58 de `IMG.CHTAB6.B`, réduites au seuil, pieds sur la corniche, centrées sur la colonne 20). Pour chaque image il calcule le rectangle à recopier (union avec l'image précédente, fond compris) : le programme n'a aucun dessin à faire.
- `src/fin.s` (en `$0600`, 100 octets) : met le mode hires, puis recopie les rectangles de `$2000` vers l'écran avec une attente après chacun, et s'arrête sur le dernier.
- `src/boot.s` assemblé avec `-DFIN=1` lit `POP/FIN.BIN` : mêmes enregistrements que `BOOT.BIN` (zéros, programme, table, écran de fond), lancement en `$0600`.
- Limites : le déplacement horizontal `chx` de la séquence n'est pas rejoué (images centrées) ; pas de musique ; le jeu ne lance pas encore la fin tout seul après le niveau 14 (il faudrait charger `FIN.TAP` depuis la clé).

### E13-1 : mort du prince et autres sorties d'origine (US-008)

Après la mort, `ctrlplayer` d'origine attend le bouton puis saute à `RESTART`. Sur l'Oric, cette routine écrivait dans les commutateurs de l'Apple II
(`$C008`, `$C009`, `$C010`), c'est-à-dire dans la table de sauts des bibliothèques (`$C000`), puis entrait dans la `MainLoop` de l'Apple au lieu d'`oric_frame`.

- `tools/relocate_oric.py` (`detourner`, `SORTIES`) place un saut en tête de cinq routines de TOPCTRL. `RESTART` va à `rn_relance` : niveau relu sur la clé, puis
  début de niveau. `START`, `GOATTRACT`, `YouLose` et `YouWin` vont à `rn_partie` : même chose, au niveau 1. Les entrées sont fixes (`NIVEAU` + 9 et + 12, table en tête de `son.s`).
- `rn_relance` revient au harnais par `HARNAIS` (`$0200`), qui commence par `jmp redebut` ; la pile y est remise à zéro.
- `sans_commutateurs` remplace toutes les écritures en `$C0xx` du code d'origine par trois `nop` (même taille, drapeaux intacts). Les lectures restent : elles sont sans effet.
- L'assemblage échoue maintenant (`.cerror`) si les bibliothèques, le bloc `NIVEAU` ou le harnais débordent.
- `make boot` met les 14 niveaux sur la clé (avant : le niveau de départ seulement, donc rien pour les niveaux suivants).
- Limites : pas de message « Press button to continue » ; la victoire et le temps écoulé reviennent au niveau 1 sans scène ; la force revient à 3 points.
- Tests : `test_mort_puis_bouton_relance_le_niveau`, `test_fin_de_partie_revient_au_niveau_1`, `test_aucune_ecriture_dans_les_commutateurs_de_l_apple`.

### E13-2 : erreurs de lecture de la LOCI (US-009)

Une lecture ratée était ignorée : le décor était dessiné avec les images de la salle précédente, ou le niveau relancé avec des données abîmées ; le chargeur, lui, se bloquait sans rien dire.

- **Jeu** : `charger_sur` (`src/changesalle.s`) lit les fichiers de salle et de niveau. En cas d'erreur, il affiche « CLE USB? » (`src/erreur.s`) dans la bande noire du bas
  (lignes 192 à 198), attend un tiers de seconde et recommence, sans limite. Le redessin complet qui suit efface le message. C'est une image de 56 octets : le jeu n'a plus de jeu de caractères
  (les images de la salle occupent `$9800-$9FFF`).
- **Chargeur** : `boot.s` écrit au départ « CLE USB ILLISIBLE : NOUVEL ESSAI... » en encre noire, invisible ; une erreur le passe en rouge, puis tout recommence. L'initialisation est en `$0600`,
  exécutée avant d'être recouverte ; le reste doit tenir en `$0500-$05FF` (`.cerror`).
- **Place** : `charger_salle` et les listes `.LST`, qui ne servaient qu'aux essais, sont dans `src/chargesalle.s`. Place restante : voir `docs/CARTE.md`.
- Limites : une image de personnage illisible n'est pas dessinée et sera relue à l'image suivante, sans message ; un fichier tronqué n'est pas détecté.
- Tests : `test_fichier_illisible_message_puis_reprise` (salle et niveau), `test_boot_bin_absent_message_puis_demarrage` : fichier retiré de la clé puis remis.

### E13-3 : le jeu sorti des essais (US-011)

La boucle principale était dans `tests/start_test.s` et les outils importaient `tests/test_start.py`. Désormais (les sections précédentes gardent les anciens noms) :

- `src/main.s` : le programme (début de niveau, boucle, changement de niveau). `RUN=1` : le jeu ; `RUN=0` : les essais, avec le même code.
- `tools/construire.py` : `assembler_jeu`, `segments` (contenu de la RAM au lancement), `charger` (dans l'émulateur), `cle_salles` (fichiers de la clé), `niveau_brut`.
  `run_oric.py`, `boot_oric.py`, `fin_oric.py`, `mesure_trames.py` et `tests/test_start.py` s'en servent : la liste des segments n'est plus recopiée quatre fois.
- Contrôle : `BOOT.BIN` identique à l'octet près avant et après (niveaux 1 et 4, et niveau 1 salle 3). `test_le_jeu_ne_depend_pas_des_essais` empêche le retour en arrière.

### E13-4 : carte mémoire mesurée (US-012)

`tools/carte_oric.py` mesure tous les blocs sur l'assemblage réel du jeu et écrit `docs/CARTE.md`. `tests/test_carte.py` s'en sert : avant, il assemblait une copie de la liste des
bibliothèques avec des symboles factices, et prenait pour le bloc `NIVEAU` toute la place disponible, donc ne pouvait pas y voir un débordement.

### E14-1 : images dans la mémoire de la LOCI (US-013)

Avant, les images de la salle occupaient 4,5 Ko de RAM et chaque image de personnage était un fichier de la clé : 5 à 6 ouvertures de fichier par image du jeu. Désormais tout reste dans
la XRAM de la LOCI (64 Ko), lue par RW0 :

| XRAM | Contenu | Fichier |
|---|---|---|
| `$0000-$7F86` | personnages communs (tables 0, 1, 2, 4, 6) | `POP/0000.BIN` |
| `$8000-$81FF` | laissé à la LOCI : réglages de son menu | |
| `$8200-$9CFF` | décor de la salle | `POP/NNSS.BIN` |
| `$9D00-$B3FF` | adversaire du niveau | `POP/0001.BIN` à `0005.BIN` |
| `$B400-$BFFB` | passage des fichiers copiés en RAM (niveau) | `POP/NN00.BIN` |

- Chaque fichier commence par ses répertoires : largeur, hauteur et adresse des pixels à 4 x numéro d'image. Une image se trouve en une lecture (avant : recherche linéaire dans l'en-tête).
- `DIMCHAR` lit ce répertoire : l'antémémoire `DIMC` a disparu, et les 700 fichiers `POP/Cn`, `POP/Dn` avec elle (l'image retournée est faite pendant la copie).
- Les trois zones sont relues à chaque début de niveau. Le menu de la LOCI (bouton Action) sauve la RAM dans la XRAM, à partir de `$0000` : `x_intact` vérifie une marque à chaque image du jeu
  et relit tout si elle a disparu.
- La LOCI refuse une lecture dont la taille demandée dépasse la fin de la XRAM : `x_lire` la calcule selon l'adresse.
- Plus aucune image retirée du fichier d'une salle trop grosse (niveau 9, salle 5).
- Gain de temps sous Phosphoric : 4 à 6 % seulement, car l'émulateur ouvre les fichiers instantanément. Sur un vrai Oric, le coût des ouvertures évitées n'est pas connu.
- Tests : `tests/test_xram.py` (plan, marque, aucune ouverture de fichier pendant 60 images du jeu, XRAM recouverte puis relue).

### E14-2 : l'écran composé hors écran (US-015)

`src/compo.s` remplace `peel.s` (fonds sauvegardés) et `bandes.s` (redessin par bandes de 6 lignes), supprimés. Avant, chaque personnage était effacé, son fond sauvegardé, puis
redessiné, jusqu'à trois passages sur les mêmes octets, avec environ 250 cycles perdus par ligne.

- **Le décor seul est gardé en RAM** (192 lignes de 40 octets, en trois zones, tables `olo` et `ohi`) : c'est la place libérée par E14-1. Essuyages, images de fond et images
  définitives y sont dessinés, hors de l'écran, par les mêmes `decor.s` et `lay.s` : `vers_ombre` et `vers_ecran` changent leurs adresses de lignes.
- **Zones à refaire** : place d'avant et place actuelle de chaque personnage qui a changé, et décor changé qui les touche. Les zones qui se touchent sont réunies ; un personnage
  identique à l'image précédente, et dont rien n'approche, n'est pas redessiné. Le décor changé loin des personnages est recopié tel quel.
- **Dessin** : dans une zone, les lignes sont prises par tranches où les personnages présents sont les mêmes, et les personnages par groupes qui se touchent. Un personnage seul va du décor
  à l'écran en un passage ; dans un groupe, la ligne passe par un tampon de 40 octets. Chaque octet d'écran est écrit une fois, dans son état final : plus de clignotement par effacement.
- Les pixels sont lus directement dans la XRAM (RW0), à reculons pour une image retournée (pas de -1) : plus de copie de l'image en RAM. Seuls les modes ET et STA passent encore par `lay`.
- Les avant-plans sont redessinés seulement s'ils touchent ce qui vient d'être refait (`bd_filtre`).
- Si le décor change (herse, planche), ses avant-plans sont aussi dessinés dans le décor en RAM ; les flammes de torche, qui changent à chaque image, en sont dispensées.

Mesures sous Phosphoric (`tools/mesure_trames.py`, sans cadence, durée médiane d'une image en cycles ; le budget à 12 images par seconde est de 83 332) :

| Scène | 0.2.0 | E14-1 | E14-2 | dont logique d'origine |
|---|---|---|---|---|
| niveau 1, salle 3, course vers le garde | 121 046 | 115 946 | 77 000 | 38 700 |
| niveau 2, salle 4, combat | 173 187 | 167 318 | 103 817 | 41 681 |
| niveau 1, début, course | 91 226 | 86 114 | 59 088 | 29 931 |

À la cadence du jeu, sur 120 images (changements de salle compris) :

| Scène | Images affichées par seconde | Images de logique par seconde |
|---|---|---|
| niveau 1, salle 3 | 6,5 -> 10,2 | 9,7 -> 11,1 |
| niveau 2, salle 4 | 8,1 -> 9,2 | 9,4 -> 10,9 |
| niveau 1, début | 9,0 -> 10,7 | 10,4 -> 11,1 |

- **Contrôle** : 84 scènes sur les 14 niveaux, écran composé comparé à un redessin complet : 76 identiques aux flammes près. Les 8 autres diffèrent sur des pièces mobiles (herse, porte de sortie,
  planche), des bouts de flamme et un morceau de frise. Les mêmes scènes différaient déjà en 0.2.0 : le nouveau dessin n'en est pas la cause. L'origine n'est pas établie (US-019).
- Limites : 6 personnages au plus par image, les suivants sont ignorés ; l'ombre (mode XOR) reste dessinée en OU ; le combat dépasse encore le budget, donc des dessins sont sautés.
- Tests : `tests/test_compo.py`, et une scène du balayage par niveau dans `tests/test_start.py`.

### E14-3 : essais reproductibles (US-014)

- `tools/neo.py` est le seul endroit qui situe Neo6502POP (`POP_NEO`). Vérifié en lançant toute la suite avec un `HOME` vide et les emplacements donnés par les variables.
- `tests/outils.py` : `exiger("emulateur", "neo", "bin2tap")` saute un fichier d'essais en disant ce qui manque, au lieu d'échouer à l'import.
- `Emu.tourner(cycles, condition)` remplace les `time.sleep` des essais : l'attente se compte en cycles émulés, pas selon la vitesse de la machine.
- `requirements.txt` : pytest et Pillow. La clé est réécrite dès que le contenu d'un fichier change (`construire.ecrire`, E14-1).

### E15-1 : écran titre et menu (US-017, première partie)

Programme indépendant, comme `FIN.TAP` : il ne prend aucune place au jeu. `POP.TAP` lit `POP/MENU.BIN` (`src/titre.s`, en `$0600`), puis JOUER fait lire `POP/BOOT.BIN` par le même
chargeur, resté en `$0500` ; l'image reste à l'écran pendant ce temps.

- Image `assets/titre.png` dessinée par `tools/titre_image.py` (versionnée ; la police n'est pas nécessaire pour construire le jeu). Une couleur d'encre par ligne, en colonne 0 ; à côté de « PERSIA », elle change aussi dans des cases vides (`ENCRES`), pour que la lune et les minarets soient d'une seule couleur.
- Menu : JOUER, NIVEAU (1 à 14), MUSIQUE, COMMANDES, À PROPOS (depuis la 0.8.0). Flèches, puis ESPACE ou RETURN. Cinq lignes, une toutes les 9 lignes d'écran à partir de la 154.
- À propos (US-021) : version (lue dans `VERSION` à la fabrication), auteur du jeu d'origine, auteur du portage. ESPACE ou RETURN revient au menu.
- Le niveau choisi est laissé en `$02FA`, suivi de son complément à `$5A` : `main.s` ne le croit que si les deux octets s'accordent, et l'oublie aussitôt. Le fichier du niveau est
  alors relu sur la clé, par la voie du changement de niveau.
- Le prince court avec les images d'origine 7 à 14, déjà décalées au pixel près : 48 pixels en 8 images, contre 44,6 dans le jeu.
- Musique : air original de Neo6502POP, sur trois voies du PSG (mélodie, basse, percussion en bruit). Rythme donné par T1 du VIA, 100 fois par seconde. Vérifiée sur les registres, pas à l'oreille.
- Fichier du jeu absent : le titre l'annonce et recommence (le message du chargeur ne se lit qu'en mode texte). Une lecture qui échoue au milieu du fichier n'a pas de message lisible.
- Tests : `tests/test_titre.py`, `tests/test_boot.py`.

### E15-2 : règles de la partie et ligne d'état (US-016)

L'original tient ces règles dans sa boucle principale (`TOPCTRL` : `NextFrame`, `LoadNext1`, `RESTART`), que l'Oric remplace. Elles manquaient ; `src/regles.s` les reprend :

- niveau 6 : tomber de la salle 1 mène au niveau 7 ; niveau 12 : la salle 23 mène au niveau 13, sans l'annoncer ;
- le maximum de points de vie est gardé au niveau suivant ; après une mort, on repart avec celui du début du niveau (ou celui du passage de la première herse du niveau 3) ;
- 60 minutes pour finir, code d'origine (`tools/temps_oric.py` extrait `GETMINLEFT` et `KEEPTIME` de SPECIALK) : 725 images par « minute », soit 60,4 s à 12 images par seconde. Temps
  écoulé avant le niveau 13 : nouvelle partie. Le temps ne s'arrête pas quand le jeu ralentit moins de 12 images de logique par seconde : la « minute » s'allonge d'autant ;
- la porte d'entrée se referme (`entrance`), les épées sonnent (`addsfx`), les planches en chute sont dessinées (`addmobs`).

La traduction `m_sec = min // 60` de Neo6502POP vaut 5 et non 12 : en 64tass, `//` est le modulo. `temps_oric.py` la corrige ; Neo6502POP n'a pas été modifié.

**Ligne d'état** (lignes 192 à 198, sous l'image) : points de vie du prince à gauche, de l'adversaire à droite, message au milieu (niveau, minutes ou secondes restantes, « TAPEZ ESPACE »).
L'original les dessine sur l'image. Ici, ils ne coûtent ni redessin de décor ni place dans le compositeur ; elle n'est récrite que lorsqu'elle change.

**Place** : `tools/atteint_oric.py` parcourt le code d'origine depuis les appels de `src/`. Environ 5 Ko de GRAFIX, SUBS, TOPCTRL, GAMEBG et MISC ne sont jamais atteints (disque, musique, écrans
de l'Apple II). `regles.s` occupe 1,2 Ko de SUBS (`SUITE`) ; `tests/test_place.py` vérifie qu'aucun code atteint ne s'y trouve.

### E15-3 : écarts entre l'écran animé et le redessin complet (US-019)

`tools/rejeu_oric.py` relève les listes de dessin de chaque image dans l'émulateur et les redessine en Python, avec les images de l'Apple II puis avec celles de l'Oric. Sur 84 scènes :

- **Images manquantes** : le fichier d'une salle ne contenait que les images de son état de départ. Le tranchoir du niveau 3 n'avait qu'une position, des piques, des bulles et le trou des planches tombées
  n'étaient pas dessinés. `images_oric.py` parcourt maintenant tous les états que chaque case peut prendre. Le plus gros fichier passe à 6 806 octets, d'où `X_SALLE` en `$8200` et `X_GARDE` en `$9D00`.
- **Porte et herse** : la diffusion d'erreur rendait différemment un même motif selon l'image qui le porte. Ces 12 images sont réduites au seuil, octet par octet.
- Restent 3 scènes, (10, 8), (13, 1) et (14, 3) : l'écart y existe aussi avec les images d'origine, il vient donc du jeu lui-même (6 cellules de plus sur l'Oric dans la deuxième).

### E15-4 : composition et logique allégées (US-020), traînée des planches

Mesures en combat (niveau 2, salle 4), cinq images de suite : 102 000 à 109 000 cycles avant, 93 000 à 100 000 après ; budget 83 332. Images affichées par seconde sous Phosphoric :
garde 10,3 -> 10,9, combat 9,6 -> 10,2, départ du niveau 1 10,4 -> 10,8. La cible de 12 n'est donc pas atteinte.

- **Composition** (`compo.s`, `cp_passe`) : un personnage est réglé une fois par bande de lignes, et non plus à chaque ligne. Quand plusieurs se touchent, la bande passe de l'un à
  l'autre par `IMG_BUF` (9, 18 ou 31 lignes selon la largeur) ; une bande s'arrête aux lignes 113 et 156, où le décor en RAM change de zone.
- **Logique** (`src/vite.s`) : `CALCBLUE` lit une table, `RDBLOCK1` évite les appels pour une case de la salle, `FAST` ne lit que les cases dont un tampon de redessin est marqué.
  `src/copies.s` déroule les copies de personnages (`LOADKID` et les sept autres). `DETOURS` (`relocate_oric.py`) y mène depuis le code d'origine, dont ils occupent des parties jamais atteintes.
- `tests/test_vite.py` joue neuf scènes avec et sans ces remplacements : mêmes listes de dessin, mêmes personnages, mêmes tampons à chaque image.
- La boucle qui dessine les octets d'un personnage coûte environ 31 000 cycles par image de combat, à peu près 55 par octet : c'est désormais le premier poste.

**Traînée des planches**, introduite par E15-2 : une planche en chute laissait sa trace à l'écran. `DrawFF` pose quatre images, dont une de type 1 (`lay` sans sauvegarde) que l'Oric croyait définitive.
Elle est provisoire si l'image d'avant, de type 2, est au même endroit ; les bulles des fioles, de type 1 aussi, restent dans le décor. `ME` passe de 6 à 8 (garde, épées et planche ensemble).
`tests/test_chute.py` compare la planche au calcul en Python. La scène (3, 2) du balayage différait pour cette raison, et (13, 1) en partie : la liste de E15-3 l'avait omise. Restent 3 scènes sur 84.

### E15-5 : de la victoire à l'épilogue (US-017)

L'original déclare la victoire dans `PrepCut` : niveau 14, entrée dans la salle 5 (`YouWin`). Le jeu revenait alors au niveau 1. Maintenant :

- `YouWin` mène à `rn_fin` (`main.s`), par l'entrée +15 du bloc NIVEAU. Le jeu a recouvert le chargeur de `POP.TAP` : il en relit une copie en `$0500`, le fichier `POP/9900.BIN`
  (`src/boot.s` avec `FIN=1`), et y saute. Clé absente à ce moment : message « CLE USB? » et nouvel essai, comme pour une salle.
- Ce chargeur lit `POP/FINI.BIN` (`src/fin.s`, ancien `FIN.BIN`). Après l'étreinte, une invite s'affiche ; ESPACE ou RETURN fait relire `POP/MENU.BIN`, donc l'écran titre.
- `make boot` et `make run_oric` mettent ces fichiers sur la clé ; `make run_fin` joue toujours l'épilogue seul.
- La scène de la chambre et le texte d'épilogue de l'original ne sont pas repris ; l'épilogue n'a pas de musique.
- `tests/test_fin.py` joue toute la chaîne ; l'entrée dans la salle 5 y est forcée en mémoire, le niveau 14 n'est pas parcouru.

### E15-6 : scènes de la princesse (US-017)

L'original joue une scène dans la chambre de la princesse avant les niveaux 2, 4, 6, 8, 9 et 12, quand le temps est écoulé et à la victoire (`PLAYCUT`, module SUBS). Sur l'Oric, chacune est un
programme lu sur la clé, comme l'épilogue ; elles ne prennent au jeu que leur lancement.

- **Relevé** (`tools/scenes_oric.py`) : `PLAYCUT` d'origine est exécuté dans l'émulateur, sans dessin ; ses listes sont lues image par image, puis composées en Python avec les tables d'images
  d'origine (`IMG.CHTAB6.B` occupe la place du décor pendant les scènes). Flammes, étoiles et sable sont ajoutés à chaque image, avec un tirage au sort fixe.
- **Décor** : le fichier de la chambre n'est pas dans les sources publiées (il était lu sur la disquette). Il est refait à partir de deux dessins préparatoires de `04 Support/DRAZ/SS` : `PAC.ROOM2`
  (fenêtre, coussins) et `PAC.HG` (la chambre sans personnage). Rien ne prouve qu'il soit identique au pixel près à celui du jeu publié.
- **Fichiers** : `POP/SCSS.BIN` (10 à 17 Ko) et `POP/99SS.BIN` (le chargeur), SS = 10 x scène + état du sablier. L'original choisit le sablier selon le temps restant (cinq états) : un fichier par état.
  Ils sont gardés dans `build/scenes` tant que leurs sources ne changent pas.
- **Lecteur** (`src/scene.s`) : rectangles modifiés seulement, rythme donné par T1. ESPACE ou RETURN passe la scène.
- **Aller et retour** : le jeu laisse le niveau dans `CHOIX`, et les points de vie et le temps au bas de la pile (`SUITE_GARDER`) ; la scène fait relire `BOOT.BIN`, qui reprend là (`SUITE_RENDRE`).
  Temps écoulé : scène 6, puis écran titre. Victoire : scène 7, puis épilogue.
- **Durées** : celles de l'original quand le son est coupé ; là où il attend la fin d'un air (scènes 6 et 7), l'image reste 2,5 secondes. La vitesse vient de la variable SPEED d'origine, elle n'a pas été
  comparée à un Apple II.
- Non repris : la scène d'ouverture (scène 0, le vizir), que l'original joue avec les titres.
- Tests : `tests/test_scenes.py` (tables, choix de la scène, aller et retour, temps écoulé), `tests/test_fin.py` (victoire).

### E15-7 : scène d'ouverture et airs (US-017)

- **Airs** (`tools/musique_oric.py`) : composés pour ce portage, en hijaz sur ré, comme l'air du titre ; la musique d'origine n'est pas dans les sources publiées. Les numéros et les moments sont ceux de
  l'original (`cuesong`) : danger, épée, potions, adversaire vaincu, porte ouverte, escalier, ombre, Jaffar, mort.
- **Dans le jeu** (`src/musique.s`, `src/airs.s`, logés dans du code de GRAFIX jamais atteint) : voies B et C du PSG, une unité par image ; les bruitages gardent la voie A. **Différence avec l'original**, qui
  arrête le jeu pendant un air : ici l'air accompagne le jeu. `SongCue` reste levé jusqu'à la fin de l'air : Jaffar l'attend avant de se mettre en garde, et le bouton n'est accepté qu'après l'air de la mort.
  L'air de l'escalier est joué jusqu'au bout avant le niveau suivant.
- **Dans les scènes** : `mettre_en_musique` place chaque air là où l'original appelle `PlaySong`, et répète l'image s'il est plus long que l'attente prévue sans son. `scene.s` lit des écritures toutes prêtes
  dans le PSG, au centième de seconde.
- **Scène d'ouverture** (scène 0, `POP/SC90.BIN`, 27 secondes) : `IMG.CHTAB6.A` contient la princesse et le vizir. L'original la montre avec les titres ; ici elle précède le niveau 1 quand on choisit JOUER. Le tonnerre et les éclairs du sablier : voir E15-8.
- **MUSIQUE : NON** au menu vaut pour le titre, les scènes et le jeu (`MUET`, `$02FC`).
- Tests : `tests/test_musique.py` (chaque air, registre par registre), `tests/test_titre.py` (ouverture puis jeu).

### E15-8 : bruitages d'origine et textes de l'histoire (US-017)

- **Bruitages** (`src/son.s`, `tools/sons_oric.py`) : cette version remplace celle décrite plus haut (tons du PSG réglés une fois par image, 83 ms au moins, déclics de bruit). L'Apple II fait claquer
  son haut-parleur ; ici, la voie A n'a ni ton ni bruit, et son volume bascule entre 0 et 15 aux mêmes instants (à 3 % près, dont l'horloge de 1,023 MHz ramenée à 1 MHz). Hauteurs et durées de `SOUND.S`.
  Tous les sons demandés dans une image sont joués, du dernier au premier. Comme à l'original, le jeu attend pendant ce temps (1 à 20 ms, 110 ms pour les messages) ; la cadence le rattrape.
- Le départ d'un saut est muet, comme dans l'original : les pas s'entendent à l'élan de la course et à la réception.
- **Textes de l'histoire** (`tools/textes_image.py`, `assets/texte1.png` et `texte2.png`) : les écrans d'origine ne sont pas publiés ; ils sont redessinés d'après des captures du jeu sur Apple II, avec une autre
  police. JOUER au niveau 1 : `SC91` (texte 1), `SC90` (scène du vizir), `SC92` (texte 2), puis le jeu. Chaque texte reste 20 secondes, avec son air ; ESPACE ou RETURN mène tout de suite au jeu.
- Tests : `tests/test_sons.py` (rythme mesuré au cycle près, valeurs relues dans `SOUND.S`), `tests/test_titre.py` (histoire complète, ou passée).
- **Texte de la victoire** (`assets/texte3.png`, `SC93`) : entre les retrouvailles (`SC70`) et l'épilogue (`FINI`), blanc sur rouge, redessiné lui aussi d'après une capture. ESPACE ou RETURN passe à l'épilogue.
  Test : `tests/test_fin.py` (victoire, texte, épilogue, écran titre).
- **Tonnerre et éclairs** : quand le vizir fait apparaître le sablier, cinq éclairs blancs (`lightning` = 5 dans l'original) et un coup de tonnerre. Un éclair est un attribut « papier blanc » dans la première case de
  chaque ligne : 192 octets suffisent à blanchir l'écran. Le tonnerre est un bruit de la voie A qui roule environ 2 secondes ; son original n'est pas dans les sources, il est refait d'après la description d'un joueur. Il se tait avec
  « MUSIQUE : NON ».
- **Correctif 0.7.2** : le lecteur de `scene.s` lisait mal une attente sans écriture (silence de plus de 2,55 secondes) ; la suite de la musique était perdue, tonnerre compris, dans la scène du vizir et dans celle de la
  victoire. `test_musique_entiere_jouee_par_le_lecteur` exécute désormais la partition complète de huit écrans et compare chaque registre.

### E15-9 : carte LOCI absente (US-025, 0.8.1)

- Sans la carte, le chargeur sautait en `$03B0`, où il n'y a rien : plantage. `src/boot.s` cherche d'abord la marque d'identité de la LOCI, un « L » que son firmware met en `$0319` au démarrage. Sans ce « L » : message rouge
  « CARTE LOCI ABSENTE : ELLE EST REQUISE », puis arrêt. Aucun registre n'a été écrit.
- Sans la carte, le VIA se répète dans toute la page 3 et `$0319` donne l'octet haut du compteur T2, qui peut valoir « L » pendant 256 cycles. Il est donc lu 256 fois de suite.
- Ce contrôle est en `$0600`, dans la partie du chargeur exécutée une seule fois ; il n'est pas refait pendant le jeu.
- Tests : `tests/test_boot.py` (sans carte, avec la carte, compteur T2 qui passe par « L »). Essayé à la main sous Oricutron, qui n'émule pas la LOCI : le message s'affiche.
