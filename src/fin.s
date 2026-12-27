; Programme de fin indépendant (E12) : joue des images de $2000 sur l'écran hires déjà en place ($A000).
; Table en $2000 : nombre d'images, puis pour chacune : adresse écran (2), largeur, hauteur, octets (lignes de haut en bas),
; et enfin un temps d'attente (octet) après l'image. Après la dernière image, ESPACE ou RETURN fait relire l'écran titre par le chargeur
; resté en $0500 (fini.inc : ses étiquettes, tools/fin_oric.py).
        .cpu "6502"
        .include "fini.inc"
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
        lda #$7F                ; aucun son
        sta snd_mix
relache: jsr appui              ; une touche tenue depuis la dernière image ne compte pas
        bne relache
fini:   jsr appui
        beq fini
        ldx #3
-       lda t_menu,x
        sta B_NOM+7,x
        dex
        bpl -
        jmp B_RELIRE
t_menu: .text "MENU"

appui:  jsr kb_scan             ; Z = 0 si ESPACE ou RETURN est enfoncée (mêmes emplacements que dans titre.s)
        lda kb_mat
        and #$10
        bne +
        lda kb_mat+5
        and #$80
+       rts
        .include "psg.s"
        .include "clavier.s"
        .cerror * > $2000, "programme de fin trop long : il recouvre sa table"
