PYTHON ?= python3
LEVEL ?= 1

# make run_oric [LEVEL=n] : le décor de départ du niveau n, dessiné par le code d'origine sur l'Oric (Phosphoric)
run_oric:
	$(PYTHON) tools/run_oric.py --level $(LEVEL)

test:
	$(PYTHON) -m pytest tests/ -q -p no:cacheprovider

.PHONY: run_oric test
