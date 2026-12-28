# Backlog

| US | Description | Priorité | Étape du plan | État |
|---|---|---|---|---|
| US-001 | Audit NMOS du code d'origine traduit | P1 | E1 | fait (4 instructions sur 12 270, toutes IIgs) |
| US-002 | Bibliothèque de dessin hires par tables | P1 | E2 | fait (17 200 cycles pour 9x41 octets, exact aux 6 décalages) |
| US-003 | Convertisseur d'images au format C, un fichier par salle | P1 | E3 | fait (336 salles, 1,9 Ko en moyenne, 4 Ko au plus) |
| US-004 | Rendu d'une salle fixe | P1 | E4 | fait (6 salles identiques à la référence) |
| US-005 | Chargement des images d'une salle par la LOCI | P1 | E5 | fait (4 salles chargées et rendues, 41 000 à 49 000 cycles) |
| US-006 | Boucle du jeu d'origine en NMOS, HAL Oric minimale | P1 | E6 | fait (E6.1 à E6.4d ; suites E7 à E12 : salles, garde, combat, niveaux, sons, démarrage, fin ; détail dans `docs/MOTEUR.md`) |
| US-007 | Clavier et marche du prince | P1 | E7 | fait (E7-1 : `src/clavier.s`, `src/entree.s`, `tests/test_clavier.py`) |
| US-008 | Mort du prince et sorties d'origine (`RESTART`, `START`, `GOATTRACT`, `YouLose`, `YouWin`) : retour à la boucle de l'Oric, plus d'écriture en `$C0xx` | P1 | E13 | fait |
| US-009 | Erreurs de la LOCI : retenue testée après chaque lecture (`frame.s`, `main.s`), nouvel essai, message à l'écran, y compris dans `boot.s` | P1 | E13 | fait (images de personnages : relues à l'image suivante, sans message) |
| US-010 | Sauvegarde : dépôt distant privé, étiquettes de version ; droits à clarifier avant toute publication | P1 | E13 | fait (dépôt GitHub privé, étiquette `v0.1.0` ; rendu public le 29 décembre 2026 à la demande de bmarty) ; droits toujours à clarifier avant toute publication |
| US-011 | Sortir le jeu des tests : `src/main.s` (boucle, début de niveau) et `tools/construire.py`, utilisés par les tests | P1 | E13 | fait (binaire identique à l'octet près) |
| US-012 | Documents à jour : README, sprints, version ; carte mémoire actuelle séparée de l'historique de `MOTEUR.md` | P1 | E13 | fait (version 0.2.0, `docs/CARTE.md` générée) |
| US-013 | Mémoire : code inutilisé retiré, adresses définies à un seul endroit, images du jeu dans la XRAM de la LOCI | P2 | E14 | fait (4,5 Ko libérés, réemployés par US-015 ; modules à la demande reportés à US-017) |
| US-014 | Tests reproductibles : `POP_NEO` respecté partout, dépendances listées, `test_boot`, `test_fin` et `test_carte` sautés sans les outils, moins de `time.sleep`, images de la clé régénérées quand le convertisseur change | P2 | E14 | fait (vérifié avec un autre `HOME`, puis sans les outils) |
| US-015 | Fluidité avec un garde (6,5 images affichées par seconde en 0.2.0) : décor en RAM, écran composé hors écran | P2 | E14 | fait (10,2 images par seconde avec un garde, 9,2 en combat) |
| US-016 | Fidélité des niveaux : sorties des niveaux 6 (chute) et 12 (salle 23), force maximale gardée au niveau suivant et après la mort, limite de temps | P2 | E15 | fait (`src/regles.s`, avec la ligne d’état : points de vie, niveau, temps) |
| US-017 | Jeu complet : écran titre et menu (fait, programme séparé `POP/MENU.BIN`), messages (faits, ligne d’état), victoire du niveau 14 suivie de l’épilogue (faite, `POP/FINI.BIN`) ; scènes de la princesse (faites, `src/scene.s`) ; scène d’ouverture et airs du jeu (faits, `src/musique.s`), bruitages d’origine et textes de l’histoire (faits) ; reste l’écoute par une personne | P3 | E15 | en partie fait |
| US-018 | Essai sur un Oric réel avec LOCI | P3 | E15 | à faire (matériel non disponible) |
| US-019 | Écrans incrémentaux : trouver pourquoi 8 scènes sur 84 diffèrent d'un redessin complet sur des pièces mobiles (déjà le cas en 0.2.0) ; comparer au jeu d'origine | P2 | E15 | fait (images manquantes ajoutées, porte et herse corrigées ; 3 scènes diffèrent aussi avec les images d’origine) |
| US-020 | Logique d'origine : 30 000 à 42 000 cycles par image, désormais le premier coût avec un garde ; alléger `CTRLSUBS` (lecture des blocs), `CALCBLUE`, `getobjid1` | P2 | E15 | fait (`src/vite.s`, `src/copies.s`, composition par bandes : 9 % de cycles en moins en combat ; 10,2 images affichées par seconde, cible de 12 non atteinte) |
| US-021 | Page « à propos » au menu de l’écran titre : version, auteurs du jeu et du portage | P3 | E15 | fait (`src/titre.s`, `tests/test_titre.py`) |
| US-022 | Deux jaquettes à imprimer, distinctes : Neo6502, et Oric-1 et Atmos avec LOCI | P3 | E15 | fait (`tools/jaquettes.py`, `docs/jaquettes/`) ; illustrations remplaçables |
| US-023 | Paquets pour le dépôt public prophet.3617.fr : Neo6502POP et OricPOP, catégorie en développement | P3 | E15 | fait (en ligne le 28 décembre 2026, fichiers servis identiques ; `prophet/construire.py`, `prophet/publier.sh`) |
| US-024 | Bouton « Jouer » d'OricPOP sur prophet.3617.fr : le lecteur web monte l'archive du paquet comme clé USB de la LOCI | P3 | E15 | fait (en ligne et essayé le 28 décembre 2026 ; `prophet/lecteur-usb.js`, `tests/test_prophet.py`) |
| US-025 | Carte LOCI absente : le chargeur le détecte, affiche un message et s'arrête, au lieu de planter | P2 | E15 | fait (`src/boot.s`, `tests/test_boot.py` ; essayé aussi sous Oricutron) |

Sprints : 1 (US-001 à US-003), 2 (US-004 à US-007, puis E8 à E12), 3 (stabilisation, US-008 à US-012), 4 (mémoire, essais, fluidité, US-013 à US-015), 5 (jeu complet et vitesse, US-016, US-019, US-020 et une partie de US-017) : terminés. Reste dans E15 : la fin de US-017 et US-018.
