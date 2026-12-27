; Harnais E6.4c-3 : oric_drawall sur des listes d'origine synthétiques (bg et fg vides, mid et wipe choisis par le test),
; sans le code d'origine du jeu. Symboles POP_* : tableaux de 64 octets à partir de $4100, voir test_peel.py.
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
PEEL_FIN = $F060
PREV_BASE = $9F50

        * = $C000
        .include "../src/hooks.s"
        .include "../src/input_orig.s"
        .include "../src/dessin.s"
        .include "../src/lay.s"
        .include "../src/loci.s"
        .include "../src/decor.s"
        .include "../src/peel.s"
        .include "../src/bandes.s"
        .include "../src/cadence.s"
        .include "../src/drawall.s"

        * = $F060
debut:  sei
        cld
        ldx #$FF
        txs
        lda #$80
        sta $0314
        lda #<PEELBASE
        sta peel_base
        lda #>PEELBASE
        sta peel_base+1
        jsr peel_init
        lda #0                      ; personnages communs : POP/0000.BIN de la clé
        tax
        jsr nom_salle
        lda #>X_PERSO
        jsr x_lire
rep:    jsr oric_drawall
fin:    jmp fin

