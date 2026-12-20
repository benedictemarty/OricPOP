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
oda_imm: .byte 0

; Scène immobile : si la liste mid (personnages) est la même qu'à la trame précédente, si elle ne contient que des personnages
; de type 2, s'il n'y a pas d'essuyage et si aucune image de la liste bg (flammes de torche...) ne touche un fond sauvegardé,
; l'écran est déjà juste : on ne remet ni ne redessine rien (si une flamme repasse sur un personnage : on ne remet pas le fond,
; on redessine seulement les personnages par-dessus la flamme, `oda_imm` = 2 ; le prince n'est alors absent que le temps d'une flamme) (le prince ne clignote plus à l'arrêt, et la trame coûte moitié
; moins). La liste fg, qui repasse devant les personnages, est redessinée comme d'habitude (ses images sont idempotentes).
; Mémoire de la trame précédente : PREV_BASE (nombre d'entrées, puis 11 colonnes de PREV_MAX + 1 octets), fournie par
; l'inclusion (la fin de la zone des images de la salle).
PREV_MAX = 4
PREV_COL = PREV_MAX + 1

oda_idem:
        lda POP_wipeX
        bne oi_non
        lda POP_midX
        beq oi_non
        cmp PREV_BASE
        bne oi_non
        cmp #PREV_MAX + 1
        bcs oi_non
        tax
oi_c:   lda POP_midTYP,x
        and #$7F
        cmp #2
        bne oi_non
        lda POP_midX,x
        cmp PREV_BASE + 1,x
        bne oi_non
        lda POP_midOFF,x
        cmp PREV_BASE + 1 + PREV_COL,x
        bne oi_non
        lda POP_midY,x
        cmp PREV_BASE + 1 + 2 * PREV_COL,x
        bne oi_non
        lda POP_midIMG,x
        cmp PREV_BASE + 1 + 3 * PREV_COL,x
        bne oi_non
        lda POP_midOP,x
        cmp PREV_BASE + 1 + 4 * PREV_COL,x
        bne oi_non
        lda POP_midTYP,x
        cmp PREV_BASE + 1 + 5 * PREV_COL,x
        bne oi_non
        lda POP_midTAB,x
        cmp PREV_BASE + 1 + 6 * PREV_COL,x
        bne oi_non
        lda POP_midCU,x
        cmp PREV_BASE + 1 + 7 * PREV_COL,x
        bne oi_non
        lda POP_midCD,x
        cmp PREV_BASE + 1 + 8 * PREV_COL,x
        bne oi_non
        lda POP_midCL,x
        cmp PREV_BASE + 1 + 9 * PREV_COL,x
        bne oi_non
        lda POP_midCR,x
        cmp PREV_BASE + 1 + 10 * PREV_COL,x
        bne oi_non
        dex
        bne oi_c
        sec                         ; même liste mid
        rts
oi_non: clc
        rts

; Mémorise la liste mid pour la trame suivante (au-delà de PREV_MAX entrées : $FF, jamais égal).
oda_memo:
        lda POP_midX
        cmp #PREV_MAX + 1
        bcc om_ok
        lda #$FF
        sta PREV_BASE
        rts
om_ok:  sta PREV_BASE
        tax
        beq om_f
om_k:   lda POP_midX,x
        sta PREV_BASE + 1,x
        lda POP_midOFF,x
        sta PREV_BASE + 1 + PREV_COL,x
        lda POP_midY,x
        sta PREV_BASE + 1 + 2 * PREV_COL,x
        lda POP_midIMG,x
        sta PREV_BASE + 1 + 3 * PREV_COL,x
        lda POP_midOP,x
        sta PREV_BASE + 1 + 4 * PREV_COL,x
        lda POP_midTYP,x
        sta PREV_BASE + 1 + 5 * PREV_COL,x
        lda POP_midTAB,x
        sta PREV_BASE + 1 + 6 * PREV_COL,x
        lda POP_midCU,x
        sta PREV_BASE + 1 + 7 * PREV_COL,x
        lda POP_midCD,x
        sta PREV_BASE + 1 + 8 * PREV_COL,x
        lda POP_midCL,x
        sta PREV_BASE + 1 + 9 * PREV_COL,x
        lda POP_midCR,x
        sta PREV_BASE + 1 + 10 * PREV_COL,x
        dex
        bne om_k
om_f:   rts

; C = 1 si aucune image de la liste bg ne recouvre un des rectangles de peel_tab (colonnes [col, col + largeur),
; lignes [haut, haut + hauteur)) ; une image est (X, Y = ligne du bas) de largeur w et de hauteur h.
od_x:   .byte 0
od_y:   .byte 0
od_w:   .byte 0
od_h:   .byte 0
od_t:   .byte 0
od_t2:  .byte 0
od_b:   .byte 0

oda_bgdisj:
        ldx #1
od_e:   cpx POP_bgX
        beq od_e1
        bcs od_ok
od_e1:  stx oda_x
        lda POP_bgIMG,x
        jsr oda_cherche
        bcs od_next
        ldy #2
        lda (D_HDR),y
        sta od_w
        iny
        lda (D_HDR),y
        sta od_h
        ldx oda_x
        lda POP_bgX,x
        sta od_x
        lda POP_bgY,x
        sta od_y
        jsr od_rects                ; C = 1 : l'image ne touche aucun fond sauvegardé
        bcc od_hit
od_next: ldx oda_x
        inx
        bne od_e
od_ok:  sec
        rts
od_hit: clc                         ; recouvrement : pas de scène immobile
        rts

od_rects:
        lda peel_n
        beq od_libre
        asl
        asl
        tax
od_r:   dex                         ; X pointe sur la fin de l'enregistrement j + 1, on le ramène au début du j
        dex
        dex
        dex
        lda peel_tab,x              ; colonnes disjointes : X >= col + largeur, ou X + w <= col
        clc
        adc peel_tab + 1,x
        sta od_t
        lda od_x
        cmp od_t
        bcs od_rn
        clc
        adc od_w
        cmp peel_tab,x
        beq od_rn
        bcc od_rn
        lda od_y                    ; lignes disjointes : Y < haut, ou Y + 1 - h >= bas
        cmp peel_tab + 2,x
        bcc od_rn
        lda peel_tab + 2,x
        clc
        adc peel_tab + 3,x
        sta od_b
        lda od_y
        sec
        sbc od_h
        sta od_t
        lda #0
        sbc #0
        sta od_t2
        inc od_t
        bne +
        inc od_t2
+       lda od_t2
        bmi od_touche
        bne od_rn
        lda od_t
        cmp od_b
        bcs od_rn
od_touche: clc
        rts
od_rn:  cpx #0
        bne od_r
od_libre: sec
        rts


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
        lda #0
        sta oda_imm
        jmp oda_wp
oda_rest: jsr oda_idem             ; personnages inchangés depuis la trame précédente ? (C = 1)
        lda #0
        sta oda_imm
        bcc oda_norm
        jsr oda_bgdisj              ; oui ; une image bg (flamme) touche-t-elle un fond sauvegardé ? (C = 1 : non)
        lda #1                      ; 1 : rien à remettre ni à redessiner
        bcs oda_i
        lda #2                      ; 2 : les flammes repassent sur le prince : on le redessine par-dessus, sans remise du fond
oda_i:  sta oda_imm
        jmp oda_bg
oda_norm:
        jsr oda_preload             ; l'image du premier personnage est lue sur la clé avant d'effacer l'ancien
        lda POP_wipeX
        bne oda_n1
        jsr oda_bgdisj              ; C = 1 : aucune image bg ne touche un fond sauvegardé
        bcc oda_n1
        jsr oda_bgl                 ; bg (flammes) d'abord : le prince est encore à l'écran pendant ce temps
        jsr oda_cmp_elig            ; C = 1 : un seul personnage, en tête de la liste mid : redessin par bandes (bandes.s)
        bcc oda_n2
        lda #1
        sta oda_cmp
        jsr oda_mid
        lda #0
        sta oda_cmp
        jsr oda_memo
        jmp oda_apres_mid
oda_n2: jsr peel_restore
        jmp oda_f0
oda_n1: jsr peel_restore            ; sinon on remet les fonds que les personnages recouvraient
        jsr oda_wcomp               ; rectangles essuyés composés hors écran puis posés d'un coup (C = 1) ; le reste de bg suit
        bcs oda_bg
oda_wp: jsr oda_wipes
oda_bg: jsr oda_bgl
        jmp oda_f0
oda_bgl: ldx #1
oda_b:  cpx POP_bgX
        beq oda_b1
        bcs oda_bgfin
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
oda_bgfin: rts
oda_f0: lda oda_imm
        cmp #1
        beq oda_apres_mid
        jsr oda_mid
        jsr oda_memo
oda_apres_mid:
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
        lda oda_ei                  ; image d'un personnage : lue sur la clé (sauf si IMG_BUF la contient déjà)
        and #$7F
        tax
        lda oda_tab
        jsr oda_charge
        bcc +
        lda oda_cmp                 ; image illisible : l'ancien fond est tout de même remis
        beq om_nr
        jmp peel_restore
om_nr:  rts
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
        bne om_nl
        lda oda_imm                 ; image 2 : le fond sauvegardé est déjà celui de ce personnage
        cmp #2
        beq om_nl
        lda oda_cmp                 ; redessin par bandes : remise de l'ancien fond, sauvegarde du nouveau et dessin ensemble
        bne om_cmp
        jsr peel_save
om_nl:  jmp lay
om_cmp: jmp cmp_draw

; C = 1 si le redessin par bandes est possible : au plus un fond sauvegardé, la première entrée non vide de la liste mid est un
; personnage de type 2 (rien à remettre sous elle) et c'est le seul.
oda_cmp: .byte 0                    ; 1 pendant ce redessin
oda_cmp_elig:
        lda peel_n
        cmp #2
        bcs ce_non
        ldx #1
ce_l:   cpx POP_midX
        beq ce_1
        bcs ce_non
ce_1:   lda POP_midIMG,x
        and #$7F
        beq ce_n
        lda POP_midTYP,x
        bpl ce_non
        and #$7F
        cmp #2
        bne ce_non
ce_2:   inx
        cpx POP_midX
        beq ce_3
        bcs ce_ok
ce_3:   lda POP_midIMG,x
        and #$7F
        beq ce_2
        lda POP_midTYP,x
        bpl ce_2
        and #$7F
        cmp #2
        bne ce_2
ce_non: clc
        rts
ce_n:   inx
        jmp ce_l
ce_ok:  sec
        rts

; Charge l'image X de la table A dans IMG_BUF, sauf si elle y est déjà (préchargée avant l'effacement). Carry = 1 : échec.
oda_ct: .byte 0
oda_ci: .byte 0                     ; 0 : IMG_BUF ne contient rien de valable
oda_charge:
        cpx oda_ci
        bne ch_non
        cmp oda_ct
        bne ch_non
        clc                         ; déjà chargée
        rts
