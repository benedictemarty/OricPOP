# Plan du prototype Oric

Objectif du prototype : **une salle du niveau 1 jouable** sous Phosphoric (décor, prince qui marche, clavier), avec le code d'origine du jeu. Rien d'autre (pas de combat, de son ni d'écran titre) avant d'avoir atteint cet objectif.

Références : projet frère `~/Projets/Neo6502POP` (étude `docs/ETUDE-ORIC.md`, outils `oric/`, `tools/`). Ce projet ne copie pas le code d'origine, sauf sept courtes routines d'entrée (`src/input_orig.s`, générées) : il le lit depuis le sous-module de `Neo6502POP` (variable `POP_NEO`, défaut `~/Projets/Neo6502POP`).

## Contraintes de départ (mesurées dans l'étude)
- RAM utile avec l'overlay : 56 Ko, dont 8 Ko d'écran hires ; code d'origine 34,5 Ko ; il reste 5 à 6 Ko pour tout le reste, d'où le chargement des images par salle.
- Budget : 83 000 cycles par image (12 images par seconde). Logique du jeu d'origine : 25 000 à 39 000 cycles ; dessin format C : 21 000 à 42 000 (course), 34 000 à 68 000 (combat). En combat, une seule passe de dessin par élément.
- L'Oric a un 6502 NMOS : aucune instruction 65C02.
- Pas de latence de lecture de la LOCI sous Phosphoric ; aucune mesure sur matériel (bmarty n'en possède pas).

## Étapes (chacune avec ses tests, sous Phosphoric quand c'est utile)
| Étape | Résultat attendu | Test d'acceptation |
|---|---|---|
| E1 | Audit NMOS du code d'origine traduit : liste des instructions 65C02 à remplacer, par module | script d'audit ; test : le rapport est exact sur un module de référence |
| E2 | Bibliothèque de dessin hires (tables de décalage, OU) et format d'image Oric | image exacte à l'écran de Phosphoric, cycles dans les bornes mesurées par l'étude |
| E3 | Convertisseur d'images au format C (personnages au seuil, décors par diffusion d'erreur), un fichier d'images par salle avec index | tailles, absence d'image effacée, relecture exacte |
| E4 | Rendu d'une salle fixe (niveau 1, salle 1) | écran de Phosphoric identique à une référence calculée en Python |
| E5 | Chargement par la LOCI des images de la salle (ouverture, lecture XRAM, copie) | contenu en RAM identique au fichier ; erreurs gérées |
| E6 | Code d'origine assemblé en NMOS avec la HAL Oric minimale, prince immobile | la boucle de jeu tourne N images, le prince est dessiné et immobile |
| E7 | Clavier et marche du prince dans la salle | scénario de touches rejoué dans Phosphoric, position attendue |

Après E7 seulement : changement de salle, garde et combat, son AY, écran titre.

**E1 à E7 sont faites, l'objectif du prototype est atteint.** Suite :

| Étape | Contenu | État |
|---|---|---|
| E8, E9 | dessin par bandes, garde, optimisations, cadence de 12 images par seconde | fait |
| E10 | combat, changement de niveau, sons | fait |
| E11, E12 | démarrage depuis `POP.TAP`, programme de fin | fait |
| E13 | stabilisation (US-008 à US-012) | fait |
| E14 | mémoire, essais reproductibles, fluidité (US-013 à US-015) | fait |
| E15 | fidélité des niveaux, jeu complet, matériel réel (US-016 à US-020) | en partie fait : restent les musiques du jeu, les scènes, le passage à la fin (US-017) et le matériel réel (US-018) |

## Risques
- Budget de cycles en combat (une passe obligatoire) ; son et écarts NMOS non comptés.
- Réduction des images : qualité à valider à l'œil (jauges, flammes, texte non évalués).
- Dépendance de Phosphoric (version 2.31.x) ; les extensions `$A7` et `$A8` sont expérimentales, on ne s'en sert pas.
