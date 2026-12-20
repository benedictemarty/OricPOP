; Harnais E6.4b : début de niveau d'origine en 6502 NMOS (port de `level_start` de Neo6502POP, sans le dessin).
; Les symboles POP_* viennent de symboles.inc ; paramètres par -D : LEVELNO, BGSET, KIDSWORD.
        .cpu "6502"
        .include "symboles.inc"
        .if DRAW && LIBS            ; partie 1 : bibliothèques, en $C000 (le harnais est assemblé à part, en HARNAIS)
        * = $C000
        .include "../src/zp.s"
ROOM_IMG = ROOMIMG
PEEL_FIN = $E800
PREV_BASE = PREVBASE
        .include "../src/hooks.s"
        .include "../src/input_orig.s"
        .include "../src/dessin.s"
        .include "../src/lay.s"
        .include "../src/loci.s"
        .include "../src/changesalle.s"
        .include "../src/decor.s"
        .include "../src/peel.s"
        .include "../src/bandes.s"
        .include "../src/drawall.s"
        .include "../src/cadence.s"
        .include "../src/clavier.s"
        .include "../src/entree.s"
        .if RUN
LIRE_TOUCHES = oric_input         ; jeu : balayage du clavier
        .else
LIRE_TOUCHES = oric_input_map     ; essais : la matrice est préparée par le harnais, sans balayage
        .endif
        .include "../src/frame.s"
        .else
        .if DRAW
        .include "libs.inc"         ; adresses des bibliothèques, relevées à l'assemblage de la partie 1
        .endif


zero    .macro
        lda #0
        sta \1
        .endm

        * = HARNAIS
debut:  sei
        cld
        .if RUN
        ldx #0                    ; texte sous l'image : lignes 25 à 27 ($BF68-$BFDE) à zéro (attribut : encre noire),
-       lda #0                    ; puis l'attribut de mode dans la dernière cellule ($BFDF) : HIRES 50 Hz (30)
        sta $BF68,x
        inx
        cpx #$77
        bne -
        lda #30
        sta $BFDF
        .endif
        lda #$80                  ; overlay Microdisc : RAM en $C000-$DFFF
        sta $0314
        ldx #$FF
        txs
        lda #0
        tax
-       sta $00,x                 ; page zéro et variables d'origine à zéro
        sta $0400,x
        sta $0500,x
        inx
        bne -
        lda #LEVELNO
        sta POP_level
        sta POP_NextLevel
        jsr POP_SETINITIALS       ; niveau brut -> état de départ (E6.4a)
        lda #BGSET
        sta POP_BGset1
        lda #$80
        sta POP_yellowflag
        lda #86
        sta POP_ShadFace
        lda #KIDSWORD
        sta POP_gotsword
        lda #2
        sta POP_ShadID
        jsr POP_initialguards
        lda #$FF
        sta POP_MinLeft
        sta POP_SecLeft
        sta POP_cutorder
        lda #1
        sta POP_soundon
        jsr POP_initCDbuf
        lda #3                    ; initmaxstr : 3 points de vie
        sta POP_origstrength
        jsr POP_startkid
        lda POP_KidScrn           ; FirstFrame : cutscrn <- KidScrn, puis PrepCut
        sta POP_cutscrn
        #zero POP_VisScrn
        jsr POP_PrepCut
        .if DRAW
        lda POP_VisScrn
        sta oric_salle             ; salle dont les images sont chargées (par le script de test)
        lda #<PEELBASE             ; tampon des fonds sauvegardés : juste après le fichier d'images de la salle
        sta peel_base
        lda #>PEELBASE
        sta peel_base+1
        jsr peel_init
        jsr POP_ZEROLSTS
        lda POP_VisScrn
        sta POP_SCRNUM
        jsr POP_SURE
        jsr oric_drawall           ; décor (bg, fg)
deco:
        jsr POP_ZEROLSTS           ; DoFast d'origine : les personnages
        lda POP_VisScrn
        sta POP_SCRNUM
        jsr POP_addchars
        jsr POP_fast
        jsr oric_drawall           ; liste mid seule : bg et fg sont vides
        .if RUN
        jsr oric_cadence_init
rn_jeu: jsr oric_frame              ; jeu : image après image, sans fin, 12 images par seconde
        jsr oric_cadence
        jmp rn_jeu
        .endif
        .if FRAMES
        .if PACE
        jsr oric_cadence_init
        .endif
        lda #FRAMES
        sta nframes
of_boucle:
        .if KEYBIT
        lda nframes                ; la touche est maintenue à partir de la trame KEYAFTER (colonne KEYCOL)
        cmp #FRAMES - KEYAFTER
        bne of_sans
        lda #KEYBIT
        sta kb_mat+KEYCOL
of_sans:
        .endif
        jsr oric_frame
        .if PACE
        jsr oric_cadence
        .endif
        dec nframes
        bne of_boucle
        .endif
        .endif
fin:    jmp fin
nframes: .byte 0
        .if FRAMES
redo_salle: jsr POP_PrepCut        ; le prince change de salle : cutscrn -> VisScrn, voisines (GETSCRNS)
redo:   jsr oric_redessin
fin2:   jmp fin2
        .endif
        .endif
