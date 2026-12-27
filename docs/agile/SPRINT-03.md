# Sprint 3 : stabilisation (E13, 27 décembre 2026)

Objectif : corriger les défauts relevés par la revue du projet, sans nouvelle fonction de jeu.

| US | Livrable | Essais |
|---|---|---|
| US-008 (fait) | mort et sorties d'origine ramenées à la boucle de l'Oric, plus d'écriture en `$C0xx` | `test_start.py` : mort, fins de partie, commutateurs |
| US-009 (fait) | lecture ratée : message et nouvel essai, dans le jeu et le chargeur | `test_start.py`, `test_boot.py` : fichier retiré puis remis |
| US-010 (fait) | dépôt distant privé, étiquettes de version | – |
| US-011 (fait) | `src/main.s`, `tools/construire.py` | binaire identique ; `test_project.py` : aucune dépendance vers `tests/` |
| US-012 (fait) | README, fiches de sprint, `docs/CARTE.md` générée, version 0.2.0 | `test_carte.py`, `test_project.py` |

Bilan : 208 essais. Reste connu : quelques centaines d'octets libres, dispersés (US-013) ; environ 6 images affichées par seconde avec un garde (US-015).
