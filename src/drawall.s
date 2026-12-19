; E6.4c-1 : DRAWALL de l'Oric. Parcourt les listes de dessin que le code d'origine a construites en mémoire
; (bg puis fg : colonnes `POP_bgX`, `POP_bgY`, `POP_bgIMG`, `POP_bgOP`, l'octet 0 de chaque colonne donne le nombre
; d'entrées, les entrées vont de 1 à n) et pose chaque image de décor avec `salle` (decor.s).
; Image : bit 7 = table (0 BGTAB1, 1 BGTAB2), bits 0-6 = numéro, cherchés dans l'en-tête du fichier d'images de la
; salle (tools/images_oric.py). Une image absente du fichier est ignorée.
; Définitions attendues : ROOM_IMG (adresse du fichier), POP_genCLS, POP_bgX..., POP_fgX... (symboles d'origine).
; Perd A, X, Y et la page zéro de zp.s (D_*).

oda_x:  .byte 0
oda_tb: .byte 0
oda_ex: .byte 0
oda_ey: .byte 0
oda_ei: .byte 0
oda_eo: .byte 0
oda_mini: .byte 1, 0, 0, 0, 0       ; liste d'une entrée pour `salle`

; La page zéro $C0-$FF sert aux routines de dessin ET aux variables du code d'origine (VisScrn en $CB, ...) :
; l'entrée publique la sauvegarde et la rétablit (64 octets, environ 700 cycles).
oric_drawall:
        ldx #$3F
-       lda $C0,x
        sta oda_zp,x
        dex
        bpl -
        jsr oda_core
        ldx #$3F
-       lda oda_zp,x
        sta $C0,x
        dex
        bpl -
        rts
oda_zp: .fill 64

oda_core:
        lda #<ROOM_IMG
        sta D_IMG
        lda #>ROOM_IMG
        sta D_IMG+1
        jsr s_dat                   ; D_DAT : début des pixels, valable pour toutes les entrées
        lda POP_genCLS
        beq oda_rest
        jsr oda_cls                 ; écran effacé : les fonds sauvegardés sont périmés
        jsr peel_init
        jmp oda_wp
oda_rest: jsr peel_restore         ; sinon on remet les fonds que les personnages recouvraient
oda_wp: jsr oda_wipes
oda_bg: ldx #1
oda_b:  cpx POP_bgX
        beq oda_b1
        bcs oda_f0
oda_b1: stx oda_x
        lda POP_bgX,x
        sta oda_ex
        lda POP_bgY,x
        sta oda_ey
        lda POP_bgIMG,x
        sta oda_ei
        lda POP_bgOP,x
        sta oda_eo
        jsr oda_un
        ldx oda_x
        inx
        bne oda_b
oda_f0: jsr oda_mid
        ldx #1
oda_f:  cpx POP_fgX
        beq oda_f1
        bcs oda_fin
oda_f1: stx oda_x
        lda POP_fgX,x
        sta oda_ex
        lda POP_fgY,x
        sta oda_ey
        lda POP_fgIMG,x
        sta oda_ei
        lda POP_fgOP,x
        sta oda_eo
        jsr oda_un
        ldx oda_x
        inx
        bne oda_f
oda_fin: rts

; Une entrée : cherche (table, numéro) dans l'en-tête du fichier (n entrées de 6 octets, n jusqu'à 255), puis
; entre dans salle (decor.s) avec D_HDR sur l'en-tête trouvé et une liste d'une entrée.
oda_un: lda oda_ei
        jsr oda_cherche
        bcs oda_non
        lda oda_ex
        sta oda_mini+2
        lda oda_ey
        sta oda_mini+3
        lda oda_eo
        sta oda_mini+4
        lda #<(oda_mini+1)
        sta D_LST
        lda #>(oda_mini+1)
        sta D_LST+1
        lda #1
        sta D_N
        jmp s_ent2
oda_non: rts

; Efface l'écran hires : 200 lignes de 40 octets (8000 octets = 31 pages et 64 octets), en blanc ($40).
oda_cls:
        lda #<ECRAN
        sta D_DST
        lda #>ECRAN
        sta D_DST+1
        ldx #31
        lda #$40
        ldy #0
oda_c:  sta (D_DST),y
        iny
        bne oda_c
        inc D_DST+1
        dex
        bne oda_c
oda_c2: sta (D_DST),y               ; les 64 derniers octets (lignes 198 et 199)
        iny
        cpy #64
        bne oda_c2
        rts

; ---------------------------------------------------------------------------------------------------------
; Liste mid : personnages et images décalées (midX, midOFF, midY, midIMG, midOP, midTYP, midTAB, midCU, midCD,
; midCL, midCR). Type : bits 0-6 = 0 pour « fastlay » (ni décalage ni découpe), bit 7 = image d'une table de
; personnage (sinon : image de décor du fichier de la salle). Mode : bits 0-6 (0 ET, 1 OU, 2 STA, 3 ombre, 4 MASQUE),
; bit 7 = image retournée. Les personnages sont lus un par un sur la clé (charger_image) dans IMG_BUF.
oda_off: .byte 0
oda_ty:  .byte 0
oda_tab: .byte 0
oda_cu:  .byte 0
oda_cd:  .byte 0
oda_cl:  .byte 0
oda_cr:  .byte 0
oda_sh:  .byte 0, 1, 2, 3, 3, 4, 5      ; décalage Apple (0 à 6 pixels de 7) -> décalage Oric (pixels de 6)

oda_mid:
        ldx #1
om_l:   cpx POP_midX
        beq om_1
        bcs om_fin
om_1:   stx oda_x
        lda POP_midIMG,x
        and #$7F
        beq om_n                    ; image 0 : rien
        lda POP_midIMG,x
        sta oda_ei
        lda POP_midX,x
        sta oda_ex
        lda POP_midY,x
        sta oda_ey
        lda POP_midOP,x
        sta oda_eo
        lda POP_midOFF,x
        sta oda_off
        lda POP_midTYP,x
        sta oda_ty
        lda POP_midTAB,x
        sta oda_tab
        lda POP_midCU,x
        sta oda_cu
        lda POP_midCD,x
        sta oda_cd
        lda POP_midCL,x
        sta oda_cl
        lda POP_midCR,x
        sta oda_cr
        jsr oda_un_mid
om_n:   ldx oda_x
        inx
        bne om_l
om_fin: rts

oda_un_mid:
        lda oda_ty
        and #$7F
        bne om_lay
        lda #0                      ; fastlay : image au pixel près de l'octet, pleine fenêtre, table 0
        sta oda_off
        sta oda_cu
        sta oda_cl
        sta oda_tab
        lda #192
        sta oda_cd
        lda #40
        sta oda_cr
om_lay: lda oda_ty
        bmi om_perso
        ; image de décor : dans le fichier de la salle
        lda oda_ei
        jsr oda_cherche
        bcc +
        rts                         ; absente du fichier
+       ldy #2
        lda (D_HDR),y
        sta LY_LARG
        iny
        lda (D_HDR),y
        sta LY_HAUT
        iny
        lda (D_HDR),y               ; pixels = D_DAT + position
        clc
        adc D_DAT
        sta LY_IMG
        iny
        lda (D_HDR),y
        adc D_DAT+1
        sta LY_IMG+1
        jmp om_param
om_perso:
        lda oda_ei                  ; image d'un personnage : lue sur la clé
        and #$7F
        tax
        lda oda_tab
        jsr charger_image
        bcc +
        rts
+       lda IMG_BUF
        sta LY_LARG
        lda IMG_BUF+1
        sta LY_HAUT
        lda #<(IMG_BUF+2)
        sta LY_IMG
        lda #>(IMG_BUF+2)
        sta LY_IMG+1
om_param:
        lda oda_ex
        sta LY_X
        lda oda_ey
        sta LY_Y
        ldx oda_off
        lda oda_sh,x
        sta LY_SH
        lda oda_eo
        and #$7F
        cmp #3                      ; ombre (XOR) : pas encore portée, dessinée en OU
        bne +
        lda #1
+       sta D_T
        lda oda_eo
        and #$80
        ora D_T
        sta LY_OP
        lda oda_cl
        sta LY_CL
        lda oda_cr
        sta LY_CR
        lda oda_cu
        sta LY_CU
        lda oda_cd
        sta LY_CD
        lda oda_ty                  ; type 2 : lay + layrsave (fond sauvegardé avant le dessin)
        and #$7F
        cmp #2
        bne +
        jsr peel_save
+       jmp lay

; Cherche l'image A (bit 7 = table) dans l'en-tête du fichier de la salle : carry = 0 et D_HDR sur son en-tête.
oda_cherche:
        sta D_T
        asl                         ; bit 7 -> retenue
        lda #0
        rol
        sta oda_tb
        lda D_T
        and #$7F
        sta D_T
        ldy #0
        lda (D_IMG),y
        beq oc_non
        sta D_N
        lda D_IMG
        clc
        adc #1
        sta D_HDR
        lda D_IMG+1
        adc #0
        sta D_HDR+1
oc_s:   ldy #0
        lda (D_HDR),y
        cmp oda_tb
        bne oc_n
        iny
        lda (D_HDR),y
        cmp D_T
        beq oc_ok
oc_n:   lda D_HDR
        clc
        adc #6
        sta D_HDR
        bcc oc_n2
        inc D_HDR+1
oc_n2:  dec D_N
        bne oc_s
oc_non: sec
        rts
oc_ok:  clc
        rts
