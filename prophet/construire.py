#!/usr/bin/env python3
"""Paquets du dépôt Prophet : build/prophet/princeofpersia-neo, princeofpersia-oric et leurs jaquettes (shots/, 320 x 240).
Usage : python3 prophet/construire.py   ; publication : prophet/publier.sh"""
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
SORTIE = RACINE / "build/prophet"
sys.path.insert(0, str(RACINE / "tools"))
from neo import POP_NEO  # noqa: E402


def neo(dossier):
    """Variante pour la carte (la même que build_carte.py), sans les programmes de mesure ni les réglages."""
    import subprocess
    travail = SORTIE / "travail"
    subprocess.run([sys.executable, "-c", "import sys; from pathlib import Path; import titre_build; titre_build.package(Path(sys.argv[1]), emulator=False)", str(travail)],
                   cwd=POP_NEO / "tools", check=True, stdout=subprocess.DEVNULL)
    for f in sorted((travail / "storage").iterdir()):
        if f.name != "POP.CFG":
            shutil.copy(f, dossier / f.name)
    shutil.rmtree(travail)


def oric(dossier):
    """Une archive : le jeu compte plusieurs centaines de fichiers, à garder dans le dossier POP."""
    import boot_oric as bo
    tap, cle = bo.fabriquer(1)
    version = (RACINE / "VERSION").read_text().strip()
    shutil.copy(tap, dossier / "POP.TAP")                    # bouton « Jouer » : le lecteur web monte l'archive comme clé USB (lecteur-usb.js)
    with zipfile.ZipFile(dossier / "princeofpersia-oric.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tap, "POP.TAP")
        z.writestr("README.txt", (ICI / "README.txt").read_text().replace("@VERSION@", version).replace("\n", "\r\n"))
        for f in sorted((cle / "POP").rglob("*")):
            if f.is_file() and f.name != "FIN.BIN":          # FIN.BIN : épilogue seul, make run_fin
                z.write(f, f.relative_to(cle))


def jaquette(nom, sortie, fond):
    """La face de la jaquette imprimée (docs/jaquettes), au centre."""
    im = Image.open(RACINE / f"docs/jaquettes/{nom}.png").convert("RGB")
    face = im.crop((round(im.width * 143.6 / 273), 0, im.width - 2, im.height))
    face = face.resize((round(face.width * 240 / face.height), 240), Image.LANCZOS)
    out = Image.new("RGB", (320, 240), fond)
    out.paste(face, ((320 - face.width) // 2, 0))
    out.save(sortie, optimize=True)


if __name__ == "__main__":
    shutil.rmtree(SORTIE, ignore_errors=True)
    (SORTIE / "shots").mkdir(parents=True)
    for nom, fabrique, image, fond in (("neo", neo, "neo6502", (18, 10, 38)), ("oric", oric, "oric", (0, 0, 0))):
        d = SORTIE / f"princeofpersia-{nom}"
        d.mkdir()
        fabrique(d)
        shutil.copy(ICI / f"desc-{nom}.yaml", d / "desc.yaml")
        jaquette(image, SORTIE / f"shots/princeofpersia-{nom}.png", fond)
        print(d, len(list(d.iterdir())), "fichiers,", sum(f.stat().st_size for f in d.iterdir()), "octets")
