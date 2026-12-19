; Harnais du test de src/dessin.s : efface l'écran hires, dessine six fois la même image avec les
; décalages 0 à 5 (positions de JOBS), s'arrête après chaque dessin (étiquette `apres_blit`).
; Définitions fournies par -D : LARG, HAUT, IMAGE (fichier des pixels, LARG x HAUT octets).
        .cpu "6502"
        .include "../src/zp.s"
tache   = $F8                ; (D_LST de zp.s : inutilisé par dessin.s)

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
        lda #0
        sta tache
suite:  ldx tache
        lda jobs_lo,x
        sta D_DST
        lda jobs_hi,x
        sta D_DST+1
        lda #<donnees
        sta D_SRC
        lda #>donnees
        sta D_SRC+1
        lda #LARG
        sta D_LARG
        lda #HAUT
        sta D_HAUT
        txa                 ; décalage = numéro de la tâche
        jsr dessiner
apres_blit:
        inc tache
        lda tache
        cmp #6
        bne suite
fin:    jmp fin

jobs_lo: .byte <(ECRAN+10*40+1),  <(ECRAN+10*40+14),  <(ECRAN+10*40+27), <(ECRAN+100*40+1), <(ECRAN+100*40+14), <(ECRAN+100*40+27)
jobs_hi: .byte >(ECRAN+10*40+1),  >(ECRAN+10*40+14),  >(ECRAN+10*40+27), >(ECRAN+100*40+1), >(ECRAN+100*40+14), >(ECRAN+100*40+27)
donnees: .binary IMAGE

        .include "../src/dessin.s"
