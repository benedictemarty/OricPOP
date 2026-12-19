# Bibliothèque de dessin hires (US-002)

`src/dessin.s` dessine une image de pixels bruts dans l'écran hires de l'Oric (240×200, 40 octets par
ligne, 6 pixels par octet) avec un décalage horizontal de 0 à 5 pixels, **par tables** comme l'Apple II
d'origine : une seule image en mémoire, au lieu de six copies décalées.

## Interface
| Zone | Rôle |
|---|---|
| `D_SRC` ($F0) | adresse des pixels de l'image (`D_LARG` octets par ligne, bit 5 = pixel de gauche) |
| `D_DST` ($F2) | adresse écran de l'octet en haut à gauche |
| `D_LARG` ($F4), `D_HAUT` ($F5) | largeur en octets, hauteur en lignes |
| A | décalage, 0 à 5 |

`jsr dessiner` : OU avec l'écran, bit 6 conservé, `D_LARG + 1` octets d'écran écrits par ligne.
Le code modifie ses propres opérandes de table : il doit résider en RAM.

## Coûts
- Mémoire : le code (~120 octets) et 3 Ko de tables alignées sur une page (6 décalages × 2 pages).
- Temps (Phosphoric, image du prince 9×41 octets) : **≈ 17 200 cycles**, indépendants du décalage à
  13 cycles près (Neo6502 : 16 730 pour la même taille). Proportionnel au nombre d'octets de l'image.

## Tests (`tests/test_dessin.py`, sous Phosphoric)
Image aléatoire dessinée aux six décalages, comparée pixel par pixel à un calcul Python, pour quatre
tailles (dont 1×1) ; coût constant et borné ; proportionnalité à la taille ; aucun débordement.

## Limites connues (suite du plan)
OU seul : les modes masque, STA et XOR de l'original viennent avec le moteur (E6). Pas de découpage aux
bords de l'écran : l'appelant doit rester dans la zone.
