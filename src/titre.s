; Écran titre et menu : programme indépendant (POP/MENU.BIN), lu par le chargeur de POP.TAP (src/boot.s, en $0500, qui reste en place).
; JOUER : le même chargeur lit ensuite POP/BOOT.BIN, le jeu, qui recouvre ce programme. Le niveau choisi est laissé en CHOIX (page 2),
; suivi de son complément à $5A pour être reconnu ; main.s le lit. L'image du titre reste affichée pendant le chargement.
; Données de tools/titre_oric.py (titredata.inc) : police, prince qui court (RUN_*), musique.
; Rythme : T1 du VIA en marche continue, 100 passages par seconde, sans interruption.
        .cpu "6502"
        .include "titredata.inc"
VIA_T1CL = $0304
VIA_T1CH = $0305
VIA_ACR  = $030B
VIA_IFR  = $030D
MIA_XSTACK = $03AC
MIA_A      = $03B4
LIGNES_MENU = 5
PAS_MENU = 9                    ; hauteur d'une ligne du menu, à partir de la ligne 154 de l'écran
SEL_A   = 11                    ; colonnes en vidéo inverse sur la ligne choisie
SEL_B   = 28
; page zéro (le chargeur occupe $F0-$F5, tant qu'il charge)
src     = $80
dst     = $82
chr     = $84
m_p     = $86                   ; 3 x 2 octets : événement suivant de chaque voie
cl_a    = $8C
cl_b    = $8D
lig     = $8E
inv     = $8F
x_txt   = $90

        * = $0600
debut:  sei
        cld
        ldx #$FF
        txs
        inx
        txa
-       sta $BF68,x             ; lignes de texte sous l'image à zéro, puis attribut HIRES 50 Hz en dernière cellule
        inx
        cpx #$77
        bne -
        lda #30
        sta $BFDF
        lda #$5C                ; voies A et B : ton ; voie C : bruit (clavier.s l'écrit à chaque balayage)
        sta snd_mix
        jsr kb_scan             ; règle aussi le port A du VIA
        jsr touches             ; une touche tenue depuis le chargement ne compte pas
        lda act
        sta prec
        lda MUET                ; choix gardé d'une partie à l'autre
        cmp #$A5
        bne +
        lda #0
        sta son
+       jsr m_debut
        jsr menu
        lda #$40
        sta VIA_ACR
        lda #<9998
        sta VIA_T1CL
        lda #>9998
        sta VIA_T1CH

boucle: lda VIA_IFR
        and #$40
        beq boucle
        lda VIA_T1CL            ; efface le drapeau
        inc tic
        jsr musique
        lda tic
        and #7                  ; 12,5 images par seconde
        beq b_pr
        and #3
        cmp #2
        bne boucle
        jsr kb_scan
        jsr touches
        jsr choisir
        jmp boucle
b_pr:   jsr prince
        jmp boucle

; --- entrées : act = touches enfoncées (1 haut, 2 bas, 4 gauche, 8 droite, 16 ESPACE ou RETURN) ---
touches:
        lda #0
        sta act
        ldx #5
-       ldy t_col,x
        lda kb_mat,y
        and t_lig,x
        beq +
        lda act
        ora t_bit,x
        sta act
+       dex
        bpl -
        rts
t_col:  .byte 3, 6, 5, 7, 0, 5   ; emplacements : table des touches de la ROM (tests/test_titre.py)
t_lig:  .byte $10, $10, $10, $10, $10, $80
t_bit:  .byte 1, 2, 4, 8, 16, 16

choisir:
        lda prec
        eor #$FF
        and act
        ldx act
        stx prec
        tax                     ; appuis nouveaux
        beq ch_r
        lda page
        beq ch_menu
        txa                     ; page des commandes ou « à propos » : ESPACE revient au menu
        and #16
        beq ch_r
        lda #0
        sta page
        jmp menu
ch_menu:
        txa
        lsr
        bcs ch_haut
        lsr
        bcs ch_bas
        lsr
        bcs ch_gau
        lsr
        bcs ch_dro
        lda sel                 ; validation
        bne +
        jmp jouer
+       cmp #1
        beq ch_dro
        cmp #2
        beq ch_mus
        sbc #2                  ; (retenue à 1) ligne 3 : page 1, ligne 4 : page 2
        sta page
        jmp menu
ch_r:   rts
ch_haut: dec sel
        bpl +
        lda #LIGNES_MENU-1
        sta sel
+       jmp menu
ch_bas: inc sel
        lda sel
        cmp #LIGNES_MENU
        bcc +
        lda #0
        sta sel
+       jmp menu
ch_gau: lda sel
        cmp #2
        beq ch_mus
        cmp #1
        bne ch_r
        dec niveau
        bne +
        lda #14
        sta niveau
+       jmp menu
ch_dro: lda sel
        cmp #2
        beq ch_mus
        cmp #1
        bne ch_r
        inc niveau
        lda niveau
        cmp #15
        bcc +
        lda #1
        sta niveau
+       jmp menu
ch_mus: lda son
        eor #1
        sta son
        bne +
        jsr silence
+       lda #0                  ; le jeu et les scènes le lisent aussi
        ldx son
        bne +
        lda #$A5
+       sta MUET
        jmp menu

; --- lancement du jeu ---
jouer:  lda #0
        sta son
        sta VIA_ACR             ; T1 et T2 au repos
        jsr silence
        lda #$7F
        sta snd_mix
        ldx #7
        jsr ay_w
        lda niveau
        sta CHOIX
        eor #$5A
        sta CHOIX+1
        ldy #3                  ; le chargeur lira BOOT.BIN ; au niveau 1, l'histoire d'abord (textes et scène du vizir ; elle le lit ensuite)
        lda niveau
        cmp #1
        bne +
        ldy #7
+       ldx #3
-       lda t_boot,y
        sta B_NOM+7,x
        dey
        dex
        bpl -
        lda #<s_charge
        ldx #>s_charge
j_ecr:  jsr seule
        ldx #B_NOM_L-1          ; la clé est-elle lisible ? (le message du chargeur ne se lit qu'en mode texte)
-       lda B_NOM,x
        sta MIA_XSTACK
        dex
        bpl -
        lda #1                  ; O_RDONLY
        sta MIA_A
        lda #$14                ; OPEN
        jsr B_OP
        cpx #$FF
        beq j_err
        sta B_FD
        jsr B_FERMER
        jmp B_RELIRE
j_err:  ldx #0
        ldy #0
-       inx
        bne -
        iny
        bne -
        lda #<s_cle
        ldx #>s_cle
        jmp j_ecr
t_boot: .text "BOOTSC91"

; --- affichage du menu ---
seule:  sta chr                 ; le texte A/X, seul
        stx chr+1
        lda #0
        sta inv
        sta lig
-       ldx lig
        lda #<s_vide
        ldy #>s_vide
        cpx #1
        bne +
        lda chr
        ldy chr+1
+       jsr texte
        inc lig
        lda lig
        cmp #LIGNES_MENU
        bne -
        rts

menu:   lda niveau              ; chiffres du niveau, OUI ou NON
        ldx #$20
        cmp #10
        bcc +
        sbc #10
        ldx #'1'
+       ora #'0'
        sta s_niveau+C_NIVEAU+1
        stx s_niveau+C_NIVEAU
        ldx #2
        ldy #2
        lda son
        bne +
        ldy #5
+
-       lda t_oui,y
        sta s_musique+C_MUSIQUE,x
        dey
        dex
        bpl -
        lda #0
        sta lig
me_l:   lda #0
        sta inv
        lda lig
        ldx page
        beq +
        clc                     ; autre page : ses textes, sans ligne choisie
        adc t_page,x
        bne me_t
+       cmp sel
        bne me_t
        inc inv
me_t:   tax
        lda t_txt_l,x
        ldy t_txt_h,x
        jsr texte
        inc lig
        lda lig
        cmp #LIGNES_MENU
        bne me_l
        rts
t_oui:  .text "OUINON"
t_page: .byte 0, LIGNES_MENU, 2*LIGNES_MENU

; Texte A/Y (38 caractères) sur la ligne lig du menu ; inv = 1 : colonnes SEL_A à SEL_B en vidéo inverse. Garde lig.
texte:  sta x_txt
        sty x_txt+1
        ldx lig
        lda t_dst_l,x
        sta dst
        lda t_dst_h,x
        sta dst+1
        lda #0
        sta cl_a                ; ligne du caractère
tx_r:   ldy #0
tx_c:   lda (x_txt),y           ; adresse de la forme : POLICE + 8 x (code - 32) + ligne
        sec
        sbc #$20
        sta src
        lda #0
        sta src+1
        asl src
        asl src
        rol src+1
        asl src
        rol src+1
        lda src
        clc
        adc cl_a
        sta src
        lda src+1
        adc #>POLICE
        sta src+1
        ldx #0
        lda (src,x)
        ora #$40
        sta cl_b
        iny
        lda inv
        beq tx_p
        cpy #SEL_A
        bcc tx_p
        cpy #SEL_B
        bcs tx_p
        lda cl_b
        ora #$80
        sta cl_b
tx_p:   lda cl_b
        sta (dst),y             ; (colonne 0 : attribut de couleur, posé par l'image)
        cpy #38
        bne tx_c
        lda dst
        clc
        adc #40
        sta dst
        bcc +
        inc dst+1
+       inc cl_a
        lda cl_a
        cmp #8
        bne tx_r
        rts
        .cerror (POLICE & 255) != 0, "la police doit commencer une page"
t_dst_l: .byte <($A000+(154+PAS_MENU*range(LIGNES_MENU))*40)
t_dst_h: .byte >($A000+(154+PAS_MENU*range(LIGNES_MENU))*40)

; --- le prince court de gauche à droite, un pas de 1/12 s ---
prince: lda #0                  ; colonnes visibles de la case : [cl_a, cl_b)
        sta cl_a
        sec
        sbc p_x
        bmi +                   ; p_x >= 1
        clc
        adc #1                  ; première colonne : 1 (la colonne 0 porte la couleur)
        sta cl_a
+       lda #40
        sec
        sbc p_x
        cmp #RUN_W
        bcc +
        lda #RUN_W
+       sta cl_b
        lda cl_a
        cmp cl_b
        bcs p_suite
        ldx p_k
        lda run_lo,x
        sta src
        lda run_hi,x
        sta src+1
        lda #<($A000 + RUN_Y*40)
        clc
        adc p_x
        sta dst
        lda #>($A000 + RUN_Y*40)
        adc #0
        ldx p_x
        bpl +
        sec
        sbc #1                  ; p_x négatif
+       sta dst+1
        ldx #RUN_H
p_l:    ldy cl_a
-       lda (src),y
        sta (dst),y
        iny
        cpy cl_b
        bne -
        lda src
        clc
        adc #RUN_W
        sta src
        bcc +
        inc src+1
+       lda dst
        clc
        adc #40
        sta dst
        bcc +
        inc dst+1
+       dex
        bne p_l
p_suite: ldx p_k
        lda p_x
        clc
        adc run_pas,x
        sta p_x
        inx
        cpx #8
        bne +
        ldx #0
+       stx p_k
        lda p_x
        bmi +                   ; pas encore entré
        cmp #40                 ; sorti à droite : il revient par la gauche après une pause
        bcc +
        lda #256-RUN_W-24
        sta p_x
+       rts

; --- musique : 3 voies ; événement = période (2), volume, durée en centièmes ; durée 0 : on reprend au début ---
m_debut: ldx #2
-       lda #1
        sta m_n,x
        txa
        asl
        tay
        lda mus_l,x
        sta m_p,y
        lda mus_h,x
        sta m_p+1,y
        dex
        bpl -
        rts
musique: lda son
        beq m_r
        ldx #2
m_v:    dec m_n,x
        beq m_ev
m_s:    dex
        bpl m_v
m_r:    rts
m_ev:   stx m_x
        txa
        asl
        tay
        lda m_p,y
        sta src
        lda m_p+1,y
        sta src+1
        ldy #3
        lda (src),y
        bne +
        lda mus_l,x
        sta src
        lda mus_h,x
        sta src+1
        lda (src),y
+       sta m_n,x
        ldy #0
        cpx #2
        beq m_br
        txa                     ; voies A et B : période de ton
        asl
        tax
        lda (src),y
        jsr ay_w
        inx
        iny
        lda (src),y
        jsr ay_w
        jmp m_vo
m_br:   lda (src),y             ; voie C : période du bruit
        ldx #6
        jsr ay_w
m_vo:   lda m_x
        clc
        adc #8
        tax
        ldy #2
        lda (src),y
        jsr ay_w
        lda m_x
        asl
        tay
        lda src
        clc
        adc #4
        sta m_p,y
        lda src+1
        adc #0
        sta m_p+1,y
        ldx m_x
        jmp m_s

silence: ldx #10
-       lda #0
        jsr ay_w
        dex
        cpx #7
        bne -
        rts
        .include "psg.s"
        .include "clavier.s"

tic:    .byte 0
act:    .byte 0
prec:   .byte 0
sel:    .byte 0
page:   .byte 0                 ; 1 : page des commandes, 2 : à propos
son:    .byte 1
niveau: .byte NIVEAU0
p_x:    .char -RUN_W
p_k:    .byte 0
m_n:    .fill 3
m_x:    .byte 0

s_jouer:   .text "                JOUER                 "
s_niveau:  .text "              NIVEAU  1               "
s_musique: .text "            MUSIQUE : OUI             "
s_cmd:     .text "              COMMANDES               "
s_apropos: .text "               A PROPOS               "
s_c1:      .text " GAUCHE, DROITE : COURIR, SE TOURNER  "
s_c2:      .text " HAUT : SAUTER   BAS : SE BAISSER     "
s_c3:      .text " ESPACE : MARCHER, PRENDRE, ATTAQUER  "
s_c4:      .text "           ESPACE : RETOUR            "
; à propos : la première ligne, s_a1, porte la version (tools/titre_oric.py)
s_a2:      .text "       D'APRES PRINCE OF PERSIA       "
s_a3:      .text "  DE JORDAN MECHNER (APPLE II, 1989)  "
s_a4:      .text "  PORTAGE ORIC ATMOS + LOCI : BMARTY  "
s_charge:  .text "            CHARGEMENT...             "
s_cle:     .text "   CLE USB ILLISIBLE : NOUVEL ESSAI   "
s_vide:    .text "                                      "
C_NIVEAU  = 21
C_MUSIQUE = 22
t_txt   = [s_jouer, s_niveau, s_musique, s_cmd, s_apropos, s_c1, s_c2, s_c3, s_vide, s_c4, s_a1, s_a2, s_a3, s_a4, s_c4]
t_txt_l: .byte <t_txt
t_txt_h: .byte >t_txt
        .include "titretab.inc"
fin_code:
        .cerror * > DONNEES, "programme du titre trop long"
        * = DONNEES
        .binary "titre.bin"
