; Harnais du test de src/decor.s : efface l'écran hires, pose la salle (LISTE, IMAGES fournis par -D),
; s'arrête à l'étiquette `fin`.
        .cpu "6502"
        .include "../src/zp.s"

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
fin:    jmp fin

        .include "../src/decor.s"
        .include "../src/loci.s"
        .include "images_xram.s"
revtab = 0                         ; (table de lay.s, absente ici : aucune image n'est retournée)
d_liste:  .binary LISTE
d_images: .binary IMAGES
d_fin:
