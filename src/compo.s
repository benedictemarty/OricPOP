; Composition de l'écran (E14-2). Le décor seul (sans personnages) est gardé en RAM, 192 lignes de 40 octets : tous les changements de
; décor s'y font, hors de l'écran. L'écran ne reçoit ensuite que le résultat, ligne par ligne : décor + personnages. Chaque octet d'écran
; est écrit une fois par image, dans son état final : rien n'est effacé puis redessiné, et aucun fond n'est sauvegardé.
;   bd_* : rectangles du décor qui ont changé (drawall.s) ;
;   en_p : personnages de la liste mid (paramètres bruts), sp_* : ce qu'il faut pour les dessiner ; pv_* : ceux de l'image précédente ;
;   rz_* : rectangles à refaire : personnages d'avant (à effacer) et de maintenant, décor qui les touche ; ceux qui se touchent sont
;          réunis, si bien qu'un personnage est tout entier dans une seule zone. Un personnage immobile dont rien n'approche est laissé.
; Le décor en RAM occupe trois zones (OMBRE1 à OMBRE3, tools/relocate_oric.py) : les adresses des lignes sont dans olo et ohi.
; Définitions attendues : decor.s (ylo, yhi, r_*, s_cr), lay.s (tables, keeptab, revtab), loci.s (x_ent), cadence.s (oric_tick), drawall.s
; (oda_charge). Code en RAM (auto-modifié).

ME = 8                          ; personnages au plus (les suivants sont ignorés)
NP = 10                         ; paramètres d'un personnage
NB = 16                         ; rectangles de décor changés (au-delà, réunis dans le dernier)
NZ = 2 * ME + 4                 ; zones (de même)

en_p:                           ; paramètres : ME octets chacun
en_img:  .fill ME
en_tab:  .fill ME               ; 0 à 6 : personnages ; 7 et 8 : décor
en_op:   .fill ME               ; mode (0 ET, 1 OU, 2 STA, 4 MASQUE), bit 7 : image retournée
en_x:    .fill ME
en_y:    .fill ME
en_sh:   .fill ME
en_cu:   .fill ME
en_cd:   .fill ME
en_cl:   .fill ME
en_cr:   .fill ME
pv_p:    .fill NP * ME          ; les mêmes, à l'image précédente
en_n:    .byte 0
pv_n:    .byte 0
en_st:   .fill ME               ; 1 : identique à l'image précédente
sp_a:    .fill ME               ; rectangle visible : colonnes [a, b), lignes [t, h)
sp_b:    .fill ME
sp_t:    .fill ME
sp_h:    .fill ME
pv_a:    .fill ME
pv_b:    .fill ME
pv_t:    .fill ME
pv_h:    .fill ME
sp_bout:  .fill ME               ; fin des octets entiers ; la colonne suivante, si elle est visible, reçoit le reste du décalage
sp_lo:   .fill ME               ; XRAM : premier octet utile de la ligne suivante
sp_hi:   .fill ME
sp_larg: .fill ME
sp_pre:  .fill ME               ; 1 : image coupée à gauche, le premier octet lu ne sert qu'au décalage
bd_a:    .fill NB
bd_b:    .fill NB
bd_t:    .fill NB
bd_h:    .fill NB
bd_n:    .byte 0
rz_a:    .fill NZ
rz_b:    .fill NZ
rz_t:    .fill NZ
rz_h:    .fill NZ
rz_d:    .fill NZ               ; 0 : intacte ; 1 : à refaire ; $FF : réunie à une autre
rz_n:    .byte 0
ac_t:    .fill ME               ; personnages de la zone, puis ceux du groupe
ac_l:    .fill ME
ac_p:    .fill ME               ; 1 : présent dans la tranche ; 2 : dans le groupe
ac_n:    .byte 0
al_n:    .byte 0
cp_i:    .byte 0
cp_j:    .byte 0
cp_c:    .byte 0
cp_y:    .byte 0
z_h:     .byte 0                ; bas de la zone
al_g:    .byte 0                ; personnages du groupe
cp_w:    .word 0

; Les dessins de decor.s et lay.s vont dans le décor en RAM, ou à l'écran.
vers_ombre:
        lda #<olo
        ldx #>olo
        jsr vers_b
        lda #<ohi
        ldx #>ohi
        bne vers_h
vers_b: sta p_l+1
        stx p_l+2
        sta ly_l+1
        stx ly_l+2
        rts
