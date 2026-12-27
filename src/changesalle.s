; E7-3 : changement de salle. `charger_decor` : A = niveau, X = salle ; lit POP/NNSS.BIN directement dans ROOM_IMG
; (images de la salle). Ne revient qu'une fois le fichier lu (charger_sur).
; Les octets $E0-$E4 (L_PTR, L_CNT, L_FD) sont aussi des variables du code d'origine : ils sont conservés.
; Définitions attendues : ROOM_IMG, msg_cle (erreur.s) ; loci.s inclus avant.

charger_decor:
        pha                     ; niveau
        ldy #4
-       lda L_PTR,y
        sta cd_zp,y
        dey
        bpl -
        pla
        jsr nom_salle
        lda #<ROOM_IMG
        sta L_PTR
        lda #>ROOM_IMG
        sta L_PTR+1
        jsr charger_sur
        ldy #4
-       lda cd_zp,y
        sta L_PTR,y
        dey
        bpl -
        rts

cd_zp:  .fill 5

; `charger_sur` : comme `charger` (l_nom vers L_PTR), mais ne revient qu'une fois le fichier lu. En cas d'erreur (clé retirée, fichier
; absent), affiche « CLE USB? » en bas de l'écran et recommence environ trois fois par seconde. Le redessin complet qui suit toujours
; ces lectures (salle, niveau) efface le message. L_PTR n'avance pas quand la lecture échoue.
MSG_POS = $A000 + 192 * 40 + 16      ; bande noire sous le décor (192 lignes) : lisible quelle que soit la salle

charger_sur:
        jsr charger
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
        beq charger_sur
