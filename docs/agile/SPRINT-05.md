# Sprint 5 : jeu complet et vitesse (E15, 27 décembre 2026)

Objectif : un écran titre avec menu, les règles qui manquaient, des écrans fidèles, une logique plus légère.

| US | Livrable | Essais |
|---|---|---|
| US-017 (en partie) | écran titre et menu, programme séparé `POP/MENU.BIN` : niveau, musique, commandes | `test_titre.py`, `test_boot.py` |
| US-016 (fait) | sorties des niveaux 6 et 12, points de vie gardés, 60 minutes, porte d'entrée, ligne d'état | `test_regles.py`, `test_place.py` |
| US-019 (fait) | images de tous les états des cases, porte et herse sans trace, planche en chute sans traînée | `test_rejeu.py`, `test_chute.py` |
| US-020 (fait) | composition par bandes, routines d'origine remplacées par des versions rapides | `test_vite.py`, `test_compo.py` |

Bilan : 271 essais. Images affichées par seconde : 10,9 avec un garde, 10,2 en combat, 10,8 au départ du niveau 1 (10,2, 9,2 et 10,7 en 0.3.0).

Reste connu :

- Le combat dépasse encore le budget : 93 000 à 100 000 cycles par image pour 83 332.
- 3 scènes sur 84 diffèrent d'un redessin complet ; l'écart existe aussi avec les images de l'Apple II.
- Musiques du jeu, scènes de la princesse, passage du niveau 14 à `FIN.TAP` : à faire (US-017).
- Aucune partie jouée du début à la fin, sons vérifiés sur les registres seulement, rien essayé sur un Oric réel (US-018).
