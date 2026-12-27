"""Emplacement du projet Neo6502POP (code d'origine traduit, niveaux, lecture des images) : variable POP_NEO, sinon ~/Projets/Neo6502POP.
Ce module n'ouvre aucun fichier : on peut l'importer sans Neo6502POP."""
import os
from pathlib import Path

POP_NEO = Path(os.environ.get("POP_NEO", Path.home() / "Projets/Neo6502POP"))