vers_h: sta p_h+1
        stx p_h+2
        sta ly_h+1
        stx ly_h+2
        rts
vers_ecran:
        lda #<ylo
        ldx #>ylo
        jsr vers_b
        lda #<yhi
        ldx #>yhi
        bne vers_h

; Rectangle r_* du décor en RAM : rempli de noir. Perd A, X, Y, D_DST.
ombre_noir:
        ldx r_t
-       lda olo,x
        clc
        adc r_a
        sta D_DST
        lda ohi,x
        adc #0
        sta D_DST+1
        lda r_b
        sec
        sbc r_a
        tay
        dey
        lda #$40
on_o:   sta (D_DST),y
        dey
        bpl on_o
        inx
        cpx r_h
        bcc -
        rts

; Rectangle r_* recopié du décor en RAM à l'écran. Perd A, X, Y.
copie_rect:
        ldx r_t
        cpx r_h
        bcs cr_fin
        lda r_b
        clc
        sbc r_a                     ; largeur - 1
        sta cr_w+1
cr_l:   lda olo,x
        clc
        adc r_a
        sta cr_s+1
        lda ohi,x
        adc #0
        sta cr_s+2
        lda ylo,x
        clc
        adc r_a
        sta cr_d+1
        lda yhi,x
        adc #0
        sta cr_d+2
cr_w:   ldy #0                      ; (patché)
cr_s:   lda $FFFF,y
cr_d:   sta $FFFF,y
        dey
        bpl cr_s
        txa
        and #31
        bne +
        jsr oric_tick
+       inx
        cpx r_h
        bcc cr_l
cr_fin: rts

