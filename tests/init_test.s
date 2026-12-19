; Harnais E6.4a : exécute SETINITIALS d'origine sur un niveau brut (non initialisé).
        .cpu "6502"
        .include "symboles.inc"

        * = $9E00
debut:  sei
        cld
        ldx #$FF
        txs
        lda #0
        tax
-       sta $00,x
        sta $0400,x
        sta $0500,x
        inx
        bne -
        lda #LEVELNO
        sta POP_level
        jsr POP_SETINITIALS
fin:    jmp fin
