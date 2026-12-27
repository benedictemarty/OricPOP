; Page zéro commune des routines du prototype Oric (à inclure UNE fois, avant les bibliothèques).
D_SRC   = $F0               ; 2 octets : pixels de l'image (decor.s : adresse dans la XRAM)
D_DST   = $F2               ; 2 octets : adresse écran du coin haut gauche
D_LARG  = $F4               ; largeur en octets (utile : celle qui reste à l'écran pour decor.s)
D_HAUT  = $F5               ; hauteur en lignes
D_RET   = $F6               ; dessin.s : partie basse de l'octet précédent
D_PAS   = $F7               ; decor.s : octets par ligne de l'image (pas dans la source)
D_LIG   = $FA               ; decor.s : ligne de l'écran
D_COL   = $FB               ; decor.s : colonne
D_LST   = $F8               ; decor.s : 2 octets, entrée courante de la liste
D_N     = $FE               ; decor.s : entrées restantes
D_T     = $FF               ; decor.s : temporaire
ECRAN   = $A000
LIGNE   = 40                ; octets par ligne de l'écran hires
L_PTR   = $E0               ; loci.s : 2 octets, destination de la copie

; lay.s (E6.2) : paramètres et variables. Provisoire : l'attribution définitive de la page zéro est E6.3.
LY_IMG  = $C0               ; 2 octets : pixels de l'image, LY_LARG octets par ligne, lignes de haut en bas
LY_LARG = $C2
LY_HAUT = $C3
LY_X    = $C4               ; XCO : colonne écran (octets) du bord gauche ; avec miroir : du bord droit
LY_Y    = $C5               ; YCO : ligne du BAS de l'image
LY_SH   = $C6               ; décalage en pixels Oric, 0 à 5
LY_OP   = $C7               ; mode (0 ET, 1 OU, 2 STA, 4 MASQUE) ; bit 7 : image retournée
LY_CL   = $C8               ; découpe : colonnes [CL, CR) et lignes [CU, CD) de l'écran
LY_CR   = $C9
LY_CU   = $CA
LY_CD   = $CB
LY_XB   = $CC               ; privés
LY_K0   = $CD
LY_K1   = $CE
LY_ROW  = $CF               ; 2 octets
LY_DST  = $D1               ; 2 octets
LY_N    = $D3
LY_RET  = $D4
LY_K    = $D5
LY_D    = $D6
LY_V    = $D7
LY_AREA = $D8
LY_AF   = $D9
LY_AL   = $DA
LY_YT   = $DB               ; 2 octets
LY_R0   = $DD
LY_SRC  = $DE               ; 2 octets : source de la ligne (image ou tampon retourné)
LY_AS   = $E8               ; mode sensible à la zone couverte
LY_KB   = $E9               ; fin exclue de la boucle rapide
LY_T    = $EA
LY_STAF = $EB               ; mode STA dans la boucle rapide


; compo.s (composition des personnages) : mêmes octets que lay.s, jamais en même temps
C_S     = $C0               ; 2 octets : ligne lue (décor en RAM, ou tampon)
C_D     = $C2               ; 2 octets : ligne écrite (écran, ou tampon)
C_FL    = $C4               ; fin des lignes à faire
C_RET   = $C8               ; partie basse de l'octet précédent
C_V     = $C9
C_A     = $CA               ; première colonne du personnage
C_FIN   = $CB               ; fin de ses octets entiers
C_B     = $CC               ; fin du personnage
C_ZA    = $CD               ; colonnes de la zone
C_ZB    = $CE
C_LIG   = $CF               ; ligne