; Ajoute le rectangle r_* au décor changé. C = 0 (l'image est à dessiner : crochet de decor.s). Perd A, X.
bd_note:
        ldx bd_n
        cpx #NB
        bcs +
        inc bd_n
        lda r_a
        sta bd_a,x
        lda r_b
        sta bd_b,x
        lda r_t
        sta bd_t,x
        lda r_h
        sta bd_h,x
        clc
        rts
+       dex                         ; plus de place : réuni au dernier
        lda r_a
        cmp bd_a,x
        bcs +
        sta bd_a,x
+       lda bd_b,x
        cmp r_b
        bcs +
        lda r_b
        sta bd_b,x
+       lda r_t
        cmp bd_t,x
        bcs +
        sta bd_t,x
+       lda bd_h,x
        cmp r_h
        bcs +
        lda r_h
        sta bd_h,x
+       clc
        rts

; Crochet de decor.s pour les avant-plans : C = 1 (rien à dessiner) si l'image ne touche rien de ce qui a été refait à l'écran.
bd_filtre:
        ldx bd_n
        beq bf_z
-       dex
        lda r_a
        cmp bd_b,x
        bcs +
        lda bd_a,x
        cmp r_b
        bcs +
        lda r_t
        cmp bd_h,x
        bcs +
        lda bd_t,x
        cmp r_h
        bcc bf_oui
+       cpx #0
        bne -
bf_z:   ldx rz_n
        beq bf_non
-       dex
        lda rz_d,x
        cmp #1
        bne +
        lda r_a
        cmp rz_b,x
        bcs +
        lda rz_a,x
        cmp r_b
        bcs +
        lda r_t
        cmp rz_h,x
        bcs +
        lda rz_t,x
        cmp r_h
        bcc bf_oui
+       cpx #0
        bne -
bf_non: sec
        rts
bf_oui: clc
        rts

; Entrée X de la liste mid -> paramètres en_* du personnage en_n. Garde X. Z = 1 si l'image est 0 (rien).
cp_lit: ldy en_n
        lda POP_midIMG,x
        and #$7F
        sta en_img,y
        bne +
        rts
+       lda POP_midX,x
        sta en_x,y
        lda POP_midY,x
        sta en_y,y
        lda POP_midOP,x
        and #$7F
        cmp #3                      ; ombre (XOR) : pas encore portée, dessinée en OU
        bne +
        lda #1
+       sta cp_w
        lda POP_midOP,x
        and #$80
        ora cp_w
        sta en_op,y
        lda POP_midTYP,x
        bmi +
        lda POP_midIMG,x            ; image de décor : tables 7 et 8 de loci.s
        asl
        lda #7
        adc #0
        bne cl_t
+       lda POP_midTAB,x
cl_t:   sta en_tab,y
        lda POP_midTYP,x
        and #$7F
        bne cl_lay
        sta en_sh,y                 ; fastlay : image au pixel près de l'octet, pleine fenêtre, table 0
        sta en_cu,y
        sta en_cl,y
        lda #192
        sta en_cd,y
        lda #40
        sta en_cr,y
        lda POP_midTYP,x
        bpl cl_fin
        lda #0
        sta en_tab,y
        beq cl_fin
cl_lay: stx cp_i
        lda POP_midOFF,x
        tax
        lda cp_sh,x
        sta en_sh,y
        ldx cp_i
        lda POP_midCU,x
        sta en_cu,y
        lda POP_midCD,x
        sta en_cd,y
        lda POP_midCL,x
        sta en_cl,y
        lda POP_midCR,x
        sta en_cr,y
cl_fin: lda #1
        rts
cp_sh:  .byte 0, 1, 2, 3, 3, 4, 5   ; décalage Apple (0 à 6 pixels de 7) -> décalage Oric (pixels de 6)

; Paramètres LY_* du personnage Y (sauf l'image : LY_LARG et LY_HAUT viennent de x_hdr). Garde Y.
cp_ly:  lda en_x,y
        sta LY_X
        lda en_y,y
        sta LY_Y
        lda en_sh,y
        sta LY_SH
        lda en_op,y
        sta LY_OP
        lda en_cl,y
        sta LY_CL
        lda en_cr,y
        sta LY_CR
        lda en_cu,y
        sta LY_CU
        lda en_cd,y
        sta LY_CD
        lda x_hdr
        sta LY_LARG
        lda x_hdr+1
        sta LY_HAUT
        rts

; Dessine le personnage Y par la voie générale (lay), là où vers_ombre ou vers_ecran l'a dit. Garde Y.
cp_lay: sty cp_j
        ldx en_img,y
        lda en_tab,y
        jsr oda_charge
        ldy cp_j
        bcs +
        lda IMG_BUF
        sta x_hdr
        lda IMG_BUF+1
        sta x_hdr+1
        jsr cp_ly
        lda #<(IMG_BUF + 2)
        sta LY_IMG
        lda #>(IMG_BUF + 2)
        sta LY_IMG+1
        jsr lay
        ldy cp_j
        clc
+       rts

; Rectangle r_* des octets que `lay` modifie avec les paramètres LY_* (mêmes calculs que lay.s). C = 0 : vide. LY_XB, LY_K0, LY_R0 réglés.
cp_rect:
        lda LY_X                    ; bord gauche, signé : XCO, ou XCO - largeur si retournée
        bit LY_OP
        bpl +
        sec
        sbc LY_LARG
+       sta LY_XB
        lda LY_CL                   ; k0 = max(0, CL - XB)
        sec
        sbc LY_XB
        bpl +
        lda #0
+       sta LY_K0
        lda LY_CR                   ; k1 = min(larg + 1, CR - XB)
        sec
        sbc LY_XB
        beq cg_vide
        bmi cg_vide
        tax
        lda LY_LARG
        clc
        adc #1
        sta LY_K1
        cpx LY_K1
        bcs +
        stx LY_K1
+       lda LY_K0
        cmp LY_K1
        bcs cg_vide
        adc LY_XB                   ; (retenue à 0)
        sta r_a
        lda LY_K1
        clc
        adc LY_XB
        sta r_b
        lda LY_Y                    ; ligne du haut : YCO + 1 - hauteur, sur 16 bits signés
        clc
        adc #1
        sta LY_V
        sec
        sbc LY_HAUT
        sta LY_YT
        lda #0
        sbc #0
        sta LY_YT+1
        lda LY_CU                   ; r0 = max(0, CU - haut) : lignes coupées en haut
        sec
        sbc LY_YT
        sta LY_R0
        lda #0
        sbc LY_YT+1
        bpl +
        lda #0
        sta LY_R0
+       lda LY_R0
        cmp LY_HAUT
        bcs cg_vide
        adc LY_YT
        sta r_t
        lda LY_V                    ; bas = min(YCO + 1, CD)
        cmp LY_CD
        bcc +
        lda LY_CD
+       sta r_h
        lda r_t
        cmp r_h
        bcs cg_vide
        sec
        rts
cg_vide: clc
        rts

; Z = 1 si l'entrée X de la liste mid est provisoire (personnage), 0 si elle reste dans le décor. Garde X. Type 2 (lay + layrsave) :
; provisoire ; 0 (fastlay) : définitive ; 1 (lay) : définitive (bulles des fioles), sauf si l'image d'avant, de type 2 et au même endroit,
; a gardé le fond pour elle (planche en chute, DrawFF).
cp_prov:
        lda POP_midTYP,x
        and #$7F
        cmp #1
        bne +
        lda POP_midX-1,x
        cmp POP_midX,x
        bne ++
        lda POP_midY-1,x
        cmp POP_midY,x
        bne ++
        lda POP_midTYP-1,x
        and #$7F
+       cmp #2
+       rts

; Les personnages de la liste mid, puis tout ce qui a changé, à l'écran.
cp_ecran:
        lda #0
        sta en_n
        ldx #1
cp_m:   cpx POP_midX
        beq +
        bcs cp_mf
+       jsr cp_prov
        bne cp_ms
        ldy en_n
        cpy #ME
        bcs cp_mf
        jsr cp_lit
        beq cp_ms
        stx cp_c
        jsr cp_prep
        ldx cp_c
        bcc cp_ms
        inc en_n
cp_ms:  inx
        bne cp_m
cp_mf:  jsr cp_zones
        jsr cp_reunir
        jsr cp_rendre
        ldx #2 * ME - 1             ; pour l'image suivante
-       .for k := 0, k < NP, k += 2
        lda en_p + k * ME,x
        sta pv_p + k * ME,x
        .next
        lda sp_a,x
        sta pv_a,x
        lda sp_a + 2 * ME,x
        sta pv_a + 2 * ME,x
        dex
        bpl -
        lda en_n
        sta pv_n
        rts

; Prépare le personnage en_n : sp_*, en_st. C = 0 : rien à dessiner.
cp_prep:
        ldy en_n
        ldx en_img,y
        lda en_tab,y
        tay
        lda x_pg,y
        jsr x_ent
        bne +
        clc                         ; image absente
        rts
+       ldy en_n
        jsr cp_ly
        jsr cp_rect
        bcs +
        rts
+       ldy en_n
        lda r_a
        sta sp_a,y
        lda r_b
        sta sp_b,y
        lda r_t
        sta sp_t,y
        lda r_h
        sta sp_h,y
        lda LY_LARG
        sta sp_larg,y
        clc                         ; fin des octets entiers : min(XB + largeur, b)
        adc LY_XB
        cmp r_b
        bcc +
        lda r_b
+       sta sp_bout,y
        lda #0                      ; octets à sauter : r0 lignes, et ce qui est coupé à gauche sauf un octet
        sta cp_w+1
        ldx LY_R0
        beq ++
-       clc
        adc LY_LARG
        bcc +
        inc cp_w+1
+       dex
        bne -
+       clc
        adc x_hdr+2
        sta cp_w
        lda x_hdr+3
        adc cp_w+1
        sta cp_w+1
        lda #0
        ldx LY_K0
        beq +
        dex                         ; octet qui précède la première colonne visible
        lda #1
+       sta sp_pre,y
        lda en_op,y
        bmi cp_ret
        txa
        clc
        adc cp_w
        sta sp_lo,y
        lda cp_w+1
        adc #0
        sta sp_hi,y
        jmp cp_cmp
cp_ret: stx LY_K0                   ; image retournée : la ligne est lue de droite à gauche
        clc
        lda LY_LARG
        sbc LY_K0                   ; largeur - 1 - k
        clc
        adc cp_w
        sta sp_lo,y
        lda cp_w+1
        adc #0
        sta sp_hi,y
cp_cmp: lda #0
        cpy pv_n                    ; identique au personnage de même rang de l'image précédente ?
        bcs cp_st
        tya
        tax
-       lda en_p,x
        cmp pv_p,x
        bne cp_non
        txa
        clc
        adc #ME
        tax
        cpx #NP * ME
        bcc -
        lda #1
        bne cp_st
cp_non: lda #0
cp_st:  sta en_st,y
        sec
        rts

; Zones de départ : personnages, places qu'ils quittent, et le décor changé qui les touche (l'autre va droit à l'écran).
cp_zones:
        ldx #0
        ldy #0
-       cpy en_n
        bcs +
        lda sp_a,y
        sta rz_a,x
        lda sp_b,y
        sta rz_b,x
        lda sp_t,y
        sta rz_t,x
        lda sp_h,y
        sta rz_h,x
        lda en_st,y
        eor #1
        sta rz_d,x
        inx
        iny
        bne -
+       ldy #0
cz_p:   cpy pv_n
        bcs cz_b
        cpy en_n
        bcs +
        lda en_st,y
        bne cz_ps
+       lda pv_a,y
        sta rz_a,x
        lda pv_b,y
        sta rz_b,x
        lda pv_t,y
        sta rz_t,x
        lda pv_h,y
        sta rz_h,x
        lda #1
        sta rz_d,x
        inx
cz_ps:  iny
        bne cz_p
cz_b:   stx rz_n
        ldy #0
cz_l:   cpy bd_n
        bcs cz_f
        ldx rz_n
        beq cz_dir
-       dex
        lda bd_a,y
        cmp rz_b,x
        bcs +
        lda rz_a,x
        cmp bd_b,y
        bcs +
        lda bd_t,y
        cmp rz_h,x
        bcs +
        lda rz_t,x
        cmp bd_h,y
        bcc cz_aj
+       cpx #0
        bne -
cz_dir: lda bd_a,y                  ; loin des personnages
        sta r_a
        lda bd_b,y
        sta r_b
        lda bd_t,y
        sta r_t
        lda bd_h,y
        sta r_h
        sty cp_i
        jsr copie_rect
        ldy cp_i
        iny
        bne cz_l
cz_aj:  ldx rz_n
        cpx #NZ
        bcs cz_plein
        lda bd_a,y
        sta rz_a,x
        lda bd_b,y
        sta rz_b,x
        lda bd_t,y
        sta rz_t,x
        lda bd_h,y
        sta rz_h,x
        lda #1
        sta rz_d,x
        inc rz_n
        iny
        bne cz_l
cz_f:   rts
cz_plein: dex                       ; plus de place : la dernière zone devient tout l'écran
        lda #0
        sta rz_a,x
        sta rz_t,x
        lda #40
        sta rz_b,x
        lda #192
        sta rz_h,x
        lda #1
        sta rz_d,x
        rts

; Réunit les zones qui se touchent, si l'une des deux est à refaire, jusqu'à ce que plus rien ne change.
cp_reunir:
        lda #0
        sta cp_c
        ldx #0
ru_i:   inx                         ; (X = i + 1)
        cpx rz_n
        bcc +
        jmp ru_f
+       stx cp_i
        dex
        lda rz_d,x
        bmi ru_is
        ldy cp_i
ru_j:   lda rz_d,y
        bmi ru_js
        ora rz_d,x
        beq ru_js                   ; toutes deux intactes
        lda rz_a,x
        cmp rz_b,y
        bcs ru_js
        lda rz_a,y
        cmp rz_b,x
        bcs ru_js
        lda rz_t,x
        cmp rz_h,y
        bcs ru_js
        lda rz_t,y
        cmp rz_h,x
        bcs ru_js
        lda rz_a,y                  ; réunion dans X
        cmp rz_a,x
        bcs +
        sta rz_a,x
+       lda rz_b,x
        cmp rz_b,y
        bcs +
        lda rz_b,y
        sta rz_b,x
+       lda rz_t,y
        cmp rz_t,x
        bcs +
        sta rz_t,x
+       lda rz_h,x
        cmp rz_h,y
        bcs +
        lda rz_h,y
        sta rz_h,x
+       lda #1
        sta rz_d,x
        sta cp_c
        lda #$FF
        sta rz_d,y
ru_js:  iny
        cpy rz_n
        bcc ru_j
ru_is:  ldx cp_i
        jmp ru_i
ru_f:   lda cp_c
        beq +
        jmp cp_reunir
+       rts

; Refait à l'écran chaque zone : décor et personnages, ligne par ligne.
cp_rendre:
        lda #0
        sta cp_c
rd_z:   ldx cp_c
        cpx rz_n
        bcc +
        rts
+       lda rz_d,x
        cmp #1
        beq +
        jmp rd_s
+       lda rz_a,x
        sta C_ZA
        sta r_a
        lda rz_b,x
        sta C_ZB
        sta r_b
        lda rz_t,x
        sta C_LIG
        sta r_t
        lda rz_h,x
        sta r_h
        lda #0                      ; personnages de la zone (chacun est tout entier dedans, ou dehors), dans l'ordre
        sta al_n
        sta cp_j                    ; 1 : l'un d'eux a un mode que la boucle rapide ne connaît pas
        tay
rd_m:   cpy en_n
        bcs rd_mf
        lda sp_a,y
        cmp r_a
        bcc rd_mn
        cmp r_b
        bcs rd_mn
        lda sp_t,y
        cmp r_t
        bcc rd_mn
        cmp r_h
        bcs rd_mn
        ldx al_n
        tya
        sta ac_t,x
        inc al_n
        lda en_op,y
        and #5                      ; 1 : OU, 4 : MASQUE
        bne rd_mn
        inc cp_j
rd_mn:  iny
        bne rd_m
rd_mf:  jsr oric_tick               ; compte les passages de T2 par 0 (cadence.s)
        lda cp_j
        beq rd_rap
        jsr copie_rect              ; voie générale : le décor, puis `lay` à l'écran
        jmp rd_gen
rd_rap: lda #$FF
        sta cg_pg
        sta cg_md
        sta cg_di
        lda r_h
        sta z_h
        ; --- tranche de lignes [C_LIG, C_FL) où les personnages présents sont les mêmes
rt_t:   lda z_h
        sta C_FL
        lda #0
        sta ac_n                    ; personnages présents
        ldx al_n
        beq rt_d
-       ldy ac_t-1,x
        lda C_LIG
        cmp sp_h,y
        bcs rt_abs                  ; déjà passé
        cmp sp_t,y
        bcc rt_apr
        inc ac_n
        lda sp_h,y                  ; présent
        cmp C_FL
        bcs +
        sta C_FL
+       lda #1
        bne rt_n
rt_apr: lda sp_t,y                  ; plus bas
        cmp C_FL
        bcs rt_abs
        sta C_FL
rt_abs: lda #0
rt_n:   sta ac_p,y
        dex
        bne -
        lda ac_n
        bne rt_g
rt_d:   lda C_LIG                   ; personne : décor
        sta r_t
        lda C_FL
        sta r_h
        jsr copie_rect
        lda C_FL
        sta C_LIG
        jmp rt_s
rt_g:   lda C_LIG
        sta cp_y
        lda r_a
        sta C_ZA
        ; --- groupe : le personnage le plus à gauche parmi ceux qui restent, et ceux qui le touchent
rt_q:   lda #$FF
        sta C_ZB
        ldx al_n
-       ldy ac_t-1,x
        lda ac_p,y
        cmp #1
        bne +
        lda sp_a,y
        cmp C_ZB
        bcs +
        sta C_ZB                    ; bord gauche
        lda sp_b,y
        sta cp_w                    ; bord droit
        sty cp_i
+       dex
        bne -
        ldy cp_i
        lda #2
        sta ac_p,y
        dec ac_n
rt_e:   lda ac_n                    ; plus personne à réunir au groupe
        beq rt_ef
        ldx al_n
-       ldy ac_t-1,x
        lda ac_p,y
        cmp #1
        bne +
        lda sp_a,y
        cmp cp_w
        bcs +
        lda #2
        sta ac_p,y
        dec ac_n
        lda sp_b,y
        cmp cp_w
        bcc rt_e
        sta cp_w                    ; le groupe s'élargit : on revoit les autres
        bcs rt_e
+       dex
        bne -
rt_ef:  lda cp_w                    ; colonnes du groupe : depuis le groupe précédent ; le dernier va au bord de la zone
        ldx ac_n
        bne +
        lda r_b
+       sta C_ZB
        lda #0
        sta al_g                    ; ses personnages, dans l'ordre de la liste
        tax
-       ldy ac_t,x
        lda ac_p,y
        cmp #2
        bne +
        lda #0
        sta ac_p,y
        tya
        ldy al_g
        sta ac_l,y
        inc al_g
+       inx
        cpx al_n
        bcc -
        lda cp_y
        sta C_LIG
        ; --- bande : les lignes suivantes du groupe, tant que le décor en RAM est d'un seul tenant. Un personnage seul va du décor à l'écran ;
        ; sinon le premier lit le décor, le dernier écrit l'écran, et la bande passe entre eux par IMG_BUF
ba_l:   lda C_FL
        sec
        sbc C_LIG
        sta C_NB
        lda C_LIG
        ldx #OMB_1
        cmp #OMB_1
        bcc +
        ldx #OMB_1 + OMB_2
        cmp #OMB_1 + OMB_2
        bcc +
        ldx #192
+       txa
        sec
        sbc C_LIG
        cmp C_NB
        bcs +
        sta C_NB
+       lda al_g
        cmp #2
        bcc ba_ok
        lda #0                      ; l'image que IMG_BUF contenait (voie générale) est perdue
        sta oda_ci
        lda C_ZB
        sec
        sbc C_ZA
        ldx #$FF
-       inx
        cmp ba_larg,x
        beq +
        bcs -
+       lda ba_larg,x
        sta cp_j
        lda ba_haut,x
        cmp C_NB
        bcs ba_ok
        sta C_NB
ba_ok:  ldx #0
ba_p:   stx cp_i
        txa
        bne +
        ldy C_LIG
        lda olo,y
        sta C_S
        lda ohi,y
        sta C_S+1
        lda #40
        bne ++
+       lda #<IMG_BUF               ; (indice : colonne de l'écran)
        sec
        sbc C_ZA
        sta C_S
        lda #>IMG_BUF
        sbc #0
        sta C_S+1
        lda cp_j
+       sta C_PS
        inx
        cpx al_g
        bcs +
        lda #<IMG_BUF
        sec
        sbc C_ZA
        sta C_D
        lda #>IMG_BUF
        sbc #0
        sta C_D+1
        lda cp_j
        bne ++
+       ldy C_LIG
        lda ylo,y
        sta C_D
        lda yhi,y
        sta C_D+1
        lda #40
+       sta C_PD
        ldx cp_i
        lda ac_l,x
        tax
        jsr cp_passe
        ldx cp_i
        inx
        cpx al_g
        bcc ba_p
        lda C_LIG
        clc
        adc C_NB
        sta C_LIG
        cmp C_FL
        bcs rt_f
        jmp ba_l
rt_f:   jsr oric_tick
        lda ac_n                    ; groupe suivant
        beq rt_s
        lda cp_w
        sta C_ZA
        jmp rt_q
rt_s:   lda C_LIG                   ; tranche suivante
        cmp z_h
        bcs rd_s
        jmp rt_t
rd_s:   inc cp_c
        jmp rd_z

rd_gen: ldy #0                      ; tous les personnages de la zone, dans l'ordre de la liste
-       cpy en_n
        bcs rd_s
        lda sp_a,y
        cmp r_a
        bcc +
        cmp r_b
        bcs +
        lda sp_t,y
        cmp r_t
        bcc +
        cmp r_h
        bcs +
        jsr cp_lay
+       iny
        bne -

ba_larg: .byte 12, 20, 40           ; pas d'une ligne dans IMG_BUF (372 octets), et lignes qui y tiennent
ba_haut: .byte 31, 18, 9

; C_NB lignes du personnage X, de C_S vers C_D (pas : C_PS et C_PD) ; le reste des colonnes de la zone est recopié.
cp_passe:
        jsr cp_regle
        stx C_PX
        lda sp_lo,x
        sta C_PL
        lda sp_hi,x
        sta C_PH
        lda sp_larg,x
        sta C_PW
        lda sp_pre,x
        sta C_PP
        lda C_NB
        sta C_N
cp_ligne:
        lda C_PL                    ; pixels de la ligne ; la ligne suivante est une largeur plus loin
        sta MIA_ADDR0
        clc
        adc C_PW
        sta C_PL
        lda C_PH
        sta MIA_ADDR0+1
        bcc +
        inc C_PH
+       ldy C_ZA                    ; à gauche du personnage
        cpy C_A
        beq cg_deb
-       lda (C_S),y
        sta (C_D),y
        iny
        cpy C_A
        bne -
cg_deb: lda #$40
        sta C_RET
        lda C_PP
        beq cg_go
        ldx MIA_RW0
cg_pr:  lda revtab,x                ; (patché : txa si l'image n'est pas retournée)
        tax
cg_pl:  lda $FF80,x                 ; (page patchée)
        sta C_RET
cg_go:  cpy C_FIN
        beq cg_bout
cg_j:   jmp cg_n                    ; (cible patchée)
cg_n:   ldx MIA_RW0                 ; octets entiers : X = pixels
cg_nh:  lda $FF00,x                 ; (page patchée) partie haute
        ora C_RET
        sta C_V
cg_nl:  lda $FF80,x                 ; (page patchée) partie basse
        sta C_RET
        ldx C_V
        lda (C_S),y
cg_nk:  and keeptab,x               ; (adresse patchée)
        ora C_V
        sta (C_D),y
        iny
        cpy C_FIN
        bne cg_n
        beq cg_bout
cg_r:   ldx MIA_RW0                 ; de même, image retournée
        lda revtab,x
        tax
cg_rh:  lda $FF00,x
        ora C_RET
        sta C_V
cg_rl:  lda $FF80,x
        sta C_RET
        ldx C_V
        lda (C_S),y
cg_rk:  and keeptab,x
        ora C_V
        sta (C_D),y
        iny
        cpy C_FIN
        bne cg_r
cg_bout: cpy C_B                    ; reste du dernier octet
        beq cg_dr
        ldx C_RET
        lda (C_S),y
cg_bk:  and keeptab,x
        ora C_RET
        sta (C_D),y
        iny
cg_dr:  cpy C_ZB                    ; à droite du personnage
        beq +
-       lda (C_S),y
        sta (C_D),y
        iny
        cpy C_ZB
        bne -
+       dec C_N
        beq cg_fin
        lda C_S
        clc
        adc C_PS
        sta C_S
        bcc +
        inc C_S+1
        clc
+       lda C_D
        adc C_PD
        sta C_D
        bcc +
        inc C_D+1
+       jmp cp_ligne
cg_fin: ldx C_PX
        lda C_PL
        sta sp_lo,x
        lda C_PH
        sta sp_hi,x
        rts

; Règle cp_ligne pour le personnage X. Garde X. Seuls changent les réglages qui diffèrent de ceux du personnage précédent.
cg_pg:  .byte $FF                   ; page des tables, mode et sens réglés ($FF : aucun)
cg_md:  .byte $FF
cg_di:  .byte $FF
cp_regle:
        lda sp_a,x
        sta C_A
        lda sp_b,x
        sta C_B
        lda sp_bout,x
        sta C_FIN
        lda en_sh,x                 ; page des tables du décalage
        cmp cg_pg
        beq +
        sta cg_pg
        clc
        adc #>tables
        sta cg_nh+2
        sta cg_nl+2
        sta cg_rh+2
        sta cg_rl+2
        sta cg_pl+2
+       lda en_op,x
        and #1
        cmp cg_md
        beq cr_di
        sta cg_md
        lsr
        ldy #<keeptab               ; MASQUE : halo gardé ; OU : tout est gardé
        lda #>keeptab
        bcc +
        ldy #<c_tout
        lda #>c_tout
+       sty cg_nk+1
        sty cg_rk+1
        sty cg_bk+1
        sta cg_nk+2
        sta cg_rk+2
        sta cg_bk+2
cr_di:  lda en_op,x                 ; image retournée : lue à reculons, bits inversés
        and #$80
        cmp cg_di
        beq cr_ok
        sta cg_di
        asl
        bcs cr_re
        lda #<cg_n
        sta cg_j+1
        lda #>cg_n
        sta cg_j+2
        lda #$8A                    ; txa, nop, nop
        sta cg_pr
        lda #$EA
        sta cg_pr+1
        sta cg_pr+2
        lda #1
        sta MIA_STEP0
cr_ok:  rts
cr_re:  lda #<cg_r
        sta cg_j+1
        lda #>cg_r
        sta cg_j+2
        lda #$BD                    ; lda revtab,x
        sta cg_pr
        lda #<revtab
        sta cg_pr+1
        lda #>revtab
        sta cg_pr+2
        lda #$FF
        sta MIA_STEP0
        rts

c_tout: .fill 128, $7F
; adresse de chaque ligne du décor en RAM
OMB_1 = ($A000 - OMBRE1) / 40      ; lignes dans la première zone
OMB_2 = (OMBRE2_FIN - OMBRE2) / 40
omb_adr .function y
        .endf y < OMB_1 ? OMBRE1 + y * 40 : y < OMB_1 + OMB_2 ? OMBRE2 + (y - OMB_1) * 40 : OMBRE3 + (y - OMB_1 - OMB_2) * 40
olo:    .for y = 0, y < 192, y += 1
        .byte <omb_adr(y)
        .next
ohi:    .for y = 0, y < 192, y += 1
        .byte >omb_adr(y)
        .next
