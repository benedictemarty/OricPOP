; Harnais : oric_drawall sur des listes d'origine synthétiques (bg et fg vides, mid et wipe choisis par le test),
; sans le code d'origine du jeu. Symboles POP_* : tableaux de 64 octets à partir de $4100, voir test_compo.py.
        .cpu "6502"
        .include "../src/zp.s"
        .include "symboles.inc"

POP_clrF = $60
POP_clrB = $61
POP_clrU = $62
POP_clrD = $63
POP_clrbtn = $64
POP_JSTKX = $65
POP_JSTKY = $66
POP_btn = $67
POP_clrSEL = $68
POP_clrDESEL = $69

        * = $C000
        .include "../src/hooks.s"
        .include "../src/input_orig.s"
        .include "../src/dessin.s"
        .include "../src/lay.s"
        .include "../src/loci.s"
        .include "../src/decor.s"
        .include "../src/compo.s"
        .include "../src/cadence.s"
        .include "../src/drawall.s"

        * = $F060
debut:  sei
        cld
        ldx #$FF
        txs
        lda #$80
        sta $0314
        jsr ecran_ombre
        lda #0                      ; personnages communs : POP/0000.BIN de la clé
        tax
        jsr nom_salle
        lda #>X_PERSO
        jsr x_lire
rep:    jsr oric_drawall
fin:    jmp fin

; L'écran préparé par le test devient le décor.
ecran_ombre:
        ldx #0
-       lda olo,x
        sta D_DST
        lda ohi,x
        sta D_DST+1
        lda ylo,x
        sta D_SRC
        lda yhi,x
        sta D_SRC+1
        ldy #39
e_o:    lda (D_SRC),y
        sta (D_DST),y
        dey
        bpl e_o
        inx
        cpx #192
        bne -
        rts

