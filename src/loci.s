; Lecture de la clé USB par l'API de la LOCI, et images gardées dans sa mémoire (XRAM, 64 Ko).
; Protocole validé par l'étude (Neo6502POP/docs/ETUDE-ORIC.md) : le nom est empilé à l'envers sur la pile
; XRAM, OPEN, READ_XRAM vers la XRAM, CLOSE ; la XRAM se lit ensuite octet par octet par RW0, à l'adresse ADDR0 qui avance seule.
;
; Toutes les images restent en XRAM : aucun fichier n'est ouvert pendant une image du jeu.
;   X_PERSO : tables de personnages communes (POP/0000.BIN) ; X_SALLE : images de décor de la salle (POP/NNSS.BIN) ;
;   X_GARDE : images de l'adversaire (POP/00CC.BIN) ; X_TMP : passage des fichiers copiés en RAM.
; Réservé à la LOCI, jamais écrit par le jeu : $8000-$81FF (réglages de son menu) et $BFFC-$FFFF (vecteurs, trampoline).
; Un répertoire commence à une page et contient, à 4 x numéro : largeur, hauteur, adresse XRAM des pixels (tools/images_oric.py).
; Le menu de la LOCI (bouton Action) sauve la RAM dans la XRAM, à partir de $0000 : la marque X_MARQUE disparaît alors, et le jeu
; relit ses fichiers (x_intact, changesalle.s).
; Le code se modifie lui-même : en RAM. (zp.s doit avoir été inclus avant)
MIA_RW0    = $03A4
MIA_STEP0  = $03A5
MIA_ADDR0  = $03A6
MIA_XSTACK = $03AC
MIA_ERRNO  = $03AD
MIA_OP     = $03AF
MIA_SPIN   = $03B0
MIA_A      = $03B4
OP_OPEN      = $14
OP_CLOSE     = $15
OP_READ_XRAM = $17
O_RDONLY     = $01
X_PERSO  = $0000            ; (mêmes valeurs dans tools/images_oric.py, vérifiées par tests/test_xram.py)
X_MARQUE = $07FC            ; « POP! » : entrée 63 de la table 5, qui n'a pas d'images
X_SALLE  = $8400
X_GARDE  = $9C00
X_TMP    = $B400
        .weak
IMG_BUF = $E714             ; 372 octets : une image de personnage (largeur, hauteur, pixels ; 371 octets au plus)
        .endweak

; Écrit le nom 1:/POP/NNSS.BIN dans l_nom : A = NN (niveau), X = SS (salle).
nom_salle:
        pha
        txa
        pha
        ldx #14
-       lda gab_salle,x
        sta l_nom,x
        dex
        bpl -
        pla
        jsr chiffres        ; dizaines en X, unités en A
        sta l_nom+10
        stx l_nom+9
        pla
        jsr chiffres
        sta l_nom+8
        stx l_nom+7
        rts

; A (0 à 99) -> A = chiffre des unités, X = chiffre des dizaines, en ASCII
chiffres:
        ldx #'0'
-       cmp #10
        bcc +
        sbc #10
        inx
        bne -
+       adc #'0'            ; la retenue est à 0 (bcc pris)
        rts

; Lit le fichier l_nom dans la XRAM, à partir de la page A. C = 1 si erreur ou fichier vide (A = errno) ; x_cnt = octets lus.
x_lire: sta x_dst
        ldx #14             ; la pile de la LOCI reçoit le nom à l'envers
-       lda l_nom,x
        sta MIA_XSTACK
        dex
        bpl -
        lda #O_RDONLY
        sta MIA_A
        lda #OP_OPEN
        jsr l_op
        cpx #$FF
        beq l_err
        sta l_fd
        lda x_dst           ; adresse XRAM
        sta MIA_XSTACK
        lda #0
        sta MIA_XSTACK
        lda x_dst           ; octets demandés au plus : la LOCI refuse plus de $7FFF, et tout ce qui dépasserait la XRAM
        lsr
        eor #$7F            ; $7FFC pour X_PERSO, $25FC à $3DFC pour les autres
        sta MIA_XSTACK
        lda #$FC
        sta MIA_XSTACK
        lda l_fd
        sta MIA_A
        lda #OP_READ_XRAM
        jsr l_op
        sta x_cnt           ; octets lus : AX
        stx x_cnt+1
        lda MIA_ERRNO
        pha
        lda l_fd
        sta MIA_A
        lda #OP_CLOSE
        jsr l_op
        pla
        ldx x_cnt+1
        cpx #$FF            ; C = 1 : lecture ratée
        bcs +
        pha
        txa
        ora x_cnt
        cmp #1              ; C = 0 : fichier vide
        pla
        bcc l_vide
        clc
+       rts
l_vide: sec
        rts
l_err:  lda MIA_ERRNO
        sec
        rts
l_op:   sta MIA_OP
        jmp MIA_SPIN        ; retour : A, X

; Copie en RAM, à partir de L_PTR, le fichier que x_lire vient de placer en X_TMP.
x_ram:  lda #<X_TMP
        sta MIA_ADDR0
        lda #>X_TMP
        sta MIA_ADDR0+1
        lda #1
        sta MIA_STEP0
        jmp x_copie

; Image de décor A (bit 7 : seconde table) : son en-tête dans x_hdr. Z = 1 si la salle ne l'a pas. Garde Y et la page zéro.
x_decor:
        cmp #$80
        and #$7F
        tax
        lda #>X_SALLE
        bcc x_ent
        lda #>(X_SALLE + $200)

