; Harnais E5 : charge la salle T_NIVEAU / SALLE depuis la clé par la LOCI puis la dessine.
; `fin` : tout va bien ; `erreur` : la LOCI a signalé une erreur (errno en A au moment de l'arrêt).
        .cpu "6502"
        .include "../src/zp.s"

        * = $0500
debut:  sei
        cld
        ldx #$FF
        txs
        lda #<ECRAN
        sta D_DST
        lda #>ECRAN
        sta D_DST+1
        ldx #$20
        ldy #0
-       lda #$40
        sta (D_DST),y
        iny
        bne -
        inc D_DST+1
        dex
        bne -
apres_efface:
        lda #T_NIVEAU
        ldx #T_SALLE
        jsr charger_salle
        bcs erreur
apres_chargement:
        jsr salle
fin:    jmp fin
erreur: jmp erreur

        .include "../src/decor.s"
        .include "../src/loci.s"
revtab = 0                         ; (table de lay.s, absente ici : aucune image n'est retournée)
        .include "../src/chargesalle.s"
