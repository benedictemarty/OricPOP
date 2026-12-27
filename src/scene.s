; Une scène de la princesse (US-017) : programme indépendant, lu par le chargeur (src/boot.s, resté en $0500) comme l'épilogue.
; Table en TABLE, faite par tools/scenes_oric.py : nombre d'images, puis pour chacune : durée en centièmes de seconde, nombre de rectangles, et
; par rectangle : adresse à l'écran (2), largeur, hauteur, adresse des octets (2). Le décor est déjà à l'écran ($A000).
; ESPACE ou RETURN passe la scène. Ensuite, le chargeur lit le programme suivant (SUIVANT : BOOT, MENU ou FINI).
; Rythme : T1 du VIA, 100 passages par seconde, sans interruption (comme titre.s).
        .cpu "6502"
        .include "scene.inc"            ; TABLE, B_NOM, B_RELIRE, SUIVANT (macro)
VIA_T1CL = $0304
VIA_T1CH = $0305
VIA_ACR  = $030B
VIA_IFR  = $030D
dest  = $80
src   = $82
tab   = $84
larg  = $86
haut  = $87
nb    = $88
rect  = $89
duree = $8A
arme  = $8B                     ; 1 : aucune touche n'était enfoncée ; une touche tenue depuis le jeu ne compte pas

        * = $0600
debut:  sei
        cld
        ldx #$FF
        txs
        lda #$80                ; overlay Microdisc
        sta $0314
        ldx #0                  ; lignes de texte sous l'image à zéro, puis attribut HIRES 50 Hz en dernière cellule
        txa
-       sta $BF68,x
        inx
        cpx #$77
        bne -
        lda #30
        sta $BFDF
        lda #$7F                ; aucun son
        sta snd_mix
        lda #0
        sta arme
        lda #$40
        sta VIA_ACR
        lda #<9998
        sta VIA_T1CL
        lda #>9998
        sta VIA_T1CH
        lda #<(TABLE + 1)
        sta tab
        lda #>(TABLE + 1)
        sta tab+1
        lda TABLE
        sta nb
image:  jsr octet
        sta duree
        jsr octet
        sta rect
        tax                     ; (Z : l'octet lu, pas le pointeur)
        beq attente
rang0:  jsr octet
        sta dest
        jsr octet
        sta dest+1
        jsr octet
        sta larg
        jsr octet
        sta haut
        jsr octet
        sta src
        jsr octet
        sta src+1
ligne:  ldy larg
        dey
-       lda (src),y
        sta (dest),y
        dey
        bpl -
        lda src
        clc
        adc larg
        sta src
        bcc +
        inc src+1
        clc
+       lda dest
        adc #40
        sta dest
        bcc +
        inc dest+1
+       dec haut
        bne ligne
        dec rect
        bne rang0
attente:
        jsr kb_scan             ; ESPACE ou RETURN (mêmes emplacements que dans titre.s)
        lda kb_mat
        and #$10
        bne enf
        lda kb_mat+5
        and #$80
        bne enf
        lda #1
        sta arme
        bne tic
enf:    lda arme
        bne fini
tic:    lda VIA_IFR
        and #$40
        beq tic
        lda VIA_T1CL            ; efface le drapeau
        dec duree
        bne tic
        dec nb
        bne image
fini:   lda #0
        sta VIA_ACR
        ldx #3
-       lda t_suivant,x
        sta B_NOM+7,x
        dex
        bpl -
        jmp B_RELIRE
t_suivant: #SUIVANT

octet:  ldy #0
        lda (tab),y
        inc tab
        bne +
        inc tab+1
+       rts
        .include "psg.s"
        .include "clavier.s"
        .cerror * > TABLE, "programme de scène trop long"
