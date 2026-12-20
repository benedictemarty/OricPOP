; E6.4d : une image du jeu, à l'Oric. Reprend `NextFrame` d'origine (comme le portage Neo6502) sans gardes, sons
; ni messages : logique du prince (code d'origine, en NMOS), puis dessin par `oric_drawall`.
; Définitions attendues : LIRE_TOUCHES (routine de lecture des touches, entree.s), les symboles d'origine POP_*, oric_drawall (drawall.s).
; Changement de salle (E7-3) : `oric_redessin` recharge les images de la salle (charger_decor) ; oric_salle = salle en mémoire
; (le code qui lance le jeu doit l'initialiser avec la salle chargée).
; Perd tout.

oric_frame:
        jsr LIRE_TOUCHES              ; touches : POP_kbdX, POP_kbdY, POP_BTN0 (défini par l'inclusion : oric_input ou oric_input_map)
        lda #0
        sta POP_ChgKidStr
        sta POP_ChgOppStr
        sta POP_SongCue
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
        jsr POP_checkstrike
        jsr POP_checkstab
        jsr POP_chgmeters
        jsr POP_cutcheck
        jsr POP_PrepCut
        jsr POP_cutguard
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
of_bg:  lda POP_VisScrn
        cmp oric_salle              ; autre salle que celle des images en mémoire : on charge POP/NNSS.BIN
        beq of_ok
        sta oric_salle
        tax
        lda POP_level
        jsr charger_decor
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
        jsr POP_addchars
        jsr POP_fast
        jmp oric_drawall            ; liste mid seule : le décor reste à l'écran
oric_salle: .byte 0                 ; salle dont les images sont en ROOM_IMG
