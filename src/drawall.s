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

oric_drawall:
        lda #<ROOM_IMG
        sta D_IMG
        lda #>ROOM_IMG
        sta D_IMG+1
        jsr s_dat                   ; D_DAT : début des pixels, valable pour toutes les entrées
        lda POP_genCLS
        beq oda_bg
        jsr oda_cls
oda_bg: ldx #1
oda_b:  cpx POP_bgX
        beq oda_b1
        bcs oda_f0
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
oda_f0: ldx #1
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
        and #$7F
        sta D_T                     ; numéro
        lda oda_ei
        asl                         ; bit 7 -> retenue
        lda #0
        rol
        sta oda_tb                  ; table 0 ou 1
        ldy #0
        lda (D_IMG),y
        beq oda_non                 ; fichier sans image
        sta D_N                     ; images restantes à examiner
        lda D_IMG                   ; D_HDR = premier en-tête (D_IMG + 1)
        clc
        adc #1
        sta D_HDR
        lda D_IMG+1
        adc #0
        sta D_HDR+1
oda_s:  ldy #0
        lda (D_HDR),y               ; table
        cmp oda_tb
        bne oda_n
        iny
        lda (D_HDR),y               ; numéro
        cmp D_T
        beq oda_ok
oda_n:  lda D_HDR
        clc
        adc #6
        sta D_HDR
        bcc oda_n2
        inc D_HDR+1
oda_n2: dec D_N
        bne oda_s
oda_non: rts
oda_ok: lda oda_ex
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

; Efface les 192 lignes de l'écran (blanc : $40).
oda_cls:
        lda #<ECRAN
        sta D_DST
        lda #>ECRAN
        sta D_DST+1
        ldx #30                     ; 30 pages = 7680 octets = 192 lignes
        lda #$40
        ldy #0
oda_c:  sta (D_DST),y
        iny
        bne oda_c
        inc D_DST+1
        dex
        bne oda_c
        rts
