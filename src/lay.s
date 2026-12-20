; Dessin d'une image de personnage (E6.2) : l'équivalent du LAY d'origine (HIRES.S) pour l'Oric.
; Dessine à la colonne LY_X avec un décalage LY_SH de 0 à 5 pixels, par tables, comme src/dessin.s, et gère
; ce que les personnages exigent : modes ET, OU, STA, MASQUE, image retournée, découpe de l'écran.
;
; Entrée (voir zp.s) : LY_IMG, LY_LARG, LY_HAUT, LY_X, LY_Y (ligne du bas), LY_SH, LY_OP (bit 7 : retournée ; bit 6 : l'image est déjà la variante retournée),
;                      LY_CL, LY_CR (colonnes [CL, CR)), LY_CU, LY_CD (lignes [CU, CD)).
; Sémantique par octet d'écran S, octet décalé V (6 pixels + bit 6), zone couverte A (les pixels que l'image
; occupe : tout l'octet au milieu, partie décalée aux deux bouts) :
;   OU : S | V    STA : (S ET NON A) | V    ET : S ET (V | NON A)    MASQUE : (S ET halo(V)) | V
;   où halo(V) garde ce qui n'est pas à moins d'un pixel d'un pixel de V, dans l'octet (comme MASKTAB d'origine).
; Une image retournée est lue de droite à gauche, ses bits inversés ; XCO désigne alors son bord droit.
; Nécessite src/dessin.s (tables de décalage), src/decor.s (ylo, yhi) et src/zp.s. Code en RAM (auto-modifié).

lay:
        lda LY_OP           ; routine du mode
        and #$3F
        tax
        lda lay_cl,x
        sta lay_jc+1
        lda lay_ch,x
        sta lay_jc+2
        lda lay_as,x        ; modes sensibles à la zone couverte : STA et ET (les bouts de ligne passent par lay_un)
        sta LY_AS
        lda lay_fl,x        ; boucle rapide du mode
        sta lay_jf+1
        lda lay_fh,x
        sta lay_jf+2
        lda lay_opc,x       ; OU ou ET dans la boucle rapide ; STA : OU avec une zone de zéros
        sta fa_o
        lda lay_sf,x
        sta LY_STAF
        beq lay_ns
        lda #<lay_zeros
        sta fa_o+1
        lda #>lay_zeros
        sta fa_o+2
lay_ns:
        lda LY_SH           ; page des tables du décalage S : tables + S (partie haute en +$00, basse en +$80)
        clc
        adc #>tables
        sta lay_hi+2
        sta lay_hia+2
        sta fa_h+2
        sta fc_h+2
        sta lay_lo+2
        sta lay_lo2+2
        sta lay_loa+2
        sta fa_l+2
        sta fc_l+2
        ldx #$3F            ; zone couverte au premier et au dernier octet : décalage d'un octet plein
lay_hia: lda $FF00,x        ; (page patchée)
        sta LY_AF
lay_loa: lda $FF80,x
        sta LY_AL
        lda LY_X            ; bord gauche, signé : XCO, ou XCO - largeur si retournée
        bit LY_OP
        bpl lay_nm
        sec
        sbc LY_LARG
lay_nm: sta LY_XB
        lda LY_CL           ; k0 = max(0, CL - XB) : premier octet visible de la ligne décalée
        sec
        sbc LY_XB
        bpl lay_k0
        lda #0
lay_k0: sta LY_K0
        lda LY_CR           ; k1 = min(larg + 1, CR - XB) : fin exclue
        sec
        sbc LY_XB
        beq lay_rien
        bmi lay_rien
        tax
        lda LY_LARG
        sec                 ; larg + 1
        adc #0
        sta LY_V
        cpx LY_V
        bcc lay_k1
        txa
        ldx LY_V
lay_k1: stx LY_K1
        cpx LY_K0
        beq lay_rien
        bcc lay_rien
        lda LY_Y            ; ligne du haut : YCO + 1 - hauteur, sur 16 bits signés
        clc
        adc #1
        sta LY_V            ; YCO + 1 : fin exclue des lignes (<= 192)
        sec
        sbc LY_HAUT
        sta LY_YT
        lda #0
        sbc #0
        sta LY_YT+1
        lda LY_CU           ; r0 = max(0, CU - ytop) : lignes coupées en haut
        sec
        sbc LY_YT
        sta LY_R0
        lda #0
        sbc LY_YT+1
        bpl lay_r0
        lda #0
        sta LY_R0
lay_r0: lda LY_R0
        cmp LY_HAUT
        bcs lay_rien
        clc                 ; ys = ytop + r0 : première ligne écran
        adc LY_YT
        sta LY_K            ; (ys)
        lda LY_V            ; ye = min(YCO + 1, CD)
        cmp LY_CD
        bcc lay_ye
        lda LY_CD
lay_ye: sec
        sbc LY_K            ; nombre de lignes visibles = ye - ys
        beq lay_rien
        bcs lay_n
lay_rien:
        rts
lay_n:  sta LY_N
        ldx LY_K            ; LY_DST = adresse écran de la ligne ys + XB (signé) : base de l'indice k
        lda LY_XB
        clc
        adc ylo,x
        sta LY_DST
        lda yhi,x
        ldy LY_XB
        bpl +
        adc #$FF            ; XB < 0 : extension de signe
        jmp ++
+       adc #0
+       sta LY_DST+1
        lda LY_IMG          ; ligne source r0 : IMG + r0 * largeur
        sta LY_ROW
        lda LY_IMG+1
        sta LY_ROW+1
        ldx LY_R0
        beq lay_lig
lay_mul: lda LY_ROW
        clc
        adc LY_LARG
        sta LY_ROW
        bcc +
        inc LY_ROW+1
+       dex
        bne lay_mul

lay_lig:
        lda LY_ROW          ; source de la ligne : l'image, ou la ligne retournée dans le tampon
        sta LY_SRC
        lda LY_ROW+1
        sta LY_SRC+1
        lda LY_OP           ; bit 7 sans bit 6 : image à retourner ici (avec le bit 6 : variante retournée lue sur la clé)
        and #$C0
        cmp #$80
        beq lay_rv
        jmp lay_ok
lay_rv: ldy LY_LARG         ; tampon : octets en ordre inverse, bits inversés
        ldx #0
lay_rev: dey
        lda (LY_ROW),y
        stx LY_V
        tax
        lda revtab,x
        ldx LY_V
        sta lay_buf,x
        inx
        cpy #0
        bne lay_rev
        lda #<lay_buf
        sta LY_SRC
        lda #>lay_buf
        sta LY_SRC+1
lay_ok: lda #$40            ; retenue : partie basse de l'octet précédent
        sta LY_RET
        ldy LY_K0
        beq lay_deb
        dey
        lda (LY_SRC),y
        tax
lay_lo: lda $FF80,x         ; (page patchée)
        sta LY_RET
lay_deb: lda LY_K0
        sta LY_K
        bne lay_f0
        lda LY_AS           ; premier octet d'un mode à zone partielle : routine générale
        beq lay_f0
        jsr lay_un
lay_f0: lda LY_K1           ; octets intérieurs [K, KB) : boucle rapide
        cmp LY_LARG
        bcc +
        lda LY_LARG
+       sta LY_KB
        ldx LY_K
        cpx LY_KB
        bcs lay_t
lay_jf: jsr fast_a          ; (cible patchée)
lay_t:  lda LY_K1           ; dernier octet (colonne larg), s'il est visible : routine générale
        cmp LY_LARG
        beq lay_nt
        bcc lay_nt
        lda LY_LARG
        sta LY_K
        jsr lay_un
lay_nt: lda LY_ROW          ; ligne suivante
        clc
        adc LY_LARG
        sta LY_ROW
        bcc +
        inc LY_ROW+1
+       clc
        lda LY_DST
        adc #LIGNE
        sta LY_DST
        bcc +
        inc LY_DST+1
+       dec LY_N
        beq lay_pret
        jmp lay_lig
lay_pret:
        rts

; Un octet d'écran, colonne LY_K, par la voie générale (modes et zone couverte). Met à jour LY_RET, avance LY_K.
lay_un: ldy LY_K
        cpy LY_LARG
        bcs un_dern         ; dernier octet : il ne reste que la partie basse
        lda (LY_SRC),y
        tax
lay_hi: lda $FF00,x         ; (page patchée) partie haute
        ora LY_RET
        sta LY_V
lay_lo2: lda $FF80,x        ; (page patchée) partie basse
        sta LY_RET
        jmp un_aire
un_dern: lda LY_RET
        sta LY_V
un_aire: lda #$7F           ; zone couverte : tout l'octet, sauf aux deux bouts
        ldx LY_K
        bne un_a1
        lda LY_AF
un_a1:  cpx LY_LARG
        bne un_a2
        lda LY_AL
un_a2:  sta LY_AREA
        lda LY_V
        ldy LY_K
lay_jc: jsr lay_ou          ; (cible patchée : routine du mode)
        inc LY_K
        rts

; Boucles rapides sur les octets intérieurs (zone couverte pleine) : X = indice de départ, LY_KB = fin exclue.
; Les opérandes absolus sont patchés à chaque ligne : source, destination (base de l'indice k).
fast_a: lda LY_SRC
        sta fa_s+1
        lda LY_SRC+1
        sta fa_s+2
        lda LY_DST
        sta fa_d+1
        lda LY_DST+1
        sta fa_d+2
        lda LY_STAF
        bne fa_go
        lda LY_DST
        sta fa_o+1
        lda LY_DST+1
        sta fa_o+2
fa_go:
fa_s:   lda $FFFF,x
        tay
fa_h:   lda $FF00,y
        ora LY_RET
fa_o:   ora $FFFF,x         ; OU, ou ET (opcode patché) ; STA : OU avec des zéros
fa_d:   sta $FFFF,x
fa_l:   lda $FF80,y
        sta LY_RET
        inx
        cpx LY_KB
        bne fa_s
        rts

fast_c: lda LY_SRC
        sta fc_s+1
        lda LY_SRC+1
        sta fc_s+2
        lda LY_DST
        sta fc_d1+1
        sta fc_d2+1
        lda LY_DST+1
        sta fc_d1+2
        sta fc_d2+2
fc_s:   lda $FFFF,x
        tay
fc_l:   lda $FF80,y
        sta LY_T
fc_h:   lda $FF00,y
        ora LY_RET
        sta LY_V
        tay
        lda keeptab,y
fc_d1:  and $FFFF,x
        ora LY_V
fc_d2:  sta $FFFF,x
        lda LY_T
        sta LY_RET
        inx
        cpx LY_KB
        bne fc_s
        rts

; routines des modes de la voie générale : A = octet décalé V, Y = colonne k, LY_AREA = zone couverte
lay_ou: ora (LY_DST),y
        sta (LY_DST),y
        rts
lay_sta: sta LY_V
        lda LY_AREA
        eor #$3F
        and (LY_DST),y
        ora LY_V
        sta (LY_DST),y
        rts
lay_et: sta LY_V
        lda LY_AREA
        eor #$3F
        ora LY_V
        and (LY_DST),y
        sta (LY_DST),y
        rts
lay_masque:
        sta LY_V
        tax
        lda keeptab,x
        and (LY_DST),y
        ora LY_V
        sta (LY_DST),y
        rts

; par mode (0 ET, 1 OU, 2 STA, 3 = ET, 4 MASQUE)
lay_cl: .byte <lay_et, <lay_ou, <lay_sta, <lay_et, <lay_masque
lay_ch: .byte >lay_et, >lay_ou, >lay_sta, >lay_et, >lay_masque
lay_as: .byte 1, 0, 1, 1, 0
lay_opc: .byte $3D, $1D, $1D, $3D, $1D
lay_sf: .byte 0, 0, 1, 0, 0
lay_fl: .byte <fast_a, <fast_a, <fast_a, <fast_a, <fast_c
lay_fh: .byte >fast_a, >fast_a, >fast_a, >fast_a, >fast_c
lay_buf: .fill 64
lay_zeros: .fill 64

; octet de 6 pixels (bit 6 à 1) : image miroir, puis octet « à garder » du mode masque (tout sauf le halo d'un pixel)
revtab: .for b = 0, b < 128, b += 1
        .byte $40 | ((b & 1) << 5) | ((b & 2) << 3) | ((b & 4) << 1) | ((b & 8) >> 1) | ((b & 16) >> 3) | ((b & 32) >> 5)
        .next
keeptab: .for b = 0, b < 128, b += 1
        .byte $40 | (($3F ^ ((b & $3F) | ((b << 1) & $3F) | ((b & $3F) >> 1))) & $3F)
        .next
