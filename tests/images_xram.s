; Harnais : copie le fichier d'images d_images (jusqu'à d_fin) dans la XRAM, à la place des images de la salle (X_SALLE).
im_xram: lda #<X_SALLE
        sta MIA_ADDR0
        lda #>X_SALLE
        sta MIA_ADDR0+1
        lda #1
        sta MIA_STEP0
        lda #<d_images
        sta im_l+1
        lda #>d_images
        sta im_l+2
        ldx #0
        ldy #(d_fin - d_images + 255) / 256
im_l:   lda $FFFF,x
        sta MIA_RW0
        inx
        bne im_l
        inc im_l+2
        dey
        bne im_l
        rts
