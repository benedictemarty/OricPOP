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
; chaque appel (optimisation prévue : table résidente de 532 octets). Rend la page zéro $E0-$FF intacte.
oric_dimchar:
        sta dm_img
        stx dm_tab
        ldx #$1F
-       lda $E0,x
        sta dm_save,x
        dex
        bpl -
        lda dm_img
        and #$7F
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
dm_fin: ldx #$1F
-       lda dm_save,x
        sta $E0,x
        dex
        bpl -
        ldx dm_h
        lda dm_w
        rts
dm_img: .byte 0
dm_tab: .byte 0
dm_w:   .byte 0
dm_h:   .byte 0
dm_save: .fill 32
