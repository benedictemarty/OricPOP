; E8 : redessin des personnages par bandes de lignes (moins de clignotement : prince, épée, garde).
; Voie ordinaire : tous les anciens fonds sont remis (les personnages disparaissent), puis chaque personnage est sauvegardé et
; dessiné : tous restent absents ~30 000 cycles. Ici le même travail est fait bande par bande (BANDE lignes) : chaque opération
; (remise d'un fond, sauvegarde, dessin) ne touche que des lignes d'écran, donc le résultat est celui de la voie ordinaire ; mais à
; chaque instant une seule bande est incomplète.
;   Phase 1 (`oda_mid` avec oda_cmp = 1, rien n'est dessiné) : pour chaque personnage de la liste mid, son image est lue sur la
;     clé dans son emplacement (SLOTS, une image par emplacement, conservée d'une trame à l'autre : un garde immobile n'est pas relu),
;     ses paramètres de dessin LY_* sont mémorisés (cm_store) et son rectangle calculé (peel_rect).
;   Phase 2 (`cmp_frame`) : pour chaque bande, remise des anciens fonds (du dernier au premier), puis pour chaque personnage dans
;     l'ordre : sauvegarde du fond de la bande, dessin de la bande par `lay` (fenêtre LY_CU/LY_CD réduite à la bande).
; Le tampon peel est coupé en deux moitiés : l'une porte les anciens fonds, l'autre reçoit les nouveaux.
; Conditions : au plus ME personnages, tous de type $82 (image de personnage avec fond sauvegardé), nouveaux fonds dans une moitié.

BANDE = 6
ME = 4                          ; personnages composés en même temps
SL_SZ = $160                    ; octet par emplacement d'image : 2 + 8 colonnes x 41 lignes au plus
HALF = $0400                    ; moitié du tampon peel (2 Ko)

; structures de 6 octets : colonne, largeur, ligne courante, ligne de fin, adresse du tampon
; anciens fonds : 6 x j (j < 6) ; nouveaux : 36 + 6 x k (k < ME)
cm_s:    .fill 60 + 6 * 16      ; ... puis 60 + 6 x b : rectangles des images bg (xl, largeur, haut, bas)
en_ly:   .fill 12 * ME          ; LY_IMG .. LY_CD de chaque personnage
en_top:  .fill ME
en_bot:  .fill ME
en_st:   .fill 8                ; 1 : personnage identique à la trame précédente, sans recouvrement : ni remis, ni redessiné
en_prev: .fill 12 * ME          ; paramètres de la trame précédente
sl_chg:  .fill ME               ; 1 : emplacement relu cette trame
cm_pk:   .byte 0                ; personnages de la trame précédente
cm_pv:   .byte 0                ; 1 : la trame précédente était faite par bandes (peel_tab concorde avec en_prev)
sl_img:  .fill ME               ; image présente dans chaque emplacement (0 : aucune)
sl_tab:  .fill ME
sl_lo:   .byte <SLOTS, <(SLOTS + SL_SZ), <(SLOTS + 2 * SL_SZ), <(SLOTS + 3 * SL_SZ)
sl_hi:   .byte >SLOTS, >(SLOTS + SL_SZ), >(SLOTS + 2 * SL_SZ), >(SLOTS + 3 * SL_SZ)
cm_a:    .word 0
cm_tot:  .word 0                ; aire totale des nouveaux fonds
cm_old:  .word 0                ; début des anciens fonds
cm_new:  .word 0                ; début des nouveaux
cm_k:    .byte 0                ; personnages mémorisés
cm_bad:  .byte 0                ; 1 : voie ordinaire
cm_l0:   .byte 0
cm_l1:   .byte 0
cm_um:   .byte 0
cm_dir:  .byte 0
cm_j:    .byte 0
cm_bgb:  .byte 0                ; 1 : les images bg sont dessinées dans les bandes (flammes sur un fond sauvegardé)
cm_nb:   .byte 0
bg_hl:   .fill 16
bg_hh:   .fill 16
bg_ix:   .fill 16
cm_ch:   .byte 0
cm_x:    .byte 0
cm_y:    .byte 0

; cm_a = A x X (produit 8 x 8 -> 16 bits par décalages : ~100 cycles au lieu d'une addition par unité de X)
cm_mul: stx cm_t
        sta D_T
        lda #0
        ldx #8
        lsr cm_t
-       bcc +
        clc
        adc D_T
+       ror
        ror cm_t
        dex
        bne -
        sta cm_a+1
        lda cm_t
        sta cm_a
        rts
cm_t:   .byte 0
cs_tab: .byte 0

; Image oda_ei de la table oda_tab dans l'emplacement cm_k (relue seulement si elle n'y est pas) ; LY_IMG, LY_LARG, LY_HAUT réglés.
; Sortie : C = 1 si l'image est illisible.
cm_slot:
        lda oda_eo                  ; clé de l'image : table, avec le bit 7 si elle est retournée (variante POP/Dn)
        and #$80
        ora oda_tab
        sta cs_tab
        ldx cm_k
        lda oda_ei
        and #$7F
        cmp sl_img,x
        bne cs_l
        lda cs_tab
        cmp sl_tab,x
        beq cs_ok
cs_l:   lda #1
        sta sl_chg,x
        lda sl_lo,x
        sta ci_dst
        lda sl_hi,x
        sta ci_dst+1
        lda oda_ei
        and #$7F
        tax
        lda cs_tab
        jsr charger_image
        lda #<IMG_BUF               ; (ne change pas la retenue)
        sta ci_dst
        lda #>IMG_BUF
        sta ci_dst+1
        ldx cm_k
        bcs cs_err
        lda oda_ei
        and #$7F
        sta sl_img,x
        lda cs_tab
        sta sl_tab,x
cs_ok:  lda sl_lo,x
        sta LY_IMG
        lda sl_hi,x
        sta LY_IMG+1
        ldy #0
        lda (LY_IMG),y
        sta LY_LARG
        iny
        lda (LY_IMG),y
        sta LY_HAUT
        lda LY_IMG
        clc
        adc #2
        sta LY_IMG
        bcc +
        inc LY_IMG+1
+       clc
        rts
cs_err: lda #0
        sta sl_img,x
        sec
        rts

; Fin de om_param quand oda_cmp = 1 : mémorise les paramètres LY_* du personnage et son rectangle.
cm_store:
        ldx cm_k
        cpx #ME
        bcc +
        inc cm_bad
        rts
+       jsr peel_rect
        bcs +
        rts                         ; rien à dessiner : le personnage est ignoré
+       lda cm_k                    ; en_ly + 12 x k
        asl
        asl
        sta D_T
        asl
        clc
        adc D_T
        tax
        ldy #0
-       lda LY_IMG,y
        sta en_ly,x
        inx
        iny
        cpy #12
        bne -
        ldx cm_k                    ; identique à la trame précédente (même image, mêmes paramètres) ?
        lda #0
        sta en_st,x
        lda cm_pv
        beq st_fin
        cpx cm_pk
        bcs st_fin
        lda sl_chg,x
        bne st_fin
        lda cm_k
        asl
        asl
        sta D_T
        asl
        clc
        adc D_T
        tax
        ldy #12
-       lda en_ly,x
        cmp en_prev,x
        bne st_fin
        inx
        dey
        bne -
        ldx cm_k
        lda #1
        sta en_st,x
st_fin: ldx cm_k
        lda pl_top
        sta en_top,x
        lda pl_bot
        sta en_bot,x
        txa                         ; nouvelle structure : 36 + 6 x k
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #36
        tax
        lda pl_xl
        sta cm_s,x
        lda D_LARG
        sta cm_s+1,x
        lda pl_top
        sta cm_s+2,x
        lda pl_bot
        sta cm_s+3,x
        lda pl_bot                  ; aire de ce fond
        sec
        sbc pl_top
        tax
        lda D_LARG
        jsr cm_mul
        lda cm_tot
        clc
        adc cm_a
        sta cm_tot
        lda cm_tot+1
        adc cm_a+1
        sta cm_tot+1
        cmp #>HALF
        bcc +
        inc cm_bad                  ; les nouveaux fonds ne tiennent pas dans une moitié du tampon
+       inc cm_k
        rts

; Redessin par bandes de la liste mid (phase 1 puis 2). Sortie : C = 1 si fait ; C = 0 : rien n'a été touché à l'écran.
cmp_frame:
        lda #0
        sta cm_k
        sta cm_bad
        ldx #7
-       sta en_st,x
        dex
        bpl -
        ldx #ME - 1
-       sta sl_chg,x
        dex
        bpl -
        sta cm_tot
        sta cm_tot+1
        lda #1
        sta oda_cmp
        jsr oda_mid
        lda #0
        sta oda_cmp
        lda cm_bad
        bne cf_non
        lda cm_k
        beq cf_non
        lda #0
        sta cm_nb
        lda cm_bgb
        beq cf_ok
        jsr cm_bgprep
        bcc cf_ok
cf_non: clc
        rts
cf_ok:  lda #0                      ; aire totale des anciens fonds
        sta cm_a
        sta cm_a+1
        sta cm_j
        lda peel_n
        beq cf_nv
cf_a:   lda cm_j
        asl
        asl
        tay
        lda peel_tab+3,y
        tax
        lda peel_tab+1,y
        jsr cm_mul2
        inc cm_j
        lda cm_j
        cmp peel_n
        bcc cf_a
cf_nv:  lda cm_a+1                  ; les anciens fonds doivent tenir dans une moitié (sinon les nouveaux les écraseraient)
        cmp #>HALF
        bcc +
        jmp cf_non
+       lda peel_free               ; début des anciens fonds = fin - aire
        sec
        sbc cm_a
        sta cm_old
        lda peel_free+1
        sbc cm_a+1
        sta cm_old+1
        lda peel_base               ; nouveaux : dans l'autre moitié
        sta cm_new
        lda peel_base+1
        sta cm_new+1
        lda cm_old
        cmp peel_base
        bne cf_s
        lda cm_old+1
        cmp peel_base+1
        bne cf_s
        lda cm_new+1
        clc
        adc #>HALF
        sta cm_new+1
cf_s:   lda cm_old                  ; structures des anciens fonds, l'un derrière l'autre
        sta D_SRC
        lda cm_old+1
        sta D_SRC+1
        lda #0
        sta cm_j
        lda peel_n
        beq cf_n
cf_o:   lda cm_j
        asl
        sta D_T
        asl
        clc
        adc D_T
        tax                         ; X = 6 x j
        lda cm_j
        asl
        asl
        tay                         ; Y = 4 x j
        lda peel_tab,y
        sta cm_s,x
        lda peel_tab+1,y
        sta cm_s+1,x
        lda peel_tab+2,y
        sta cm_s+2,x
        clc
        adc peel_tab+3,y
        sta cm_s+3,x
        lda D_SRC
        sta cm_s+4,x
        lda D_SRC+1
        sta cm_s+5,x
        lda peel_tab+3,y            ; D_SRC += largeur x hauteur
        tax
        lda peel_tab+1,y
        jsr cm_mul
        lda D_SRC
        clc
        adc cm_a
        sta D_SRC
        lda D_SRC+1
        adc cm_a+1
        sta D_SRC+1
        inc cm_j
        lda cm_j
        cmp peel_n
        bcc cf_o
cf_n:   lda cm_new                  ; adresses des nouveaux fonds
        sta D_SRC
        lda cm_new+1
        sta D_SRC+1
        lda #0
        sta cm_j
cf_p:   lda cm_j
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #36
        tay                         ; Y = 36 + 6 x k
        lda D_SRC
        sta cm_s+4,y
        lda D_SRC+1
        sta cm_s+5,y
        lda cm_s+3,y
        sec
        sbc cm_s+2,y
        tax
        lda cm_s+1,y
        jsr cm_mul
        lda D_SRC
        clc
        adc cm_a
        sta D_SRC
        bcc +
        inc D_SRC+1
+       inc cm_j
        lda cm_j
        cmp cm_k
        bcc cf_p
        jsr cm_statiques
        lda #255                    ; bandes de min(hauts) à max(bas)
        sta cm_l0
        lda #0
        sta cm_um
        ldx #0
cf_m:   lda en_st,x
        bne cf_ms
        lda en_top,x
        cmp cm_l0
        bcs cf_m2
        sta cm_l0
cf_m2:  lda en_bot,x
        cmp cm_um
        bcc cf_ms
        sta cm_um
cf_ms:  inx
        cpx cm_k
        bcc cf_m
        lda peel_n
        beq cf_b
        ldx #0
cf_q:   lda en_st,x
        bne cf_qs
        txa
        asl
        sta D_T
        asl
        clc
        adc D_T
        tay
        lda cm_s+2,y
        cmp cm_l0
        bcs +
        sta cm_l0
+       lda cm_s+3,y
        cmp cm_um
        bcc cf_qs
        sta cm_um
cf_qs:  inx
        cpx peel_n
        bcc cf_q
cf_b:   jsr oric_tick               ; compte les passages de T2 par 0 (cadence.s)
        lda cm_l0                   ; --- une bande [l0, l1)
        clc
        adc #BANDE
        bcs +
        cmp cm_um
        bcc ++
+       lda cm_um
+       sta cm_l1
        lda peel_n                  ; remise des anciens fonds, du dernier au premier
        sta cm_j
cf_r:   lda cm_j
        beq cf_d
        dec cm_j
        lda cm_j
        asl
        sta D_T
        asl
        clc
        adc D_T
        tax
        clc
        jsr cm_band
        jmp cf_r
cf_d:   lda cm_nb
        beq cf_d2
        jsr cm_bgband
cf_d2:  lda #0                      ; sauvegarde puis dessin de chaque personnage, dans l'ordre
        sta cm_j
cf_e:   lda cm_j
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #36
        tax
        sec
        jsr cm_band
        ldx cm_j
        lda en_st,x
        bne cf_f
                                    ; fenêtre : [max(haut, l0), min(bas, l1))
        lda en_top,x
        cmp cm_l0
        bcs +
        lda cm_l0
+       sta cm_x
        lda en_bot,x
        cmp cm_l1
        bcc +
        lda cm_l1
+       cmp cm_x
        bcc cf_f
        beq cf_f
        sta cm_y
        lda cm_j                    ; paramètres du personnage : en_ly + 12 x j
        asl
        asl
        sta D_T
        asl
        clc
        adc D_T
        tax
        ldy #0
-       lda en_ly,x
        sta LY_IMG,y
        inx
        iny
        cpy #12
        bne -
        lda cm_x
        sta LY_CU
        lda cm_y
        sta LY_CD
        jsr lay
cf_f:   inc cm_j
        lda cm_j
        cmp cm_k
        bcs +
        jmp cf_e
+       lda cm_l1
        sta cm_l0
        cmp cm_um
        bcs cf_z
        jmp cf_b
cf_z:   ldx #0                      ; les nouveaux fonds sont les seuls enregistrés
cf_t:   stx cm_j
        txa
        asl
        asl
        sta cm_x                    ; 4 x k
        txa
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #36
        tay                         ; 36 + 6 x k
        ldx cm_x
        lda cm_s,y
        sta peel_tab,x
        lda cm_s+1,y
        sta peel_tab+1,x
        ldy cm_j
        lda en_top,y
        sta peel_tab+2,x
        lda en_bot,y
        sec
        sbc en_top,y
        sta peel_tab+3,x
        ldx cm_j
        inx
        cpx cm_k
        bcc cf_t
        ldx #12 * ME - 1            ; paramètres mémorisés pour la trame suivante
-       lda en_ly,x
        sta en_prev,x
        dex
        bpl -
        lda cm_k
        sta cm_pk
        lda #1
        sta cm_pv
        lda cm_k
        sta peel_n
        lda cm_new
        clc
        adc cm_tot
        sta peel_free
        lda cm_new+1
        adc cm_tot+1
        sta peel_free+1
        sec
        rts

; Les images des emplacements sont oubliées (changement de salle ou de niveau : les fichiers peuvent différer).
cm_inval:
        lda #0
        sta cm_pv
        ldx #63                     ; antémémoire des dimensions (hooks.s)
-       sta DIMC,x
        dex
        bpl -
        ldx #ME - 1
        lda #0
-       sta sl_img,x
        dex
        bpl -
        rts

; Images bg de la liste d'origine, avec leur en-tête (une seule recherche par trame) et leur rectangle (structures 60 + 6 x b de cm_s).
; Sortie : C = 1 si elles sont trop nombreuses.
cm_bgprep:
        ldx #1
bp_l:   cpx POP_bgX
        beq bp_e
        bcc bp_e
        clc
        rts
bp_e:   stx oda_x
        lda POP_bgIMG,x
        jsr oda_cherche
        bcc bp_c1                   ; absente du fichier de la salle : ignorée, comme oda_un
        jmp bp_n
bp_c1:
        ldx cm_nb
        cpx #16
        bcc +
        sec
        rts
+       ldy #2
        lda (D_HDR),y               ; largeur
        sta D_T
        iny
        lda (D_HDR),y               ; hauteur
        sta D_N
        ldx oda_x
        lda POP_bgY,x               ; bas = YCO + 1, haut = bas - hauteur
        clc
        adc #1
        bcc +
        lda #255
+       cmp #193
        bcc +
        lda #192
+       sta cm_a                    ; bas
        sec
        sbc D_N
        bcs +
        lda #0
+       sta cm_a+1                  ; haut
        lda POP_bgX,x               ; colonnes [x, min(x + largeur, 40))
        sta cm_y
        clc
        adc D_T
        bcs bp_sat
        cmp #41
        bcc bp_xr
bp_sat: lda #40
bp_xr:  sec
        sbc cm_y
        bcc bp_j1
        bne bp_c2
bp_j1:  jmp bp_n
bp_c2:
        sta D_T                     ; largeur utile
        lda cm_a+1
        cmp cm_a
        bcc bp_c3                   ; image vide ou hors écran
        jmp bp_n
bp_c3:
        ldx cm_nb
        lda D_HDR
        sta bg_hl,x
        lda D_HDR+1
        sta bg_hh,x
        lda oda_x
        sta bg_ix,x
        txa
        asl
        sta D_N
        asl
        clc
        adc D_N
        adc #60
        tay
        lda cm_y
        sta cm_s,y
        lda D_T
        sta cm_s+1,y
        lda cm_a+1
        sta cm_s+2,y
        lda cm_a
        sta cm_s+3,y
        inc cm_nb
bp_n:   ldx oda_x
        inx
        jmp bp_l

; Images bg qui touchent la bande [cm_l0, cm_l1), dessinées à l'écran coupées à la bande (decor.s s_win), dans l'ordre de la liste.
cm_bgband:
        lda #0
        sta cm_j
bb_l:   lda cm_j
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #60
        tay
        lda cm_s+3,y                ; bas <= l0 : au-dessus de la bande
        cmp cm_l0
        bcc bb_n
        beq bb_n
        lda cm_s+2,y                ; haut >= l1 : au-dessous
        cmp cm_l1
        bcs bb_n
        ldx cm_j
        lda bg_hl,x
        sta D_HDR
        lda bg_hh,x
        sta D_HDR+1
        ldy bg_ix,x
        lda POP_bgX,y
        sta oda_mini+2
        lda POP_bgY,y
        sta oda_mini+3
        lda POP_bgOP,y
        sta oda_mini+4
        lda #<(oda_mini+1)
        sta D_LST
        lda #>(oda_mini+1)
        sta D_LST+1
        lda #1
        sta D_N
        lda cm_l0
        sta DB_TOP
        lda cm_l1
        sta DB_BOT
        lda #2
        sta DB_ON
        jsr s_ent2
        lda #0
        sta DB_ON
bb_n:   inc cm_j
        lda cm_j
        cmp cm_nb
        bcc bb_l
        rts

; Rectangles des structures X et Y de cm_s : C = 1 s'ils se recouvrent.
cm_isect:
        lda cm_s,x
        clc
        adc cm_s+1,x
        cmp cm_s,y
        bcc ci_non
        beq ci_non
        lda cm_s,y
        clc
        adc cm_s+1,y
        cmp cm_s,x
        bcc ci_non
        beq ci_non
        lda cm_s+3,x
        cmp cm_s+2,y
        bcc ci_non
        beq ci_non
        lda cm_s+3,y
        cmp cm_s+2,x
        bcc ci_non
        beq ci_non
        sec
        rts
ci_non: clc
        rts

; Personnages identiques à la trame précédente : s'ils ne recouvrent aucun autre rectangle (anciens ou nouveaux), ils restent à
; l'écran tels quels ; leur fond sauvegardé est simplement recopié dans la nouvelle moitié du tampon. (Les structures sont prêtes :
; lignes de début intactes.) Les structures de ces personnages sont désactivées (ligne de début = ligne de fin).
cm_statiques:
        lda peel_n                  ; les anciens fonds suivent les personnages de la trame précédente, dans l'ordre
        cmp cm_pk
        beq sx_rep
        ldx #7
        lda #0
-       sta en_st,x
        dex
        bpl -
sx_rep: lda #0                      ; un personnage ne reste immobile que s'il ne recouvre aucun personnage qui bouge (anciens ou
        sta cm_ch                   ; nouveaux rectangles) : on retire les autres jusqu'à ce que cela ne change plus
        sta cm_j
sx_k:   ldx cm_j
        cpx cm_k
        bcc sx_k1
        jmp sx_fin
sx_k1:  lda en_st,x
        bne sx_k2
        jmp sx_nk
sx_k2:
        lda cm_j                    ; structure du nouveau rectangle de ce personnage : 36 + 6 x k
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #36
        sta cm_x
        lda #0
        sta cm_y                    ; nouveaux rectangles des personnages qui bougent
sx_m:   lda cm_y
        cmp cm_k
        bcs sx_b
        cmp cm_j
        beq sx_mn
        tax
        lda en_st,x
        bne sx_mn
        txa
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #36
        tay
        ldx cm_x
        jsr cm_isect
        bcs sx_perd
sx_mn:  inc cm_y
        bne sx_m
sx_b:   lda #0                      ; images bg
        sta cm_y
sx_bb:  lda cm_y
        cmp cm_nb
        bcs sx_o
        asl
        sta D_T
        asl
        clc
        adc D_T
        adc #60
        tay
        ldx cm_x
        jsr cm_isect
        bcs sx_perd
        inc cm_y
        bne sx_bb
sx_o:   lda #0                      ; anciens rectangles des personnages qui bougent
        sta cm_y
sx_oo:  lda cm_y
        cmp peel_n
        bcc sx_o1
        jmp sx_nk
sx_o1:          cmp cm_j
        beq sx_on
        tax
        lda en_st,x
        bne sx_on
        txa
        asl
        sta D_T
        asl
        clc
        adc D_T
        tay
        ldx cm_x
        jsr cm_isect
        bcs sx_perd
sx_on:  inc cm_y
        bne sx_oo
sx_perd: ldx cm_j
        lda #0
        sta en_st,x
        inc cm_ch
sx_nk:  inc cm_j
        jmp sx_k
sx_fin: lda cm_ch
        beq sx_cp
        jmp sx_rep
sx_cp:          lda #0                      ; fonds des personnages immobiles recopiés, structures désactivées
        sta cm_j
sx_c:   ldx cm_j
        cpx cm_k
        bcs sx_end
        lda en_st,x
        beq +
        jsr cm_recopie
+       inc cm_j
        jmp sx_c
sx_end: rts

; Fond du personnage immobile cm_j : de l'ancienne moitié vers la nouvelle ; ses deux structures n'ont plus de lignes à traiter.
cm_recopie:
        lda cm_j
        asl
        sta D_T
        asl
        clc
        adc D_T
        tax                         ; X = 6 x j (ancien)
        adc #36                     ; (retenue effacée par le asl du dessus)
        tay                         ; Y = 36 + 6 x j (nouveau)
        lda cm_s+4,x
        sta D_SRC
        lda cm_s+5,x
        sta D_SRC+1
        lda cm_s+4,y
        sta D_DST
        lda cm_s+5,y
        sta D_DST+1
        sty cm_y
        stx cm_x
        lda cm_s+3,y
        sec
        sbc cm_s+2,y
        tax
        lda cm_s+1,y
        jsr cm_mul                  ; cm_a = octets du fond
        ldy #0
        ldx cm_a+1
        beq cr_r
cr_p:   lda (D_SRC),y
        sta (D_DST),y
        iny
        bne cr_p
        inc D_SRC+1
        inc D_DST+1
        dex
        bne cr_p
cr_r:   cpy cm_a
        beq cr_f
        lda (D_SRC),y
        sta (D_DST),y
        iny
        jmp cr_r
cr_f:   ldx cm_x                    ; désactivation : ligne de début = ligne de fin
        lda cm_s+3,x
        sta cm_s+2,x
        ldy cm_y
        lda cm_s+3,y
        sta cm_s+2,y
        rts

; cm_a += A x X
cm_mul2:
        stx cm_t
        sta D_T
        lda #0
        ldx #8
        lsr cm_t
-       bcc +
        clc
        adc D_T
+       ror
        ror cm_t
        dex
        bne -
        tax                         ; octet haut du produit
        lda cm_a
        clc
        adc cm_t
        sta cm_a
        txa
        adc cm_a+1
        sta cm_a+1
        rts

; Lignes de la structure X comprises dans la bande [., cm_l1) : C = 0 tampon -> écran, C = 1 écran -> tampon.
cm_band:
        lda #0
        rol
        sta cm_dir
cb_l:   lda cm_s+2,x
        cmp cm_s+3,x
        bcs cb_f
        cmp cm_l1
        bcs cb_f
        tay
        lda ylo,y
        clc
        adc cm_s,x
        sta D_DST
        lda yhi,y
        adc #0
        sta D_DST+1
        lda cm_s+4,x
        sta D_SRC
        lda cm_s+5,x
        sta D_SRC+1
        lda cm_s+1,x
        sta D_LARG
        lda cm_dir
        beq +
        lda D_SRC                   ; écran -> tampon : échange source et destination
        ldy D_DST
        sta D_DST
        sty D_SRC
        lda D_SRC+1
        ldy D_DST+1
        sta D_DST+1
        sty D_SRC+1
+       lda D_SRC                   ; copie en comptant à rebours, opérandes patchés (14 cycles par octet au lieu de 19)
        sta cb_s+1
        lda D_SRC+1
        sta cb_s+2
        lda D_DST
        sta cb_d+1
        lda D_DST+1
        sta cb_d+2
        ldy D_LARG
        dey
cb_s:   lda $FFFF,y
cb_d:   sta $FFFF,y
        dey
        bpl cb_s
        lda cm_s+4,x
        clc
        adc D_LARG
        sta cm_s+4,x
        bcc +
        inc cm_s+5,x
+       inc cm_s+2,x
        jmp cb_l
cb_f:   rts
