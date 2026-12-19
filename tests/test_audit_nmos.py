"""US-001 : audit NMOS du code d'origine."""
import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import audit_nmos as a  # noqa: E402

POP_NEO = Path(os.environ.get("POP_NEO", Path.home() / "Projets/Neo6502POP"))
ASM = POP_NEO / "build/asm"
reel = pytest.mark.skipif(not list(ASM.glob("*.lst")), reason="listings de Neo6502POP absents (make build)")


def test_opcodes_c02_connus():
    for op in (0x80, 0xDA, 0x5A, 0xFA, 0x7A, 0x64, 0x9C, 0x04, 0x14, 0x1A, 0x3A, 0x89, 0x7C, 0xB2):
        assert op in a.C02, hex(op)
    for op in (0xA9, 0x4C, 0x20, 0x60, 0xEA, 0x6C):   # lda #, jmp, jsr, rts, nop, jmp (abs)
        assert op not in a.C02, hex(op)


def test_listing_synthetique(tmp_path):
    (tmp_path / "X.lst").write_text(
        ".1000\ta9 01\t\tlda #$01\t lda #1\n"
        ".1002\t80 fe\t\tbra $1002\t bra here\n"
        ".1004\t9c 00 20\tstz $2000\t stz $2000\n"
        ".1007\t1a\t\tinc a\t inc a\n"
        ".1008\t60\t\trts\t rts\n"
        ">100a\t\t\t\t\tdata .fill 4\n")
    res, tot = a.auditer(tmp_path)
    assert tot["X"] == 5
    assert {c: len(v) for c, v in res["X"].items()} == {"bra": 1, "stz": 1, "inc a": 1}


@reel
def test_code_d_origine_quasi_nmos():
    res, tot = a.auditer(ASM)
    fautifs = {m: {c: len(v) for c, v in cats.items()} for m, cats in res.items() if cats}
    assert fautifs == {"GRAFIX": {"phy": 2, "tsb": 1, "trb": 1}}
    assert sum(tot.values()) > 12000


@reel
def test_les_quatre_instructions_sont_la_vitesse_iigs():
    res, _ = a.auditer(ASM)
    sources = [x[2] for v in res["GRAFIX"].values() for x in v]
    assert any("$c036" in s.lower() for s in sources)       # registre de vitesse de l'Apple IIgs


@reel
@pytest.mark.skipif(not shutil.which("64tass"), reason="64tass absent")
def test_reassemblage_6502_seule_grafix_echoue():
    err = a.assembler_nmos(ASM)
    assert set(err) == {"GRAFIX"}
