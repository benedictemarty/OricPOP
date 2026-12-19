; Harnais E6.1 : exécute GETSCRNS, ZEROLSTS et SURE du code d'origine (réadressé pour l'Oric) sur une salle.
; Définitions par -D : LEVELNO, SCRN, BGSET. `symboles.inc` (généré par le test) donne les adresses POP_*.
        .cpu "6502"
        .include "symboles.inc"

        * = $5000
debut:  sei
        cld
        ldx #$FF
        txs
        lda #0
        tax
-       sta $00,x           ; le code d'origine suppose à zéro la page zéro et ses variables
        sta $0400,x
        sta $0500,x
        inx
        bne -
.if INITS
        lda #LEVELNO
        sta POP_level
        jsr POP_SETINITIALS   ; niveau brut : état de départ calculé par le code d'origine (il modifie SCRNUM)
.endif
        lda #SCRN
        sta POP_VisScrn
        sta POP_SCRNUM
        lda #LEVELNO
        sta POP_level
        lda #BGSET
        sta POP_BGset1
        lda #0
        sta POP_KidScrn
        jsr POP_GETSCRNS
        jsr POP_ZEROLSTS
        jsr POP_SURE
fin:    jmp fin
