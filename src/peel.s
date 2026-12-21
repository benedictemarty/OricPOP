; E6.4c-3 : fond sauvegardé sous les personnages (« peel »), et essuyages (« wipes »).
;
; Un personnage dessiné avec le type 2 (lay + layrsave d'origine) laisse derrière lui le fond du rectangle qu'il va
; recouvrir : peel_save, appelée avec les paramètres LY_* de `lay` avant le dessin, copie dans le tampon les octets
; d'écran des colonnes [xl, xr) et des lignes [top, bot) que `lay` peut modifier (image + un octet de décalage,
; découpe comprise). À la trame suivante, peel_restore les remet en place, dans l'ordre inverse.
; Mémoire : le tampon commence juste après le fichier d'images de la salle (peel_base, réglé au chargement) et ne
; dépasse pas PEEL_FIN ; s'il est plein, le fond n'est pas sauvegardé (le personnage laissera une trace).
; Enregistrement : colonne, largeur, ligne du haut, hauteur (4 octets) ; PEEL_MAX enregistrements.
; Utilise les paramètres LY_* en lecture seule et D_SRC, D_DST, D_N, D_T, D_LARG, D_HAUT. (zp.s, decor.s : ylo, yhi)

PEEL_MAX = 6

peel_n:    .byte 0
peel_base: .word 0              ; début du tampon (règle : ROOM_IMG + taille du fichier de la salle)
peel_free: .word 0              ; prochain octet libre
peel_tab:  .fill 4 * PEEL_MAX
pl_xl:     .byte 0
pl_xr:     .byte 0
pl_top:    .byte 0
pl_bot:    .byte 0

; Réinitialise le tampon (et oublie la liste mid de la trame précédente) : à appeler quand l'écran est effacé ou la salle change.
peel_init:
        lda #0
        sta peel_n
        sta PREV_BASE           ; la liste mid mémorisée (scène immobile, drawall.s) est périmée aussi
        lda peel_base
        sta peel_free
        lda peel_base+1
        sta peel_free+1
        rts

; Rectangle des octets d'écran que `lay` peut modifier avec les paramètres LY_* : colonnes [pl_xl, pl_xr), lignes
; [pl_top, pl_bot), D_LARG et D_HAUT. Sortie : C = 1 si le rectangle n'est pas vide. Perd A.
peel_rect:
        ; --- lignes : bot = min(YCO + 1, CD) ; top = max(YCO + 1 - hauteur, CU, 0)
        lda LY_Y
        clc
        adc #1
        bcc +
        lda #255
+       sta D_T                 ; YCO + 1
        cmp LY_CD
        bcc +
        lda LY_CD
+       sta pl_bot
        lda D_T
        sec
        sbc LY_HAUT
        bcs +
        lda #0
+       cmp LY_CU
        bcs +
        lda LY_CU
+       sta pl_top
        lda pl_bot
        cmp pl_top
        beq ps_a
        bcs ps_b
ps_a:   clc
        rts
ps_b:
        ; --- colonnes : xl = max(bord gauche, CL), xr = min(bord gauche + largeur + 1, CR)
        lda LY_OP
        bpl ps_dr
        lda LY_X                ; miroir : LY_X est le bord droit ; bord gauche = X - largeur (peut être négatif)
        sec
        sbc LY_LARG
        bcs ps_xl
        lda #0                  ; négatif : borné par CL >= 0
        jmp ps_xl
ps_dr:  lda LY_X
        bpl ps_xl
        clc                     ; bord gauche négatif (X >= $80, signé) : dernière colonne = X + largeur - 256 + 1, première = 0
        adc LY_LARG
        bcc ps_c                ; toute l'image est à gauche de l'écran
        clc
        adc #1
        ldx #0
        stx D_N
        jmp ps_xr
ps_xl:  sta D_N                 ; bord gauche (borné à 0)
        clc
        adc LY_LARG
        bcs ps_sat
        adc #1
        bcc ps_xr
ps_sat: lda #255
ps_xr:  cmp LY_CR
        bcc +
        lda LY_CR
+       sta pl_xr
        lda D_N
        cmp LY_CL
        bcs +
        lda LY_CL
+       sta pl_xl
        lda pl_xr
        cmp pl_xl
        beq ps_c
        bcs pr_ok
ps_c:   clc
        rts
pr_ok:
        ; --- place disponible : (xr - xl) x (bot - top) octets
        lda pl_xr
        sec
        sbc pl_xl
        sta D_LARG
        lda pl_bot
        sec
        sbc pl_top
        sta D_HAUT
        sec
        rts

; Sauvegarde le fond sous l'image décrite par LY_*. Perd A, X, Y.
peel_save:
        lda peel_n
        cmp #PEEL_MAX
        bcc +
        rts
+       jsr peel_rect
        bcs ps_d
        rts
ps_d:
        lda #0                  ; D_SRC = largeur x hauteur (produit 16 bits)
        sta D_SRC
        sta D_SRC+1
        ldx D_HAUT
-       lda D_SRC
        clc
        adc D_LARG
        sta D_SRC
        bcc +
        inc D_SRC+1
+       dex
        bne -
        lda peel_free
        clc
        adc D_SRC
        sta D_DST               ; fin du tampon après cette sauvegarde
        lda peel_free+1
        adc D_SRC+1
        sta D_DST+1
        bcc ps_e
        rts
ps_e:   lda D_DST+1
        cmp #>PEEL_FIN
        bcc +
        beq ps_f
        rts
