; Programme de fin indépendant (E12) : joue des images de $2000 sur l'écran hires déjà en place ($A000).
; Table en $2000 : nombre d'images, puis pour chacune : adresse écran (2), largeur, hauteur, octets (lignes de haut en bas),
; et enfin un temps d'attente (octet) après l'image. Après la dernière image, le programme reste là.
        .cpu "6502"
dest  = $F0
src   = $F2
larg  = $F4
haut  = $F5
nb    = $F6
        * = $0600
debut:  sei
        cld
        ldx #$FF
        txs
        lda #$80                ; overlay Microdisc (déjà mis par le chargeur)
        sta $0314
        ldx #0                  ; lignes de texte sous l'image à zéro, puis attribut HIRES 50 Hz en dernière cellule
        lda #0
-       sta $BF68,x
        inx
        cpx #$77
        bne -
        lda #30
        sta $BFDF
        lda #<$2001
        sta src
        lda #>$2001
        sta src+1
        lda $2000
        sta nb
image:  ldy #0
        lda (src),y
        sta dest
        iny
        lda (src),y
        sta dest+1
        iny
        lda (src),y
        sta larg
        iny
        lda (src),y
        sta haut
        clc
        lda src
        adc #4
        sta src
        bcc rang
        inc src+1
rang:   ldy #0
-       lda (src),y
        sta (dest),y
        iny
        cpy larg
        bne -
        clc
        lda src
        adc larg
        sta src
        bcc +
        inc src+1
+       clc
        lda dest
        adc #40
        sta dest
        bcc +
        inc dest+1
+       dec haut
        bne rang
        ldy #0                  ; attente : A x 256 x 256 x ~5 cycles
        lda (src),y
        tax
        inc src
        bne +
        inc src+1
+       ldy #0
-       dey
        bne -
        dex
        bne -
        dec nb
        bne image
fini:   jmp fini
