; E6.4d : une image du jeu, à l'Oric. Reprend `NextFrame` d'origine (comme le portage Neo6502) sans gardes, sons
; ni messages : logique du prince (code d'origine, en NMOS), puis dessin par `oric_drawall`.
; Définitions attendues : LIRE_TOUCHES (routine de lecture des touches, entree.s), les symboles d'origine POP_*, oric_drawall (drawall.s).
; Changement de salle (E7-3) : `oric_redessin` recharge les images de la salle (charger_decor) ; oric_salle = salle en mémoire
; (le code qui lance le jeu doit l'initialiser avec la salle chargée).
; Perd tout.

oric_frame:
        jsr x_intact                  ; images toujours dans la XRAM de la LOCI ?
        jsr POP_playback              ; sons demandés à l'image précédente (SOUND d'origine : PLAYBACK puis ZEROSOUND)
        jsr POP_zerosound
        jsr MUSIQUE                   ; l'air en cours (src/musique.s) ; SongCue y est tenu à jour
        jsr LIRE_TOUCHES              ; touches : POP_kbdX, POP_kbdY, POP_BTN0 (défini par l'inclusion : oric_input ou oric_input_map)
        jsr POP_rnd
        lda #0
        sta POP_ChgKidStr
        sta POP_ChgOppStr
        jsr POP_misctimers
        jsr POP_animmobs
        jsr POP_animtrans
        jsr POP_bonesrise
        jsr POP_checkalert
        jsr POP_LoadKidwOp          ; DoKid
        jsr POP_rereadblocks
        jsr POP_unholy
        jsr POP_ctrlplayer
        lda POP_invert
        beq of_i
        lda POP_CharLife
        bmi of_i
        lda #2
        sta POP_redrawflg
        lda #0
        sta POP_invert
of_i:   jsr POP_wtlessflash
        lda POP_CharScrn
        beq of_sk
        jsr POP_animchar
        jsr POP_gravity
        jsr POP_addfall
        jsr POP_setupchar
        jsr POP_rereadblocks
        jsr POP_getedges
        jsr POP_firstguard
        jsr POP_checkbarr
        jsr POP_collisions
        jsr POP_checkgate
        jsr POP_checkfloor
        jsr POP_checkpress
        jsr POP_checkspikes
        jsr POP_checkimpale
        jsr POP_checkslice
        jsr POP_shakeloose
of_sk:  jsr POP_SaveKid
        jsr POP_DoShad                ; adversaire (garde) : AUTO (ShadCtrl), puis sa physique
        jsr POP_checkstrike
        jsr POP_checkstab
        jsr POP_addsfx                ; choc des épées
        jsr POP_chgmeters
        jsr POP_cutcheck
        jsr POP_PrepCut
        jsr POP_cutguard
        jsr SUITE_REGLES                 ; sorties des niveaux 6 et 12, temps, ligne d'état (src/regles.s)
        lda POP_cutplan             ; changement de salle : décor complet
        beq of_r
        lda #0
        sta POP_cutplan
        lda #2
        sta POP_CUTTIMER
        jmp oric_redessin
of_r:   lda POP_redrawflg           ; redessin forcé (écran retourné)
        beq of_fast
        dec POP_redrawflg
oric_redessin:                      ; décor complet, puis personnages (sans la logique)
        jsr SUITE_OUBLI               ; l'écran effacé, la ligne d'état est à refaire
of_bg:  lda POP_VisScrn
        cmp oric_salle              ; autre salle que celle des images en mémoire : on charge POP/NNSS.BIN
        beq of_ok
        sta oric_salle
        tax
        jsr charger_visible
of_ok:  lda POP_VisScrn
        sta POP_SCRNUM
        jsr POP_ZEROLSTS
        jsr POP_SURE
        jsr POP_zeropeels
        jsr POP_zerored
        jsr oric_drawall            ; décor (genCLS : écran effacé, fonds sauvegardés oubliés)
of_fast:
        jsr POP_ZEROLSTS            ; DoFast d'origine : les personnages
        lda POP_VisScrn
        sta POP_SCRNUM
        jsr POP_addmobs               ; planches en chute
        jsr POP_addchars
        jsr POP_fast
        lda cad_sk                  ; l'image précédente n'a pas été dessinée : on dessine
        bne of_dr
        lda cad_dh                  ; en retard de plus de 16 000 cycles ?
        cmp #$40
        bcc of_dr
        lda POP_wipeX               ; rien d'autre que des personnages et des flammes à redessiner ? (fg : avant-plans des personnages, refaits à chaque image)
        bne of_dr
        ldx POP_bgX
        beq of_sk2
of_bgc: lda POP_bgIMG,x
        and #$7F
        cmp #$52
        bcc of_dr
        cmp #$57
        bcc of_fl
        cmp #$61
        bcc of_dr
        cmp #$65
        bcs of_dr
of_fl:  dex
        bne of_bgc
of_sk2: lda #1                      ; dessin sauté : la logique tient la cadence, l'écran reste celui de l'image précédente
        sta cad_sk
        rts
of_dr:  lda #0
        sta cad_sk
        jmp oric_drawall            ; liste mid seule : le décor reste à l'écran
oric_salle: .byte 0                 ; salle dont les images sont en XRAM
