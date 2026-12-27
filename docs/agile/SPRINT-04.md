# Sprint 4 : mémoire, essais, fluidité (E14, 27 décembre 2026)

Objectif : libérer de la mémoire, rendre les essais reproductibles et afficher plus d'images par seconde avec un garde.

| US | Livrable | Essais |
|---|---|---|
| US-013 (fait) | images du jeu dans la XRAM de la LOCI : 4,5 Ko de RAM libérés, aucun fichier ouvert pendant une image ; adresses définies dans `relocate_oric.py` seulement | `test_xram.py`, `test_carte.py` |
| US-015 (fait) | écran composé hors écran (`src/compo.s`) : 35 à 40 % de cycles en moins par image ; 10,2 images affichées par seconde avec un garde au lieu de 6,5 | `test_compo.py`, `test_start.py` (une scène par niveau) |
| US-014 (fait) | `POP_NEO` respecté partout, outils absents signalés, attentes en cycles émulés, `requirements.txt` | suite complète avec un autre `HOME`, puis sans Neo6502POP ni émulateur |

Bilan : 228 essais. La mémoire libérée par US-013 sert au décor en RAM de US-015 : il reste 1,2 Ko, en petits morceaux.

Reste connu :

- Le combat (niveau 2) dépasse encore le budget de 83 332 cycles : 9,2 images affichées par seconde.
- Les modules à la demande, prévus dans US-013, n'ont pas été faits : ils seront nécessaires pour US-017.
- 8 scènes sur 84 diffèrent d'un redessin complet sur des pièces mobiles, comme en 0.2.0 (US-019).
- Rien n'a été essayé sur un Oric réel.
