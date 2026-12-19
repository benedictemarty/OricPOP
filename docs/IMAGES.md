# Convertisseur d'images, format C (US-003)

`tools/images_oric.py` produit, pour chacune des 336 salles (14 niveaux × 24), un fichier `NNSS.BIN` qui
contient seulement les images de décor que SURE dessine dans cette salle (listes bg, mid et fore du rendu
de référence de Neo6502POP).

## Format C du prototype (variante de l'étude)
L'étude avait retenu 240×200. Ici l'écran garde les **192 lignes de l'original sans rééchantillonnage
vertical**, et **un octet Apple (7 pixels) devient un octet Oric (6 pixels)**. Raisons :
- une image placée à l'octet X de l'Apple se place à l'octet X de l'Oric : le code d'origine garde ses
  coordonnées horizontales ;
- les hauteurs restent entières : pas de couture entre blocs superposés, que le facteur 25/24 de
  240×200 aurait imposée (hauteurs de 65,6 lignes à arrondir selon la position) ;
- un bloc de décor de 4 octets reste de 4 octets, aligné ;
- coût : l'image est environ 4 % plus large qu'un écran 4:3 ne l'exige, et il y a 4 lignes libres en bas.

Réduction 7 → 6 pixels par moyenne d'aire, puis **seuil** (personnages) ou **diffusion d'erreur** (décors :
leurs ombres sont des trames de points qu'un seuil effacerait). Les décors utilisent la diffusion.

## Fichier d'une salle
Un octet n (nombre d'images), n entrées de 6 octets (table 0/1, index, largeur, hauteur, décalage 16 bits),
puis les pixels : largeur × hauteur octets par image, bit 5 à gauche, bit 6 à 1, lignes de haut en bas.
`lire_fichier` relit le format.

## Résultats
336 salles : **1 882 octets en moyenne, de 265 à 4 083** (contre 48 Ko d'images par niveau en tables
entières) : toute salle tient dans les 5 à 6 Ko libres. Les 4 tables de décor (donjon et palais) sont
vérifiées image par image : aucune image n'est effacée et la quantité de pixels allumés est conservée
à 15 % près.

## Hors de ce livrable
- Les **personnages** (prince, gardes, épée) : leurs images dépendent de la pose, pas de la salle ; elles
  viennent avec le moteur (E6) par la même réduction au seuil.
- Les **masques** (`fastmask`) et les modes de dessin (STA, ET, OU, OU exclusif) : étape E6.
- Les coutures de trame entre images de décor voisines, car chaque image est tramée seule : à juger sur
  le rendu de la salle (E4).
