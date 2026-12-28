#!/usr/bin/env python3
"""Ajoute au lecteur web Phosphoric (shell.js) la clé USB de la LOCI, tirée de l'archive .zip du paquet (lecteur-usb.js).
Usage : python3 prophet/lecteur.py shell.js sortie.js   ; un fichier déjà modifié est recopié tel quel."""
import sys
from pathlib import Path

BLOC = Path(__file__).resolve().parent / "lecteur-usb.js"
AVANT_BLOC = "function idb(cb){"
AVANT_MONTAGE = "    function(){ if(!mediaName) return; addRunDependency('media-file');"
MONTAGE = ("    function(){ if(!loci || mediaKind!=='tap') return; addRunDependency('loci-usb');\n"
           "    usbMount(function(){ removeRunDependency('loci-usb'); }); },\n")


def modifier(texte):
    if "function usbMount(" in texte:
        return texte
    for repere in (AVANT_BLOC, AVANT_MONTAGE):
        if texte.count(repere) != 1:
            raise SystemExit(f"shell.js inattendu, rien n'est modifié : repère absent ou multiple : {repere}")
    return texte.replace(AVANT_BLOC, BLOC.read_text() + "\n" + AVANT_BLOC).replace(AVANT_MONTAGE, MONTAGE + AVANT_MONTAGE)


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(modifier(Path(sys.argv[1]).read_text()))
