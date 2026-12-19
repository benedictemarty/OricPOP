; Harnais E6.4c-3 : oric_drawall sur des listes d'origine synthétiques (bg et fg vides, mid et wipe choisis par le test),
; sans le code d'origine du jeu. Symboles POP_* : tableaux de 64 octets à partir de $4100, voir test_peel.py.
        .cpu "6502"
        .include "../src/zp.s"
        .include "symboles.inc"

PEEL_FIN = $E000
ROOM_IMG = $8E50

        * = $C000
        .include "../src/hooks.s"
        .include "../src/dessin.s"
        .include "../src/lay.s"
        .include "../src/loci.s"
        .include "../src/decor.s"
        .include "../src/peel.s"
        .include "../src/drawall.s"

        * = HARNAIS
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
rep:    jsr oric_drawall
fin:    jmp fin

