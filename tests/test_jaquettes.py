"""Jaquettes (tools/jaquettes.py) : une par machine, distinctes, avec leurs images."""
import re
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import jaquettes as j  # noqa: E402


@pytest.mark.parametrize("nom, attendus", (("neo6502", ("Neo6502", "Trinity")), ("oric", ("Oric-1", "Atmos", "LOCI (indispensable)"))))
def test_page_complete(nom, attendus):
    html = j.page(nom)
    assert all(a in html for a in attendus) and "Jordan Mechner" in html and "Ubisoft" in html
    images = re.findall(r'src="([^"]+)"', html)
    assert len(images) == 5 and all((j.DOSSIER / i).is_file() for i in images)
    assert (j.DOSSIER / f"{nom}.html").read_text(encoding="utf-8") == html, "jaquette à refaire : make jaquettes"
    pdf = (j.DOSSIER / f"{nom}.pdf").read_bytes()
    assert pdf.startswith(b"%PDF") and len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
    larg, haut = Image.open(j.DOSSIER / f"{nom}.png").size
    assert abs(larg / haut - 273 / 183) < 0.01


def test_illustrations_distinctes():
    neo, oric = (Image.open(j.DOSSIER / f"illustration-{n}.png").convert("RGB") for n in ("neo6502", "oric"))
    assert neo.height > neo.width and oric.height > oric.width and neo.tobytes() != oric.tobytes()
