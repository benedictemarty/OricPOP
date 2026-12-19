; E7 : de la matrice du clavier aux entrées du jeu d'origine (POP_kbdX, POP_kbdY, POP_BTN0), comme `read_input` du
; portage Neo6502 : flèche gauche -1 / droite +1 en X, haut -1 / bas +1 en Y, ESPACE = bouton ($80).
; Emplacements dans la matrice (colonne PSG, ligne VIA) : ceux de la table des touches de la ROM Atmos
; (ROM $FF78 : octet [colonne][ligne] = 8 gauche, 9 droite, 10 bas, 11 haut, 32 espace), vérifiés par tests/test_clavier.py.
; Nécessite src/clavier.s et les symboles d'origine POP_kbdX, POP_kbdY, POP_BTN0.
KB_COL_GAUCHE = 5
KB_COL_DROITE = 7
KB_COL_BAS    = 6
KB_COL_HAUT   = 3
KB_COL_ESPACE = 0
KB_BIT_FLECHE = $10         ; flèches : ligne 4 ; espace : ligne 4 aussi (colonne 0)

oric_input:
        jsr kb_scan
oric_input_map:             ; sans balayage : la matrice `kb_mat` est déjà à jour
        lda #0
        sta POP_kbdX
        sta POP_kbdY
        sta POP_BTN0
        lda kb_mat+KB_COL_GAUCHE
        and #KB_BIT_FLECHE
        beq oi_d
        dec POP_kbdX
oi_d:   lda kb_mat+KB_COL_DROITE
        and #KB_BIT_FLECHE
        beq oi_h
        inc POP_kbdX
oi_h:   lda kb_mat+KB_COL_HAUT
        and #KB_BIT_FLECHE
        beq oi_b
        dec POP_kbdY
oi_b:   lda kb_mat+KB_COL_BAS
        and #KB_BIT_FLECHE
        beq oi_e
        inc POP_kbdY
oi_e:   lda kb_mat+KB_COL_ESPACE
        and #KB_BIT_FLECHE
        beq oi_f
        lda #$80
        sta POP_BTN0
oi_f:   rts