ch_non: sta oda_ct
        stx oda_ci
        jsr charger_image
        bcc ch_ok
        lda #0
        sta oda_ci
        sec
ch_ok:  rts

; Précharge l'image du premier personnage de la liste mid (type 2 : image d'une table de personnage).
oda_preload:
        ldx POP_midX
        beq op_fin
op_l:   lda POP_midTYP,x
        bpl op_n
        lda POP_midIMG,x
        and #$7F
        beq op_n
        pha
        lda POP_midTAB,x
        tax
        pla
        stx oda_t
        tax
        lda oda_t
        jmp oda_charge
op_n:   dex
        bne op_l
op_fin: rts
oda_t:  .byte 0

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

; ---------------------------------------------------------------------------------------------------------
; Essuyages sans trou noir : pour chaque rectangle essuyé, les images bg sont posées dans WBUF (sur du noir), coupées au rectangle
; (decor.s s_buf), puis le rectangle est recopié à l'écran d'un coup. Les images bg sont ensuite rejouées en entier à l'écran
; (comme avant) pour celles qui ne sont dans aucun rectangle. Un rectangle de plus de 2 Ko est essuyé à l'écran.
; Sortie : C = 1 si les essuyages sont faits.
wc_i:   .byte 0
wc_a:   .word 0
oda_wcomp:
        lda POP_wipeX
        bne wc_0
        jmp wc_non
