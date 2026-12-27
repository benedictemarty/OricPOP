# Backlog

| US | Description | Priorité | Étape du plan | État |
|---|---|---|---|---|
| US-001 | Audit NMOS du code d'origine traduit | P1 | E1 | fait (4 instructions sur 12 270, toutes IIgs) |
| US-002 | Bibliothèque de dessin hires par tables | P1 | E2 | fait (17 200 cycles pour 9x41 octets, exact aux 6 décalages) |
| US-003 | Convertisseur d'images au format C, un fichier par salle | P1 | E3 | fait (336 salles, 1,9 Ko en moyenne, 4 Ko au plus) |
| US-004 | Rendu d'une salle fixe | P1 | E4 | fait (6 salles identiques à la référence) |
| US-005 | Chargement des images d'une salle par la LOCI | P1 | E5 | fait (4 salles chargées et rendues, 41 000 à 49 000 cycles) |
| US-006 | Boucle du jeu d'origine en NMOS, HAL Oric minimale | P1 | E6 | en cours : E6.1 (SURE d'origine), E6.2 (personnages), E6.3 (page zéro), E6.4a (SETINITIALS), E6.4b (carte, début de niveau), E6.4c-1 (décor), E6.4c-2 (prince dessiné), E6.4c-3 (fond sauvegardé, essuyages, mémoire), E6.4d (boucle d'images), E7-1 (clavier, commandes), E7-2 (mesure, scène immobile, cadence), E7-3 (changement de salle) faits |
| US-007 | Clavier et marche du prince | P1 | E7 | fait (E7-1 : `src/clavier.s`, `src/entree.s`, `tests/test_clavier.py`) |
| US-008 | Mort du prince et sorties d'origine (`RESTART`, `START`, `GOATTRACT`, `YouLose`, `YouWin`) : retour à la boucle de l'Oric, plus d'écriture en `$C0xx` | P1 | E13 | fait |
| US-009 | Erreurs de la LOCI : retenue testée après chaque lecture (`frame.s`, `main.s`), nouvel essai, message à l'écran, y compris dans `boot.s` | P1 | E13 | fait (images de personnages : relues à l'image suivante, sans message) |
| US-010 | Sauvegarde : dépôt distant privé, étiquettes de version ; droits à clarifier avant toute publication | P1 | E13 | fait (dépôt GitHub privé, étiquette `v0.1.0`) ; droits toujours à clarifier avant toute publication |
| US-011 | Sortir le jeu des tests : `src/main.s` (boucle, début de niveau) et `tools/construire.py`, utilisés par les tests | P1 | E13 | fait (binaire identique à l'octet près) |
| US-012 | Documents à jour : README, sprints, version ; carte mémoire actuelle séparée de l'historique de `MOTEUR.md` | P1 | E13 | à faire |
| US-013 | Mémoire : code inutilisé retiré (`charger_salle` et listes `.LST` : fait avec US-009), carte définie à un seul endroit, taille réelle du bloc `NIVEAU` dans `test_carte.py`, modules à la demande | P2 | E14 | à faire |
| US-014 | Tests reproductibles : `POP_NEO` respecté partout, dépendances listées, `test_boot`, `test_fin` et `test_carte` sautés sans les outils, moins de `time.sleep`, images de la clé régénérées quand le convertisseur change | P2 | E14 | à faire |
| US-015 | Fluidité avec un garde (environ 6 images affichées par seconde) : cache d'images en RAM ; dépend de US-013 | P2 | E14 | à faire |
| US-016 | Fidélité des niveaux : sorties des niveaux 6 (chute) et 12 (salle 23), force maximale gardée au niveau suivant et après la mort, limite de temps | P2 | E15 | à faire |
| US-017 | Jeu complet : écran titre, messages (« Press button to continue »), musique, passage du niveau 14 à `FIN.TAP` | P3 | E15 | à faire |
| US-018 | Essai sur un Oric réel avec LOCI | P3 | E15 | à faire (matériel non disponible) |

Sprint de stabilisation (E13) : US-008 à US-012, sans nouvelle fonction de jeu avant la fin du sprint.
