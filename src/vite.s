; Remplacements rapides de routines d'origine (US-020), appelés par les détours de tools/relocate_oric.py. Mêmes entrées, mêmes résultats :
; tests/test_vite.py compare le jeu avec et sans eux, image par image. Le bloc occupe du code de GRAFIX jamais atteint sur l'Oric.
; Les symboles FA_* et les autres noms d'origine viennent de symboles.inc.
        .cpu "6502"
        .include "symboles.inc"
        * = VITE
        jmp v_calcblue
        jmp v_rdblock1
        jmp v_fast

; CALCBLUE : BlueType et BlueSpec, adresses des 30 cases de la salle A (1 à 24 ; 0 : la « salle » du menu, code d'origine).
v_calcblue:
        tax
        beq vc_0
        lda vt_tl-1,x
        sta POP_BlueType
        lda vt_th-1,x
        sta POP_BlueType+1
        lda vt_sl-1,x
        sta POP_BlueSpec
        lda vt_sh-1,x
        sta POP_BlueSpec+1
        rts
vc_0:   jmp POP_calcmenu

; RDBLOCK1 : A et X = pièce de la case tempblockx, tempblocky de la salle tempscrn. Hors de la salle : `handler` d'origine cherche la voisine.
v_rdblock1:
        ldx POP_tempblockx
        cpx #10
        bcs vr_h
        ldy POP_tempblocky
        cpy #3
        bcs vr_h
vr_ok:  ldx POP_tempscrn
        beq vr_nul
        lda vt_tl-1,x
        sta POP_BlueType
        lda vt_th-1,x
        sta POP_BlueType+1
        lda vt_sl-1,x
        sta POP_BlueSpec
        lda vt_sh-1,x
        sta POP_BlueSpec+1
        lda POP_Mult10,y
        clc
        adc POP_tempblockx
        tay
        lda (POP_BlueType),y
        and #$1F
        tax
        rts
vr_h:   jsr POP_handler
        ldy POP_tempblocky
        jmp vr_ok
vr_nul: lda #20                    ; block
        tax
        rts

; FAST : listes de dessin de l'image. L'original relit les 40 cases visibles à chaque image, avec leurs voisines ; ici, une case n'est lue que si
; l'un de ses tampons de redessin est marqué. Les points de vie ne sont plus dans l'image (src/regles.s).
v_fast: lda #30                    ; personnages hors de l'écran d'abord
        sta FA_yindex
        jsr FA_drawobjs
        lda #0
        sta vf_ini
        ldy #2
vf_rang:
        sty FA_rowno
        lda POP_Mult10,y
        sta FA_yindex
        tay
        ldx #0
        stx vf_bas
vf_case:
        lda POP_wipebuf,y
        ora POP_redbuf,y
        ora POP_movebuf,y
        ora POP_floorbuf,y
        ora POP_halfbuf,y
        ora POP_objbuf,y
        ora POP_fredbuf,y
        bne vf_oui
vf_suiv: iny
        inx
        cpx #10
        bcc vf_case
        ldy FA_rowno
        dey
        bpl vf_rang
        ldx #9                     ; rangée du dessus : seulement si l'une de ses cases est marquée
-       lda POP_topbuf,x
        bne vf_haut
        dex
        bpl -
        jsr FA_setback
        lda #$FF                   ; étoiles des coups
        sta FA_yindex
        jmp FA_drawobjs
vf_haut: jmp FA_L_FAST_cont

vf_oui: stx FA_colno
        sty vf_y
        lda vf_ini
        bne +
        inc vf_ini
        jsr FA_getprev
        lda POP_SCRNUM
        jsr v_calcblue
+       lda vf_bas                 ; première case de la rangée : ses hauteurs, et la rangée du dessous
        bne +
        inc vf_bas
        ldy FA_rowno
        lda POP_BlockBot+1,y
        sta FA_Dy
        sec
        sbc #3
        sta FA_Ay
        jsr FA_getbelow
+       ldy vf_y
        lda FA_colno
        bne +
        ldx FA_rowno
        lda FA_PREV,x
        sta FA_PRECED
        lda FA_sprev,x
        sta FA_spreced
        jmp vf_moi
+       dey                        ; la case de gauche
        jsr FA_getobjid
        sta FA_PRECED
        lda FA_state
        sta FA_spreced
        iny
vf_moi: sty FA_yindex
        lda FA_colno
        asl
        asl
        sta POP_XCO
        sta FA_blockxco
        jsr FA_getobjid
        sta FA_objid
        jsr FA_RedBlockFast
        ldx FA_colno
        ldy vf_y
        jmp vf_suiv

vf_ini: .byte 0                    ; 1 : cases de la salle de gauche lues
vf_bas: .byte 0                    ; 1 : rangée du dessous lue
vf_y:   .byte 0
vt_tl:  .for s = 0, s < 24, s += 1
        .byte <(BLUEPRINT + 30 * s)
        .next
vt_th:  .for s = 0, s < 24, s += 1
        .byte >(BLUEPRINT + 30 * s)
        .next
vt_sl:  .for s = 0, s < 24, s += 1
        .byte <(BLUEPRINT + 720 + 30 * s)
        .next
vt_sh:  .for s = 0, s < 24, s += 1
        .byte >(BLUEPRINT + 720 + 30 * s)
        .next
        .cerror * > VITE_FIN, "bloc VITE trop long"
