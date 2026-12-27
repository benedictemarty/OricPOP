; Bruitages : remplace SOUND.S d'origine. Trois points d'entrée, appelés par le code d'origine :
;   ADDSOUND (A = numéro du son : ajouté à `soundtable`), ZEROSOUND (table vidée), PLAYBACK (une fois par image : tous les sons demandés,
;   du dernier au premier).
; L'Apple II n'a qu'un haut-parleur, que le programme fait claquer. Ici, la voie A du PSG n'a ni ton ni bruit (mélangeur $79) : sa sortie suit
; son volume, qui bascule entre 0 et SND_VOL aux mêmes instants que le haut-parleur d'origine. Comme à l'original, le jeu attend pendant
; ce temps : 1 à 20 ms par son, 110 ms pour les messages.
; Définitions attendues : POP_soundtable, POP_soundon, MAC_SONS et MAC_TONS (tools/sons_oric.py), oric_tick (cadence.s).

SND_MAX = $20

snd_entrees:
        jmp snd_zero               ; ZEROSOUND (octet 0 de la table de sauts)
        jmp snd_add                ; ADDSOUND  (octet 3)
        jmp snd_play               ; PLAYBACK  (octet 6)
        jmp rn_relance             ; RESTART d'origine (octet 9) : mort + bouton, niveau relancé (tools/relocate_oric.py, SORTIES)
        jmp rn_partie              ; fin de partie (octet 12) : nouvelle partie au niveau 1
        jmp rn_fin                 ; victoire (octet 15)
        jmp rn_perdu               ; temps écoulé (octet 18)

snd_zero:
        lda #0
        sta POP_soundtable
        rts

snd_add:
        stx snd_sx
        ldx POP_soundtable
        cpx #SND_MAX
        bcs +
        inx
        sta POP_soundtable,x
        stx POP_soundtable
+       ldx snd_sx
        rts

snd_play:
        lda POP_soundon
        beq sp_fin
        ldx POP_soundtable
        beq sp_fin
sp_son: stx snd_sx
        lda POP_soundtable,x
        cmp #20
        bcs sp_suiv
        tax
        ldy tb_sons,x              ; premier ton, puis fin
        lda tb_sons+1,x
        sta snd_f
sp_ton: lda tb_tons,y              ; attente entre deux claquements (2 octets), nombre de claquements
        sta st_lo+1
        lda tb_tons+1,y
        sta st_hi+1
        lda tb_tons+2,y
        sta snd_n
        iny
        iny
        iny
        sty snd_p
        lda #8                     ; registre 8 : volume de la voie A
        sta $030F
        lda #$FF
        sta $030C
        lda #$DD
        sta $030C
st_cl:  lda snd_v                  ; un claquement : 46 cycles + 5 x lo + 1284 x (hi - 1)
        eor #SND_VOL
        sta snd_v
        sta $030F
        lda #$FD
        sta $030C
        lda #$DD
        sta $030C
st_lo:  ldx #0
st_hi:  ldy #0
-       dex
        bne -
        dey
        bne -
        dec snd_n
        bne st_cl
        jsr oric_tick              ; (le temps passé ici compte dans la cadence)
        ldy snd_p
        cpy snd_f
        bcc sp_ton
sp_suiv: ldx snd_sx
        dex
        bne sp_son
sp_fin: rts
snd_coupe:
        lda #0
        sta snd_v
        ldx #8
        jmp ay_w

        .include "psg.s"

SND_VOL = 15
snd_sx:  .byte 0
snd_p:   .byte 0                   ; octet de tb_tons du ton suivant
snd_f:   .byte 0                   ; fin de la suite des tons du son en cours
snd_n:   .byte 0                   ; claquements restants
snd_v:   .byte 0                   ; niveau de la voie A
tb_sons: #MAC_SONS                 ; offsets des 20 sons (+ fin) dans tb_tons
tb_tons: #MAC_TONS                 ; attente (2 octets), claquements
