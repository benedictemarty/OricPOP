"""E6.3 : la HAL laisse la page zéro du code d'origine intacte, quelles que soient ses valeurs."""
import random
import re
import shutil
import struct
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import phosphoric as ph  # noqa: E402

_absent = not (Path(ph.EMU).exists() and shutil.which("64tass") and (Path.home() / "Projets/Neo6502POP/tools").exists())
pytestmark = pytest.mark.skipif(_absent, reason="Phosphoric, 64tass ou Neo6502POP absent")
if not _absent:
    import images_oric as io  # noqa: E402
    import salle_oric as so  # noqa: E402
    from test_lay import oracle  # noqa: E402

COLS, LIGNES = 40, 192
PERSOS = [("IMG.CHTAB1", 39, 12, 188, 1, 4), ("IMG.CHTAB1", 12, 30, 150, 4, 4 | 0x80)]


def lire(e, adr, n):
    return b"".join(bytes.fromhex(e.cmd(f"read {a:X} {min(0x1000, adr + n - a):X}")[3:].replace(" ", ""))
                    for a in range(adr, adr + n, 0x1000))


def executer(zp, raw=0):
    """Rend (page zéro finale, écran, état 'fin' ou 'erreur') ; la page zéro initiale est ZP (256 octets)."""
    cle = Path(tempfile.mkdtemp(prefix="cle-"))
    so.ecrire_cle(cle, [(1, 1)])
    tables = io.lire_table(io.fichier_table("IMG.CHTAB1"))
    params, blocs, adr = bytearray([len(PERSOS)]), [], 0x4100
    for nom, num, x, y, sh, op in PERSOS:
        larg, haut, octets = tables[num]
        blocs.append((adr, octets))
        params += struct.pack("<HBBBBBBBBBB", adr, larg, haut, x, y, sh, op, 0, 40, 0, 192)
        adr += len(octets)
    binf, lab = ph.assembler(ROOT / "tests/hal_test.s", ["T_NIVEAU=1", "T_SALLE=1", f"NPERSO={len(PERSOS)}", f"RAW={raw}"])
    e = ph.Emu(cle)
    try:
        d = Path(tempfile.mkdtemp(prefix="zp-"))
        (d / "zp.bin").write_bytes(zp)
        (d / "params.bin").write_bytes(bytes(params))
        e.cmd(f"load-mem {binf} 500")
        e.cmd(f"load-mem {d / 'params.bin'} 4000")
        for k, (a, octets) in enumerate(blocs):
            (d / f"i{k}.bin").write_bytes(octets)
            e.cmd(f"load-mem {d / f'i{k}.bin'} {a:X}")
        e.cmd(f"load-mem {d / 'zp.bin'} 0")
        e.cmd(f"set PC {lab['debut']:X}")
        e.cmd(f"break {lab['fin']:X}")
        e.cmd(f"break {lab['erreur']:X}")
        e.cmd("continue")
        stop = e.attendre("EVT stopped")
        pc = int(re.search(r"pc=([0-9A-Fa-f]+)", stop).group(1), 16)
        return lire(e, 0, 256), lire(e, 0xA000, LIGNES * COLS), "fin" if pc == lab["fin"] else "erreur"
    finally:
        e.fin()


def voulu():
    ecran = so.reference(1, 1)
    tables = io.lire_table(io.fichier_table("IMG.CHTAB1"))
    for nom, num, x, y, sh, op in PERSOS:
        larg, haut, octets = tables[num]
        ecran = oracle(ecran, octets, larg, haut, x, y, sh, op, 0, 40, 0, 192)
    return ecran


@pytest.mark.parametrize("graine", [1, 2, 3])
def test_page_zero_intacte_et_resultat_independant(graine):
    r = random.Random(graine)
    zp = bytes(r.randrange(256) for _ in range(256))
    zp_fin, ecran, etat = executer(zp)
    assert etat == "fin"
    assert zp_fin == zp, [hex(i) for i in range(256) if zp_fin[i] != zp[i]]
    assert ecran == voulu()


def test_controle_negatif_sans_sauvegarde_la_page_zero_change():
    """Sans les points d'entrée de la HAL (RAW = 1), la page zéro est abîmée dans les zones annoncées : le test ci-dessus mesure bien quelque chose."""
    zp = bytes(random.Random(9).randrange(256) for _ in range(256))
    zp_fin, ecran, etat = executer(zp, raw=1)
    assert etat == "fin"
    modifies = [i for i in range(256) if zp_fin[i] != zp[i]]
    assert len(modifies) >= 20, modifies
    assert all(0xC0 <= i <= 0xFF for i in modifies), [hex(i) for i in modifies]    # seulement les deux zones de la HAL
