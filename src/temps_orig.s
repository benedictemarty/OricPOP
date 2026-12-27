; GÉNÉRÉ par tools/temps_oric.py : le temps de la partie, repris de SPECIALK d'origine (725 images par « minute », 60 minutes).
; Ne pas modifier à la main.
min = 725
m_sec = min / 60
t = 60
V_count_1344 .word 0
V_rts_2434 rts
GETMINLEFT
 lda #((0) & $ff)
 sta V_count_1344
 sta V_count_1344 + 1
 lda #((min) & $ff)
 sta L_GETMINLEFT_sm1 + 1
 lda #((min) >> 8 & $ff)
 sta L_GETMINLEFT_sm2 + 1
 jsr L_GETMINLEFT_sub
 sty POP_MinLeft
 cpy #((2) & $ff)
 bcs V_rts_2434
 lda #((59 * min) & $ff)
 sta V_count_1344
 lda #((59 * min) >> 8 & $ff)
 sta V_count_1344 + 1
 lda #((m_sec) & $ff)
 sta L_GETMINLEFT_sm1 + 1
 lda #((m_sec) >> 8 & $ff)
 sta L_GETMINLEFT_sm2 + 1
 jsr L_GETMINLEFT_sub
 sty POP_SecLeft
 rts
L_GETMINLEFT_sub ldy #(($61) & $ff)
L_GETMINLEFT_loop lda V_count_1344 + 1
 cmp POP_FrameCount + 1
 bcc L_GETMINLEFT_1
 bne V_rts_2434
 lda V_count_1344
 cmp POP_FrameCount
 bcs V_rts_2434
L_GETMINLEFT_1
 lda V_count_1344
 clc
L_GETMINLEFT_sm1 adc #((min) & $ff)
 sta V_count_1344
 lda V_count_1344 + 1
L_GETMINLEFT_sm2 adc #((min) >> 8 & $ff)
 sta V_count_1344 + 1
 sed
 tya
 sec
 sbc #((1) & $ff)
 cld
 tay
 bpl L_GETMINLEFT_loop
 ldy #((0) & $ff)
V_rts_2515 rts
timetable
L_timetable_0 .word ((t - 60) * min) & $ffff
 .word ((t - 55) * min) & $ffff
 .word ((t - 50) * min) & $ffff
 .word ((t - 45) * min) & $ffff
 .word ((t - 40) * min) & $ffff
 .word ((t - 35) * min) & $ffff
 .word ((t - 30) * min) & $ffff
 .word ((t - 25) * min) & $ffff
 .word ((t - 20) * min) & $ffff
 .word ((t - 15) * min) & $ffff
L_timetable_20 .word ((t - 10) * min) & $ffff
 .word ((t - 5) * min) & $ffff
 .word ((t - 4) * min) & $ffff
 .word ((t - 3) * min) & $ffff
 .word ((t - 2) * min) & $ffff
 .word (((t - 1) * min) + 1) & $ffff
 .word ((t * min) + 5) & $ffff
 .word (65535) & $ffff
nummsg = * - timetable
V_rts_2545 rts
KEEPTIME
 lda POP_level
 beq V_rts_2545
 lda POP_KidLife
 bpl V_rts_2545
 inc POP_FrameCount
 bne L_KEEPTIME_1
 inc POP_FrameCount + 1
L_KEEPTIME_1 bne L_KEEPTIME_2
 lda #(($ff) & $ff)
 sta POP_FrameCount
 sta POP_FrameCount + 1
L_KEEPTIME_2 ldy POP_NextTimeMsg
 cpy #((nummsg) & $ff)
 bcs V_rts_2545
 lda POP_FrameCount + 1
 cmp timetable + 1,y
 bcc V_rts_2545
 lda POP_FrameCount
 cmp timetable,y
 bcc V_rts_2545
 lda POP_msgtimer
 bne V_rts_2545
 inc POP_NextTimeMsg
 inc POP_NextTimeMsg
 lda #((2) & $ff)
 sta POP_timerequest
V_rts_2589 rts
