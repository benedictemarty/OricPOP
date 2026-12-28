#!/usr/bin/env python3
"""Pilotage de Phosphoric en mode --control pour les tests : assemblage 64tass, chargement en RAM,
points d'arrêt, cycles et lecture mémoire. Les cycles sont ceux de l'émulateur.
Variables : ORIC_EMU (exécutable Phosphoric), ORIC_ROM (ROM Atmos)."""
import os, re, subprocess, sys, tempfile, time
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
    def __init__(self, usb, fenetre=False, extra=(), loci=True):
        """FENETRE : ouvre la fenêtre de l'émulateur (sinon sans écran, pour les tests). LOCI : False pour un Oric sans la carte."""
        carte = ["--loci", "--loci-usb", "none", "--loci-usb", str(usb)] if loci else []
        self.p = subprocess.Popen([EMU, *([] if fenetre else ["-n"]), "--control", "-m", "atmos", "-r", ROM, *carte, *extra],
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

    def tourner(self, cycles, jusqua=None):
        """Reprend le programme (arrêté) pour CYCLES cycles au moins, puis l'arrête : la durée ne dépend pas de la vitesse de la machine.
        JUSQUA : condition vérifiée régulièrement, émulateur arrêté ; rend True dès qu'elle est vraie, False si elle ne l'a jamais été."""
        fin = self.cycles() + cycles
        while True:
            self.cmd("continue")
            time.sleep(0.02)
            self.p.stdin.write("pause\n")
            self.p.stdin.flush()
            self.attendre("EVT stopped")
            if jusqua is not None and jusqua():
                return True
            if self.cycles() >= fin:
                return jusqua is None

    def lire_xram(self, adresse, n):
        """N octets de la XRAM de la LOCI (l'émulateur ne la montre pas : un petit programme en $9000, sur le décor en RAM, la recopie en
        $9100 page par page). Le programme en cours est abandonné : à n'utiliser qu'en fin d'essai, émulateur arrêté."""
        with tempfile.TemporaryDirectory(prefix="xram-") as d:
            code, sortie = Path(d) / "xram.bin", b""
            for a in range(adresse, adresse + n, 256):
                code.write_bytes(bytes([0x78, 0xA9, a & 255, 0x8D, 0xA6, 0x03, 0xA9, a >> 8, 0x8D, 0xA7, 0x03, 0xA9, 1, 0x8D, 0xA5, 0x03,
                                        0xA2, 0, 0xAD, 0xA4, 0x03, 0x9D, 0x00, 0x91, 0xE8, 0xD0, 0xF7, 0x4C, 0x1B, 0x90]))
                self.cmd(f"load-mem {code} 9000")
                ident = re.search(r"id=(\d+)", self.cmd("break 901B")).group(1)
                self.cmd("set PC 9000")
                self.cmd("continue")
                self.attendre("EVT stopped")
                self.cmd(f"unbreak {ident}")
                sortie += bytes.fromhex(self.cmd("read 9100 100")[3:].replace(" ", ""))
        return sortie[:n]

    def fin(self):
        try:
            self.p.stdin.write("quit\n"); self.p.stdin.flush()
        except Exception:
            pass
        self.p.wait(timeout=10)


NOMS_BIBLIOTHEQUES = ("cad_d", "cad_dh", "cad_sk", "cad_w", "charger_image", "oric_salle", "of_fast", "oric_cadence", "oric_cadence_init", "lay",
                      "oda_core", "oda_pe", "oda_fg", "cp_zones", "cp_rendre", "cp_ligne", "oric_drawall", "oric_frame", "oric_redessin", "oric_input",
                      "oric_input_map", "kb_mat", "gset", "charger_visible", "charger_persos", "nom_salle", "L_PTR", "rn_niveau", "rn_relance", "rn_partie", "rn_fin", "rn_perdu", "rn_prog", "st_lo", "rn_choisi",
                      "tb_bg", "tb_gs")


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
