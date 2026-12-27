; Essais seulement (E5, hal.s) : `charger_salle` : A = niveau (1 à 14), X = salle (1 à 24).
;   Lit POP/NNSS.BIN (images) dans BUF_IMG et POP/NNSS.LST (liste de dessin) dans BUF_LST, et place D_IMG et D_LST sur ces
;   tampons. Carry = 1 en cas d'erreur (A = errno). Le jeu ne lit plus de liste : ce code n'est pas dans ses bibliothèques.
; À inclure après loci.s.
BUF_IMG      = $2000        ; 5 Ko : $2000 à $33FF
BUF_LST      = $3400        ; 1 Ko : liste de dessin (4 x 182 + 1 octets au plus)

charger_salle:
        jsr nom_salle
        lda #<BUF_IMG
        sta L_PTR
        lda #>BUF_IMG
        sta L_PTR+1
        jsr charger
        bcs l_fin
        ldx #2              ; extension LST
-       lda ext_lst,x
        sta l_nom+12,x
        dex
        bpl -
        lda #<BUF_LST
        sta L_PTR
        lda #>BUF_LST
        sta L_PTR+1
        jsr charger
        bcs l_fin
        lda #<BUF_IMG
        sta D_IMG
        lda #>BUF_IMG
        sta D_IMG+1
        lda #<BUF_LST
        sta D_LST
        lda #>BUF_LST
        sta D_LST+1
        clc
l_fin:  rts
ext_lst: .text "LST"
