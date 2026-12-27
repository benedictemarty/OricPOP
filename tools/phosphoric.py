#!/usr/bin/env python3
"""Pilotage de Phosphoric en mode --control pour les tests : assemblage 64tass, chargement en RAM,
points d'arrêt, cycles et lecture mémoire. Les cycles sont ceux de l'émulateur.
Variables : ORIC_EMU (exécutable Phosphoric), ORIC_ROM (ROM Atmos)."""
import os, re, subprocess, sys, tempfile
from pathlib import Path

EMU = os.environ.get("ORIC_EMU", str(Path.home() / "Projets/Phosphoric/phosphoric"))
ROM = os.environ.get("ORIC_ROM", str(Path.home() / "Projets/Phosphoric/roms/basic11b.rom"))
TAILLE = 0x8000


def assembler(src, defs=(), include=None):
    tmp = Path(tempfile.mkdtemp(prefix="oric-"))
    binf, lab = tmp / "p.bin", tmp / "p.lab"
    subprocess.run(["64tass", "-q", "-Wno-portable", "--nostart", *([f"-I{include}"] if include else []), *[f"-D{d}" for d in defs], "-o", str(binf), "-l", str(lab), str(src)], check=True)
    labels = {}
    for ligne in lab.read_text().splitlines():
        m = re.match(r"(\w+)\s*=\s*(?:\$([0-9a-fA-F]+)|(\d+))\s*$", ligne)    # 64tass écrit l'hexadécimal ou le décimal
        if m:
            labels[m.group(1)] = int(m.group(2), 16) if m.group(2) else int(m.group(3))
    return binf, labels


class Emu:
    def __init__(self, usb, fenetre=False, extra=()):
        """FENETRE : ouvre la fenêtre de l'émulateur (sinon sans écran, pour les tests)."""
        self.p = subprocess.Popen([EMU, *([] if fenetre else ["-n"]), "--control", "-m", "atmos", "-r", ROM, "--loci",
                                   "--loci-usb", "none", "--loci-usb", str(usb), *extra],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=(open(os.environ["ORIC_ERR"], "w") if os.environ.get("ORIC_ERR") else subprocess.DEVNULL), text=True)
        self.attendre("EVT stopped")

    def attendre(self, prefixe):
        while True:
            l = self.p.stdout.readline()
            if not l:
                raise RuntimeError("émulateur arrêté")
            if l.startswith(prefixe) or l.startswith("ERR"):
                return l.strip()

    def cmd(self, c, prefixe="OK"):
        self.p.stdin.write(c + "\n")
        self.p.stdin.flush()
        l = self.attendre(prefixe)
        if l.startswith("ERR"):
            raise RuntimeError(f"{c} : {l}")
        return l

    def overlay(self):
        """Overlay Microdisc : RAM en $C000-$FFEF (sans cela, un chargement dans cette zone est perdu)."""
        self.cmd("write 314 80")

    def cycles(self):
        return int(re.search(r"cycles=(\d+)", self.cmd("regs")).group(1))

    def fin(self):
        try:
            self.p.stdin.write("quit\n"); self.p.stdin.flush()
        except Exception:
            pass
        self.p.wait(timeout=10)


NOMS_BIBLIOTHEQUES = ("oda_wcomp", "cmp_frame", "cf_ok", "cf_z", "cm_store", "peel_tab", "peel_free", "cm_s", "cad_d", "cad_dh", "cad_sk", "cad_w", "charger_image", "cm_slot", "en_st", "cm_pk", "cm_pv", "peel_n", "cm_k", "sl_chg", "oric_salle", "of_fast", "oric_cadence", "oric_cadence_init", "peel_save", "lay", "om_perso", "om_param", "oda_wp", "oda_bg", "oda_f0", "oda_apres_mid", "peel_restore", "oric_drawall", "oric_frame", "oric_redessin", "oric_input", "oric_input_map", "peel_init", "peel_base", "kb_mat", "gset", "cm_inval", "charger_decor", "nom_salle", "charger", "L_PTR", "rn_niveau", "rn_relance", "tb_bg", "tb_gs")


def assembler_en_deux(src, defs, include, dessin):
    """Harnais en deux binaires : les bibliothèques (partie 1, en $C000) et le harnais (partie 2, ailleurs), pour que les
    deux ne forment pas un seul bloc contigu. Retourne (binaire des bibliothèques ou None, binaire du harnais, étiquettes)."""
    include = Path(include)
    if not dessin:
        b, lab = assembler(src, [*defs, "LIBS=0"], include=include)
        return None, b, lab
    b1, lab1 = assembler(src, [*defs, "LIBS=1"], include=include)
    (include / "libs.inc").write_text("".join(f"{n} = ${lab1[n]:04x}\n" for n in NOMS_BIBLIOTHEQUES if n in lab1))
    b2, lab2 = assembler(src, [*defs, "LIBS=0"], include=include)
    return b1, b2, lab2
