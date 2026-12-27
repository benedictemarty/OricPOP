; Règles de la partie que l'original tient dans sa boucle principale (TOPCTRL : NextFrame, LoadNext1, RESTART), et la ligne d'état.
; Le bloc occupe une partie de SUBS qui n'est jamais atteinte sur l'Oric (tables et effets de l'Apple II) : voir SUITE dans
; tools/relocate_oric.py et tests/test_place.py. Assemblé à part ; on y entre par la table de sauts ci-dessous (adresses SUITE_* de symboles.inc).
        .cpu "6502"
        .include "symboles.inc"
        * = SUITE
        jmp rg_regles              ; SUITE_REGLES  : une fois par image, après la logique
        jmp rg_debut               ; SUITE_DEBUT   : début de niveau, avant startkid
        jmp rg_entree              ; SUITE_ENTREE  : début de niveau, après startkid
        jmp rg_sauver              ; SUITE_SAUVER  : niveau relancé ou niveau suivant
        jmp rg_nouvelle            ; SUITE_NOUVELLE : nouvelle partie
        jmp GETMINLEFT             ; entrées de SPECIALK
        jmp KEEPTIME
        jmp rg_continuer           ; remplacent CONTINUEMSG, PRINTLEVEL et TIMELEFTMSG de GAMEBG
        jmp rg_niveau
        jmp rg_temps
        jmp rg_oubli               ; SUITE_OUBLI : l'écran vient d'être effacé, ligne d'état à refaire
        jmp rg_garder              ; SUITE_GARDER : avant une scène, qui fait relire le jeu entier
        jmp rg_rendre              ; SUITE_RENDRE : au retour. Garde X

        .include "temps_orig.s"

; --- ce qui survit au début de niveau (redebut efface toutes les variables d'origine) ---------------------------------------------
RG_NB = 6
rg_lo:  .byte <POP_origstrength, <POP_milestone, <POP_FrameCount, <(POP_FrameCount+1), <POP_NextTimeMsg, <POP_timerequest
rg_hi:  .byte >POP_origstrength, >POP_milestone, >POP_FrameCount, >(POP_FrameCount+1), >POP_NextTimeMsg, >POP_timerequest
rg_ini: .byte 3, 0, 0, 0, 0, 0     ; nouvelle partie : 3 points de vie (initmaxstr), le temps à zéro
rg_s:   .byte 3, 0, 0, 0, 0, 0
rg_saut: .byte 0                   ; skipmessage d'origine : le niveau 13 suit le 12 sans l'annoncer

rg_nouvelle:
        ldx #RG_NB-1
-       lda rg_ini,x
        sta rg_s,x
        dex
        bpl -
        lda #1
        sta POP_NextLevel
        rts

; Bas de la pile : la seule RAM que ni le chargeur, ni une scène, ni BOOT.BIN n'écrivent. GARDE : deux marques liées à CHOIX, puis rg_s.
GARDE = $0100
rg_garder:
        ldy #RG_NB-1
-       lda rg_s,y
        sta GARDE+2,y
        dey
        bpl -
        lda CHOIX+1
        eor #$A5
        sta GARDE
        eor #$FF
        sta GARDE+1
        rts
rg_rendre:
        lda CHOIX+1
        eor #$A5
        cmp GARDE
        bne +
        eor #$FF
        cmp GARDE+1
        bne +
        sta GARDE                  ; (ne sert qu'une fois)
        ldy #RG_NB-1
-       lda GARDE+2,y
        sta rg_s,y
        dey
        bpl -
+       rts

; LoadNextLevel d'origine : au niveau suivant, le maximum de points de vie est gardé ; après une mort, on repart avec celui du début
; (ou celui du passage de la première herse du niveau 3, milestone).
rg_sauver:
        lda POP_NextLevel
        cmp POP_level
        beq rs_go
        cmp #14
        beq +
        ldx rg_saut
        bne +
        ldx #1
        stx POP_timerequest        ; montre le temps restant
+       lda POP_MaxKidStr
        sta POP_origstrength
        lda #0
        sta POP_milestone
rs_go:  ldx #RG_NB-1
-       jsr rg_adr
rs_l:   lda $FFFF
        sta rg_s,x
        dex
        bpl -
        rts
rg_adr: lda rg_lo,x
        sta rs_l+1
        sta rd_e+1
        lda rg_hi,x
        sta rs_l+2
        sta rd_e+2
        rts

rg_debut:
        ldx #RG_NB-1
-       jsr rg_adr
        lda rg_s,x
rd_e:   sta $FFFF
        dex
        bpl -
        jsr MUSIQUE + 3            ; silence
rg_oubli:
        ldx #$FF
        stx rg_vu
        stx rg_vie
        stx rg_opp
        rts

; RESTART d'origine : la porte d'entrée se referme, le niveau est annoncé.
rg_entree:
        jsr POP_entrance
        lda POP_level
        cmp #14
        beq re_fin
        cmp #13
        bne +
        lda rg_saut
        bne re_fin
+       lda #1                     ; LevelMsg
        sta POP_message
        lda #20                    ; leveltimer
        sta POP_msgtimer
        lda POP_level              ; StartGame d'origine : nouvelle partie au niveau 1, l'air du danger
        cmp #1
        bne re_fin
        lda POP_FrameCount
        ora POP_FrameCount+1
        bne re_fin
        lda #3
        jsr MUSIQUE + 6
re_fin: lda #0
        sta rg_saut
        rts

; --- fin de NextFrame d'origine ----------------------------------------------------------------------------------------------------
rg_regles:
        lda POP_level
        cmp #6                     ; niveau 6 : le prince tombe de la salle 1, c'est la sortie
        bne rr_12
        lda POP_KidScrn
        cmp #1
        bne rr_t
        lda POP_KidY
        cmp #20
        bcs rr_t
        lda #$FF
        sta POP_KidY
        inc POP_NextLevel
        bne rr_t
rr_12:  cmp #12                    ; niveau 12 : la salle 23 est la sortie
        bne rr_t
        lda POP_KidScrn
        cmp #23
        bne rr_t
        inc POP_NextLevel
        lda #1
        sta rg_saut
        jmp NIVEAU + 9             ; rn_relance
rr_t:   lda POP_level
        cmp #14
        bcs rr_arr
        cmp #13
        bcc rr_tic
        lda POP_exitopen           ; niveau 13 : le temps s'arrête à la mort de Jaffar
        bne rr_arr
rr_tic: jsr KEEPTIME
rr_arr: jsr POP_SHOWTIME
        lda POP_level
        cmp #13
        bcs rg_etat
        lda POP_MinLeft
        ora POP_SecLeft
        bne rg_etat
        jmp NIVEAU + 18            ; temps écoulé (YouLose) : rn_perdu

; --- ligne d'état : lignes 192 à 198 de l'écran, sous l'image (à l'original : sur l'image) -----------------------------------------
LIG = $A000 + 192 * 40
rg_etat:
        lda #0
        sta rg_v
        jsr POP_dispmsg            ; compte et choisit le message ; appelle rg_continuer, rg_niveau ou rg_temps s'il y en a un
        lda rg_v
        cmp rg_vu
        bne rm_msg
        lda rg_n
        cmp rg_nu
        beq rm_ok
rm_msg: lda rg_v
        sta rg_vu
        ldx rg_n
        stx rg_nu
        asl                        ; 12 caractères par message
        asl
        sta rg_t
        asl
        adc rg_t
        tay
        ldx #0
rm_l:   lda rg_txt,y
        sty rg_t
        cmp #TX_D
        bcc rm_c
        bne rm_u
        lda rg_n                   ; dizaines, sans zéro de tête
        lsr
        lsr
        lsr
        lsr
        bne rm_ch
        lda #TX_ESP
        bne rm_c
rm_u:   lda rg_n
        and #$0F
rm_ch:  sta rg_c                   ; chiffre : 7 octets par caractère
        asl
        asl
        asl
        sec
        sbc rg_c
rm_c:   tay
        .for r := 0, r < 7, r += 1
        lda rg_car+r,y
        sta LIG+40*r+14,x
        .next
        ldy rg_t
        iny
        inx
        cpx #12
        bne rm_l
rm_ok:
; points de vie : le prince à gauche (pleins, puis vides jusqu'au maximum), l'adversaire à droite ; le dernier clignote
        inc rg_cl
        lda POP_KidStrength
        jsr rg_clig
        ldx POP_MaxKidStr
        cmp rg_vie
        bne +
        cpx rg_max
        beq rv_opp
+       sta rg_vie
        stx rg_max
        ldx #0
-       ldy #GL_PLEIN
        cpx rg_vie
        bcc +
        ldy #GL_VIDE
        cpx rg_max
        bcc +
        ldy #TX_ESP
+       .for r := 0, r < 7, r += 1
        lda rg_car+r,y
        sta LIG+40*r,x
        .next
        inx
        cpx #12
        bne -
rv_opp: lda POP_OppStrength        ; conditions de DRAWOPPMETER : ni souris, ni squelette ; l'ombre au niveau 12 seulement
        beq rv_o
        ldx POP_ShadID
        cpx #24
        beq rv_non
        cpx #4
        beq rv_non
        cpx #1
        bne rv_o
        ldx POP_level
        cpx #12
        beq rv_o
rv_non: lda #0
rv_o:   jsr rg_clig
        cmp rg_opp
        beq rv_fin
        sta rg_opp
        ldx #0
-       ldy #GL_ADV
        cpx rg_opp
        bcc +
        ldy #TX_ESP
+       stx rg_t
        lda #11
        sec
        sbc rg_t
        tax
        .for r := 0, r < 7, r += 1
        lda rg_car+r,y
        sta LIG+40*r+28,x
        .next
        ldx rg_t
        inx
        cpx #12
        bne -
rv_fin: rts

rg_clig:
        cmp #1                     ; un seul point : affiché 4 images sur 8
        bne +
        lda rg_cl
        lsr
        lsr
        and #1
+       rts

rg_continuer:
        lda #2
        ldx #0
        beq rg_voir
rg_niveau:
        jsr POP_getlevelno         ; X = numéro affiché (12 au plus)
        txa
        cmp #10
        bcc +
        adc #5                     ; en décimal codé (retenue mise : + 6)
+       tax
        lda #1
        bne rg_voir
rg_temps:
        jsr GETMINLEFT
        ldx POP_MinLeft
        lda #3
        cpx #2
        bcs rg_voir
        ldx POP_SecLeft
        lda #4
rg_voir:
        sta rg_v
        stx rg_n
        rts

rg_v:   .byte 0                    ; message voulu, son nombre ; message affiché, son nombre
rg_n:   .byte 0
rg_vu:  .byte $FF
rg_nu:  .byte 0
rg_t:   .byte 0
rg_c:   .byte 0
rg_cl:  .byte 0
rg_vie: .byte $FF
rg_max: .byte 0
rg_opp: .byte $FF
        #MAC_ETAT                  ; caractères et messages (tools/etat_oric.py)
        .cerror * > SUITE_FIN, "bloc SUITE trop long"
