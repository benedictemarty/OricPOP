; Harnais E6.2 : copie le bloc PARAMS (12 octets, ordre de LY_IMG à LY_CD) en page zéro puis appelle `lay`.
; Le test (Python) charge les paramètres en $4000, l'image et un écran de départ avant chaque exécution.
        .cpu "6502"
        .include "../src/zp.s"
PARAMS  = $4000

        * = $0500
debut:  sei
        cld
        ldx #$FF
        txs
        ldx #11
-       lda PARAMS,x
        sta LY_IMG,x
        dex
        bpl -
        jsr lay
fin:    jmp fin

        .include "../src/dessin.s"
        .include "../src/decor.s"
        .include "../src/lay.s"
        .include "../src/loci.s"
