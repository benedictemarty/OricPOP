; Rendu d'une salle (E4) : `salle` parcourt la liste de dessin de SURE (bg puis fore) et pose chaque image
; de décor à l'écran, alignée sur un octet (les images de décor n'ont pas de décalage, un octet Apple = un octet
; Oric). Écran de 192 lignes en haut du hires, lignes 192 à 199 libres.
;
; Entrée de `salle` : D_LST -> liste, D_IMG -> fichier d'images de la salle (tools/images_oric.py).
;   liste : octet n, puis n entrées de 4 octets : décalage de l'en-tête de l'image dans le fichier, colonne X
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
s_deb:  jsr s_dat
        inc D_LST           ; saute le compteur
        bne s_ent
        inc D_LST+1
s_ent:  ldy #0
        lda (D_LST),y       ; décalage de l'en-tête de l'image dans le fichier
        clc
        adc D_IMG
        sta D_HDR
        lda D_IMG+1
        adc #0
        sta D_HDR+1
s_ent2: ldy #2              ; (drawall.s entre ici avec D_HDR, D_LST et D_N réglés)
        lda (D_HDR),y       ; largeur
        sta D_PAS
        iny
        lda (D_HDR),y       ; hauteur
        sta D_HAUT
        iny
        lda (D_HDR),y       ; position des pixels : D_SRC = D_DAT + position
        clc
        adc D_DAT
        sta D_SRC
        iny
        lda (D_HDR),y
        adc D_DAT+1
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
        bcc s_cp2
        inc D_SRC+1
s_cp2:  dec D_T
        bne s_cp
        lda #0
s_haut: tax                 ; X = ligne du haut
        lda ylo,x
        ldy #1
        clc
        adc (D_LST),y       ; + colonne
        sta D_DST
        lda yhi,x
        adc #0
        sta D_DST+1
        lda #LIGNE          ; largeur utile : ce qui reste à droite de la colonne X
        sec
        sbc (D_LST),y
        cmp D_PAS
        bcc s_lg
        lda D_PAS
s_lg:   sta D_LARG
        ldy #3
        lda (D_LST),y       ; mode
        tax
        lda mode_a,x
        sta p_a+1
        lda mode_b,x
        sta p_b
        lda mode_c,x
        sta p_b+1
        lda D_LARG
        beq s_suiv
        jsr poser
s_suiv: clc
        lda D_LST
        adc #4
        sta D_LST
        bcc s_n
        inc D_LST+1
s_n:    dec D_N
        beq s_fin
        jmp s_ent
s_fin:  rts

; D_DAT = D_IMG + 1 + 6 * n : début des pixels du fichier d'images (n images, 6 octets d'en-tête chacune)
s_dat:  ldy #0
        lda (D_IMG),y       ; n
        sta D_T
        sty D_DAT+1
        asl
        rol D_DAT+1         ; 2n
        clc
        adc D_T
        bcc +
        inc D_DAT+1
+       asl                 ; 6n = 2 x 3n
        rol D_DAT+1
        sec                 ; + 1 pour l'octet n
        adc D_IMG
        sta D_DAT
        lda D_DAT+1
        adc D_IMG+1
        sta D_DAT+1
        rts

; Pose D_HAUT lignes de D_LARG octets (pas de la source : D_PAS) de D_SRC vers D_DST. Le mode est patché.
poser:
p_row:  ldy #0
p_oct:  lda (D_SRC),y
p_a:    eor #$00            ; $3F pour le mode masque
p_b:    ora #$00            ; patché : and (D_DST),y / ora (D_DST),y / ora #0
        sta (D_DST),y
        iny
        cpy D_LARG
        bne p_oct
        clc
        lda D_SRC
        adc D_PAS
        sta D_SRC
        bcc +
        inc D_SRC+1
+       clc
        lda D_DST
        adc #LIGNE
        sta D_DST
        bcc +
        inc D_DST+1
+       dec D_HAUT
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
