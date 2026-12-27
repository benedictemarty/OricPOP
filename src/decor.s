; Rendu d'une salle (E4) : `salle` parcourt la liste de dessin de SURE (bg puis fore) et pose chaque image
; de décor à l'écran, alignée sur un octet (les images de décor n'ont pas de décalage, un octet Apple = un octet
; Oric). Écran de 192 lignes en haut du hires, lignes 192 à 199 libres.
;
; Entrée de `salle` : D_LST -> liste ; les images de la salle sont dans la XRAM de la LOCI (loci.s, x_decor).
;   liste : octet n, puis n entrées de 4 octets : image (bit 7 : seconde table ; absente : ignorée), colonne X
;           (octets), ligne YCO du BAS de l'image (1 à 191), mode (0 ET, 1 OU, 2 STA, 4 MASQUE = ET avec le
;           complément des pixels, pour effacer la forme de l'image)
; Comme l'original : l'image est coupée en haut si elle dépasse (lignes < 0), et à droite au bord de l'écran.
; Le code se modifie lui-même (mode) : en RAM. A, X, Y et toute la page zéro de zp.s sont perdus.

salle:
        ldy #0
        lda (D_LST),y       ; nombre d'entrées
        sta D_N
        bne s_deb
        rts
s_deb:  inc D_LST           ; saute le compteur
        bne s_ent
        inc D_LST+1
s_ent:  ldy #0              ; (drawall.s entre ici avec D_LST et D_N réglés)
        lda (D_LST),y       ; image
        jsr x_decor
        bne +
        jmp s_suiv
+       sta D_HAUT          ; hauteur
        lda x_hdr
        sta D_PAS           ; largeur
        lda x_hdr+2
        sta D_SRC           ; pixels, dans la XRAM
        lda x_hdr+3
        sta D_SRC+1
        ldy #2              ; YCO : ligne du bas
        lda (D_LST),y
        clc
        adc #1              ; YCO + 1
        sec
        sbc D_HAUT          ; moins la hauteur : ligne du haut (négative si l'image dépasse)
        bcs s_haut
        eor #$FF            ; nombre de lignes coupées en haut
        adc #1
        sta D_T
        lda D_HAUT          ; la hauteur diminue, la source avance de lignes x largeur
        sec
        sbc D_T
        sta D_HAUT
s_cp:   lda D_SRC
        clc
        adc D_PAS
        sta D_SRC
        bcc +
        inc D_SRC+1
+       dec D_T
        bne s_cp
        lda #0
s_haut: sta D_LIG           ; ligne du haut
        sta r_t
        clc
        adc D_HAUT
        cmp #193            ; coupée en bas de l'image de 192 lignes
        bcc +
        lda #192
        sec
        sbc D_LIG
        beq s_suiv
        bcc s_suiv
        sta D_HAUT
        lda #192
+       sta r_h
        ldy #1
        lda (D_LST),y
        sta D_COL
        sta r_a
        lda #LIGNE          ; largeur utile : ce qui reste à droite de la colonne X
        sec
        sbc D_COL
        beq s_suiv
        bcc s_suiv
        cmp D_PAS
        bcc s_lg
        lda D_PAS
s_lg:   sta D_LARG
        clc
        adc D_COL
        sta r_b
s_cr:   jsr s_rien          ; (cible patchée par drawall.s) rectangle r_* connu ; C = 1 : ne pas dessiner
        bcs s_suiv
        ldy #3
        lda (D_LST),y       ; mode
        tax
        lda mode_a,x
        sta p_a+1
        lda mode_b,x
        sta p_b
        lda mode_c,x
        sta p_b+1
        jsr poser
s_suiv: clc
        lda D_LST
        adc #4
        sta D_LST
        bcc +
        inc D_LST+1
+       dec D_N
        beq s_rien
        jmp s_ent
s_rien: clc
        rts

; rectangle de la dernière image : colonnes [r_a, r_b), lignes [r_t, r_h)
r_a:    .byte 0
r_b:    .byte 0
r_t:    .byte 0
r_h:    .byte 0

; Pose D_HAUT lignes de D_LARG octets (pas de la source : D_PAS) de D_SRC (XRAM, lue par RW0) à partir de la ligne D_LIG, colonne
; D_COL, de l'écran ou du décor en RAM (adresses des lignes : opérandes p_l et p_h, patchés par compo.s). Le mode est patché.
poser:  lda D_SRC
        sta MIA_ADDR0
        lda D_SRC+1
        sta MIA_ADDR0+1
        lda D_PAS           ; octets à sauter en fin de ligne (image coupée)
        sec
        sbc D_LARG
        sta D_T
p_row:  ldx D_LIG
        inc D_LIG
p_l:    lda ylo,x
        clc
        adc D_COL
        sta D_DST
p_h:    lda yhi,x
        adc #0
        sta D_DST+1
        ldy #0
p_oct:  lda MIA_RW0
p_a:    eor #$00            ; $3F pour le mode masque
p_b:    ora #$00            ; patché : and (D_DST),y / ora (D_DST),y / ora #0
        sta (D_DST),y
        iny
        cpy D_LARG
        bne p_oct
        ldx D_T
        beq p_nx
-       lda MIA_RW0
        dex
        bne -
p_nx:   dec D_HAUT
        bne p_row
        rts

; par mode (0 ET, 1 OU, 2 STA, 3 inutilisé, 4 MASQUE) : opérande du eor, puis opcode et opérande du 2e opérateur
mode_a: .byte $00, $00, $00, $00, $3F
mode_b: .byte $31, $11, $09, $09, $31       ; and (zp),y / ora (zp),y / ora # / ora # / and (zp),y
mode_c: .byte D_DST, D_DST, $00, $00, D_DST

; adresse écran de chaque ligne
ylo:    .for y = 0, y < 200, y += 1
        .byte <(ECRAN + y * LIGNE)
        .next
yhi:    .for y = 0, y < 200, y += 1
        .byte >(ECRAN + y * LIGNE)
        .next
