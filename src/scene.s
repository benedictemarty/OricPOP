; Une scène de la princesse (US-017) : programme indépendant, lu par le chargeur (src/boot.s, resté en $0500) comme l'épilogue.
; Table en TABLE, faite par tools/scenes_oric.py : nombre d'images (2), adresse de la musique (2, voir musique_oric.partition), puis pour chacune : durée en centièmes de seconde, nombre de rectangles, et
; par rectangle : adresse à l'écran (2), largeur, hauteur, adresse des octets (2). Le décor est déjà à l'écran ($A000).
; ESPACE ou RETURN passe la scène (et, au début de l'histoire, mène tout de suite au jeu). Ensuite, le chargeur lit le programme suivant (SUIVANT : BOOT, MENU ou FINI).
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
nb_h  = $8C
mus   = $8D
m_n   = $8F                     ; centièmes avant l'écriture suivante ; 0 : musique finie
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
        lda #$71                ; voies B et C : les airs ; voie A : bruit (le tonnerre)
        sta snd_mix
        jsr silence
        jsr kb_scan             ; (écrit aussi le mélangeur)
        lda #0
        sta arme
        lda #$40
        sta VIA_ACR
        lda #<9998
        sta VIA_T1CL
        lda #>9998
        sta VIA_T1CH
        lda #<(TABLE + 4)
        sta tab
        lda #>(TABLE + 4)
        sta tab+1
        lda TABLE
        sta nb
        lda TABLE + 1
        sta nb_h
        lda TABLE + 2
        sta mus
        lda TABLE + 3
        sta mus+1
        ldy #0
        lda MUET                ; « MUSIQUE : NON » au menu
        cmp #$A5
        beq +
        lda (mus),y
        tay
+       sty m_n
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
        beq tic
        ldy #7                  ; passée : le second nom
        bne suite
tic:    lda VIA_IFR
        and #$40
        beq tic
        lda VIA_T1CL            ; efface le drapeau
        jsr musique
        dec duree
        bne attente             ; (le clavier est lu à chaque centième : un texte reste 2 secondes par image)
        lda nb
        bne +
        dec nb_h
+       dec nb
        lda nb
        ora nb_h
        beq fini
        jmp image
fini:   ldy #3                  ; finie : le premier nom
suite:  lda #0
        sta VIA_ACR
        jsr silence
        ldx #3
-       lda t_suivant,y
        sta B_NOM+7,x
        dey
        dex
        bpl -
        jmp B_RELIRE
t_suivant: #SUIVANT             ; deux noms de 4 lettres

; un centième de seconde de musique : (attente, nombre, (registre, valeur)...), attente 0 à la fin
musique: lda m_n
        beq m_r
        dec m_n
        bne m_r
        jsr m_oct
        jsr m_oct
        sta larg
        tax                     ; (Z : l'octet lu, pas le pointeur) aucune écriture : simple attente, dans un long silence
        beq m_suite
-       jsr m_oct
        tax
        jsr m_oct
        jsr ay_w
        dec larg
        bne -
m_suite: ldy #0
        lda (mus),y
        sta m_n
m_r:    rts
m_oct:  ldy #0
        lda (mus),y
        inc mus
        bne +
        inc mus+1
+       rts
silence: ldx #10
-       lda #0
        jsr ay_w
        dex
        cpx #7
        bne -
        rts

octet:  ldy #0
        lda (tab),y
        inc tab
        bne +
        inc tab+1
+       rts
        .include "psg.s"
        .include "clavier.s"
        .cerror * > TABLE, "programme de scène trop long"
