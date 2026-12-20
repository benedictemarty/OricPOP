PYTHON ?= python3
LEVEL ?= 1
ROOM ?= 0

# make run_oric [LEVEL=n] [ROOM=k] (ROOM : salle de départ du prince, par exemple LEVEL=1 ROOM=3 pour le premier garde) : le décor de départ du niveau n, dessiné par le code d'origine sur l'Oric (Phosphoric)
run_oric:
	$(PYTHON) tools/run_oric.py --level $(LEVEL) --room $(ROOM)

test:
	$(PYTHON) -m pytest tests/ -q -p no:cacheprovider

.PHONY: run_oric test
