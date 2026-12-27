; Essais seulement (E5, hal.s) : `charger_salle` : A = niveau (1 à 14), X = salle (1 à 24).
;   Lit POP/NNSS.BIN (images) dans la XRAM et POP/NNSS.LST (liste de dessin) dans BUF_LST ; place D_LST sur ce tampon.
;   Carry = 1 en cas d'erreur (A = errno). Le jeu ne lit plus de liste : ce code n'est pas dans ses bibliothèques.
; À inclure après loci.s.
BUF_LST      = $3400        ; 1 Ko : liste de dessin (4 x 182 + 1 octets au plus)

charger_salle:
        jsr nom_salle
        lda #>X_SALLE
        jsr x_lire
        bcs l_fin
        ldx #2              ; extension LST
-       lda ext_lst,x
        sta l_nom+12,x
        dex
        bpl -
        lda #>X_TMP
        jsr x_lire
        bcs l_fin
        lda #<BUF_LST
        sta L_PTR
        sta D_LST
        lda #>BUF_LST
        sta L_PTR+1
        sta D_LST+1
        jsr x_ram
        clc
l_fin:  rts
ext_lst: .text "LST"
