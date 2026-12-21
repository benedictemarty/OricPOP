; Chargeur de démarrage (E11) : POP.TAP contient ce seul programme, en $0500. Il lit 1:/POP/BOOT.BIN sur la clé de la LOCI
; et le recopie en RAM par enregistrements, puis lance le jeu.
; Enregistrement : type (0 données, 1 remplissage, 2 lancement), adresse (2), longueur (2), valeur de remplissage (1),
; puis les données (type 0 seulement ; au plus $4000 octets, la XRAM en a $10000).
        .cpu "6502"
MIA_RW0    = $03A4
MIA_STEP0  = $03A5
MIA_ADDR0  = $03A6
MIA_XSTACK = $03AC
MIA_OP     = $03AF
MIA_SPIN   = $03B0
MIA_A      = $03B4
OP_OPEN      = $14
OP_CLOSE     = $15
OP_READ_XRAM = $17
O_RDONLY     = $01
ptr   = $F0             ; destination courante
cnt   = $F2             ; octets restants
val   = $F4             ; valeur de remplissage
typ   = $F5

        * = $0500
debut:  sei
        cld
        ldx #$FF
        txs
        lda #$80                ; overlay Microdisc : RAM en $C000-$FFEF
        sta $0314
        ldx #nom_fin-nom-1      ; la pile de la LOCI reçoit le nom à l'envers
-       lda nom,x
        sta MIA_XSTACK
        dex
        bpl -
        lda #O_RDONLY
        sta MIA_A
        lda #OP_OPEN
        jsr op
        cpx #$FF
        bne +
        jmp erreur
+       sta fd
boucle: lda #6                  ; en-tête de l'enregistrement
        ldx #0
        jsr lire
        jsr debut_xram
        lda MIA_RW0
        sta typ
        lda MIA_RW0
        sta ptr
        lda MIA_RW0
        sta ptr+1
        lda MIA_RW0
        sta cnt
        lda MIA_RW0
        sta cnt+1
        lda MIA_RW0
        sta val
        lda typ
        cmp #2
        beq lance
        cmp #1
        beq remplir
        lda cnt                 ; données : lire dans la XRAM, puis copier
        ldx cnt+1
        jsr lire
        jsr debut_xram
        ldx cnt+1
        beq reste
page:   ldy #0
-       lda MIA_RW0
        sta (ptr),y
        iny
        bne -
        inc ptr+1
        dex
        bne page
reste:  ldy #0
-       cpy cnt
        beq boucle
        lda MIA_RW0
        sta (ptr),y
        iny
        jmp -
remplir: ldx cnt+1
        beq rest2
        lda val
pg2:    ldy #0
-       sta (ptr),y
        iny
        bne -
        inc ptr+1
        dex
        bne pg2
rest2:  lda val
        ldy #0
-       cpy cnt
        beq boucle
        sta (ptr),y
        iny
        jmp -
lance:  lda fd
        sta MIA_A
        lda #OP_CLOSE
        jsr op
        jmp (ptr)
erreur: jmp erreur

; Lit A + 256*X octets de la clé vers la XRAM, à partir de $0000.
lire:   pha
        txa
        pha
        lda #0
        sta MIA_XSTACK
        sta MIA_XSTACK
        pla
        sta MIA_XSTACK
        pla
        sta MIA_XSTACK
        lda fd
        sta MIA_A
        lda #OP_READ_XRAM
        jsr op
        cpx #$FF
        beq erreur
        rts
debut_xram:
        lda #1
        sta MIA_STEP0
        lda #0
        sta MIA_ADDR0
        sta MIA_ADDR0+1
        rts
op:     sta MIA_OP
        jmp MIA_SPIN            ; retour : A, X
fd:     .byte 0
nom:    .if FIN
        .text "1:/POP/FIN.BIN"
        .else
        .text "1:/POP/BOOT.BIN"
        .endif
nom_fin:
