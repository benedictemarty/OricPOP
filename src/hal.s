; HAL Oric : points d'entrée appelés par le code d'origine (E6.3).
;
; PAGE ZÉRO. Le code d'origine l'occupe presque entièrement (25 octets libres) : ses variables et ses temporaires
; vivent dans $00-$FF. Les bibliothèques de dessin et de chargement ont besoin d'environ 50 octets de page zéro.
; Règle : chaque point d'entrée SAUVE la zone de page zéro qu'utilise sa routine, travaille dedans, puis la
; RESTAURE. Le code d'origine ne voit jamais une de ses variables modifiée. Les paramètres passent par des
; octets ABSOLUS (P_*), jamais en page zéro, car la zone de travail recouvre des variables du jeu.
; Coût : 7 cycles par octet sauvé, autant pour restaurer.
;
; Zones : ZONE_BAS $E0-$FF (dessin d'un décor, chargement : zp.s D_*, L_*), ZONE_LAY $C0-$EB (personnages : LY_*).
; (zp.s doit avoir été inclus avant, ainsi que les bibliothèques)

ZBAS_LO = $E0
ZBAS_N  = $20
ZLAY_LO = $C0
ZLAY_N  = $2C

zsave   .macro              ; \1 : début de la zone, \2 : nombre d'octets, \3 : tampon
        .for i = 0, i < \2, i += 1
        lda \1 + i
        sta \3 + i
        .next
        .endm
zrest   .macro
        .for i = 0, i < \2, i += 1
        lda \3 + i
        sta \1 + i
        .next
        .endm

; Paramètres (octets absolus, à remplir avant l'appel)
P_LST   .word 0             ; liste de dessin de la salle
P_IMG   .word 0             ; fichier d'images de la salle
P_LAY   .fill 12            ; LY_IMG, LY_LARG, LY_HAUT, LY_X, LY_Y, LY_SH, LY_OP, LY_CL, LY_CR, LY_CU, LY_CD
P_NIV   .byte 0             ; chargement : niveau (1 à 14)
P_SAL   .byte 0             ;               salle (1 à 24)
P_ERR   .byte 0             ; sortie du chargement : 0 si tout va bien, sinon l'errno de la LOCI

; Dessine la salle décrite par P_LST et P_IMG.
hal_salle:
        #zsave ZBAS_LO, ZBAS_N, zb_bas
        lda P_LST
        sta D_LST
        lda P_LST+1
        sta D_LST+1
        lda P_IMG
        sta D_IMG
        lda P_IMG+1
        sta D_IMG+1
        jsr salle
        #zrest ZBAS_LO, ZBAS_N, zb_bas
        rts

; Dessine une image de personnage selon P_LAY.
hal_lay:
        #zsave ZLAY_LO, ZLAY_N, zb_lay
        ldx #11
-       lda P_LAY,x
        sta LY_IMG,x
        dex
        bpl -
        jsr lay
        #zrest ZLAY_LO, ZLAY_N, zb_lay
        rts

; Charge les fichiers de la salle P_NIV / P_SAL. P_ERR = 0 si tout va bien. Après un chargement réussi,
; P_LST et P_IMG désignent les tampons.
hal_charger:
        #zsave ZBAS_LO, ZBAS_N, zb_bas
        lda P_NIV
        ldx P_SAL
        jsr charger_salle
        bcs hc_err
        lda #0
        sta P_ERR
        lda D_LST
        sta P_LST
        lda D_LST+1
        sta P_LST+1
        lda D_IMG
        sta P_IMG
        lda D_IMG+1
        sta P_IMG+1
        jmp hc_fin
hc_err: sta P_ERR
hc_fin: #zrest ZBAS_LO, ZBAS_N, zb_bas
        rts

zb_bas: .fill ZBAS_N
zb_lay: .fill ZLAY_N
