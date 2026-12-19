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

charger_salle:
        pha                 ; niveau
        txa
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

; Lit le fichier l_nom dans la RAM à partir de L_PTR. Carry = 1 si erreur (A = errno).
charger:
        ldx #l_nom_fin-l_nom-1  ; la pile de la LOCI reçoit le nom à l'envers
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
        ldx L_CNT+1
        beq l_reste
        ldy #0
-       lda MIA_RW0
        sta (L_PTR),y
        iny
        bne -
        inc L_PTR+1
        dex
        bne -
l_reste:
        ldy #0
        cpy L_CNT
        beq l_ok
-       lda MIA_RW0
        sta (L_PTR),y
        iny
        cpy L_CNT
        bne -
l_ok:   clc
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

l_op:   sta MIA_OP
        jmp MIA_SPIN        ; retour : A, X

l_nom:  .text "1:/POP/NNSS.BIN"
l_nom_fin:
ext_bin: .text "BIN"
ext_lst: .text "LST"
