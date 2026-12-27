"""Ligne d'état sous l'image (src/regles.s) : caractères repris de la ROM à la construction, messages, points de vie."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phosphoric as ph  # noqa: E402

# 12 caractères par message ; d et u : dizaines et unités
MESSAGES = (" " * 12, " NIVEAU du  ", "TAPEZ ESPACE", " du MINUTES ", "du SECONDES ")
PLEIN = (0, 0b110000, 0b111100, 0b111111, 0b111100, 0b110000, 0)
VIDE = (0, 0b110000, 0b101100, 0b100011, 0b101100, 0b110000, 0)
ADVERSAIRE = tuple(int(f"{v:06b}"[::-1], 2) for v in PLEIN)
LETTRES = " " + "".join(sorted({c for m in MESSAGES for c in m if c.isupper()}))
CARACTERES = "0123456789" + LETTRES


def dessins():
    """7 octets d'écran par caractère : CARACTERES (police de la ROM, sans sa huitième ligne, vide), puis plein, vide, adversaire."""
    rom = Path(ph.ROM).read_bytes()[0xFC78 - 0xC000:]
    s = [tuple(rom[8 * (ord(c) - 32) + k] & 0x3F for k in range(7)) for c in CARACTERES]
    return [bytes(v | 0x40 for v in d) for d in (*s, PLEIN, VIDE, ADVERSAIRE)]


def macro():
    n = len(CARACTERES)
    codes = {c: 7 * k for k, c in enumerate(CARACTERES)} | {"d": 0xFE, "u": 0xFF}
    octets = ", ".join(str(b) for d in dessins() for b in d)
    texte = ", ".join(str(codes[c]) for m in MESSAGES for c in m)
    assert 7 * (n + 3) < 0xFE
    return (f"TX_D = $FE\nTX_ESP = {codes[' ']}\nGL_PLEIN = {7 * n}\nGL_VIDE = {7 * n + 7}\nGL_ADV = {7 * n + 14}\n"
            f"MAC_ETAT .segment\nrg_car: .byte {octets}\nrg_txt: .byte {texte}\n.endm\n")
