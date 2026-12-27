; Le jeu : début de niveau d'origine en 6502 NMOS (port de `level_start` de Neo6502POP), boucle d'images, changement de niveau.
; Assemblé en deux parties par tools/construire.py : LIBS=1, les bibliothèques en $C000 ; LIBS=0, le programme en page 2 (HARNAIS).
; RUN=1 : le jeu ; RUN=0 : les essais (FRAMES images, touche simulée KEYCOL/KEYBIT/KEYAFTER, puis arrêt en `fin`).
; Les symboles POP_* viennent de symboles.inc ; niveau de départ : LEVELNO.
        .cpu "6502"
        .include "symboles.inc"
lv_niv = ADR_NIV                   ; niveau en cours (changement de niveau)
        .if DRAW && LIBS            ; partie 1 : bibliothèques, en $C000 (le harnais est assemblé à part, en HARNAIS)
        * = $C000
        .include "zp.s"
        .include "hooks.s"
        .include "input_orig.s"
        .include "dessin.s"
        .include "lay.s"
        .include "loci.s"
        .include "changesalle.s"
        .include "decor.s"
        .include "compo.s"
        .include "drawall.s"
        .include "cadence.s"
        .include "clavier.s"
        .include "entree.s"
        .if RUN
LIRE_TOUCHES = oric_input         ; jeu : balayage du clavier
        .else
LIRE_TOUCHES = oric_input_map     ; essais : la matrice est préparée par le harnais, sans balayage
        .endif
        .include "frame.s"
