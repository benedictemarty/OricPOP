; Bibliothèque de dessin hires de l'Oric (US-002) : décalage PAR TABLES, comme l'Apple II d'origine
; (HIRES.S : SHIFTL / SHIFTH). Une seule image non décalée ; deux tables par décalage donnent, pour un
; octet source, sa partie haute (même octet d'écran) et sa partie basse (octet suivant).
; Sortie : OU avec l'écran (image transparente), marqueur de bit 6 conservé.
;
; Entrée de `dessiner` :
;   D_SRC   (2 octets) adresse des pixels de l'image : D_LARG octets par ligne, bit 5 = pixel de gauche,
;           bits 6-7 ignorés
;   D_DST   (2 octets) adresse écran de l'octet en haut à gauche
;   D_LARG  octets par ligne de l'image ; D_HAUT lignes
;   A       décalage horizontal en pixels, 0 à 5
; Sortie : D_SRC et D_DST sont modifiés ; A, X, Y perdus. Écrit D_LARG + 1 octets d'écran par ligne.
; Le code se modifie lui-même (opérandes de page des tables) : il doit être en RAM.
; Coût mesuré : voir tests/test_dessin.py. Mémoire : tables de 1,5 Ko alignées sur une page.

; (zp.s doit avoir été inclus avant)

dessiner:
        clc                 ; page des tables du décalage S : tables + S ; partie haute au début de la page, basse à +$80
        adc #>tables
        sta d_hi_op+2
        sta d_lo_op+2
d_ligne:
        lda #$40
        sta D_RET
        ldy #0
d_octet:
        lda (D_SRC),y
        tax
d_hi_op: lda $FF00,x         ; partie haute (page modifiée)
        ora D_RET
        ora (D_DST),y
        sta (D_DST),y
d_lo_op: lda $FF80,x         ; partie basse (page modifiée)
        sta D_RET
        iny
        cpy D_LARG
        bne d_octet
        lda D_RET           ; reste du dernier octet, dans l'octet d'écran suivant
        ora (D_DST),y
        sta (D_DST),y
        clc
        lda D_SRC
        adc D_LARG
        sta D_SRC
        bcc +
        inc D_SRC+1
+       clc
        lda D_DST
        adc #LIGNE
        sta D_DST
        bcc +
        inc D_DST+1
+       dec D_HAUT
        bne d_ligne
        rts

; Les octets d'image valent au plus $7F (bit 6 = marqueur) : 128 entrées par table suffisent. Pour chaque décalage S,
; une page : partie haute en +$00, partie basse en +$80 (6 pages = 1536 octets).
        .align 256
tables:
        .for s = 0, s < 6, s += 1
        .for b = 0, b < 128, b += 1
        .byte ((b & $3F) >> s) | $40
        .next
        .for b = 0, b < 128, b += 1
        .byte (((b & $3F) << (6 - s)) & $3F) | $40
        .next
        .next
