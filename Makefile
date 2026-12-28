PYTHON ?= python3
LEVEL ?= 1
ROOM ?= 0

# make run_oric [LEVEL=n] [ROOM=k] (ROOM : salle de départ du prince, par exemple LEVEL=1 ROOM=3 pour le premier garde) : le décor de départ du niveau n, dessiné par le code d'origine sur l'Oric (Phosphoric)
run_oric:
	$(PYTHON) tools/run_oric.py --level $(LEVEL) --room $(ROOM)

# make boot [LEVEL=n] [ROOM=k] : fabrique build/boot/POP.TAP et POP/BOOT.BIN (sur la clé de test) ; make run_boot ouvre Phosphoric, le jeu démarre seul depuis POP.TAP
boot:
	$(PYTHON) tools/boot_oric.py --level $(LEVEL) --room $(ROOM)

# make run : le jeu complet, depuis l'écran titre
run: run_boot

run_boot:
	$(PYTHON) tools/boot_oric.py --level $(LEVEL) --room $(ROOM) --lancer

# make run_fin : le programme de fin indépendant (FIN.TAP : ciel de nuit, étreinte de la princesse)
run_fin:
	$(PYTHON) tools/fin_oric.py --lancer

# make carte : réécrit docs/CARTE.md (carte mémoire mesurée sur l'assemblage)
carte:
	$(PYTHON) tools/carte_oric.py

test:
	$(PYTHON) -m pytest tests/ -q -p no:cacheprovider

# make jaquettes : refait docs/jaquettes/*.pdf et *.png (illustrations du dossier gardées telles quelles)
jaquettes:
	$(PYTHON) tools/jaquettes.py

.PHONY: run run_oric boot run_boot run_fin carte test jaquettes
