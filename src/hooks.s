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
; l'Oric sont celles de l'Apple (un octet Apple = un octet Oric, aucune ligne ajoutée). Lues dans le répertoire en XRAM.
; Rend la page zéro et Y intacts.
oric_dimchar:
        and #$7F
        sta dm_img
        lda x_pg,x
        ldx dm_img
        jsr x_ent
        ldx x_hdr+1
        lda x_hdr
        rts
dm_img: .byte 0
