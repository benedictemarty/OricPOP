; Sons (PSG AY-3-8912) : remplace SOUND.S d'origine. Trois points d'entrée, appelés par le code d'origine :
;   ADDSOUND (A = numéro du son : ajouté à `soundtable`), ZEROSOUND (table vidée), PLAYBACK (une fois par image : le dernier son
;   demandé démarre ; sinon le son en cours avance d'une image). Un son est une suite de tons de `tb_sons` (période du PSG, bit 7 de
;   l'octet haut = déclic de bruit, durée en images) ; une image dure 1/12 s. Voie A du PSG ; le mélangeur (registre 7) est mémorisé
;   dans `snd_mix`, que le balayage du clavier (clavier.s) rétablit à chaque image.
; Définitions attendues : POP_soundtable, POP_soundon, maxsfx = $20, SND_TONS (macro des tables).

SND_MAX = $20

snd_entrees:
        jmp snd_zero               ; ZEROSOUND (octet 0 de la table de sauts)
        jmp snd_add                ; ADDSOUND  (octet 3)
        jmp snd_play               ; PLAYBACK  (octet 6)
        jmp rn_relance             ; RESTART d'origine (octet 9) : mort + bouton, niveau relancé (tools/relocate_oric.py, SORTIES)
        jmp rn_partie              ; fin de partie (octet 12) : nouvelle partie au niveau 1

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
        beq sp_ent
        ldx POP_soundtable
        beq sp_ent
        lda POP_soundtable,x       ; le dernier son demandé
        cmp #20
        bcs sp_ent
        tax
        lda tb_sons,x              ; premier ton, puis fin (déclarés par les offsets)
        sta snd_p
        lda tb_sons+1,x
        sta snd_f
        jmp snd_suite
sp_ent: lda snd_n
        beq sp_fin
        dec snd_n
        bne sp_fin
snd_suite:
        ldx snd_p
        cpx snd_f
        bcs snd_coupe              ; plus de ton : silence
        lda tb_tons,x              ; période basse
        sta snd_lo
        lda tb_tons+1,x
        sta snd_hi
        lda tb_tons+2,x
        sta snd_n
        inx
        inx
        inx
        stx snd_p
        lda snd_hi
        bmi sp_bruit
        lda #$7E                   ; voie A : tonalité seule
        sta snd_mix
        ldx #0
        lda snd_lo
        jsr ay_w
        inx
        lda snd_hi
        jsr ay_w
        jmp sp_vol
sp_bruit:
        lda #$77                   ; voie A : bruit seul
        sta snd_mix
        ldx #6
        lda #6
        jsr ay_w
sp_vol: ldx #8
        lda #12
        jsr ay_w
        ldx #7
        lda snd_mix
        jmp ay_w
snd_coupe:
        lda #0
        sta snd_n
        lda #$7F
        sta snd_mix
        ldx #8
        lda #0
        jsr ay_w
        ldx #7
        lda #$7F
        jmp ay_w
sp_fin: rts

; Écrit A dans le registre X du PSG (par le VIA) ; perd A. Le port A du VIA doit être en sortie (clavier.s le règle).
ay_w:
        pha
        stx $030F
        lda #$FF
        sta $030C
        lda #$DD
        sta $030C
        pla
        sta $030F
        lda #$FD
        sta $030C
        lda #$DD
        sta $030C
        rts

snd_sx:  .byte 0
snd_p:   .byte 0                   ; octet de tb_tons du prochain ton
snd_f:   .byte 0                   ; fin de la suite des tons du son en cours
snd_n:   .byte 0                   ; images restantes du ton en cours (0 : aucun son)
snd_lo:  .byte 0
snd_hi:  .byte 0
tb_sons: #MAC_SONS                 ; offsets des 20 sons (+ fin) dans tb_tons
tb_tons: #MAC_TONS                 ; période basse, période haute (+ bit 7 : bruit), images
