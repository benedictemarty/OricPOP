; Points d'entrée que le code d'origine appelle (réadressés par tools/relocate_oric.py) : à placer EN PREMIER dans les
; bibliothèques, à l'adresse HAL ($C000).
;

; Table de sauts, à l'adresse HAL ($C000) : le code d'origine y arrive par des `jmp` écrits par tools/relocate_oric.py
; (DIMCHAR de GRAFIX) ou par les remplacements des tables de sauts de SPECIALK (stubs()). Ne pas changer l'ordre.
        jmp oric_dimchar    ; $C000
        jmp FACEJSTK        ; $C003 : entrées d'origine, voir input_orig.s
        jmp SAVESELECT      ; $C006
        jmp LOADSELECT      ; $C009
        jmp SAVEDESEL       ; $C00C
        jmp LOADDESEL       ; $C00F
        jmp INITINPUT       ; $C012
        jmp CLRJSTK         ; $C015

; oric_dimchar remplace DIMCHAR d'origine, qui lisait l'en-tête de l'image dans les tables à leurs adresses Apple
; par le module HIRES (absent). Entrée : A = image (bit 7 ignoré), X = table de personnage (0 à 6).
; Sortie : A = largeur en octets, X = hauteur en lignes (0, 0 si l'image n'existe pas). Les largeurs et hauteurs de
; l'Oric sont celles de l'Apple (un octet Apple = un octet Oric, aucune ligne ajoutée). Lue sur la clé : une image à
; chaque appel, sauf si elle est dans l'antémémoire de 16 entrées DIMC (vidée par cm_inval à chaque changement de salle). Rend la page zéro $E0-$FF intacte.
oric_dimchar:
        and #$7F
        sta dm_img
        stx dm_tab
        txa                         ; antémémoire de 16 entrées (DIMC) : indice = (5 x table + image) & 15
        asl
        asl
        clc
        adc dm_tab
        clc
        adc dm_img
        and #15
        asl
        asl
        sta dm_ix
        tax
        lda DIMC,x
        cmp dm_img
        bne dm_miss
        lda DIMC+1,x
        cmp dm_tab
        bne dm_miss
        lda DIMC+3,x                ; trouvée : aucune lecture de fichier
        sta dm_h
        lda DIMC+2,x
        ldx dm_h
        rts
dm_miss:
        ldx #$1F
-       lda $E0,x
        sta dm_save,x
        dex
        bpl -
        lda dm_img
        tax
        lda dm_tab
        jsr charger_image
        lda #0
        sta dm_w
        sta dm_h
        bcs dm_fin
        lda IMG_BUF
        sta dm_w
        lda IMG_BUF+1
        sta dm_h
        ldx dm_ix                   ; mémorisée pour les appels suivants
        lda dm_img
        sta DIMC,x
        lda dm_tab
        sta DIMC+1,x
        lda dm_w
        sta DIMC+2,x
        lda dm_h
        sta DIMC+3,x
dm_fin: ldx #$1F
-       lda dm_save,x
        sta $E0,x
        dex
        bpl -
        ldx dm_h
        lda dm_w
        rts
dm_ix:  .byte 0
dm_img: .byte 0
dm_tab: .byte 0
dm_w:   .byte 0
dm_h:   .byte 0
dm_save: .fill 32
