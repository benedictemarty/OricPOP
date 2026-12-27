; E7-2 : cadence du jeu, 12 images par seconde (83 332 cycles à 1 MHz ; quand le dessin dépasse le budget, frame.s saute un dessin sur deux et le retard est rattrapé), par le temporisateur T2 du VIA 6522, sans interruption.
; T2 décompte librement (de $FFFF vers 0, puis il repart de $FFFF : son drapeau reste levé après le premier passage par 0).
; `oric_cadence_init` le lance au début de l'image ; `oric_cadence`, en fin d'image, en déduit le travail W de l'image
; (65 535 - compteur, + 65 536 par passage de T2 par 0, comptés par oric_tick pendant la composition de l'écran puis ici avec le drapeau), attend ce qui manque pour atteindre
; 83 332 - CAD_K cycles (en une ou deux attentes de T2 en mode chronomètre), puis relance T2 pour l'image suivante.
; Un travail plus long que la période n'est pas rattrapé (pas d'attente).

VIA_ACR  = $030B
VIA_IFR  = $030D
VIA_T2CL = $0308
VIA_T2CH = $0309
CAD_P    = 83332 - 140   ; période visée, moins les cycles du calcul et de l'attente (réglé par test_cadence_douze_images_par_seconde)

cad_f:  .byte 0
cad_d:  .byte 0         ; retard accumulé en cycles (16 bits) : rattrapé par les images suivantes, qui n'attendent pas (frame.s saute alors un dessin)
cad_dh: .byte 0
cad_sk: .byte 0         ; 1 : le dessin de l'image précédente a été sauté
cad_w:  .byte 0         ; passages de T2 par 0 déjà comptés (oric_tick)
cad_h:  .byte 0
cad_l:  .byte 0
cad_r0: .byte 0
cad_r1: .byte 0
cad_r2: .byte 0

oric_cadence_init:
        lda #0
        sta VIA_ACR             ; T2 en mode chronomètre
oc_lance:
        lda #0
        sta cad_w
        lda #$FF
        sta VIA_T2CL            ; (écriture : latch bas)
        sta VIA_T2CH            ; charge $FFFF et lance, drapeau effacé
        rts

; À appeler au moins une fois par 65 000 cycles : compte les passages de T2 par 0 (la lecture du compteur efface le drapeau).
oric_tick:
        lda VIA_IFR
        and #$20
        beq +
        lda VIA_T2CL
        inc cad_w
+       rts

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
        lda cad_w                   ; passages comptés + drapeau restant
        ldx cad_f
        beq oc_pw
        clc
        adc #1
oc_pw:  sta cad_f
        lda cad_r2
        sec
        sbc cad_f
        sta cad_r2
        sec                     ; moins le retard déjà accumulé
        lda cad_r0
        sbc cad_d
        sta cad_r0
        lda cad_r1
        sbc cad_dh
        sta cad_r1
        lda cad_r2
        sbc #0
        sta cad_r2
oc_pos: lda cad_r2
        bpl oc_hr
        sec                     ; en retard : le retard devient -R (au plus 65 535), pas d'attente
        lda #0
        sbc cad_r0
        sta cad_d
        lda #0
        sbc cad_r1
        sta cad_dh
        lda #0
        sbc cad_r2
        beq oc_fin
        lda #$FF
        sta cad_d
        sta cad_dh
        jmp oc_fin
oc_hr:  lda #0                  ; à l'heure : plus de retard
        sta cad_d
        sta cad_dh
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
