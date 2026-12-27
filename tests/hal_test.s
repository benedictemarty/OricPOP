; Harnais E6.3 : la page zéro est remplie de valeurs aléatoires par le test (elles figurent le code d'origine),
; puis on appelle les points d'entrée de la HAL. Le harnais n'utilise AUCUN octet de page zéro.
; Définitions par -D : T_NIVEAU, T_SALLE, NPERSO (nombre d'images de personnage) ; le bloc $4000 contient les
; NPERSO blocs de 12 octets des personnages.
        .cpu "6502"
        .include "../src/zp.s"
PARAMS  = $4000

        * = $0500
debut:  sei
        cld
        ldx #$FF
        txs
        ldx #0              ; écran effacé
        lda #<ECRAN
        sta h_ecr+1
        lda #>ECRAN
        sta h_ecr+2
        ldy #$20
h_page: lda #$40
h_ecr:  sta $A000,x
        inx
        bne h_ecr
        inc h_ecr+2
        dey
        bne h_page
        lda #T_NIVEAU
        sta P_NIV
        lda #T_SALLE
        sta P_SAL
        jsr hal_charger
apres_chargement:
        lda P_ERR
        bne erreur
        jsr appel_salle
        ldx #0              ; personnages : index dans PARAMS (octet absolu hors page zéro)
        stx h_i
h_suite: lda h_i
        cmp #NPERSO
        beq fin
        asl                 ; 12 octets par bloc : i*12 = i*8 + i*4
        asl
        sta h_t
        asl
        adc h_t
        tax
        ldy #0
h_cp:   lda PARAMS+1,x
        sta P_LAY,y
        inx
        iny
        cpy #12
        bne h_cp
        jsr appel_lay
        inc h_i
        jmp h_suite
h_i:    .byte 0
h_t:    .byte 0
fin:    jmp fin
erreur: jmp erreur

; RAW = 1 : appels directs, SANS sauvegarde de la page zéro (contrôle négatif : le test doit alors voir la page zéro changer)
.if RAW
appel_salle:
        lda P_LST
        sta D_LST
        lda P_LST+1
        sta D_LST+1
        lda P_IMG
        sta D_IMG
        lda P_IMG+1
        sta D_IMG+1
        jmp salle
appel_lay:
        ldx #11
-       lda P_LAY,x
        sta LY_IMG,x
        dex
        bpl -
        jmp lay
.else
appel_salle = hal_salle
appel_lay = hal_lay
.endif

        .include "../src/dessin.s"
        .include "../src/decor.s"
        .include "../src/lay.s"
        .include "../src/loci.s"
        .include "../src/chargesalle.s"
        .include "../src/hal.s"
