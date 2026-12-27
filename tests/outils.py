"""Outils extérieurs dont dépendent les essais. `exiger` saute tout le module d'essais, en disant ce qui manque, au lieu d'échouer à l'import."""
import os
import shutil
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "tools"))
import phosphoric as ph  # noqa: E402
from neo import POP_NEO  # noqa: E402


def exiger(*noms):
    """Noms : « emulateur » (Phosphoric, sa ROM et 64tass), « neo » (Neo6502POP construit), « bin2tap »."""
    presents = {
        "emulateur": Path(ph.EMU).exists() and Path(ph.ROM).exists() and shutil.which("64tass"),
        "neo": (POP_NEO / "build/asm/SUBS.asm").exists() and (POP_NEO / "tools/popdata").exists(),
        "bin2tap": Path(os.environ.get("BIN2TAP", Path.home() / "Projets/Phosphoric/bin2tap")).exists(),
    }
    manque = [n for n in noms if not presents[n]]
    if manque:
        pytest.skip("absent : " + ", ".join(manque), allow_module_level=True)
