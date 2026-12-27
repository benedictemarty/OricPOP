; E15-7 : les airs du jeu, sur les voies B et C du PSG ; les bruitages (son.s) gardent la voie A. L'original arrête le jeu pendant un air ;
; ici, l'air accompagne le jeu. Bloc logé dans du code de GRAFIX qui n'est jamais atteint (MUSIQUE, tools/relocate_oric.py).
; SongCue garde le numéro de l'air jusqu'à sa fin : Jaffar (AUTO) l'attend avant de se mettre en garde.
        .cpu "6502"
        .include "symboles.inc"
        * = MUSIQUE
        jmp mu_tic                 ; MU_TIC   : une fois par image
        jmp mu_coupe               ; MU_COUPE : silence
; CUESONG d'origine : A = numéro de l'air. Il commence à l'image suivante. Garde X et Y.
mu_cue: sta POP_SongCue
        sta mu_dem
        rts

mu_tic: ldy mu_dem
        beq mt_on
        ldx #0
        stx mu_dem
        inx
        stx mu_n
        stx mu_n+1
        lda MUET                   ; « MUSIQUE : NON » au menu (titre.s)
        cmp #$A5
        beq mu_coupe
        cpy #13
        bcs mu_coupe
        lda mu_deb-1,y
        sta mu_i
        lda mu_deb2-1,y
        sta mu_i+1
        sty mu_on
mt_on:  lda mu_on
        beq mt_r
        ldx #1
mt_v:   stx mu_x
        dec mu_n,x
        bne mt_dec
        inc mu_n,x                 ; (si la voie est finie, elle le reste)
        ldy mu_i,x
        lda mu_airs,y
        bne mt_note
        cpx #0
        beq mu_coupe               ; fin du chant : fin de l'air
        bne mt_s                   ; la basse est finie, pas le chant
mt_note: inc mu_i,x
        pha
        and #7
        tay
        lda mu_dur,y
        sta mu_n,x
        pla
        lsr
        lsr
        lsr
        tay
        txa
        asl
        adc #2                     ; (retenue à 0)
        tax
        lda mu_plo-1,y
        jsr ay_w
        inx
        lda mu_phi-1,y
        jsr ay_w
        ldx mu_x
        lda mu_vol,x
        bne mt_vol
mt_dec: lda mu_v,x
        cmp #MU_BAS+1
        bcc mt_s
        sbc #1
mt_vol: sta mu_v,x
        pha
        txa
        clc
        adc #9
        tax
        pla
        jsr ay_w
mt_s:   ldx mu_x
        dex
        bpl mt_v
mt_r:   rts

mu_coupe:
        lda #0
        sta mu_on
        sta mu_dem
        sta POP_SongCue
        ldx #9
        jsr ay_w
        lda #0
        inx
        jmp ay_w
        .include "psg.s"
MU_BAS = 6
mu_on:  .byte 0                    ; air en cours
mu_dem: .byte 0                    ; air demandé
mu_x:   .byte 0
mu_n:   .byte 0, 0                 ; par voie : images restantes, note suivante, volume
mu_i:   .byte 0, 0
mu_v:   .byte 0, 0
        .virtual AIRS              ; les tables sont dans un autre bloc : src/airs.s
        #MAC_AIRS
        .endv
        .cerror * > MUSIQUE_FIN, "bloc MUSIQUE trop long"
