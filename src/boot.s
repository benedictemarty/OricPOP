; Chargeur de démarrage (E11) : POP.TAP contient ce seul programme, en $0500. Il lit 1:/POP/MENU.BIN (écran titre), puis BOOT.BIN (le jeu), sur la clé de la LOCI
; et le recopie en RAM par enregistrements, puis lance le jeu.
; Enregistrement : type (0 données, 1 remplissage, 2 lancement), adresse (2), longueur (2), valeur de remplissage (1),
; puis les données (type 0 seulement ; au plus $4000 octets, la XRAM en a $10000).
        .cpu "6502"
LOCI_ID    = $0319              ; marque d'identité de la LOCI : « L »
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
typ   = $F0             ; en-tête de l'enregistrement, dans l'ordre du fichier : type,
ptr   = $F1             ; destination courante,
cnt   = $F3             ; octets restants,
val   = $F5             ; valeur de remplissage
MESSAGE = $BB80 + 12 * 40   ; ligne 12 de l'écran de texte

        * = $0500
debut:  jmp init                ; (au-delà de $0600 : exécuté une seule fois, avant d'être recouvert par le jeu)
relire: ldx #$FF
        txs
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
        beq erreur
        sta fd
boucle: lda #6                  ; en-tête de l'enregistrement
        ldx #0
        jsr lire
-       lda MIA_RW0
        sta typ,x
        inx
        cpx #6
        bne -
        lda typ
        cmp #2
        beq lance
        cmp #1
        beq remplir
        lda cnt                 ; données : lire dans la XRAM, puis copier
        ldx cnt+1
        jsr lire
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
lance:  jsr fermer
        jmp (ptr)

illisible:
        jsr fermer
erreur: lda #1                  ; le message, écrit en noir par init, passe en rouge ; on recommence tout après une demi-seconde environ
        sta MESSAGE
        ldx #0
        ldy #0
-       inx
        bne -
        iny
        bne -
        jmp relire

fermer: lda fd
        sta MIA_A
        lda #OP_CLOSE
        bne op                  ; (toujours)

; Lit A + 256*X octets de la clé vers la XRAM, à partir de $0000, et prépare leur lecture par RW0. Rend X = 0.
lire:   ldy #0
        sty MIA_XSTACK
        sty MIA_XSTACK
        stx MIA_XSTACK
        sta MIA_XSTACK
        lda fd
        sta MIA_A
        lda #OP_READ_XRAM
        jsr op
        cpx #$FF
        beq illisible
        ldx #1
        stx MIA_STEP0
        dex
        stx MIA_ADDR0
        stx MIA_ADDR0+1
        rts
op:     sta MIA_OP
        jmp MIA_SPIN            ; retour : A, X
fd:     .byte 0
nom:    .if FIN
        .text "1:/POP/FINI.BIN" ; épilogue (src/fin.s) : ce chargeur est aussi le fichier POP/9900.BIN, que le jeu lit en $0500 à la victoire (main.s)
        .else
        .text "1:/POP/MENU.BIN"  ; écran titre ; il fait ensuite lire BOOT.BIN (le jeu) par ce même chargeur (src/titre.s)
        .endif
nom_fin:
        .cerror * > $0600, "chargeur trop long : il serait recouvert par le jeu"

        * = $0600
init:   sei
        cld
        ldx #0                  ; carte LOCI présente ? Son firmware met un « L » en $0319. Sans elle, on lit là l'octet haut du compteur T2
-       lda LOCI_ID             ; du VIA (répété dans toute la page 3), qui change tous les 256 cycles : le « L » doit tenir 256 lectures.
        cmp #'L'                ; À vérifier avant d'écrire en $0314
        bne absente
        inx
        bne -
        lda #$80                ; overlay Microdisc : RAM en $C000-$FFEF
        sta $0314
        ldx #0
-       lda texte,x
        sta MESSAGE,x
        inx
        cpx #40
        bne -
        jmp relire
absente: ldx #0                 ; message en rouge, puis arrêt : rien d'autre n'a été modifié, le bouton RESET rend la main au BASIC
-       lda texte_loci,x
        sta MESSAGE,x
        inx
        cpx #40
        bne -
arret:  jmp arret
texte_loci: .byte 1             ; encre rouge
        .text "CARTE LOCI ABSENTE : ELLE EST REQUISE  "
        .cerror * - texte_loci != 40, "message : 40 caractères"
texte:  .byte 0                 ; encre noire : invisible tant que tout va bien
        .text "CLE USB ILLISIBLE : NOUVEL ESSAI..."
        .fill 4, $20
