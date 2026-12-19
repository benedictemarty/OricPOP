; GÉNÉRÉ par tools/input_oric.py : routines d'entrée d'origine (module SPECIALK), variables préfixées POP_.
; Ne pas modifier à la main.
FACEJSTK
 lda #((0) & $ff)
 sec
 sbc POP_JSTKX
 sta POP_JSTKX ; ;reverse jstk x
 ldx POP_clrF
 lda POP_clrB
 sta POP_clrF
 stx POP_clrB ; ;& switch clrF/clrB
V_rts_2084 rts
SAVESELECT
 ldx #((4) & $ff)
L_SAVESELECT_loop lda POP_clrF,x
 sta POP_clrSEL,x
 dex
 bpl L_SAVESELECT_loop
 rts
LOADSELECT
 ldx #((4) & $ff)
L_LOADSELECT_loop lda POP_clrSEL,x
 sta POP_clrF,x
 dex
 bpl L_LOADSELECT_loop
 rts
SAVEDESEL
 ldx #((4) & $ff)
L_SAVEDESEL_loop lda POP_clrF,x
 sta POP_clrDESEL,x
 dex
 bpl L_SAVEDESEL_loop
 rts
LOADDESEL
 ldx #((4) & $ff)
L_LOADDESEL_loop lda POP_clrDESEL,x
 sta POP_clrF,x
 dex
 bpl L_LOADDESEL_loop
 rts
INITINPUT
 lda #((0) & $ff)
 ldx #((4) & $ff)
L_INITINPUT_loop sta POP_clrDESEL,x
 sta POP_clrSEL,x
 dex
 bpl L_INITINPUT_loop
V_rts_2136 rts
CLRJSTK
 lda POP_clrF
 bmi L_CLRJSTK_1 ; ;leave it set at -1
 ldx POP_JSTKX ; ;jstk fwd?
 bmi L_CLRJSTK_yesF ; ;yes--if clr = 0, set clr = -1
 lda #((0) & $ff)
 beq L_CLRJSTK_staF
L_CLRJSTK_yesF cmp #((0) & $ff)
 bne L_CLRJSTK_1
 lda #((-1) & $ff)
L_CLRJSTK_staF sta POP_clrF
L_CLRJSTK_1 lda POP_clrB
 bmi L_CLRJSTK_2
 ldx POP_JSTKX
 cpx #((1) & $ff)
 beq L_CLRJSTK_yesB
 lda #((0) & $ff)
 beq L_CLRJSTK_staB
L_CLRJSTK_yesB cmp #((0) & $ff)
 bne L_CLRJSTK_2
 lda #((-1) & $ff)
L_CLRJSTK_staB sta POP_clrB
L_CLRJSTK_2 lda POP_clrU
 bmi L_CLRJSTK_3
 ldx POP_JSTKY
 bmi L_CLRJSTK_yesU
 lda #((0) & $ff)
 beq L_CLRJSTK_staU
L_CLRJSTK_yesU cmp #((0) & $ff)
 bne L_CLRJSTK_3
 lda #((-1) & $ff)
L_CLRJSTK_staU sta POP_clrU
L_CLRJSTK_3 lda POP_clrD
 bmi L_CLRJSTK_4
 ldx POP_JSTKY
 cpx #((1) & $ff)
 beq L_CLRJSTK_yesD
 lda #((0) & $ff)
 beq L_CLRJSTK_staD
L_CLRJSTK_yesD cmp #((0) & $ff)
 bne L_CLRJSTK_4
 lda #((-1) & $ff)
L_CLRJSTK_staD sta POP_clrD
L_CLRJSTK_4 lda POP_clrbtn
 bmi L_CLRJSTK_5
 ldx POP_btn
 bmi L_CLRJSTK_yesbtn
 lda #((0) & $ff)
 beq L_CLRJSTK_stabtn
L_CLRJSTK_yesbtn cmp #((0) & $ff)
 bne L_CLRJSTK_5
 lda #((-1) & $ff)
L_CLRJSTK_stabtn sta POP_clrbtn
L_CLRJSTK_5
V_rts_2251 rts
