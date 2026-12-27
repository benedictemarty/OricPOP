; Fichiers d'images du jeu, lus dans la XRAM de la LOCI. Ces routines ne reviennent qu'une fois le fichier lu. Elles n'utilisent pas la page zéro.
; Définitions attendues : msg_cle (erreur.s), oric_salle, POP_level, POP_redrawflg ; loci.s inclus avant.

; Images encore en XRAM ? Sinon (le menu de la LOCI y a sauvé la RAM) : tout est relu, et l'écran redessiné. Appelée à chaque image.
x_intact:
        lda #<X_MARQUE
        sta MIA_ADDR0
        lda #>X_MARQUE
        sta MIA_ADDR0+1
        lda #1
        sta MIA_STEP0
        lda MIA_RW0
        cmp #'P'
        bne +
        lda MIA_RW0
        cmp #'O'
        bne +
        rts
+       lda #1
        sta POP_redrawflg
        ldx oric_salle
        jsr charger_visible

; Personnages communs, puis adversaire du niveau (gset).
charger_persos:
        lda #0
        tax
        jsr nom_salle           ; POP/0000.BIN
        lda #>X_PERSO
        jsr x_sur
        lda #0
        ldx gset
        jsr nom_salle           ; POP/00CC.BIN
        lda #>X_GARDE
        bne x_sur

; Images de décor de la salle X du niveau en cours (POP/NNSS.BIN).
charger_visible:
        lda POP_level
charger_decor:                  ; A = niveau
        jsr nom_salle
        lda #>X_SALLE

; `x_sur` : comme `x_lire` (l_nom vers la page A de la XRAM), mais ne revient qu'une fois le fichier lu. En cas d'erreur (clé retirée,
; fichier absent), affiche « CLE USB? » en bas de l'écran et recommence environ trois fois par seconde. Le redessin complet qui suit
; toujours ces lectures (salle, niveau) efface le message.
MSG_POS = $A000 + 192 * 40 + 16      ; bande noire sous le décor (192 lignes) : lisible quelle que soit la salle

x_sur:  sta cs_pg
cs_enc: lda cs_pg
        jsr x_lire
        bcs cs_msg
        rts
cs_msg: lda #<MSG_POS
        sta cs_d+1
        lda #>MSG_POS
        sta cs_d+2
        ldx #0
cs_rg:  ldy #0
-       lda msg_cle,x
cs_d:   sta $FFFF,y
        inx
        iny
        cpy #8
        bne -
        lda cs_d+1
        clc
        adc #40
        sta cs_d+1
        bcc +
        inc cs_d+2
+       cpx #56
        bne cs_rg
        ldy #0
-       inx
        bne -
        iny
        bne -
        beq cs_enc
cs_pg:  .byte 0
