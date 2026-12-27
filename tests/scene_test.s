; Harnais de scène : dessine la salle (liste LISTE, images IMAGES) puis N personnages décrits par des blocs de
; 12 octets (ordre de LY_IMG à LY_CD) à partir de PARAMS ($4000 : octet N, puis les blocs).
        .cpu "6502"
        .include "../src/zp.s"
PARAMS  = $4000

        * = $0500
debut:  sei
        cld
        ldx #$FF
        txs
        lda #<ECRAN
        sta D_DST
        lda #>ECRAN
        sta D_DST+1
        ldx #$20
        ldy #0
-       lda #$40
        sta (D_DST),y
        iny
        bne -
        inc D_DST+1
        dex
        bne -
        lda #<d_liste
        sta D_LST
        lda #>d_liste
        sta D_LST+1
        jsr im_xram                 ; images de la salle, copiées dans la XRAM
        jsr salle
        lda PARAMS
        sta D_N
        lda #<(PARAMS+1)
        sta D_SRC
        lda #>(PARAMS+1)
        sta D_SRC+1
suite:  lda D_N
        beq fin
        ldy #11
-       lda (D_SRC),y
        sta LY_IMG,y
        dey
        bpl -
        jsr lay
        lda D_SRC
        clc
        adc #12
        sta D_SRC
        bcc +
        inc D_SRC+1
+       dec D_N
        jmp suite
fin:    jmp fin

        .include "../src/dessin.s"
        .include "../src/decor.s"
        .include "../src/lay.s"
        .include "../src/loci.s"
        .include "images_xram.s"
d_liste:  .binary LISTE
d_images: .binary IMAGES
d_fin:
