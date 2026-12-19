; Balayage du clavier en boucle ; `vu` garde, par colonne, toutes les lignes vues enfoncées depuis le début.
        .cpu "6502"
        * = $0210
debut:  sei
-       jsr kb_scan
        ldx #7
-       lda kb_mat,x
        ora vu,x
        sta vu,x
        dex
        bpl -
        jmp --
vu:     .fill 8
        .include "../src/clavier.s"
