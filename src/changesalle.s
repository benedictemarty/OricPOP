; E7-3 : changement de salle. `charger_decor` : A = niveau, X = salle ; lit POP/NNSS.BIN directement dans ROOM_IMG
; (images de la salle). Carry = 1 si la lecture échoue (A = errno) : le fichier d'images reste alors celui d'avant.
; Les octets $E0-$E4 (L_PTR, L_CNT, L_FD) sont aussi des variables du code d'origine : ils sont conservés.
; Définition attendue : ROOM_IMG ; loci.s inclus avant.

charger_decor:
        pha                     ; niveau
        ldy #4
-       lda L_PTR,y
        sta cd_zp,y
        dey
        bpl -
        pla
        jsr nom_salle
        lda #<ROOM_IMG
        sta L_PTR
        lda #>ROOM_IMG
        sta L_PTR+1
        jsr charger
        php
        pha
        ldy #4
-       lda cd_zp,y
        sta L_PTR,y
        dey
        bpl -
        pla
        plp
        rts

cd_zp:  .fill 5
