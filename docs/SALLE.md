# Rendu d'une salle fixe (US-004, étape E4)

`src/decor.s` (`jsr salle`) pose à l'écran toutes les images de décor d'une salle, d'après la **liste de
dessin de SURE** (bg puis fore) et le **fichier d'images de la salle** (voir `docs/IMAGES.md`).
`tools/salle_oric.py` fabrique cette liste et calcule la référence en Python.

## Interface
`D_LST` → liste, `D_IMG` → fichier d'images. Liste : un octet n, puis n entrées de 4 octets (décalage de
l'en-tête de l'image dans le fichier, colonne, ligne du bas YCO de 1 à 191, mode). Modes : 0 ET, 1 OU,
2 STA, 4 MASQUE (ET avec le complément des pixels). Comme l'original : coupure en haut, et à droite au bord.
Le mode est patché dans la boucle (+2 cycles par octet pour un seul code) : le code est en RAM.

## Résultats
- Écran lu dans Phosphoric **identique octet pour octet** à la référence Python pour 6 salles (niveaux 1,
  4, 6 et 12, donjon et palais).
- Coût : 380 000 cycles pour le niveau 1 salle 1, 436 000 pour le niveau 4 salle 5, effacement de l'écran
  compris (104 000). Un redessin complet vaut donc 4 à 5 images à 12 images par seconde : le jeu ne
  redessine que ce qui change, comme l'original.
- Comparaison visuelle : `docs/salles-oric.png` (à gauche le rendu d'origine, à droite l'Oric, niveau 1
  salle 1 en haut, niveau 4 salle 5 en bas). Briques, ombres tramées, torches, arches, frise et colonnes
  du palais restent lisibles ; les trames des ombres gardent leur aspect. Les coutures de trame entre
  images voisines sont discrètes.

## Non traité
Les bulles des fioles (liste « mid », décalage de 0 à 6 pixels), les personnages, les couleurs (hires
mono : le noir et blanc de l'étude).
