; Copies des 16 variables d'un personnage (US-020) : LOADKID, SAVEKID, ... de CTRLSUBS, déroulées. À la place de code de TOPCTRL jamais atteint
; (boucle principale de l'original) ; appelées par les détours de tools/relocate_oric.py.
        .cpu "6502"
        .include "symboles.inc"
        * = COPIES
        jmp c_lk                   ; LOADKID
        jmp c_sk                   ; SAVEKID
        jmp c_ls                   ; LOADSHAD
        jmp c_ss                   ; SAVESHAD
        jmp c_lko                  ; LOADKIDWOP
        jmp c_sko                  ; SAVEKIDWOP
        jmp c_lso                  ; LOADSHADWOP
        jmp c_sso                  ; SAVESHADWOP

seize   .macro
        .for k := 0, k < 16, k += 1
        lda \1+k
        sta \2+k
        .next
        .endm

c_lko:  #seize POP_Shad, POP_Op
c_lk:   #seize POP_Kid, POP_Char
        rts
c_sko:  #seize POP_Op, POP_Shad
c_sk:   #seize POP_Char, POP_Kid
        rts
c_lso:  #seize POP_Kid, POP_Op
c_ls:   #seize POP_Shad, POP_Char
        rts
c_sso:  #seize POP_Op, POP_Kid
c_ss:   #seize POP_Char, POP_Shad
        rts
        .cerror * > COPIES_FIN, "bloc COPIES trop long"
