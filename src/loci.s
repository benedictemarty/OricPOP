; Chargement des fichiers d'une salle depuis la clé USB par l'API de la LOCI (E5).
; Protocole validé par l'étude (Neo6502POP/docs/ETUDE-ORIC.md) : le nom est empilé à l'envers sur la pile
; XRAM, OPEN, READ_XRAM vers la XRAM, CLOSE, puis copie de la XRAM vers la RAM par RW0.
;
; `charger_salle` : A = niveau (1 à 14), X = salle (1 à 24).
;   Lit POP/NNSS.BIN (images) dans BUF_IMG et POP/NNSS.LST (liste de dessin) dans BUF_LST, et place
;   D_IMG et D_LST sur ces tampons. Sortie : carry = 0 si tout va bien ; carry = 1 en cas d'erreur
;   (A = errno de la LOCI lu en $03AD). Les fichiers sont lus en lecture seule.
; Le code se modifie lui-même (chiffres du nom) : en RAM.

; (zp.s doit avoir été inclus avant)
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
MAX_LU       = $1400        ; octets demandés au plus (une salle fait au plus 4 083 octets)
BUF_IMG      = $2000        ; 5 Ko : $2000 à $33FF
BUF_LST      = $3400        ; 1 Ko : liste de dessin (4 x 182 + 1 octets au plus)
IMG_BUF      = $E714        ; 372 octets : une image de personnage (largeur, hauteur, pixels ; 371 octets au plus)

charger_salle:
        jsr nom_salle
        lda #<BUF_IMG
        sta L_PTR
        lda #>BUF_IMG
        sta L_PTR+1
        jsr charger
        bcs l_fin
        ldx #2              ; extension LST
-       lda ext_lst,x
        sta l_nom+12,x
        dex
        bpl -
        lda #<BUF_LST
        sta L_PTR
        lda #>BUF_LST
        sta L_PTR+1
        jsr charger
        bcs l_fin
        lda #<BUF_IMG
        sta D_IMG
        lda #>BUF_IMG
        sta D_IMG+1
        lda #<BUF_LST
        sta D_LST
        lda #>BUF_LST
        sta D_LST+1
        clc
l_fin:  rts

; Écrit le nom 1:/POP/NNSS.BIN dans l_nom : A = niveau, X = salle.
nom_salle:
        pha                 ; niveau
        txa
        pha                 ; salle
        ldx #14             ; gabarit du nom : 1:/POP/NNSS.BIN
        stx l_len
-       lda gab_salle,x
        sta l_nom,x
        dex
        bpl -
        pla
        jsr chiffres        ; salle : dizaines en X, unités en A
        sta l_nom+10
        stx l_nom+9
        pla
        jsr chiffres
        sta l_nom+8
        stx l_nom+7
        ldx #2              ; extension BIN
-       lda ext_bin,x
        sta l_nom+12,x
        dex
        bpl -
        rts

gset:   .byte '3'          ; chiffre du dossier des images de l'adversaire (table 3), selon le niveau (harnais)
ci_dst: .word IMG_BUF      ; destination de charger_image (IMG_BUF, ou un emplacement d'image de bandes.s)

; `charger_image` : A = table de personnage (0 à 6), X = image (1 à 255) ; lit POP/Cn/NNN.IMG dans IMG_BUF
; (largeur, hauteur, puis les pixels). Sortie : carry = 1 et A = errno si le fichier manque.
charger_image:
        pha
        txa
        pha
        ldx #16
        stx l_len
-       lda gab_image,x
        sta l_nom,x
        dex
        bpl -
        pla                 ; image : centaines, dizaines, unités
        ldy #'0'
-       cmp #100
        bcc +
        sbc #100
        iny
        bne -
+       sty l_nom+10
        jsr chiffres
        sta l_nom+12
        stx l_nom+11
        pla                 ; table (0 à 6), bit 7 : variante retournée (POP/Dn)
        asl
        bcc +
        ldx #'D'
        stx l_nom+7
+       lsr
        clc
        adc #'0'
        cmp #'3'            ; table 3 : l'adversaire du niveau en cours (gset : '3', '7', '8', '9' ou 'A')
        bne +
        lda gset
+       sta l_nom+8
        lda ci_dst
        sta L_PTR
        lda ci_dst+1
        sta L_PTR+1
        jmp charger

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

l_err2: lda L_FD            ; lecture échouée : fermer, puis signaler
        sta MIA_A
        lda MIA_ERRNO
        pha
        lda #OP_CLOSE
        jsr l_op
        pla
        sec
        rts
l_err:  lda MIA_ERRNO
        sec
        rts

; Lit le fichier l_nom dans la RAM à partir de L_PTR. Carry = 1 si erreur (A = errno).
charger:
        ldx l_len           ; la pile de la LOCI reçoit le nom à l'envers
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
        sta L_FD
        lda #0              ; adresse XRAM 0
        sta MIA_XSTACK
        sta MIA_XSTACK
        lda #>MAX_LU        ; nombre d'octets demandés
        sta MIA_XSTACK
        lda #<MAX_LU
        sta MIA_XSTACK
        lda L_FD
        sta MIA_A
        lda #OP_READ_XRAM
        jsr l_op
        cpx #$FF
        beq l_err2
        sta L_CNT           ; octets lus : AX
        stx L_CNT+1
        lda L_FD
        sta MIA_A
        lda #OP_CLOSE
        jsr l_op
        lda #1              ; copie XRAM -> RAM par RW0
        sta MIA_STEP0
        lda #0
        sta MIA_ADDR0
        sta MIA_ADDR0+1
        lda L_CNT+1                 ; pages entières : groupes de 4 octets, adresses patchées (12 cycles par octet au lieu de 18)
        sta L_PG
        beq l_reste
-       jsr lr_patch
        lda #64
        jsr lr_go
        inc L_PTR+1
        dec L_PG
        bne -
l_reste:
        jsr lr_patch                ; reste : groupes de 4 puis octets isolés
        lda L_CNT
        lsr
        lsr
        beq lr_t
        jsr lr_go
lr_t:   lda L_CNT
        and #3
        beq l_ok
        tax
-       lda MIA_RW0
lr_e:   sta $FFFF,y
        iny
        dex
        bne -
        jmp l_ok
l_ok:   clc
        rts
l_op:   sta MIA_OP
        jmp MIA_SPIN        ; retour : A, X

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
L_PG:   .byte 0
L_GR:   .byte 0
l_nom:  .fill 17            ; nom du fichier en cours de lecture (au plus 17 caractères)
l_len:  .byte 0             ; longueur du nom moins 1
gab_salle: .text "1:/POP/NNSS.BIN"
gab_image: .text "1:/POP/C0/NNN.IMG"
ext_bin: .text "BIN"
ext_lst: .text "LST"
