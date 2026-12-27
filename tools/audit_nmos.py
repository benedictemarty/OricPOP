#!/usr/bin/env python3
"""US-001 : audit NMOS du code d'origine traduit (listings 64tass de Neo6502POP).

Le 6502 de l'Oric est un NMOS : il n'a pas les instructions ni les modes d'adressage du 65C02.
L'outil lit les listings (une ligne = adresse, octets, mnémonique) et classe chaque instruction
d'après son OCTET D'OPCODE, ce qui évite de se fier au texte. Il rapporte, par module et par
catégorie, les instructions à réécrire, avec leur adresse et leur ligne source.

Usage : python3 tools/audit_nmos.py [--json] [répertoire des .lst]   (défaut : $POP_NEO/build/asm)"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from neo import POP_NEO  # noqa: E402

LIGNE = re.compile(r"^\.([0-9a-f]{4})\t((?:[0-9a-f]{2} ?)+)\t+(\w+)([^\t]*)\t(.*)$")

# opcode 65C02 seul -> (catégorie, remplacement NMOS)
C02 = {
    0x80: ("bra", "branche inconditionnelle : jmp, ou branche sur un drapeau connu"),
    0xDA: ("phx", "txa / pha / (reprendre A) : sauver A d'abord"),
    0x5A: ("phy", "tya / pha"),
    0xFA: ("plx", "pla / tax"),
    0x7A: ("ply", "pla / tay"),
    0x64: ("stz", "lda #0 / sta (perd A) ou utiliser un registre à zéro"),
    0x74: ("stz", "idem, indexé"), 0x9C: ("stz", "idem, absolu"), 0x9E: ("stz", "idem, absolu,x"),
    0x04: ("tsb", "ora puis sta, avec test Z à part"), 0x0C: ("tsb", "idem, absolu"),
    0x14: ("trb", "eor/and puis sta"), 0x1C: ("trb", "idem, absolu"),
    0x1A: ("inc a", "clc / adc #1 (ou cmp pour garder la retenue)"),
    0x3A: ("dec a", "sec / sbc #1"),
    0x89: ("bit #imm", "and #imm perd A : utiliser une constante en mémoire"),
    0x34: ("bit zp,x", "lda zp,x puis and"), 0x3C: ("bit abs,x", "idem"),
    0x7C: ("jmp (abs,x)", "table de sauts : empiler l'adresse - 1 puis rts"),
    0x12: ("(zp)", "ora (zp) sans index : ldy #0 puis (zp),y"), 0x32: ("(zp)", "and (zp) : ldy #0"),
    0x52: ("(zp)", "eor (zp) : ldy #0"), 0x72: ("(zp)", "adc (zp) : ldy #0"),
    0x92: ("(zp)", "sta (zp) : ldy #0"), 0xB2: ("(zp)", "lda (zp) : ldy #0"),
    0xD2: ("(zp)", "cmp (zp) : ldy #0"), 0xF2: ("(zp)", "sbc (zp) : ldy #0"),
}
for b in range(0x07, 0x100, 0x10):      # rmb0-7 / smb0-7 (WDC)
    C02[b] = ("rmb/smb", "and/ora sur la mémoire")
for b in range(0x0F, 0x100, 0x10):      # bbr0-7 / bbs0-7 (WDC)
    C02[b] = ("bbr/bbs", "lda / and / branche")


def lire(repertoire):
    """{module: [(adresse, octets, mnémonique, opérande, source, ligne)]} d'après les .lst."""
    modules = {}
    for lst in sorted(Path(repertoire).glob("*.lst")):
        instrs = []
        for n, ligne in enumerate(lst.read_text(errors="replace").splitlines(), 1):
            m = LIGNE.match(ligne)
            if m:
                octets = bytes(int(x, 16) for x in m.group(2).split())
                instrs.append((int(m.group(1), 16), octets, m.group(3), m.group(4).strip(), m.group(5).strip(), n))
        modules[lst.stem] = instrs
    return modules


def est_instruction(octets, mnem):
    """Vrai si la ligne est une instruction (pas une donnée .byte/.word/.fill)."""
    return not mnem.startswith(".") and mnem.isalpha() and len(mnem) == 3 and len(octets) <= 3


def auditer(repertoire):
    """-> (par module {catégorie: [détails]}, total d'instructions par module)."""
    resultat, totaux = {}, {}
    for module, instrs in lire(repertoire).items():
        cats, total = defaultdict(list), 0
        for adr, octets, mnem, oper, src, ligne in instrs:
            if not est_instruction(octets, mnem):
                continue
            total += 1
            op = octets[0]
            if op in C02:
                cats[C02[op][0]].append((adr, f"{mnem} {oper}".strip(), src, ligne))
        resultat[module], totaux[module] = dict(cats), total
    return resultat, totaux


def assembler_nmos(repertoire):
    """Contre-vérification : réassemble chaque .asm avec `.cpu "6502"` (64tass refuse alors tout
    opcode 65C02). -> {module: [messages d'erreur]}. Vide si 64tass est absent."""
    import shutil
    import subprocess
    import tempfile
    if not shutil.which("64tass"):
        return {}
    erreurs = {}
    with tempfile.TemporaryDirectory() as tmp:
        for asm in sorted(Path(repertoire).glob("*.asm")):
            src = re.sub(r'\.cpu\s+"w65c02"', '.cpu "6502"', asm.read_text(errors="replace"))
            cible = Path(tmp) / asm.name
            cible.write_text(src)
            r = subprocess.run(["64tass", "-C", "-a", "--nostart", "-q", "-o", str(Path(tmp) / "x.bin"), str(cible)],
                               capture_output=True, text=True, cwd=tmp)
            msgs = [l for l in (r.stdout + r.stderr).splitlines() if "error" in l.lower()]
            if msgs:
                erreurs[asm.stem] = msgs
    return erreurs


def remplacement(categorie):
    for cat, texte in C02.values():
        if cat == categorie:
            return texte
    return ""


def rapport(repertoire):
    resultat, totaux = auditer(repertoire)
    lignes, global_ = [], Counter()
    lignes.append(f"{'module':<10}{'instr.':>8}{'65C02':>8}  détail")
    for module in sorted(resultat):
        cats = resultat[module]
        n = sum(len(v) for v in cats.values())
        for c, v in cats.items():
            global_[c] += len(v)
        detail = ", ".join(f"{c} {len(v)}" for c, v in sorted(cats.items(), key=lambda kv: -len(kv[1])))
        lignes.append(f"{module:<10}{totaux[module]:>8}{n:>8}  {detail}")
    lignes.append("")
    lignes.append(f"TOTAL : {sum(totaux.values())} instructions, {sum(global_.values())} propres au 65C02 "
                  f"({100 * sum(global_.values()) / max(1, sum(totaux.values())):.2f} %)")
    for c, n in global_.most_common():
        lignes.append(f"  {c:<14}{n:>5}  -> {remplacement(c)}")
    err = assembler_nmos(repertoire)
    lignes.append("")
    lignes.append("Contre-vérification 64tass en mode 6502 : "
                  + (", ".join(f"{m} {len(e)} erreur(s)" for m, e in err.items()) if err else "aucune erreur"))
    return "\n".join(lignes), resultat, totaux


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--json"]
    rep = args[0] if args else POP_NEO / "build/asm"
    texte, resultat, totaux = rapport(rep)
    if "--json" in sys.argv:
        print(json.dumps({m: {c: len(v) for c, v in cats.items()} for m, cats in resultat.items()}, indent=1))
    else:
        print(texte)
