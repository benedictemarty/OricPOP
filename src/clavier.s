; E7 : clavier de l'Oric par balayage direct de la matrice (VIA 6522 + PSG AY-3-8912), sans la ROM ni les interruptions.
; Matrice : 8 colonnes choisies par le registre 14 du PSG (bit à 0 = colonne sélectionnée) et 8 lignes choisies par
; PB0-PB2 du VIA ; PB3 lit l'état (1 = touche enfoncée à l'intersection).
; `kb_scan` remplit `kb_mat` : un octet par colonne, bit n = ligne n enfoncée. Perd A, X, Y.
; Doit être en RAM ? non : aucune auto-modification (peut être en ROM).

VIA_B   = $0300
VIA_DDRB = $0302
VIA_DDRA = $0303
VIA_PCR = $030C
VIA_A   = $030F

kb_scan:
        lda #$FF
        sta VIA_DDRA            ; port A : sortie (bus du PSG)
        lda #$F7
        sta VIA_DDRB            ; port B : tout en sortie sauf PB3 (lecture)
        lda #$DD                ; PSG inactif
        sta VIA_PCR
        lda #7                  ; registre 7 du PSG : bit 6 = 1, le port A est en entrée (sinon le balayage ne voit rien) ;
        sta VIA_A               ; les trois canaux de son sont coupés (bits 0 à 5)
        lda #$FF
        sta VIA_PCR
        lda #$DD
        sta VIA_PCR
        lda snd_mix             ; mélangeur du son en cours ($7F : silence ; son.s)
        sta VIA_A
        lda #$FD
        sta VIA_PCR
        lda #$DD
        sta VIA_PCR
        lda #14                 ; sélection du registre 14 (port A du PSG)
        sta VIA_A
        lda #$FF
        sta VIA_PCR
        lda #$DD
        sta VIA_PCR
        ldx #7
ks_col: lda kb_bit,x            ; colonne x : son bit à 0
        eor #$FF
        sta VIA_A
        lda #$FD                ; écriture dans le registre
        sta VIA_PCR
        lda #$DD
        sta VIA_PCR
        ldy #7
        lda #0
        sta kb_mat,x
ks_lig: sty VIA_B
        lda VIA_B
        and #8
        cmp #8                  ; C = 1 si la touche est enfoncée
        rol kb_mat,x            ; (les lignes arrivent de 7 à 0 : le bit 0 sort en dernier)
        dey
        bpl ks_lig
        dex
        bpl ks_col
        rts

kb_bit: .byte 1, 2, 4, 8, $10, $20, $40, $80
kb_mat: .fill 8
snd_mix: .byte $79              ; mélangeur du PSG (registre 7) : voie A coupée, B et C ouvertes (musique.s règle leur volume) ; réglé par son.s
