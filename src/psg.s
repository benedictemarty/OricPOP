; Écrit A dans le registre X du PSG (par le VIA) ; perd A. Le port A du VIA doit être en sortie (clavier.s le règle).
ay_w:
        pha
        stx $030F
        lda #$FF
        sta $030C
        lda #$DD
        sta $030C
        pla
        sta $030F
        lda #$FD
        sta $030C
        lda #$DD
        sta $030C
        rts