; Entrée X du répertoire de la page A : x_hdr = largeur, hauteur, adresse XRAM des pixels. Z = 1 si l'image n'existe pas. Garde Y.
x_ent:  sta x_dst
        txa
        asl
        asl                 ; retenue : seconde page du répertoire
        sta MIA_ADDR0
        lda x_dst
        adc #0
        sta MIA_ADDR0+1
        lda #1
        sta MIA_STEP0
        lda MIA_RW0
        sta x_hdr
        lda MIA_RW0
        sta x_hdr+1
        lda MIA_RW0
        sta x_hdr+2
        lda MIA_RW0
        sta x_hdr+3
        lda x_hdr+1
        rts

x_adr:  lda x_hdr+2         ; RW0 sur les pixels de l'image x_hdr
        sta MIA_ADDR0
        lda x_hdr+3
        sta MIA_ADDR0+1
        rts

; Pixels de l'image x_hdr vers L_PTR.
x_pix:  lda #0
        sta x_cnt+1
        ldx x_hdr           ; largeur x hauteur
        clc
-       adc x_hdr+1
        bcc +
        inc x_cnt+1
        clc
+       dex
        bne -
        sta x_cnt
        jsr x_adr

; x_cnt octets de RW0 vers L_PTR (12 cycles par octet).
x_copie:
        lda x_cnt+1         ; pages entières : groupes de 4 octets, adresses patchées
        sta L_PG
        beq l_reste
-       jsr lr_patch
        lda #64
        jsr lr_go
        inc L_PTR+1
        dec L_PG
        bne -
l_reste:
        jsr lr_patch        ; reste : groupes de 4 puis octets isolés
        lda x_cnt
        lsr
        lsr
        beq lr_t
        jsr lr_go
lr_t:   lda x_cnt
        and #3
        beq l_ok
        tax
-       lda MIA_RW0
lr_e:   sta $FFFF,y
        iny
        dex
        bne -
l_ok:   clc
        rts

; lr_patch : opérandes patchés sur L_PTR, Y = 0 ; lr_go : A groupes de 4 octets de RW0 vers L_PTR + Y (Y avance)
lr_patch:
        lda L_PTR
        sta lr_a+1
        sta lr_b+1
        sta lr_c+1
        sta lr_d+1
        sta lr_e+1
        lda L_PTR+1
        sta lr_a+2
        sta lr_b+2
        sta lr_c+2
        sta lr_d+2
        sta lr_e+2
        ldy #0
        rts
lr_go:  sta L_GR
lr_g:   lda MIA_RW0
lr_a:   sta $FFFF,y
        iny
        lda MIA_RW0
lr_b:   sta $FFFF,y
        iny
        lda MIA_RW0
lr_c:   sta $FFFF,y
        iny
        lda MIA_RW0
lr_d:   sta $FFFF,y
        iny
        dec L_GR
        bne lr_g
        rts

gset:   .byte 1             ; jeu d'images de l'adversaire (POP/00CC.BIN), selon le niveau
ci_dst: .word IMG_BUF       ; destination de charger_image (IMG_BUF, ou un emplacement d'image de bandes.s)
x_pg:   .byte >X_PERSO, >(X_PERSO + $200), >(X_PERSO + $400), >X_GARDE, >(X_PERSO + $600), >(X_PERSO + $700), >(X_PERSO + $800) ; répertoire de chaque table
        .byte >X_SALLE, >(X_SALLE + $200)                 ; 7 et 8 : décor (images décalées de la liste mid)

; `charger_image` : A = table (0 à 6 : personnages, 7 et 8 : décor ; bit 7 : image à retourner), X = image (1 à 127) ; copie de la XRAM vers ci_dst
; la largeur, la hauteur, puis les pixels. Sortie : C = 1 si l'image n'existe pas. Nécessite revtab (lay.s).
charger_image:
        sta ci_t
        and #$7F
        tay
        lda x_pg,y
        jsr x_ent
        bne +
        sec
        rts
+       lda ci_dst
        sta L_PTR
        lda ci_dst+1
        sta L_PTR+1
        ldy #0
        lda x_hdr
        sta (L_PTR),y
        iny
        lda x_hdr+1
        sta (L_PTR),y
        lda L_PTR
        clc
        adc #2
        sta L_PTR
        bcc +
        inc L_PTR+1
+       bit ci_t
        bmi +
        jmp x_pix
+               jsr x_adr           ; retournée : chaque ligne est lue de gauche à droite et rangée de droite à gauche, bits inversés
ci_l:   ldy x_hdr
        dey
-       ldx MIA_RW0
        lda revtab,x
        sta (L_PTR),y
        dey
        bpl -
        lda L_PTR
        clc
        adc x_hdr
        sta L_PTR
        bcc +
        inc L_PTR+1
+       dec x_hdr+1
        bne ci_l
        clc
        rts

ci_t:   .byte 0
l_fd:   .byte 0
x_dst:  .byte 0
x_cnt:  .word 0
x_hdr:  .fill 4             ; largeur, hauteur, adresse XRAM des pixels
L_PG:   .byte 0
L_GR:   .byte 0
l_nom:  .fill 15            ; nom du fichier à lire
gab_salle: .text "1:/POP/NNSS.BIN"