ps_f:   lda D_DST
        cmp #<PEEL_FIN
        bcc +
        rts
+       ; --- enregistrement
        lda peel_n
        asl
        asl
        tax
        lda pl_xl
        sta peel_tab,x
        lda D_LARG
        sta peel_tab+1,x
        lda pl_top
        sta peel_tab+2,x
        lda D_HAUT
        sta peel_tab+3,x
        inc peel_n
        ; --- copie écran -> tampon
        lda peel_free
        sta D_SRC
        lda peel_free+1
        sta D_SRC+1
        lda D_DST               ; le tampon libre commence après cette sauvegarde
        sta peel_free
        lda D_DST+1
        sta peel_free+1
        ldx pl_top
-       lda ylo,x
        clc
        adc pl_xl
        sta D_DST
        lda yhi,x
        adc #0
        sta D_DST+1
        ldy #0
-       lda (D_DST),y
        sta (D_SRC),y
        iny
        cpy D_LARG
        bne -
        lda D_SRC
        clc
        adc D_LARG
        sta D_SRC
        bcc +
        inc D_SRC+1
+       inx
        cpx pl_bot
        bne --
ps_rien: rts

; Remet à l'écran les fonds sauvegardés, du dernier au premier, puis vide le tampon.
peel_restore:
        lda #0
        sta cm_pv               ; les fonds ne sont plus ceux d'un redessin par bandes (bandes.s)
        lda peel_n
        bne pr_deb
        jmp pr_fin
pr_deb:
        lda peel_free           ; on remonte le tampon depuis sa fin
        sta D_SRC
        lda peel_free+1
        sta D_SRC+1
pr_enr: dec peel_n
        lda peel_n
        asl
        asl
        tax
        lda peel_tab+1,x
        sta D_LARG
        lda peel_tab+3,x
        sta D_HAUT
        lda peel_tab,x
        sta pl_xl
        lda peel_tab+2,x
        sta pl_top
        ; D_SRC recule de largeur x hauteur
        lda #0
        sta D_N
        sta D_T
        ldy D_HAUT
-       lda D_N
        clc
        adc D_LARG
        sta D_N
        bcc +
        inc D_T
+       dey
        bne -
        lda D_SRC
        sec
        sbc D_N
        sta D_SRC
        lda D_SRC+1
        sbc D_T
        sta D_SRC+1
        ; copie tampon -> écran, ligne par ligne, avec un pointeur de lecture local
        lda D_SRC
        sta pr_lit+1
        lda D_SRC+1
        sta pr_lit+2
        ldx pl_top
pr_lig: lda ylo,x
        clc
        adc pl_xl
        sta D_DST
        lda yhi,x
        adc #0
        sta D_DST+1
        ldy #0
pr_lit: lda $FFFF,y
        sta (D_DST),y
        iny
        cpy D_LARG
        bne pr_lit
        lda pr_lit+1
        clc
        adc D_LARG
        sta pr_lit+1
        bcc +
        inc pr_lit+2
+       inx
        txa
        sec
        sbc pl_top
        cmp D_HAUT
        bne pr_lig
        lda peel_n
        beq pr_fin
        jmp pr_enr
pr_fin: lda peel_base
        sta peel_free
        lda peel_base+1
        sta peel_free+1
        rts

; Essuyages : rectangles de la liste wipe (wipeX colonne, wipeW largeur en octets, wipeY ligne du BAS, wipeH hauteur),
; remplis de noir ($40) et découpés à l'écran.
pw_i:   .byte 0
oda_wipes:
        ldx #1
pw_l:   cpx POP_wipeX
        beq +
        bcs pw_fin
+       stx pw_i
        jsr pw_rect
        bcc pw_suiv
        jsr pw_fill
pw_suiv: ldx pw_i
        inx
        bne pw_l
pw_fin: rts

; Rectangle de l'essuyage X : pl_xl, pl_xr, pl_top, pl_bot, D_LARG ; C = 1 s'il n'est pas vide. Perd A.
pw_rect:
        lda POP_wipeY,x         ; bas = YCO + 1 ; haut = bas - hauteur (0 si négatif) ; bas borné à 192
        clc
        adc #1
        bcc +
        lda #255
+       cmp #193
        bcc +
        lda #192
+       sta pl_bot
        sec
        sbc POP_wipeH,x
        bcs +
        lda #0
+       sta pl_top
        lda POP_wipeX,x         ; colonnes [x, min(x + largeur, 40))
        sta pl_xl
        clc
        adc POP_wipeW,x
        bcs pw_sat
        cmp #41
        bcc pw_xr
pw_sat: lda #40
pw_xr:  sta pl_xr
        lda pl_xl
        cmp pl_xr
        bcs pr_vide
        lda pl_top
        cmp pl_bot
        bcs pr_vide
        lda pl_xr
        sec
        sbc pl_xl
        sta D_LARG
        sec
        rts
pr_vide: clc
        rts

; Remplit de noir ($40) le rectangle pl_* à l'écran. Perd A, X, Y.
pw_fill:
        ldx pl_top
pw_lig: lda ylo,x
        clc
        adc pl_xl
        sta D_DST
        lda yhi,x
        adc #0
        sta D_DST+1
        ldy #0
        lda #$40
-       sta (D_DST),y
        iny
        cpy D_LARG
        bne -
        inx
        cpx pl_bot
        bne pw_lig
        rts
