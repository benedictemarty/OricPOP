; E8 : redessin du personnage par bandes de lignes (moins de clignotement du prince en mouvement).
; Voie ordinaire : tout l'ancien fond est remis (le prince disparaît), puis `lay` redessine le nouveau prince : il reste absent
; ~30 000 cycles. Ici, pour chaque bande de BANDE lignes couvrant l'ancien et le nouveau rectangle : on remet l'ancien fond de
; la bande, on sauvegarde le fond du nouveau rectangle dans la bande, puis `lay` dessine la bande (fenêtre LY_CU/LY_CD).
; Deux emplacements de SLOT octets dans le tampon peel alternent (ancien fond / nouveau fond).
; Appelé par drawall.s à la place de `peel_save` + `lay` quand `oda_cmp` = 1 (au plus un ancien fond sauvegardé).
; Entrée : paramètres LY_*. Perd A, X, Y et D_*.

BANDE = 6
SLOT = $150                     ; plus grand rectangle de prince : 328 octets

; deux enregistrements de 6 octets : ancien (+0) et nouveau (+6) : colonne, largeur, ligne, fin, adresse du tampon
cm_s:    .fill 12
cm_a:    .word 0
cm_na:   .word 0
cm_l0:   .byte 0
cm_l1:   .byte 0
cm_um:   .byte 0
cm_cu:   .byte 0
cm_cd:   .byte 0
cm_dir:  .byte 0

; cm_a = A x X
cm_mul: sta D_T
        lda #0
        sta cm_a
        sta cm_a+1
        cpx #0
        beq +
-       lda cm_a
        clc
        adc D_T
        sta cm_a
        bcc ++
        inc cm_a+1
+       dex
        bne -
+       rts

cmp_draw:
        jsr peel_rect
        bcs +
        jmp peel_restore        ; rien à dessiner
+       lda pl_xl               ; nouvel enregistrement
        sta cm_s+6
        lda D_LARG
        sta cm_s+7
        lda pl_top
        sta cm_s+8
        lda pl_bot
        sta cm_s+9
        ldx D_HAUT
        jsr cm_mul
        lda cm_a
        sta cm_na
        lda cm_a+1
        sta cm_na+1
        cmp #>SLOT
        bcc cd_go
        bne cd_non
        lda cm_a
        cmp #<SLOT
        bcc cd_go
cd_non: jsr peel_restore        ; voie ordinaire
        jsr peel_save
        jmp lay
cd_go:  lda #0                  ; ancien enregistrement (vide s'il n'y a pas de fond sauvegardé)
        ldx #5
-       sta cm_s,x
        dex
        bpl -
        lda peel_n
        beq cd_nv
        lda peel_tab
        sta cm_s
        lda peel_tab+1
        sta cm_s+1
        lda peel_tab+2
        sta cm_s+2
        clc
        adc peel_tab+3
        sta cm_s+3
        lda peel_tab+1
        ldx peel_tab+3
        jsr cm_mul
        lda peel_free           ; début de l'ancien fond = fin - aire
        sec
        sbc cm_a
        sta cm_s+4
        lda peel_free+1
        sbc cm_a+1
        sta cm_s+5
cd_nv:  lda peel_base           ; nouvel emplacement : l'autre
        sta cm_s+10
        lda peel_base+1
        sta cm_s+11
        lda cm_s+4
        cmp peel_base
        bne cd_l
        lda cm_s+5
        cmp peel_base+1
        bne cd_l
        lda cm_s+10
        clc
        adc #<SLOT
        sta cm_s+10
        lda cm_s+11
        adc #>SLOT
        sta cm_s+11
cd_l:   lda LY_CU               ; fenêtre de découpe d'origine
        sta cm_cu
        lda LY_CD
        sta cm_cd
        lda cm_s+8              ; bandes de min(hauts) à max(bas)
        sta cm_l0
        lda cm_s+9
        sta cm_um
        lda peel_n
        beq cd_b
        lda cm_s+2
        cmp cm_l0
        bcs +
        sta cm_l0
+       lda cm_s+3
        cmp cm_um
        bcc cd_b
        sta cm_um
cd_b:   lda cm_l0               ; --- une bande [l0, l1)
        clc
        adc #BANDE
        bcs +
        cmp cm_um
        bcc ++
+       lda cm_um
+       sta cm_l1
        ldx #0                  ; remet l'ancien fond
        clc
        jsr cm_band
        ldx #6                  ; sauvegarde le nouveau
        sec
        jsr cm_band
        lda cm_cu               ; dessine : [max(CU, l0), min(CD, l1))
        cmp cm_l0
        bcs +
        lda cm_l0
+       sta LY_CU
        lda cm_cd
        cmp cm_l1
        bcc +
        lda cm_l1
+       sta LY_CD
        lda LY_CU
        cmp LY_CD
        bcs +
        jsr lay
+       lda cm_l1
        sta cm_l0
        cmp cm_um
        bcs cd_f
        jmp cd_b
cd_f:   lda cm_cu
        sta LY_CU
        lda cm_cd
        sta LY_CD
        lda cm_s+6              ; le nouveau fond devient l'unique enregistrement
        sta peel_tab
        lda cm_s+7
        sta peel_tab+1
        lda cm_s+8
        sta peel_tab+2
        lda cm_s+9
        sec
        sbc cm_s+8
        sta peel_tab+3
        lda #1
        sta peel_n
        lda cm_s+10             ; le pointeur a avancé de l'aire : fin du fond
        sta peel_free
        lda cm_s+11
        sta peel_free+1
        rts

; Lignes de l'enregistrement X comprises dans la bande [., cm_l1) : C = 0 tampon -> écran, C = 1 écran -> tampon.
cm_band:
        lda #0
        rol
        sta cm_dir
cb_l:   lda cm_s+2,x
        cmp cm_s+3,x
        bcs cb_f
        cmp cm_l1
        bcs cb_f
        tay
        lda ylo,y
        clc
        adc cm_s,x
        sta D_DST
        lda yhi,y
        adc #0
        sta D_DST+1
        lda cm_s+4,x
        sta D_SRC
        lda cm_s+5,x
        sta D_SRC+1
        lda cm_s+1,x
        sta D_LARG
        lda cm_dir
        beq +
        lda D_SRC               ; écran -> tampon : échange source et destination
        ldy D_DST
        sta D_DST
        sty D_SRC
        lda D_SRC+1
        ldy D_DST+1
        sta D_DST+1
        sty D_SRC+1
+       ldy #0
-       lda (D_SRC),y
        sta (D_DST),y
        iny
        cpy D_LARG
        bne -
        lda cm_s+4,x
        clc
        adc D_LARG
        sta cm_s+4,x
        bcc +
        inc cm_s+5,x
+       inc cm_s+2,x
        jmp cb_l
cb_f:   rts
