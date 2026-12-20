; E7-2 : cadence du jeu, 12 images par seconde (83 332 cycles à 1 MHz), par le temporisateur T2 du VIA 6522, sans interruption.
; T2 décompte librement (de $FFFF vers 0, puis il repart de $FFFF : son drapeau reste levé après le premier passage par 0).
; `oric_cadence_init` le lance au début de l'image ; `oric_cadence`, en fin d'image, en déduit le travail W de l'image
; (65 535 - compteur, + 65 536 si le drapeau est levé : valable jusqu'à 131 000 cycles), attend ce qui manque pour atteindre
; 83 332 - CAD_K cycles (en une ou deux attentes de T2 en mode chronomètre), puis relance T2 pour l'image suivante.
; Un travail plus long que la période n'est pas rattrapé (pas d'attente).

VIA_ACR  = $030B
VIA_IFR  = $030D
VIA_T2CL = $0308
VIA_T2CH = $0309
CAD_P    = 83332 - 140   ; période visée, moins les cycles du calcul et de l'attente (réglé par test_cadence_douze_images_par_seconde)

cad_f:  .byte 0
cad_h:  .byte 0
cad_l:  .byte 0
cad_r0: .byte 0
cad_r1: .byte 0
cad_r2: .byte 0

oric_cadence_init:
        lda #0
        sta VIA_ACR             ; T2 en mode chronomètre
oc_lance:
        lda #$FF
        sta VIA_T2CL            ; (écriture : latch bas)
        sta VIA_T2CH            ; charge $FFFF et lance, drapeau effacé
        rts

oric_cadence:
        lda VIA_IFR             ; T2 est-il déjà passé par 0 ? (bit 5)
        and #$20
        sta cad_f
oc_lis: lda VIA_T2CH            ; lecture cohérente du compteur
        sta cad_h
        lda VIA_T2CL
        sta cad_l
        lda VIA_T2CH
        cmp cad_h
        bne oc_lis
        lda cad_l               ; W = $FFFF - compteur
        eor #$FF
        sta cad_l
        lda cad_h
        eor #$FF
        sta cad_h
        sec                     ; R = CAD_P - W (24 bits), diminué de 65 536 si le drapeau est levé
        lda #<CAD_P
        sbc cad_l
        sta cad_r0
        lda #>CAD_P
        sbc cad_h
        sta cad_r1
        lda #<(CAD_P >> 16)
        sbc #0
        sta cad_r2
        lda cad_f
        beq oc_pos
        dec cad_r2
oc_pos: lda cad_r2
        bmi oc_fin              ; en retard : pas d'attente
oc_att: lda cad_r2
        bne oc_gros
        lda cad_r1
        bne oc_un
        lda cad_r0
        cmp #20
        bcc oc_fin              ; reste trop peu
oc_un:  lda cad_r0              ; R tient sur 16 bits : une dernière attente
        sta VIA_T2CL
        lda cad_r1
        sta VIA_T2CH
        jsr oc_top
        jmp oc_fin
oc_gros: lda #$FF               ; R >= 65 536 : attente de 65 535 cycles, puis on recommence avec le reste
        sta VIA_T2CL
        sta VIA_T2CH
        jsr oc_top
        sec                     ; R -= 65 537
        lda cad_r0
        sbc #1
        sta cad_r0
        lda cad_r1
        sbc #0
        sta cad_r1
        lda cad_r2
        sbc #1
        sta cad_r2
        bmi oc_fin
        jmp oc_att
oc_fin: jmp oc_lance            ; image suivante : T2 repart de $FFFF

oc_top: lda VIA_IFR
        and #$20
        beq oc_top
        lda VIA_T2CL            ; la lecture efface le drapeau
        rts
