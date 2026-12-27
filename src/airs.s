; Tables des airs du jeu (tools/musique_oric.py), lues par src/musique.s. Bloc logé dans du code de GRAFIX qui n'est jamais atteint (AIRS).
        .cpu "6502"
        .include "symboles.inc"
        * = AIRS
        #MAC_AIRS
        .cerror * > AIRS_FIN, "bloc AIRS trop long"
