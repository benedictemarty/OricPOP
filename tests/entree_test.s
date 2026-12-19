; Correspondance matrice -> entrées du jeu : kb_mat est écrite par le test, puis oric_input_map est appelée.
        .cpu "6502"
POP_kbdX = $50
POP_kbdY = $51
POP_BTN0 = $52
        * = $0210
debut:  jsr oric_input_map
fin:    jmp fin
        .include "../src/clavier.s"
        .include "../src/entree.s"
