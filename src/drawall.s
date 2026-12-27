; DRAWALL de l'Oric : dessine les listes que le code d'origine a construites en mémoire (colonnes POP_xxX, POP_xxY... : l'octet 0 donne le
; nombre d'entrées, les entrées vont de 1 à n).
;   wipe : rectangles à noircir ; bg, fg : images de décor ; mid : personnages, et images décalées ou découpées.
; Le décor est dessiné en RAM ; l'écran reçoit ensuite le décor et les personnages ensemble (compo.s). Les avant-plans (fg) repassent
; enfin sur ce qui vient d'être refait.
; Image de décor : bit 7 = table (0 BGTAB1, 1 BGTAB2), bits 0-6 = numéro, dans le répertoire de la salle en XRAM (loci.s, x_decor).
; Type d'une entrée mid : bits 0-6 = 0 « fastlay » (ni décalage ni découpe), 1 « lay » (dessin définitif : fait partie du décor), 2 « lay +
; layrsave » (personnage, effacé à l'image suivante) ; bit 7 = image d'une table de personnage, sinon de décor.
; Définitions attendues : POP_genCLS, POP_bgX... (symboles d'origine). Perd A, X, Y et la page zéro de zp.s (D_*).

oda_x:    .byte 0
oda_mini: .byte 1, 0, 0, 0, 0     ; liste d'une entrée pour `salle`
oda_chg:  .byte 0                 ; 1 : le décor a changé (autre chose que des flammes)

; La page zéro $C0-$FF sert aux routines de dessin ET aux variables du code d'origine (VisScrn en $CB, ...) :
; l'entrée publique la sauvegarde et la rétablit (64 octets, environ 1 200 cycles).
oric_drawall:
        ldx #$0F
-       lda $C0,x
        sta oda_zp,x
        lda $D0,x
        sta oda_zp+$10,x
        lda $E0,x
        sta oda_zp+$20,x
        lda $F0,x
        sta oda_zp+$30,x
        dex
        bpl -
        jsr oda_core
        ldx #$0F
-       lda oda_zp,x
        sta $C0,x
        lda oda_zp+$10,x
        sta $D0,x
        lda oda_zp+$20,x
        sta $E0,x
        lda oda_zp+$30,x
        sta $F0,x
        dex
        bpl -
        rts
oda_zp: .fill 64

oda_core:
        lda #0
        sta bd_n
        sta oda_chg
        jsr vers_ombre
        lda #<bd_note               ; chaque image de décor dessinée est notée : à recopier à l'écran
        ldx #>bd_note
        jsr oda_crochet
        lda POP_genCLS
        beq oda_wp
        lda #0                      ; écran effacé : plus de personnages, images de la salle changées
        sta pv_n
        sta oda_ci
        jsr oda_plein
        jsr ombre_noir
        inc oda_chg
oda_wp: ldx #1                      ; essuyages
-       cpx POP_wipeX
        beq +
        bcs oda_bg
+       stx oda_x
        jsr pw_rect
        bcc +
        jsr bd_note
        jsr ombre_noir
        lda #1
        sta oda_chg
+       ldx oda_x
        inx
        bne -
oda_bg: ldx #1                      ; images de fond
oda_b:  cpx POP_bgX
        beq +
        bcs oda_mi
+       lda POP_bgIMG,x
        jsr oda_flamme
        beq +
        ldy #1
        sty oda_chg
+       lda POP_bgIMG,x
        sta oda_mini+1
        lda POP_bgX,x
        sta oda_mini+2
        lda POP_bgY,x
        sta oda_mini+3
        lda POP_bgOP,x
        sta oda_mini+4
        jsr oda_un
        ldx oda_x
        inx
        bne oda_b
oda_mi: lda #0                      ; images définitives de la liste mid
        sta en_n
        ldx #1
-       cpx POP_midX
        beq +
        bcs oda_fd
+       jsr cp_prov
        beq oda_ms
        jsr cp_lit
        beq oda_ms
        stx oda_x
        ldy #0
        jsr cp_lay
        bcs +
        jsr cp_rect
        bcc +
        jsr bd_note
        lda #1
        sta oda_chg
+       ldx oda_x
oda_ms: inx
        bne -
oda_fd: lda #<s_rien
        ldx #>s_rien
        jsr oda_crochet
        lda oda_chg                 ; décor changé : il comprend aussi ses avant-plans
        beq +
        jsr oda_fg
+       jsr vers_ecran
        lda POP_genCLS
        beq oda_pe
        lda #0                      ; écran entier, et la bande du bas en noir (elle a pu porter un message)
        sta bd_n
        sta oda_chg
        jsr oda_plein
        jsr copie_rect
        lda #$40
        ldx #0
-       sta ECRAN + 192 * LIGNE,x
        sta ECRAN + 200 * LIGNE - 256,x
        inx
        bne -
oda_pe: jsr cp_ecran                ; personnages et décor changé
        lda oda_chg                 ; avant-plans : tous si le décor a changé, sinon ceux qui touchent ce qui a été refait
        bne oda_fg
        lda #<bd_filtre
        ldx #>bd_filtre
        jsr oda_crochet
oda_fg: ldx #1
oda_f:  cpx POP_fgX
        beq +
        bcs oda_fin
+       lda POP_fgIMG,x
        sta oda_mini+1
        lda POP_fgX,x
        sta oda_mini+2
        lda POP_fgY,x
        sta oda_mini+3
        lda POP_fgOP,x
        sta oda_mini+4
        jsr oda_un
        ldx oda_x
        inx
        bne oda_f
oda_fin: rts

; Dessine l'image de décor décrite par oda_mini (une liste d'une entrée pour decor.s). X est gardé dans oda_x.
oda_un: stx oda_x
        lda #<(oda_mini+1)
        sta D_LST
        lda #>(oda_mini+1)
        sta D_LST+1
        lda #1
        sta D_N
        jmp s_ent

oda_crochet:
        sta s_cr+1
        stx s_cr+2
        rts

oda_plein:                          ; r_* = tout l'écran
        lda #0
        sta r_a
        sta r_t
        lda #40
        sta r_b
        lda #192
        sta r_h
        rts

; Z = 1 si l'image A est une flamme de torche ($52 à $56, $61 à $64) : elle change à chaque image. Garde X.
oda_flamme:
        ldy #8
-       cmp oda_fl,y
        beq +
        dey
        bpl -
+       rts
oda_fl: .byte $52, $53, $54, $55, $56, $61, $62, $63, $64

; Rectangle r_* de l'essuyage X (wipeX colonne, wipeW largeur en octets, wipeY ligne du BAS, wipeH hauteur) ; C = 1 s'il n'est pas vide.
pw_rect:
        lda POP_wipeY,x             ; bas = YCO + 1, borné à 192 ; haut = bas - hauteur (0 si négatif)
        clc
        adc #1
        bcc +
        lda #255
+       cmp #193
        bcc +
        lda #192
+       sta r_h
        sec
        sbc POP_wipeH,x
        bcs +
        lda #0
+       sta r_t
        lda POP_wipeX,x             ; colonnes [x, min(x + largeur, 40))
        sta r_a
        clc
        adc POP_wipeW,x
        bcs pw_sat
        cmp #41
        bcc +
pw_sat: lda #40
+       sta r_b
        lda r_a
        cmp r_b
        bcs pw_vide
        lda r_t
        cmp r_h
        bcs pw_vide
        sec
        rts
pw_vide: clc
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