wc_0:   ldx #1
wc_l:   cpx POP_wipeX
        beq wc_p
        bcc wc_p
        jmp wc_ok
wc_p:   stx wc_i
        jsr pw_rect
        bcs wc_y
        jmp wc_n
wc_y:
        lda pl_xl
        sta DB_XL
        lda pl_xr
        sta DB_XR
        lda pl_top
        sta DB_TOP
        lda pl_bot
        sta DB_BOT
        lda D_LARG
        sta DB_W
        lda #0                      ; aire = largeur x hauteur
        sta wc_a
        sta wc_a+1
        lda pl_bot
        sec
        sbc pl_top
        tax
-       lda wc_a
        clc
        adc DB_W
        sta wc_a
        bcc +
        inc wc_a+1
+       dex
        bne -
        lda wc_a+1
        cmp #8
        bcc wc_c
        jsr pw_fill                 ; trop grand : essuyé à l'écran
        jmp wc_n
wc_c:   lda #<WBUF                  ; tampon noir
        sta D_DST
        lda #>WBUF
        sta D_DST+1
        ldy #0
        lda #$40
        ldx wc_a+1
        beq wc_f2
wc_f1:  sta (D_DST),y
        iny
        bne wc_f1
        inc D_DST+1
        dex
        bne wc_f1
wc_f2:  cpy wc_a
        beq wc_f3
        sta (D_DST),y
        iny
        jmp wc_f2
wc_f3:  lda #1                      ; images bg coupées au rectangle, posées dans le tampon
        sta DB_ON
        jsr oda_bgl
        lda #0
        sta DB_ON
        lda #<WBUF                  ; tampon -> écran
        sta D_SRC
        lda #>WBUF
        sta D_SRC+1
        ldx DB_TOP
wc_r:   lda ylo,x
        clc
        adc DB_XL
        sta D_DST
        lda yhi,x
        adc #0
        sta D_DST+1
        ldy #0
-       lda (D_SRC),y
        sta (D_DST),y
        iny
        cpy DB_W
        bne -
        lda D_SRC
        clc
        adc DB_W
        sta D_SRC
        bcc +
        inc D_SRC+1
+       inx
        cpx DB_BOT
        bne wc_r
wc_n:   ldx wc_i
        inx
        jmp wc_l
wc_ok:  sec
        rts
wc_non: clc
        rts