; Scènes de la princesse et épilogue : ce sont d'autres programmes (tools/scenes_oric.py, tools/fin_oric.py). Le jeu a recouvert le chargeur
; de POP.TAP : il en relit une copie, le fichier POP/99SS.BIN (src/boot.s), qui lit POP/SCSS.BIN et le lance. SS = 10 x scène + état du
; sablier (3 à 7, getglass d'origine). Victoire (YouWin) : scène 7, puis l'épilogue ; temps écoulé (YouLose) : scène 6, puis l'écran titre.
        .if RUN
; Niveau suivant (LoadNext1 d'origine) : une scène avant les niveaux 2, 4, 6, 8, 9 et 12. Elle fait relire le jeu (BOOT.BIN), qui reprend au
; niveau laissé dans CHOIX, avec les points de vie et le temps laissés au bas de la pile (SUITE_GARDER).
rn_scenes:
        ldx POP_NextLevel
        cpx POP_level
        beq rn_coupe               ; mort : le niveau recommence
        jsr snd_coupe
-       jsr MUSIQUE                ; l'air de l'escalier est joué jusqu'au bout
        jsr oric_cadence
        lda POP_SongCue
        bne -
        ldx POP_NextLevel
        cpx #15
        bcs rn_sans
        lda rn_cuts,x
        beq rn_sans
        pha
        txa
        sta CHOIX
        eor #$5A
        sta CHOIX+1
        jsr SUITE_GARDER
        jsr SUITE + 15             ; GETMINLEFT
        pla
        ldx POP_MinLeft            ; état du sablier (BCD, comme getglass)
        cpx #$41
        bcs rn_verre
        adc #1                     ; (retenue à 0)
        cpx #$21
        bcs rn_verre
        adc #1
        cpx #$11
        bcs rn_verre
        adc #1
        cpx #6
        bcs rn_verre
        adc #1
rn_verre:
        jmp rn_prog
rn_coupe: jsr MUSIQUE + 3
rn_sans: jmp rn_choisi
rn_cuts: .byte 0, 0, 13, 0, 23, 0, 33, 0, 83, 43, 0, 0, 53, 0, 0

rn_perdu: lda #60
        bne rn_prog
rn_fin: lda #70
rn_prog:
        pha
        jsr snd_coupe
        jsr MUSIQUE + 3
        pla
        tax
        lda #99
        jsr nom_salle              ; "1:/POP/99SS.BIN"
        lda #>X_TMP
        jsr x_sur
        lda #<CHARGEUR
        sta L_PTR
        lda #>CHARGEUR
        sta L_PTR+1
        jsr x_ram
        jmp CHARGEUR + 3           ; `relire`
CHARGEUR = $0500
        .else
rn_fin: jmp rn_fin
rn_perdu = rn_fin
        .endif
fin_bibliotheques:
        .cerror * > IMG_BUF, "bibliothèques trop longues : elles recouvrent le tampon d'image"
        * = NIVEAU                   ; sons, message, changement de niveau
        .include "son.s"
        .include "erreur.s"
tb_bg:  #MAC_BG                     ; fond du décor par niveau (indice : niveau)
tb_gs:  #MAC_GS                     ; fichier des images de l'adversaire (POP/00CC.BIN) par niveau
        .if RUN
; Changement de niveau (LoadNextLevel d'origine, sans les scènes) : lit POP/NN00.BIN (le niveau) dans blueprnt, le début de niveau
; (redebut) refait le reste. Niveau illégal : on recommence le niveau en cours.
rn_niveau:
        lda POP_NextLevel
        beq rn_ill
        cmp #15
        bcc rn_ok
rn_ill: lda POP_level
rn_ok:  sta lv_niv
        ldx #0
        jsr nom_salle              ; A = niveau, X = salle 0 : "1:/POP/NN00.BIN"
        lda #>X_TMP
        jsr x_sur
        lda #<BLUEPRINT
        sta L_PTR
        lda #>BLUEPRINT
        sta L_PTR+1
        jmp x_ram
; Sorties du code d'origine : fin de partie (niveau 1), mort (niveau en cours : NextLevel = level) et niveau suivant.
; Le niveau est relu sur la clé (l'état des herses, gardes et potions a changé), puis le début de niveau remet la pile à zéro.
rn_partie:
        jsr SUITE_NOUVELLE
        jmp rn_choisi
rn_relance:
        jsr SUITE_SAUVER              ; points de vie, temps (src/regles.s)
        jmp rn_scenes              ; une scène avant ce niveau ?
rn_choisi:
        jsr rn_niveau
        jmp HARNAIS                ; jmp redebut
        .else
rn_partie:                         ; essais sans boucle de jeu : arrêt sur place
rn_relance: jmp rn_relance
        .endif
fin_niveau:
        .cerror * > $F068, "bloc NIVEAU trop long : il recouvre AUTO"
        .else
        .if DRAW
        .include "libs.inc"         ; adresses des bibliothèques, relevées à l'assemblage de la partie 1
        .endif


zero    .macro
        lda #0
        sta \1
        .endm

        * = HARNAIS
        .if RUN
        jmp redebut                ; entrée fixe pour rn_relance (assemblé avec les bibliothèques)
        .endif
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
        lda #LEVELNO              ; (lv_niv : fin de la page 2, hors du harnais)
        sta lv_niv
        .if RUN
        lda CHOIX                 ; niveau choisi au menu (titre.s) : il est lu sur la clé, sauf si c'est celui de BOOT.BIN
        tax
        eor #$5A
        cmp CHOIX+1
        bne redebut
        sta CHOIX                 ; (ne sert qu'une fois)
        jsr SUITE_RENDRE          ; au retour d'une scène : points de vie et temps
        cpx #LEVELNO
        beq redebut
        stx POP_NextLevel
        jmp rn_choisi
        .endif
redebut:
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
        ldx lv_niv                ; niveau en cours (changement de niveau : le harnais le relance avec le suivant)
        stx POP_level
        stx POP_NextLevel
        .if DRAW
        lda tb_gs,x               ; images des personnages et de l'adversaire de ce niveau, lues dans la XRAM
        sta gset
        jsr charger_persos
        .endif
        jsr POP_SETINITIALS       ; niveau brut -> état de départ (E6.4a)
        .if DRAW
        ldx lv_niv
        lda tb_bg,x
        .else
        lda #BGSET
        .endif
        sta POP_BGset1
        lda #$80
        sta POP_yellowflag
        lda #86
        sta POP_ShadFace
        ldx lv_niv
        lda #0                    ; l'épée : dès le niveau 2
        cpx #1
        beq +
        lda #1
+       sta POP_gotsword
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
        jsr SUITE_DEBUT               ; points de vie et temps gardés d'un niveau à l'autre
        jsr POP_startkid
        jsr SUITE_ENTREE              ; porte d'entrée, annonce du niveau
        lda POP_KidScrn           ; FirstFrame : cutscrn <- KidScrn, puis PrepCut
        sta POP_cutscrn
        #zero POP_VisScrn
        jsr POP_PrepCut
        .if DRAW
        lda POP_VisScrn
        sta oric_salle
        tax
        jsr charger_visible        ; images de la salle de départ
        jsr POP_ZEROLSTS
        lda POP_VisScrn
        sta POP_SCRNUM
        jsr POP_SURE
        jsr oric_drawall           ; décor (bg, fg)
deco:
        jsr POP_ZEROLSTS           ; DoFast d'origine : les personnages
        lda POP_VisScrn
        sta POP_SCRNUM
        jsr POP_addmobs
        jsr POP_addchars
        jsr POP_fast
        jsr oric_drawall           ; liste mid seule : bg et fg sont vides
        .if RUN
        jsr oric_cadence_init
rn_jeu: jsr oric_frame              ; jeu : image après image, sans fin, 12 images par seconde
        jsr oric_cadence
        lda POP_NextLevel          ; le prince est sorti du niveau ? (MainLoop d'origine : NextLevel != level)
        cmp POP_level
        beq rn_jeu
        jmp rn_relance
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
        .if DRAW
        .cerror * > ADR_NIV, "harnais trop long : il recouvre lv_niv"
        .endif
        .if FRAMES
redo_salle: jsr POP_PrepCut        ; le prince change de salle : cutscrn -> VisScrn, voisines (GETSCRNS)
redo:   jsr oric_redessin
fin2:   jmp fin2
        .endif
        .endif
