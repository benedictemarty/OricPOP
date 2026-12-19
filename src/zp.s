; Page zéro commune des routines de dessin du prototype Oric.
D_SRC   = $F0               ; 2 octets : pixels de l'image
D_DST   = $F2               ; 2 octets : adresse écran du coin haut gauche
D_LARG  = $F4               ; largeur en octets (utile : celle qui reste à l'écran pour decor.s)
D_HAUT  = $F5               ; hauteur en lignes
D_RET   = $F6               ; dessin.s : partie basse de l'octet précédent
D_PAS   = $F7               ; decor.s : octets par ligne de l'image (pas dans la source)
D_LST   = $F8               ; decor.s : 2 octets, entrée courante de la liste
D_IMG   = $FA               ; decor.s : 2 octets, fichier d'images de la salle
D_DAT   = $FC               ; decor.s : 2 octets, début des pixels dans ce fichier
D_N     = $FE               ; decor.s : entrées restantes
D_T     = $FF               ; decor.s : temporaire
ECRAN   = $A000
LIGNE   = 40                ; octets par ligne de l'écran hires
